"""Kartengrund je Finder-Seite aus OpenStreetMap: Wasser, Küste, Grün, Strand, Flughafenflächen, Straßen, Bahn.

Aufruf (im Projektordner):  python _src/pipeline/kartengrund.py [nische-id …] [--neu]
Ergebnis: _daten/karten/<nische>-<id>.json mit vereinfachten Linien und Flächen (Länge/Breite, 5 Nachkommastellen).
Der Ausschnitt kommt aus build.karten_rahmen, also genau der Ausschnitt der Karte auf der Seite (plus Rand).
Ohne --neu werden vorhandene Dateien übersprungen, solange der Ausschnitt noch hineinpasst.
Lizenz: ODbL, Nachweis „© OpenStreetMap-Mitwirkende“ steht unter jeder Karte.
"""
import datetime as dt
import json
import math
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import build  # noqa: E402
from aktualisieren import overpass  # noqa: E402

OUT = os.path.join(ROOT, "_daten", "karten")
RAND = 0.3   # Zuschlag je Seite beim Abruf, damit Linien sauber aus dem Bild laufen

# Ebene: (Art, Overpass-Filter). Art "flaeche" = Polygone, "linie" = Linien
EBENEN = {
    "kueste": ("linie", ['way["natural"="coastline"]']),
    "wasser": ("flaeche", ['nwr["natural"="water"]', 'nwr["waterway"="riverbank"]', 'way["landuse"="reservoir"]',
                           'way["landuse"="basin"]']),
    "fluss": ("linie", ['way["waterway"~"^(river|canal)$"]']),
    "gruen": ("flaeche", ['nwr["landuse"~"^(forest|grass|meadow|recreation_ground|village_green|cemetery|allotments)$"]',
                          'nwr["natural"~"^(wood|scrub|heath|grassland)$"]',
                          'nwr["leisure"~"^(park|golf_course|garden|nature_reserve)$"]']),
    "strand": ("flaeche", ['nwr["natural"="beach"]']),
    "vorfeld": ("flaeche", ['nwr["aeroway"~"^(apron|terminal)$"]']),
    "rollbahn": ("linie", ['way["aeroway"="runway"]']),
    "rollweg": ("linie", ['way["aeroway"="taxiway"]']),
    "bahn": ("linie", ['way["railway"="rail"][!"service"]']),
    "autobahn": ("linie", ['way["highway"~"^(motorway|trunk|motorway_link|trunk_link)$"]']),
    "hauptstrasse": ("linie", ['way["highway"~"^(primary|secondary|primary_link|secondary_link)$"]']),
    "strasse": ("linie", ['way["highway"~"^(tertiary|tertiary_link)$"]']),
    "nebenstrasse": ("linie", ['way["highway"~"^(residential|unclassified|living_street|pedestrian)$"]']),
}


def ebenen_fuer(breite_m):
    """Bei großen Ausschnitten keine kleinen Straßen (zu dicht und zu viele Daten)."""
    weg = set()
    if breite_m > 5000:
        weg.add("nebenstrasse")
    if breite_m > 14000:
        weg.add("strasse")
    return {k: v for k, v in EBENEN.items() if k not in weg}


# ---------------------------------------------------------------- Geometrie
def proj(lat0, lon0):
    kx, ky = math.cos(math.radians(lat0)) * 111320, 110540
    return (lambda la, lo: ((lo - lon0) * kx, (la - lat0) * ky)), (lambda x, y: (lat0 + y / ky, lon0 + x / kx))


