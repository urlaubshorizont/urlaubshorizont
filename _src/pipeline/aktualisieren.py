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
import re
import sys
import time
import urllib.parse
import urllib.request

# Windows-Konsole kann Namen wie „Hersonissos“ in Griechisch nicht ausgeben: immer UTF-8, sonst bricht der Lauf ab
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
sys.path.insert(0, os.path.join(SRC, "config"))
from nischen import ANKER, NISCHEN, WEGE  # noqa: E402

OUT = os.environ.get("UW_ORTE") or os.path.join(ROOT, "_daten", "orte")   # UW_ORTE: Zwischenablage zum Prüfen
UA = "urlaubsweiser.de-datenlauf/1.0 (+https://urlaubsweiser.de)"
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
                res = http_json(url, {"data": q}, tries=1)
                if "runtime error" in res.get("remark", "") or "timed out" in res.get("remark", ""):
                    raise RuntimeError("Teilantwort: " + res["remark"][:80])  # überlastet, Ergebnis unvollständig
                return res["elements"]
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
def strand_finden(p, radius):
    """Alle Strände (natural=beach) im Umkreis. Ziele sind Punkte entlang der Strandumrisse, etwa alle 100 m.
    So zählt der Weg bis zum Sand, nicht bis zur Mitte einer langen Strandfläche. Welche Punkte geroutet werden,
    entscheidet strand_ziele() anhand der Hotels."""
    q = f"[out:json][timeout:90];({p['osm']}(around:{radius + 500},{p['lat']},{p['lon']}););out geom;"
    els = overpass(q)
    punkte = []
    for e in els:
        name = lesbarer_name(e.get("tags", {}))   # nur lateinische Schrift, sonst ohne Namen
        if e["type"] == "node":
            geo = [{"lat": e["lat"], "lon": e["lon"]}]
        elif e["type"] == "way":
            geo = e.get("geometry", [])
        else:
            geo = [g for m in e.get("members", []) for g in m.get("geometry", [])]
        letzter = None
        for g in geo:
            pt = (round(g["lat"], 6), round(g["lon"], 6))
            if letzter is None or luftlinie(pt, letzter) >= 100:
                punkte.append((pt, name))
                letzter = pt
    mitte = (p["lat"], p["lon"])
    punkte.sort(key=lambda x: luftlinie(x[0], mitte))
    auswahl = punkte[:40]
    if not auswahl:
        return {**p, "gefunden": False, "lat_osm": None, "lon_osm": None, "ziele": []}
    namen = sorted({lesbarer_name(e.get("tags", {})) for e in els} - {""})
    return {**p, "gefunden": True, "lat_osm": auswahl[0][0][0], "lon_osm": auswahl[0][0][1],
            "ziele": [a for a, _ in auswahl], "ziel_namen": [n for _, n in auswahl], "_alle": punkte,
            "strände": len(els), "osm_treffer": namen[:8]}


def strand_ziele(p, hotels, je_hotel=2, max_ziele=60):
    """Je Hotel die nächsten Strandpunkte (Luftlinie); davon die häufigsten, höchstens max_ziele."""
    alle = p.pop("_alle", None)
    if not alle:
        return
    zaehler = {}
    for h in hotels:
        naechste = sorted(range(len(alle)), key=lambda k: luftlinie(alle[k][0], (h["lat"], h["lon"])))[:je_hotel]
        for k in naechste:
            zaehler[k] = zaehler.get(k, 0) + 1
    wahl = sorted(zaehler, key=lambda k: -zaehler[k])[:max_ziele]
    p["ziele"] = [alle[k][0] for k in wahl]
    p["ziel_namen"] = [alle[k][1] for k in wahl]


