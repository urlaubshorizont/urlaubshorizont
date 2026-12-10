"""Klimawerte je Reiseziel aus ERA5 (Copernicus Climate Change Service / ECMWF), Mittel 1991–2020.

Aufruf (im Projektordner):  python _src/pipeline/klima.py [ziel-slug …]
Braucht: pip install cdsapi netCDF4  und einen CDS-Schlüssel in ~/.cdsapirc (nie ins Repo).
Läuft einmalig je Ziel (Klima ändert sich nicht wöchentlich). Ergebnis: _daten/klima/<slug>.json

Quellen:
  Temperatur, Niederschlag, Regentage, Sonnenstunden: WMO-Klimanormalwerte 1991–2020 der nächsten Wetterstation
    (WMO Member Nations, NOAA NCEI Accession 0253808, doi:10.25921/800j-vn07, CC0), wenn eine passende Station
    höchstens 60 km entfernt und unter 200 m hoch liegt. Sonnenstunden auch von einer Station bis 100 km.
  Sonst Temperatur und Niederschlag aus ERA5-Land (nächster Landpunkt, 0,1°), stündlich 1991–2020.
  Wassertemperatur: ERA5 (nächste Meeres-Gitterzelle). ERA5/ERA5-Land: Copernicus Climate Change Service / ECMWF,
    CC BY 4.0, verändert (Monatsmittel). Sonnenstunden ohne Station: keine Angabe (ERA5 hat sie nicht als Zeitreihe).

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


# ---------------------------------------------------------------- Stationswerte (WMO-Klimanormalwerte 1991–2020)
WMO_URL = ("https://www.ncei.noaa.gov/data/oceans/archive/arc0216/0253808/6.6/data/0-data/"
           "data-composite-primary-parameters/wmo_normals_9120_{}.csv")
WMO_DIR = os.path.join(ROOT, "_agent", "wmo")   # Zwischenspeicher, nicht im Repo
WMO_PARAM = ["TMAX", "TMIN", "PRCP", "DP01", "TSUN"]
LAND_WMO = {"Spanien": "Spain", "Italien": "Italy", "Bulgarien": "Bulgaria", "Zypern": "Cyprus", "Türkei": "Turkiye",
            "Vereinigte Arabische Emirate": "United_Arab_Emirates", "Ägypten": "Egypt", "Tunesien": "Tunisia",
            "Marokko": "Morocco", "Kap Verde": "Cabo_Verde_Republic", "Mauritius": "Mauritius", "Tansania": "Tanzania",
            "Griechenland": "Greece", "Portugal": "Portugal", "Kroatien": "Croatia", "Malta": "Malta", "Oman": "Oman",
            "Kenia": "Kenya", "Jordanien": "Jordan"}
LAND_DE = {v: k for k, v in LAND_WMO.items()} | {"Israel": "Israel"}
MAX_KM, MAX_KM_FREMD, MAX_KM_SONNE, MAX_HOEHE = 60, 15, 100, 200
# ERA5-Land unterschätzt an Küsten oft die Tageshöchstwerte (Landpunkt mit viel Meereseinfluss oder im Bergland).
# Ziele ohne Station werden nur veröffentlicht, wenn die Werte gegen bekannte Normalwerte geprüft sind.
ERA5LAND_GEPRUEFT = {
    "kreta": "Juli 30,4/21,4 °C, Niederschlag 479 mm; passt zu Heraklion (HNMS)",
    "algarve": "Juli 31,1/18,4 °C; nahe Faro",
}
UNGEPRUEFT = os.path.join(ROOT, "_agent", "klima_ungeprueft")

# Geprüfte Ausnahmen: Station liegt im Landesinneren oder in anderem Klima als die Strandorte -> ERA5-Land (None)
# oder eine andere Station (WMO-ID). Je Eintrag kurz begründen.
STATION_FEST = {
    "costa-brava": None,   # Girona Flughafen: 24 km landeinwärts, Winternächte rund 4 °C kälter als an der Küste
}
TAGE = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def wmo_stationen():
    import urllib.request
    os.makedirs(WMO_DIR, exist_ok=True)
    st = {}
    for p in WMO_PARAM:
        pfad = os.path.join(WMO_DIR, f"{p}.csv")
        if not os.path.exists(pfad):
            urllib.request.urlretrieve(WMO_URL.format(p), pfad)
        with open(pfad, encoding="latin-1") as f:
            r = csv.reader(f)
            next(r)
            for z in r:
                z = [x.strip() for x in z]
                werte = [float(x) for x in z[9:21]]
                if min(werte) <= -99:
                    continue   # unvollständig
                s = st.setdefault(z[2], {"id": z[2], "lat": float(z[4]), "lon": float(z[5]), "hoehe": float(z[6]),
                                         "land": z[7], "name": z[8].replace("_", " ")})
                s[p] = werte
    return st


def km(a, b, c, d):
    a, b, c, d = map(math.radians, (a, b, c, d))
    return 6371 * math.acos(min(1, math.sin(a) * math.sin(c) + math.cos(a) * math.cos(c) * math.cos(d - b)))


def station_waehlen(st, z, noetig, max_km):
    lat, lon = z["klima"]
    land = LAND_WMO.get(z["land"])
    beste = None
    for s in st.values():
        if not all(p in s for p in noetig) or s["hoehe"] > MAX_HOEHE:
            continue
        d = km(lat, lon, s["lat"], s["lon"])
        if d <= (max_km if s["land"] == land else MAX_KM_FREMD) and (beste is None or d < beste[0]):
            beste = (d, s)
    return beste


# Lesbare Stationsnamen (die WMO-Dateien schreiben sie zusammen und teils in Großbuchstaben)
NAMEN = {"00060250": "Agadir Inezgane", "00041217": "Abu Dhabi Flughafen", "00017300": "Antalya Flughafen",
         "00017290": "Bodrum", "00015655": "Burgas", "00016564": "Capo Carbonara", "00041194": "Dubai Flughafen",
         "00040199": "Eilat", "00060035": "Fuerteventura Flughafen", "00017375": "Finike",
         "00060030": "Gran Canaria Flughafen", "00062463": "Hurghada Flughafen", "00008373": "Ibiza Es Codolar",
         "00060040": "Lanzarote Flughafen", "00017609": "Larnaka Flughafen", "00008482": "Málaga Flughafen",
         "00016420": "Messina", "00060728": "Nabeul", "00008301": "Palma Hafen", "00061990": "Plaisance",
         "00008594": "Sal", "00060025": "Teneriffa Süd", "00015552": "Varna", "00063870": "Sansibar"}


def station_info(d, s):
    return {"art": "station", "name": NAMEN.get(s["id"], s["name"]), "land": LAND_DE.get(s["land"], s["land"]), "km": round(d),
            "wmo_id": s["id"], "hoehe": round(s["hoehe"])}


# ---------------------------------------------------------------- ERA5-Land, wo keine Station passt
def land_zeilen(roh):
    """ERA5-Land liefert je Variable eine CSV im ZIP. Zusammenführen nach Zeitpunkt."""
    daten = defaultdict(dict)
    with zipfile.ZipFile(io.BytesIO(roh)) as zf:
        for n in zf.namelist():
            for z in csv.DictReader(io.StringIO(zf.read(n).decode("utf-8"))):
                for k, v in z.items():
                    if k in ("t2m", "tp"):
                        daten[z["valid_time"]][k] = v
    return daten


def land_punkt(c, lat, lon):
    """Nächster Gitterpunkt (0,1°) mit Landdaten. Punkte im Meer liefern leere Werte."""
    kand = sorted({(round(lat + i / 10, 1), round(lon + j / 10, 1)) for i in range(-3, 4) for j in range(-3, 4)},
                  key=lambda p: km(lat, lon, *p))
    for la, lo in kand[:20]:
        roh = lade(c, "reanalysis-era5-land-timeseries", {"variable": ["2m_temperature"],
                   "location": {"longitude": lo, "latitude": la}, "date": ["2019-07-01/2019-07-02"], "data_format": "csv"})
        if any(v.get("t2m") for v in land_zeilen(roh).values()):
            return la, lo
    return None


def era5land_werte(c, lat, lon):
    punkt = land_punkt(c, lat, lon)
    if not punkt:
        return None, None
    roh = lade(c, "reanalysis-era5-land-timeseries", {"variable": ["2m_temperature", "total_precipitation"],
               "location": {"longitude": punkt[1], "latitude": punkt[0]}, "date": [f"{ZEITRAUM[0]}/{ZEITRAUM[1]}"],
               "data_format": "csv"})
    daten = land_zeilen(roh)
    tage = defaultdict(lambda: [math.inf, -math.inf, 0.0])
    for zeit, v in daten.items():
        if not v.get("t2m"):
            continue
        t = float(v["t2m"])
        d = tage[zeit[:10]]
        d[0], d[1] = min(d[0], t), max(d[1], t)
        d[2] += max(float(v.get("tp") or 0), 0)   # Zeitreihe liefert stündliche Mengen (geprüft an Kreta)
    return monatsmittel(tage), {"art": "era5land", "punkt": list(punkt)}


def monatsmittel(tage):
    monat = defaultdict(lambda: {"max": [], "min": [], "regen": defaultdict(float), "regentage": defaultdict(int)})
    for tag, (tmin, tmax, regen) in tage.items():
        j, m = int(tag[:4]), int(tag[5:7])
        if j not in JAHRE or tmin == math.inf:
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


TEIL = os.path.join(ROOT, "_agent", "klima_teil")   # Zwischenstand Temperatur/Regen/Wasser je Ziel


def teil_lauf(c, z):
    """Schritt 1: Zeitreihen (schnell). Zwischenspeichern, damit ein Neustart nichts wiederholt."""
    pfad = os.path.join(TEIL, f"{z['slug']}.json")
    if os.path.exists(pfad):
        return
    lat, lon = z["klima"]
    print(f"== {z['slug']}: {z['name']}")
    land = land_werte(c, lat, lon)
    wasser, meer_punkt = wasser_werte(c, lat, lon)
    os.makedirs(TEIL, exist_ok=True)
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump({"land": land, "wasser": wasser, "meer_punkt": meer_punkt}, f)
    print(f"   Zeitreihen fertig, Wasser {'ja' if wasser else 'nein'}")


def lauf(c, st, z):
    """Schritt 2: Temperatur und Regen von der Station (sonst ERA5-Land), Sonne von einer Station, Wasser aus ERA5."""
    lat, lon = z["klima"]
    with open(os.path.join(TEIL, f"{z['slug']}.json"), encoding="utf-8") as f:
        t = json.load(f)
    wasser = {int(k): v for k, v in (t["wasser"] or {}).items()}
    if z["slug"] in STATION_FEST:
        fest = STATION_FEST[z["slug"]]
        gew = (km(lat, lon, st[fest]["lat"], st[fest]["lon"]), st[fest]) if fest else None
    else:
        gew = station_waehlen(st, z, ["TMAX", "TMIN", "PRCP", "DP01"], MAX_KM)
    if gew:
        d, s = gew
        land = {m: {"tag_max": s["TMAX"][m - 1], "nacht_min": s["TMIN"][m - 1], "niederschlag_mm": round(s["PRCP"][m - 1]),
                    "regentage": s["DP01"][m - 1]} for m in range(1, 13)}
        temp_q = station_info(d, s)
        if sum(s["PRCP"]) / max(sum(s["DP01"]), 0.1) < 4:
            # Unplausibel viele Regentage für die Menge: Station zählt offenbar schon Spuren (unter 1 mm).
            # Dann Regentage aus ERA5 (Tage mit mindestens 1 mm), Menge weiter von der Station.
            for m in range(1, 13):
                land[m]["regentage"] = t["land"][str(m)]["regentage"]
            temp_q["regentage"] = "era5"
    else:
        land, temp_q = era5land_werte(c, lat, lon)
        if not land:
            raise RuntimeError("kein Landpunkt gefunden")
    sgew = (gew if gew and "TSUN" in gew[1] else None) or (
        None if z["slug"] in STATION_FEST else station_waehlen(st, z, ["TSUN"], MAX_KM_SONNE))
    sonne = {m: round(sgew[1]["TSUN"][m - 1] / TAGE[m - 1], 1) for m in range(1, 13)} if sgew else {}
    monate = [{"monat": m, **land[m], "sonne_h": sonne.get(m), "wasser": wasser.get(m)} for m in range(1, 13)]
    daten = {"ziel": z["slug"], "name": z["name"], "punkt": [lat, lon], "meer_punkt": t["meer_punkt"],
             "zeitraum": "1991–2020", "abruf": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
             "temperatur_quelle": temp_q, "sonne_quelle": station_info(*sgew) if sgew else None,
             "monate": monate}
    ziel = OUT if temp_q["art"] == "station" or z["slug"] in ERA5LAND_GEPRUEFT else UNGEPRUEFT
    os.makedirs(ziel, exist_ok=True)
    alt = os.path.join(OUT, f"{z['slug']}.json")
    if ziel != OUT and os.path.exists(alt):
        os.remove(alt)
    with open(os.path.join(ziel, f"{z['slug']}.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    q = temp_q.get("name", "ERA5-Land") + (f" ({temp_q['km']} km)" if "km" in temp_q else "")
    print(f"== {z['slug']}: {q}, Sonne {sgew[1]['name'] if sgew else '-'} | "
          + " | ".join(f"{x['monat']}: {x['tag_max']}/{x['nacht_min']}° {x['sonne_h']}h {x['wasser']}°" for x in monate[::3]))


def main():
    wahl = set(sys.argv[1:])
    c = client()
    st = wmo_stationen()
    ziele = [z for z in ZIELE if z["slug"] in wahl] if wahl else ZIELE
    fehler = []
    for z in ziele:
        try:
            teil_lauf(c, z)
            lauf(c, st, z)
        except Exception as e:
            print(f"   FEHLER {z['slug']}: {e}")
            fehler.append(z["slug"])
    if fehler:
        print("Fehlgeschlagen:", ", ".join(fehler))
        sys.exit(1)


if __name__ == "__main__":
    main()