def vereinfachen(pts, tol):
    """Douglas-Peucker auf (x, y) in Metern."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stapel = [(0, len(pts) - 1)]
    while stapel:
        a, b = stapel.pop()
        (ax, ay), (bx, by) = pts[a], pts[b]
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1e-9
        best, idx = -1, -1
        for i in range(a + 1, b):
            px, py = pts[i]
            d = abs(dy * (px - ax) - dx * (py - ay)) / n if (dx or dy) else math.hypot(px - ax, py - ay)
            if d > best:
                best, idx = d, i
        if best > tol:
            keep[idx] = True
            stapel += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def flaeche(pts):
    return sum(pts[i - 1][0] * p[1] - p[0] * pts[i - 1][1] for i, p in enumerate(pts)) / 2


def laenge(pts):
    return sum(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(pts, pts[1:]))


def ketten(linien):
    """Linien mit gemeinsamen Endpunkten zu möglichst langen Ketten verbinden (Richtung bleibt erhalten)."""
    linien = [list(l) for l in linien if len(l) >= 2]
    geaendert = True
    while geaendert:
        geaendert = False
        start = {}
        for i, l in enumerate(linien):
            start.setdefault(l[0], i)
        for i, l in enumerate(linien):
            if l is None:
                continue
            j = start.get(l[-1])
            if j is not None and j != i and linien[j] is not None:
                l.extend(linien[j][1:])
                linien[j] = None
                geaendert = True
        linien = [l for l in linien if l is not None]
    return linien


def ringe(linien):
    """Teilstücke einer Fläche (Relation) zu Ringen schließen, Richtung egal."""
    offen = [list(l) for l in linien if len(l) >= 2]
    fertig = []
    while offen:
        r = offen.pop()
        while r[0] != r[-1]:
            for k, l in enumerate(offen):
                if l[0] == r[-1]:
                    r.extend(l[1:])
                elif l[-1] == r[-1]:
                    r.extend(l[-2::-1])
                elif l[-1] == r[0]:
                    r[:0] = l[:-1]
                elif l[0] == r[0]:
                    r[:0] = l[:0:-1]
                else:
                    continue
                offen.pop(k)
                break
            else:
                break   # nicht schließbar (Teil außerhalb des Abrufs): trotzdem als Fläche nehmen
        fertig.append(r)
    return fertig


def clip_ring(ring, x0, y0, x1, y1):
    """Sutherland-Hodgman gegen ein Rechteck."""
    def schnitt(p, q, achse, wert):
        t = (wert - p[achse]) / ((q[achse] - p[achse]) or 1e-12)
        return (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
    pts = ring
    for achse, wert, innen in ((0, x0, lambda p: p[0] >= x0), (0, x1, lambda p: p[0] <= x1),
                               (1, y0, lambda p: p[1] >= y0), (1, y1, lambda p: p[1] <= y1)):
        if not pts:
            break
        neu = []
        for i, q in enumerate(pts):
            p = pts[i - 1]
            if innen(q):
                if not innen(p):
                    neu.append(schnitt(p, q, achse, wert))
                neu.append(q)
            elif innen(p):
                neu.append(schnitt(p, q, achse, wert))
        pts = neu
    return pts


def clip_linie(linie, x0, y0, x1, y1):
    """Linie auf das Rechteck kürzen; je ein Punkt außerhalb bleibt stehen, damit sie sauber aus dem Bild läuft."""
    def drin(p):
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1
    teile, akt = [], []
    for i, p in enumerate(linie):
        nah = drin(p) or (i > 0 and drin(linie[i - 1])) or (i + 1 < len(linie) and drin(linie[i + 1]))
        if not nah and i > 0 and i + 1 < len(linie):
            # Segment kann das Rechteck auch ohne Punkt darin kreuzen: großzügig behalten, wenn die Nachbarn
            # auf verschiedenen Seiten liegen
            a, b = linie[i - 1], linie[i + 1]
            nah = (min(a[0], p[0], b[0]) <= x1 and max(a[0], p[0], b[0]) >= x0 and
                   min(a[1], p[1], b[1]) <= y1 and max(a[1], p[1], b[1]) >= y0)
        if nah:
            akt.append(p)
        elif akt:
            if len(akt) >= 2:
                teile.append(akt)
            akt = []
    if len(akt) >= 2:
        teile.append(akt)
    return teile


# ---------------------------------------------------------------- Filter
def bedingungen(f):
    """'way["railway"="rail"][!"service"]' -> [("", "railway", "=", "rail"), ("!", "service", "", "")]"""
    return re.findall(r'\[(!?)"([^"]+)"(?:(=|~)"([^"]*)")?\]', f)


def erfuellt(tags, nicht, k, op, v):
    if nicht:
        return k not in tags
    if op == "=":
        return tags.get(k) == v
    if op == "~":
        return k in tags and re.search(v, tags[k]) is not None
    return k in tags


# ---------------------------------------------------------------- Abruf
def abrufen(o):
    hotels = o["hotels"][:build.SCHWELLEN["max_tabelle"]]
    r = build.karten_rahmen(o, hotels)
    s, w, n, e = r["bbox"](RAND)
    ebenen = ebenen_fuer(r["breite_m"])
    filter_zu_ebene = []
    teile = []
    for name, (_, filter_) in ebenen.items():
        for f in filter_:
            teile.append(f"{f};")
            filter_zu_ebene.append((name, f))
    q = f"[out:json][timeout:180][bbox:{s:.5f},{w:.5f},{n:.5f},{e:.5f}];(" + "".join(teile) + ");out geom;"
    elemente = overpass(q)

    lat0, lon0 = (s + n) / 2, (w + e) / 2
    zu_xy, zu_ll = proj(lat0, lon0)
    x0, y0 = zu_xy(s, w)
    x1, y1 = zu_xy(n, e)
    px_m = r["breite_m"] / 640
    tol = px_m * 0.7                  # Abweichung unter einem Bildpunkt fällt nicht auf
    min_flaeche = (px_m * 4) ** 2     # kleiner als 4 x 4 Bildpunkte: weglassen
    min_laenge = px_m * 6   # etwa ein Bildpunkt bei 640 px Breite, doppelt so fein
    daten = {k: [] for k in ebenen}

    def passt(tags, name):
        return any(all(erfuellt(tags, *b) for b in bedingungen(f)) for f in ebenen[name][1])

    kueste = []
    for el in elemente:
        tags = el.get("tags", {})
        if el["type"] == "way" and "geometry" in el:
            stuecke = [[(g["lat"], g["lon"]) for g in el["geometry"]]]
        elif el["type"] == "relation":
            stuecke = [[(g["lat"], g["lon"]) for g in m["geometry"]] for m in el.get("members", [])
                       if m.get("type") == "way" and m.get("geometry")]
        else:
            continue
        for name in ebenen:
            if not passt(tags, name):
                continue
            art = ebenen[name][0]
            if name == "kueste":
                kueste += stuecke
                break
            if art == "flaeche":
                rs = ringe(stuecke) if el["type"] == "relation" else stuecke
                feld = []
                for ring in rs:
                    xy = clip_ring([zu_xy(*p) for p in ring], x0, y0, x1, y1)
                    xy = vereinfachen(xy, tol)
                    if len(xy) >= 3 and abs(flaeche(xy)) >= min_flaeche:
                        feld.append([[round(v, 5) for v in zu_ll(*p)] for p in xy])
                if feld:
                    daten[name].append(feld)
            else:
                for st in stuecke:
                    for teil in clip_linie([zu_xy(*p) for p in st], x0, y0, x1, y1):
                        teil = vereinfachen(teil, tol)
                        if len(teil) >= 2 and laenge(teil) >= min_laenge:
                            daten[name].append([[round(v, 5) for v in zu_ll(*p)] for p in teil])
            break
    # Küste: erst ganze Ketten bilden (Richtung zählt: Land links, Meer rechts), dann kürzen
    for kette in ketten(kueste):
        for teil in clip_linie([zu_xy(*p) for p in kette], x0, y0, x1, y1):
            teil = vereinfachen(teil, tol)
            if len(teil) >= 2:
                daten["kueste"].append([[round(v, 5) for v in zu_ll(*p)] for p in teil])
    return {"anker": f"{o['a']['nische']}-{o['a']['id']}", "bbox": [round(v, 5) for v in (s, w, n, e)],
            "abruf": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "quelle": "© OpenStreetMap-Mitwirkende (ODbL)", "ebenen": daten}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    neu = "--neu" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    fehler = []
    for o in build.lade_orte():
        name = f"{o['a']['nische']}-{o['a']['id']}"
        if not o["ok"] or (args and name not in args):
            continue
        ziel = os.path.join(OUT, name + ".json")
        if os.path.exists(ziel) and not neu:
            with open(ziel, encoding="utf-8") as f:
                alt = json.load(f)["bbox"]
            s, w, n, e = build.karten_rahmen(o, o["hotels"][:build.SCHWELLEN["max_tabelle"]])["bbox"](0)
            if alt[0] <= s and alt[1] <= w and alt[2] >= n and alt[3] >= e:
                continue
        print(f"== {name}", flush=True)
        try:
            d = abrufen(o)
        except Exception as ex:
            print("   FEHLER:", ex)
            fehler.append(name)
            continue
        with open(ziel, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        print("   " + ", ".join(f"{k} {len(v)}" for k, v in d["ebenen"].items() if v),
              f"| {os.path.getsize(ziel) // 1024} KB", flush=True)
        time.sleep(5)
    if fehler:
        print("Fehlgeschlagen:", ", ".join(fehler))
        sys.exit(1)


if __name__ == "__main__":
    main()