def punkt_finden(p):
    """Sucht den Zielpunkt (Terminal, Arena …) in OSM nahe der ungefähren Lage.

    Ergebnis enthält "ziele": die Eingänge (entrance) des gefundenen Gebäudes. Wege werden zum nächsten Eingang
    berechnet, nicht zur Gebäudemitte (sonst wirkt ein Hotel gegenüber dem Terminal 10 Minuten entfernt).
    Ohne eingetragene Eingänge dient die Gebäudemitte als Ziel."""
    q = (f"[out:json][timeout:60];({p['osm']}(around:3000,{p['lat']},{p['lon']}););out center;out count;"
         f'way._;node(w)["entrance"];out;')
    els = overpass(q)
    trenn = next((k for k, e in enumerate(els) if e["type"] == "count"), len(els))
    kand, eing = els[:trenn], {e["id"]: e for e in els[trenn + 1:]}
    if not kand:
        return {**p, "gefunden": False, "lat_osm": None, "lon_osm": None, "ziele": []}

    def ziele_von(auswahl):
        z = [(e["lat"], e["lon"]) for w in auswahl if w["type"] == "way"
             for nid in w.get("nodes", []) if nid in eing for e in [eing[nid]]]
        z = list(dict.fromkeys((round(a, 6), round(b, 6)) for a, b in z))
        return z or [tuple(round(x, 6) for x in lage(w)) for w in auswahl]

    if p["osm"].startswith('nwr["aeroway"="terminal"]'):
        # Flughafen: Passagierterminals nach Namen (je Anker einstellbar), dazu unbenannte Terminalteile direkt daneben
        muster = re.compile(p.get("terminal_namen") or r"^terminal\b", re.I)
        benannt = [e for e in kand if muster.search(e.get("tags", {}).get("name", ""))] or kand
        mitte = (sum(lage(e)[0] for e in benannt) / len(benannt), sum(lage(e)[1] for e in benannt) / len(benannt))
        auswahl = benannt + [e for e in kand if e not in benannt and not e.get("tags", {}).get("name")
                             and luftlinie(lage(e), mitte) < 600]
        return {**p, "gefunden": True, "lat_osm": round(mitte[0], 6), "lon_osm": round(mitte[1], 6),
                "ziele": ziele_von(auswahl)[:20],
                "osm_treffer": [e.get("tags", {}).get("name", "") for e in auswahl][:8]}
    # Sonst: echte Gebäude/Flächen vor Linien und Punkten (z. B. Arena statt Dachbogen oder Haltestelle)
    flaeche = [e for e in kand if e["type"] != "node" and any(k in e.get("tags", {}) for k in
               ("building", "leisure", "amenity", "landuse", "aeroway", "man_made"))]
    best = min(flaeche or kand, key=lambda e: luftlinie(lage(e), (p["lat"], p["lon"])))
    c = lage(best)
    return {**p, "gefunden": True, "lat_osm": round(c[0], 6), "lon_osm": round(c[1], 6), "ziele": ziele_von([best])[:20],
            "osm_id": f"{best['type'][0]}{best['id']}", "osm_name": best.get("tags", {}).get("name", ""),
            "abweichung_m": round(luftlinie(c, (p["lat"], p["lon"])))}


def hotels_holen(punkte, radius):
    seen = {}
    for p in punkte:
        if not p["gefunden"]:
            continue
        q = (f'[out:json][timeout:120];(nwr["tourism"~"^(hotel|motel|guest_house|hostel)$"]'
             f'(around:{radius},{p["lat"] if p.get("art") == "strand" else p["lat_osm"]},'
             f'{p["lon"] if p.get("art") == "strand" else p["lon_osm"]}););out center tags;')
        for e in overpass(q):
            seen[f"{e['type'][0]}{e['id']}"] = e
        time.sleep(3)
    return list(seen.values())


LATEIN = re.compile(r"[A-Za-zÀ-ɏ]")


FREMD = re.compile(r"[Ͱ-ϿЀ-ӿ֐-ۿݐ-ݿࢠ-ࣿﭐ-﻿]+")


