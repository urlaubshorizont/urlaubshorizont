"""Klimawerte je Reiseziel aus ERA5 (Copernicus Climate Change Service / ECMWF), Mittel 1991–2020.

Aufruf (im Projektordner):  python _src/pipeline/klima.py [ziel-slug …]
Braucht: pip install cdsapi netCDF4  und einen CDS-Schlüssel in ~/.cdsapirc (nie ins Repo).
Läuft einmalig je Ziel (Klima ändert sich nicht wöchentlich). Ergebnis: _daten/klima/<slug>.json

Quellen (Lizenz CC BY 4.0, Nachweis auf jeder Seite: „Copernicus Climate Change Service / ECMWF, ERA5“, verändert):
  reanalysis-era5-single-levels-timeseries   stündlich je Punkt: 2-m-Temperatur, Niederschlag, Wassertemperatur
  reanalysis-era5-single-levels-monthly-means  Sonnenscheindauer (Monatsmittel, kleiner Ausschnitt um das Ziel)

Je Monat: tag_max (mittlere Tageshöchsttemperatur °C), nacht_min (mittlere Tiefsttemperatur °C),
niederschlag_mm (Monatssumme), regentage (Tage mit mindestens 1 mm), sonne_h (Sonnenstunden je Tag),
wasser (mittlere Wassertemperatur °C, nächste Meeres-Gitterzelle).
Tage werden in UTC gezählt; für die Klimatabelle ist der Unterschied zur Ortszeit vernachlässigbar.
"""
import csv
import datetime as dt
import io
import json
import math
import os
import sys
import tempfile
import zipfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
sys.path.insert(0, os.path.join(SRC, "config"))
from reiseziele import ZIELE  # noqa: E402

OUT = os.path.join(ROOT, "_daten", "klima")
ZEITRAUM = ("1991-01-01", "2020-12-31")
JAHRE = range(1991, 2021)


def client():
    import cdsapi
    return cdsapi.Client(quiet=True, progress=False)


def lade(c, dataset, req):
    with tempfile.TemporaryDirectory() as tmp:
        ziel = os.path.join(tmp, "daten")
        c.retrieve(dataset, req, ziel)
        with open(ziel, "rb") as f:
            return f.read()


