"""Datenlauf: holt Hotels aus OpenStreetMap, berechnet Wege und speichert alles im gemeinsamen Schema.

Aufruf (im Projektordner):
  python _src/pipeline/aktualisieren.py              alle Anker
  python _src/pipeline/aktualisieren.py kiel hamburg nur Anker mit diesen IDs

Ergebnis: _daten/orte/<nische>-<id>.json (wird committet; build.py liest nur diese Dateien).
Reine Datenverarbeitung ohne KI. Quellen: OpenStreetMap (ODbL, © OpenStreetMap-Mitwirkende),
Routing über routing.openstreetmap.de (FOSSGIS). Beide Dienste sparsam nutzen (Pausen, Wiederholung).
"""
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
sys.path.insert(0, os.path.join(SRC, "config"))
from nischen import ANKER, NISCHEN, WEGE  # noqa: E402

OUT = os.path.join(ROOT, "_daten", "orte")
UA = "urlaubshorizont.de-datenlauf/1.0 (+https://urlaubshorizont.de)"
OVERPASS = ["https://overpass-api.de/api/interpreter",
            "https://overpass.private.coffee/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
ROUTING = {"fuss": "https://routing.openstreetmap.de/routed-foot/table/v1/driving/",
           "auto": "https://routing.openstreetmap.de/routed-car/table/v1/driving/"}
TYPEN = {"hotel": "Hotel", "motel": "Motel", "guest_house": "Pension", "hostel": "Hostel"}


# ---------------------------------------------------------------- Hilfen
def http_json(url, data=None, tries=6):
    last = None
    for i in range(tries):
        try:
            body = urllib.parse.urlencode(data).encode() if data else None
            req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except Exception as e:  # Server ausgelastet, Zeitüberschreitung, HTML statt JSON
            last = e
            time.sleep(min(60, 5 * (i + 1)))
    raise RuntimeError(f"{url}: {last}")


def overpass(q):
    errors = []
    for _ in range(3):
        for url in OVERPASS:
            try:
                return http_json(url, {"data": q}, tries=1)["elements"]
            except Exception as e:
                errors.append(str(e)[:120])
                time.sleep(5)
        time.sleep(30)
    raise RuntimeError("Overpass nicht erreichbar: " + " | ".join(errors[-3:]))


def luftlinie(a, b):
    r = 6371000
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    return 2 * r * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))


def lage(e):
    return (e["lat"], e["lon"]) if "lat" in e else (e["center"]["lat"], e["center"]["lon"])


# ---------------------------------------------------------------- Schritte
def punkt_finden(p):
    """Sucht den Zielpunkt (Terminal, Arena …) in OSM nahe der ungefähren Lage."""
    els = overpass(f"[out:json][timeout:60];({p['osm']}(around:3000,{p['lat']},{p['lon']}););out center tags;")
    if not els:
        return {**p, "gefunden": False, "lat_osm": None, "lon_osm": None}
    if p["osm"].startswith('nwr["aeroway"="terminal"]'):
        # Flughafen: Mittelpunkt der Passagierterminals („Terminal …“), sonst aller Terminals
        benannt = [e for e in els if e.get("tags", {}).get("name", "").lower().startswith("terminal")]
        els = benannt or els
        pts = [lage(e) for e in els]
        c = (sum(x[0] for x in pts) / len(pts), sum(x[1] for x in pts) / len(pts))
        return {**p, "gefunden": True, "lat_osm": round(c[0], 6), "lon_osm": round(c[1], 6),
                "osm_treffer": [e.get("tags", {}).get("name", "") for e in els][:6]}
    best = min(els, key=lambda e: luftlinie(lage(e), (p["lat"], p["lon"])))
    c = lage(best)
    return {**p, "gefunden": True, "lat_osm": round(c[0], 6), "lon_osm": round(c[1], 6),
            "osm_id": f"{best['type'][0]}{best['id']}", "osm_name": best.get("tags", {}).get("name", ""),
            "abweichung_m": round(luftlinie(c, (p["lat"], p["lon"])))}


def hotels_holen(punkte, radius):
    seen = {}
    for p in punkte:
        if not p["gefunden"]:
            continue
        q = (f'[out:json][timeout:120];(nwr["tourism"~"^(hotel|motel|guest_house|hostel)$"]'
             f'(around:{radius},{p["lat_osm"]},{p["lon_osm"]}););out center tags;')
        for e in overpass(q):
            seen[f"{e['type'][0]}{e['id']}"] = e
        time.sleep(3)
    return list(seen.values())


def normalisieren(els, abruf):
    out = []
    for e in els:
        t = e.get("tags", {})
        name = (t.get("name") or "").strip()
        if not name:
            continue  # ohne Namen nicht brauchbar
        lat, lon = lage(e)
        sterne = t.get("stars", "").replace(",", ".").rstrip("S").strip()
        try:
            sterne = float(sterne) if sterne else None
            if sterne is not None and not 0 < sterne <= 5:
                sterne = None
        except ValueError:
            sterne = None
        strasse = " ".join(x for x in (t.get("addr:street"), t.get("addr:housenumber")) if x)
        ort = " ".join(x for x in (t.get("addr:postcode"), t.get("addr:city")) if x)
        out.append({
            "id": f"osm-{e['type'][0]}{e['id']}",
            "name": name,
            "typ": TYPEN.get(t.get("tourism"), "Unterkunft"),
            "lat": round(lat, 6), "lon": round(lon, 6),
            "sterne": sterne,
            "marke": t.get("brand") or None,
            "website": t.get("website") or t.get("contact:website") or None,
            "adresse": ", ".join(x for x in (strasse, ort) if x) or None,
            "zimmer": t.get("rooms") or None,
            "rollstuhl": t.get("wheelchair") or None,
            "hunde": t.get("dog") or t.get("pets") or None,
            "quelle": "OpenStreetMap", "abruf": abruf,
            # Felder für spätere Feeds (Phase 3): preis_ab, preis_stand, programme [{programm, link, preis}]
            "programme": [],
        })
    # Dubletten (gleicher Name, < 150 m, z. B. Punkt + Gebäude) zusammenführen
    out.sort(key=lambda h: (h["name"].lower(), h["id"]))
    merged = []
    for h in out:
        dup = next((m for m in merged if m["name"].lower() == h["name"].lower()
                    and luftlinie((m["lat"], m["lon"]), (h["lat"], h["lon"])) < 150), None)
        if dup:
            for k, v in h.items():
                if dup.get(k) in (None, "", []) and v not in (None, "", []):
                    dup[k] = v
        else:
            merged.append(h)
    return merged