# Griechische und kyrillische Buchstaben, die in lateinischen Namen als Ersatz auftauchen („Eλia“, „Mahmоud“)
GLEICH = str.maketrans("ΑΒΕΖΗΙΚΜΝΟΡΤΥΧαεικνορτυχλАВЕКМНОРСТХаеорсухіј", "ABEZHIKMNOPTYXaeikvoptuxlABEKMHOPCTXaeopcyxij")


def nur_latein(v):
    """Gemischte Namen: einzelne Ersatzbuchstaben in lateinischen Wörtern angleichen, Wörter ganz in fremder
    Schrift entfernen. Bleibt kein lesbares Wort übrig, leer zurückgeben (dann greift die nächste Namensvariante)."""
    if not FREMD.search(v):
        return v
    woerter = []
    for w in v.split():
        if LATEIN.search(w):
            w = w.translate(GLEICH)
            if FREMD.search(w):
                w = FREMD.sub("", w)
        else:
            w = FREMD.sub("", w)
        if w:
            woerter.append(w)
    v = " ".join(woerter)
    v = re.sub(r"\(\s*\)", "", v)
    if re.fullmatch(r"\(([^()]*)\)(.*)", v):          # „(Chaika Beach) / Metropol“
        v = re.sub(r"^\(([^()]*)\)", lambda t: t.group(1), v)
    v = re.sub(r"\s{2,}", " ", v).strip(" -/|,")
    return v if re.search(r"[A-Za-zÀ-ɏ]{3,}", v) else ""


def lesbarer_name(t):
    """Name in lateinischer Schrift: arabische, kyrillische oder griechische Namen sind für Leser
    der Seite nicht nutzbar. Dann deutsche, englische oder internationale Variante nehmen."""
    for k in ("name", "name:de", "name:en", "int_name", "name:latin", "name:fr", "name:it", "name:es"):
        v = (t.get(k) or "").strip()
        if v and LATEIN.search(v) and len(LATEIN.findall(nur_latein(v))) >= 3:   # „M“, „Kr“: kein nutzbarer Name
            return nur_latein(v)
    return ""


def namens_schluessel(name):
    return re.sub(r"[^0-9a-zÀ-ɏ]", "", name.lower())


def normalisieren(els, abruf):
    out = []
    for e in els:
        t = e.get("tags", {})
        name = lesbarer_name(t)
        if not name:
            continue  # ohne Namen in lateinischer Schrift nicht brauchbar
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
    # Dubletten (gleicher Name ohne Satzzeichen, < 300 m, z. B. Punkt + Gebäude) zusammenführen
    out.sort(key=lambda h: (namens_schluessel(h["name"]), h["id"]))
    merged = []
    for h in out:
        dup = next((m for m in merged if namens_schluessel(m["name"]) == namens_schluessel(h["name"])
                    and luftlinie((m["lat"], m["lon"]), (h["lat"], h["lon"])) < 300), None)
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