def csv_zeilen(roh):
    """CSV direkt oder in einer ZIP-Datei. Gibt Zeilen als dict zurück."""
    if roh[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(roh)) as z:
            name = next(n for n in z.namelist() if n.endswith(".csv"))
            roh = z.read(name)
    text = roh.decode("utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def spalte(zeile, *teile):
    for k in zeile:
        if any(k.lower() == t or k.lower().startswith(t) for t in teile):
            return k
    raise KeyError(f"Spalte {teile} nicht gefunden: {list(zeile)}")


def zeitreihe(c, lat, lon, variablen):
    return csv_zeilen(lade(c, "reanalysis-era5-single-levels-timeseries", {
        "variable": variablen,
        "location": {"longitude": round(lon, 3), "latitude": round(lat, 3)},
        "date": [f"{ZEITRAUM[0]}/{ZEITRAUM[1]}"],
        "data_format": "csv",
    }))


def land_werte(c, lat, lon):
    zeilen = zeitreihe(c, lat, lon, ["2m_temperature", "total_precipitation"])
    kz, kt, kp = spalte(zeilen[0], "valid_time", "time", "date"), spalte(zeilen[0], "t2m"), spalte(zeilen[0], "tp")
    tage = defaultdict(lambda: [math.inf, -math.inf, 0.0])   # (min K, max K, Niederschlag m)
    for z in zeilen:
        tag = z[kz][:10]
        t, p = float(z[kt]), float(z[kp] or 0)
        d = tage[tag]
        d[0], d[1], d[2] = min(d[0], t), max(d[1], t), d[2] + max(p, 0)
    monat = defaultdict(lambda: {"max": [], "min": [], "regen": defaultdict(float), "regentage": defaultdict(int)})
    for tag, (tmin, tmax, regen) in tage.items():
        j, m = int(tag[:4]), int(tag[5:7])
        if j not in JAHRE:
            continue
        mo = monat[m]
        mo["max"].append(tmax - 273.15)
        mo["min"].append(tmin - 273.15)
        mo["regen"][j] += regen * 1000
        mo["regentage"][j] += 1 if regen * 1000 >= 1 else 0
    out = {}
    for m in range(1, 13):
        mo = monat[m]
        n_j = len(mo["regen"]) or 1
        out[m] = {"tag_max": round(sum(mo["max"]) / len(mo["max"]), 1),
                  "nacht_min": round(sum(mo["min"]) / len(mo["min"]), 1),
                  "niederschlag_mm": round(sum(mo["regen"].values()) / n_j),
                  "regentage": round(sum(mo["regentage"].values()) / n_j, 1)}
    return out


def wasser_werte(c, lat, lon):
    """Nächste Gitterzelle mit Meerestemperatur: erst der Punkt selbst, dann Ringe in 0,25°-Schritten."""
    kandidaten = [(lat, lon)] + [(lat + r * math.sin(w), lon + r * math.cos(w) / max(.2, math.cos(math.radians(lat))))
                                 for r in (0.25, 0.5, 0.75) for w in [k * math.pi / 4 for k in range(8)]]
    for la, lo in kandidaten:
        zeilen = zeitreihe(c, la, lo, ["sea_surface_temperature"])
        ks, kz = spalte(zeilen[0], "sst"), spalte(zeilen[0], "valid_time", "time", "date")
        werte = defaultdict(list)
        for z in zeilen:
            if z[ks] not in ("", "nan", "NaN") and int(z[kz][:4]) in JAHRE:
                werte[int(z[kz][5:7])].append(float(z[ks]) - 273.15)
        if len(werte) == 12:
            return {m: round(sum(v) / len(v), 1) for m, v in werte.items()}, (round(la, 2), round(lo, 2))
    return None, None


def sonne_werte(c, lat, lon):
    from netCDF4 import Dataset
    roh = lade(c, "reanalysis-era5-single-levels-monthly-means", {
        "product_type": ["monthly_averaged_reanalysis"], "variable": ["sunshine_duration"],
        "year": [str(j) for j in JAHRE], "month": [f"{m:02d}" for m in range(1, 13)], "time": ["00:00"],
        "area": [lat + 0.13, lon - 0.13, lat - 0.13, lon + 0.13], "data_format": "netcdf",
    })
    if roh[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(roh)) as z:
            roh = z.read(next(n for n in z.namelist() if n.endswith(".nc")))
    ds = Dataset("sonne", memory=roh)
    var = ds.variables["sund"]
    zeit = ds.variables.get("valid_time") or ds.variables["time"]
    basis = dt.datetime(1970, 1, 1)
    werte = defaultdict(list)
    for i, sek in enumerate(zeit[:]):
        m = (basis + dt.timedelta(seconds=float(sek))).month
        feld = var[i].compressed() if hasattr(var[i], "compressed") else var[i].ravel()
        werte[m].append(float(sum(feld) / len(feld)) / 3600)   # Sekunden je Tag -> Stunden je Tag
    return {m: round(sum(v) / len(v), 1) for m, v in werte.items()}


def lauf(c, z):
    lat, lon = z["klima"]
    print(f"== {z['slug']}: {z['name']}")
    land = land_werte(c, lat, lon)
    wasser, meer_punkt = wasser_werte(c, lat, lon)
    sonne = sonne_werte(c, lat, lon)
    monate = [{"monat": m, **land[m], "sonne_h": sonne.get(m), "wasser": (wasser or {}).get(m)} for m in range(1, 13)]
    daten = {"ziel": z["slug"], "name": z["name"], "punkt": [lat, lon], "meer_punkt": meer_punkt,
             "zeitraum": "1991–2020", "abruf": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
             "quelle": "Copernicus Climate Change Service / ECMWF, ERA5 (CC BY 4.0), verändert: Monatsmittel 1991–2020",
             "monate": monate}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"{z['slug']}.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    print("   " + " | ".join(f"{x['monat']}: {x['tag_max']}° {x['sonne_h']}h {x['wasser']}°" for x in monate[::3]))


def main():
    wahl = set(sys.argv[1:])
    c = client()
    fehler = []
    for z in ZIELE:
        if wahl and z["slug"] not in wahl:
            continue
        if not wahl and os.path.exists(os.path.join(OUT, f"{z['slug']}.json")):
            continue   # schon vorhanden; zum Neuberechnen den Slug angeben
        try:
            lauf(c, z)
        except Exception as e:
            print(f"   FEHLER: {e}")
            fehler.append(z["slug"])
    if fehler:
        print("Fehlgeschlagen:", ", ".join(fehler))
        sys.exit(1)


if __name__ == "__main__":
    main()