def plausibel(weg_m, sek, luft_m):
    kmh = (weg_m / 1000) / (sek / 3600) if sek else 99
    return weg_m <= WEGE["plausibel_faktor"] * luft_m + WEGE["plausibel_puffer_m"] and kmh >= WEGE["plausibel_min_kmh"]


def wege(hotels, punkte):
    """Fußweg und Autofahrt je Hotel zu jedem Zielpunkt (OSRM-Table, Blöcke à 80).

    Je Weg: {"luftlinie_m", "fuss": {"m", "min"} | None, "auto": {...} | None}. Unplausible Routen (riesige Umwege,
    z. B. weil der Punkt auf einer Insel im Routennetz liegt) werden verworfen. Welcher Weg zuerst angezeigt wird,
    entscheidet build.py nach WEGE in nischen.py."""
    verworfen = 0
    for i, p in enumerate(punkte):
        for h in hotels:
            h.setdefault("wege", [None] * len(punkte))
            if p["gefunden"]:
                h["wege"][i] = {"luftlinie_m": round(luftlinie((h["lat"], h["lon"]), (p["lat_osm"], p["lon_osm"]))),
                                "fuss": None, "auto": None}
        if not p["gefunden"]:
            continue
        for verkehr in ("fuss", "auto"):
            for start in range(0, len(hotels), 80):
                block = hotels[start:start + 80]
                coords = ";".join([f"{p['lon_osm']},{p['lat_osm']}"] + [f"{h['lon']},{h['lat']}" for h in block])
                url = (ROUTING[verkehr] + coords + "?sources=" + ";".join(str(k) for k in range(1, len(block) + 1))
                       + "&destinations=0&annotations=duration,distance")
                try:
                    res = http_json(url, tries=3)
                except Exception as e:
                    print(f"   Routing {verkehr} nicht verfügbar ({e}); nur Luftlinie")
                    break
                for h, dur, dist in zip(block, res.get("durations", []), res.get("distances", [])):
                    if not dur or dur[0] is None:
                        continue
                    w = h["wege"][i]
                    if plausibel(dist[0], dur[0], w["luftlinie_m"]):
                        w[verkehr] = {"m": round(dist[0]), "min": max(1, round(dur[0] / 60))}
                    else:
                        verworfen += 1
                time.sleep(2)
    if verworfen:
        print(f"   {verworfen} unplausible Routen verworfen (nur Luftlinie bzw. anderer Verkehrsweg)")


def lauf(anker):
    n = NISCHEN[anker["nische"]]
    abruf = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    print(f"== {anker['nische']}/{anker['id']}: {anker['name']}")
    punkte = []
    for p in anker["punkte"]:
        r = punkt_finden(p)
        msg = (f"gefunden ({r.get('osm_name') or ', '.join(r.get('osm_treffer', []))[:60]}, "
               f"{r.get('abweichung_m', 0)} m von Suchmitte)") if r["gefunden"] else "NICHT gefunden"
        print(f"   Punkt {p['name']}: {msg}")
        punkte.append(r)
        time.sleep(2)
    hotels = normalisieren(hotels_holen(punkte, n["radius"]), abruf)
    wege(hotels, punkte)

    def key(h):  # grobe Vorsortierung nach kürzester Strecke; build.py sortiert endgültig
        ws = [w for w in h["wege"] if w]
        return min(min([r["m"] for r in (w["fuss"], w["auto"]) if r] or [w["luftlinie_m"]]) for w in ws) if ws else 10 ** 9
    hotels.sort(key=key)
    os.makedirs(OUT, exist_ok=True)
    daten = {"anker": {k: v for k, v in anker.items() if k != "punkte"}, "punkte": punkte,
             "radius_m": n["radius"], "verkehr": n["verkehr"], "abruf": abruf,
             "quelle": "OpenStreetMap (ODbL), Routing: routing.openstreetmap.de", "hotels": hotels}
    path = os.path.join(OUT, f"{anker['nische']}-{anker['id']}.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    print(f"   {len(hotels)} Unterkünfte gespeichert -> {os.path.relpath(path, ROOT)}")
    return len(hotels)


def main():
    wahl = set(sys.argv[1:])
    fehler = []
    for a in ANKER:
        if NISCHEN[a["nische"]].get("quelle") == "feed":
            continue
        if wahl and a["id"] not in wahl and f"{a['nische']}-{a['id']}" not in wahl:
            continue
        try:
            lauf(a)
        except Exception as e:
            print(f"   FEHLER: {e}")
            fehler.append(f"{a['nische']}-{a['id']}")
        time.sleep(3)
    if fehler:
        print("Fehlgeschlagen:", ", ".join(fehler))
        sys.exit(1)


if __name__ == "__main__":
    main()
