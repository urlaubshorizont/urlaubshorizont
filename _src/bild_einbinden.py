"""Bild für einen Kopfbereich einbinden: herunterladen, verkleinern (WebP 1800 und 900 px), Nachweis speichern.

Aufruf (im Projektordner):
  python _src/bild_einbinden.py SCHLUESSEL BILD-URL --seite SEITEN-URL --fotograf "Name" --quelle Pexels \
      --lizenz "Pexels-Lizenz" --lizenz-url https://www.pexels.com/de-de/lizenz/ --alt "Was zu sehen ist" [--pos "center 60%"]

SCHLUESSEL: "start", "ort:Hamburg" (alle Seiten einer Stadt), "nische:kreuzfahrt" (Übersicht)
oder "kreuzfahrt-hamburg" (eine Finder-Seite; hat Vorrang vor ort:…).

Nur Bilder mit passender Lizenz (Pexels, Wikimedia Commons mit Namensnennung, eigene). Keine KI-Bilder echter Orte.
Ergebnis: bilder/<name>-1800.webp, bilder/<name>-900.webp und ein Eintrag in _daten/bilder.json (Quelle, Fotograf,
Link, Lizenz, Abrufzeitpunkt). build.py zeigt den Bildnachweis automatisch an.
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATEI = os.path.join(ROOT, "_daten", "bilder.json")
UA = "urlaubsweiser.de-bilder/1.0 (+https://urlaubsweiser.de)"


def teilbild(img, pos="center"):
    """Ausschnitt 1200 x 630 (1,91 : 1). pos wie CSS object-position, z. B. "center 40%" (nur die Höhe zählt)."""
    w, h = 1200, 630
    f = max(w / img.width, h / img.height)
    b = img.resize((round(img.width * f), round(img.height * f)), Image.LANCZOS)
    teile = pos.split()
    y_anteil = float(teile[1].rstrip("%")) / 100 if len(teile) > 1 and teile[1].endswith("%") else 0.5
    x0 = (b.width - w) // 2
    y0 = round((b.height - h) * y_anteil)
    return b.crop((x0, y0, x0 + w, y0 + h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("schluessel")
    ap.add_argument("bild_url")
    ap.add_argument("--seite", required=True, help="Seite des Bildes bei der Quelle (für den Nachweis)")
    ap.add_argument("--fotograf", required=True)
    ap.add_argument("--fotograf-url", default="")
    ap.add_argument("--quelle", required=True)
    ap.add_argument("--lizenz", required=True)
    ap.add_argument("--lizenz-url", default="")
    ap.add_argument("--alt", required=True)
    ap.add_argument("--pos", default="center")
    a = ap.parse_args()

    req = urllib.request.Request(a.bild_url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        roh = r.read()
    img = Image.open(io.BytesIO(roh))
    img.verify()  # nur echte Bilddateien
    img = Image.open(io.BytesIO(roh)).convert("RGB")

    name = re.sub(r"[^a-z0-9]+", "-", a.schluessel.lower().replace("ort:", "").replace("nische:", "nische-")).strip("-")
    os.makedirs(os.path.join(ROOT, "bilder"), exist_ok=True)
    dateien = {}
    for breite in (1800, 900):
        b = img.copy()
        if b.width > breite:
            b = b.resize((breite, round(b.height * breite / b.width)), Image.LANCZOS)
        rel = f"bilder/{name}-{breite}.webp"
        b.save(os.path.join(ROOT, rel), "WEBP", quality=72, method=6)
        dateien[breite] = rel
        print(f"{rel}: {b.width}x{b.height}, {os.path.getsize(os.path.join(ROOT, rel)) // 1024} KB")

    # Vorschaubild zum Teilen (og:image): 1200 x 630 als JPEG, das lesen alle Dienste
    rel = f"bilder/{name}-teilen.jpg"
    teilbild(img, a.pos).save(os.path.join(ROOT, rel), "JPEG", quality=82, optimize=True, progressive=True)
    dateien["teilen"] = rel
    print(f"{rel}: 1200x630, {os.path.getsize(os.path.join(ROOT, rel)) // 1024} KB")

    daten = {}
    if os.path.exists(DATEI):
        with open(DATEI, encoding="utf-8") as f:
            daten = json.load(f)
    alt = daten.get(a.schluessel, {})
    daten[a.schluessel] = {
        **{k: v for k, v in alt.items() if k in ("text",)},   # Einstellungen von Hand bleiben erhalten
        "gross": dateien[1800], "klein": dateien[900], "teilen": dateien["teilen"], "alt": a.alt, "pos": a.pos,
        "fotograf": a.fotograf, "fotograf_url": a.fotograf_url, "quelle": a.quelle, "seite": a.seite,
        "lizenz": a.lizenz, "lizenz_url": a.lizenz_url, "bild_url": a.bild_url,
        "abruf": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
    }
    with open(DATEI, "w", encoding="utf-8", newline="\n") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"Eintrag „{a.schluessel}“ gespeichert in _daten/bilder.json")


if __name__ == "__main__":
    main()