def wege(hotels, punkte, verkehrsarten=("fuss", "auto")):
    """Fußweg und Autofahrt je Hotel zum nächsten Eingang jedes Zielpunkts (OSRM-Table, Blöcke à 60).

    Je Weg: {"luftlinie_m", "fuss": {"m", "min"} | None, "auto": {...} | None}. Unplausible Routen (riesige Umwege,
    Fähren mit Wartezeit) werden verworfen. Welcher Weg zuerst angezeigt wird, entscheidet build.py (WEGE)."""
    verworfen = 0
    for i, p in enumerate(punkte):
        ziele = [tuple(z) for z in (p.get("ziele") or ([(p["lat_osm"], p["lon_osm"])] if p["gefunden"] else []))]
        for h in hotels:
            h.setdefault("wege", [None] * len(punkte))
            if ziele:
                h["wege"][i] = {"luftlinie_m": round(min(luftlinie((h["lat"], h["lon"]), z) for z in ziele)),
                                "fuss": None, "auto": None}
        if not ziele:
            continue
        nz = len(ziele)
        groesse = max(20, 100 - nz)   # öffentlicher OSRM-Server: höchstens 100 Koordinaten je Anfrage
        for verkehr in verkehrsarten:
            for start in range(0, len(hotels), groesse):
                block = hotels[start:start + groesse]
                coords = ";".join([f"{z[1]},{z[0]}" for z in ziele] + [f"{h['lon']},{h['lat']}" for h in block])
                url = (ROUTING[verkehr] + coords
                       + "?sources=" + ";".join(str(k) for k in range(nz, nz + len(block)))
                       + "&destinations=" + ";".join(str(k) for k in range(nz))
                       + "&annotations=duration,distance")
                try:
                    res = http_json(url, tries=3)
                except Exception as e:
                    print(f"   Routing {verkehr} nicht verfügbar ({e}); nur Luftlinie")
                    break
                for h, durs, dists in zip(block, res.get("durations", []), res.get("distances", [])):
                    w = h["wege"][i]
                    beste = None
                    for k, (z, dur, dist) in enumerate(zip(ziele, durs or [], dists or [])):
                        if dur is None or dist is None:
                            continue
                        if not plausibel(dist, dur, luftlinie((h["lat"], h["lon"]), z)):
                            verworfen += 1
                            continue
                        if beste is None or dur < beste[0]:
                            beste = (dur, dist, k)
                    if beste:
                        w[verkehr] = {"m": round(beste[1]), "min": max(1, round(beste[0] / 60))}
                        name = (p.get("ziel_namen") or [""] * nz)[beste[2]]
                        if name:
                            w[verkehr]["ziel"] = name
                time.sleep(2)
    if verworfen:
        print(f"   {verworfen} unplausible Routen verworfen")


def lauf(anker):
    n = NISCHEN[anker["nische"]]
    abruf = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    print(f"== {anker['nische']}/{anker['id']}: {anker['name']}")
    punkte = []
    for p in anker["punkte"]:
        r = strand_finden(p, n["radius"]) if p.get("art") == "strand" else punkt_finden(p)
        msg = (f"gefunden ({r.get('osm_name') or ', '.join(x for x in r.get('osm_treffer', []) if x)[:60]}, "
               f"{r.get('abweichung_m', 0)} m von Suchmitte, {len(r['ziele'])} Ziel(e)/Eingänge)") if r["gefunden"] else "NICHT gefunden"
        print(f"   Punkt {p['name']}: {msg}")
        punkte.append(r)
        time.sleep(2)
    path = os.path.join(OUT, f"{anker['nische']}-{anker['id']}.json")
    if not any(p["gefunden"] for p in punkte):
        raise RuntimeError("Zielpunkt nicht gefunden; bisherige Daten bleiben unverändert")
    hotels = normalisieren(hotels_holen(punkte, n["radius"]), abruf)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            vorher = len(json.load(f).get("hotels", []))
        if vorher >= 10 and len(hotels) < vorher * 0.5:
            raise RuntimeError(f"nur {len(hotels)} statt bisher {vorher} Unterkünfte; vermutlich unvollständige "
                               "Antwort, bisherige Daten bleiben unverändert")
    for p in punkte:
        if p.get("art") == "strand":
            strand_ziele(p, hotels)
    wege(hotels, punkte, ("fuss",) if n.get("nur_fuss") else ("fuss", "auto"))

    def key(h):  # grobe Vorsortierung nach kürzester Strecke; build.py sortiert endgültig
        ws = [w for w in h["wege"] if w]
        return min(min([r["m"] for r in (w["fuss"], w["auto"]) if r] or [w["luftlinie_m"]]) for w in ws) if ws else 10 ** 9
    hotels.sort(key=key)
    os.makedirs(OUT, exist_ok=True)
    daten = {"anker": {k: v for k, v in anker.items() if k != "punkte"}, "punkte": punkte,
             "radius_m": n["radius"], "verkehr": n["verkehr"], "abruf": abruf,
             "quelle": "OpenStreetMap (ODbL), Routing: routing.openstreetmap.de", "hotels": hotels}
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
