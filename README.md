# urlaubshorizont.de

Hotels für den Anlass: am Flughafen, vor der Kreuzfahrt, nahe Arenen und Messen. Statische Website auf GitHub Pages,
erzeugt aus offenen Daten (OpenStreetMap) mit berechneten Wegen.

## Aufbau

| Ordner/Datei | Inhalt |
|---|---|
| `_src/config/seite.py` | Grundeinstellungen (Name, Vorschau-Modus, Google-Tag) |
| `_src/config/nischen.py` | Nischen, Ankerpunkte (Terminals, Häfen, Arenen, Messen), Qualitätsschwellen |
| `_src/config/texte.py` | Textbausteine; Zahlen werden beim Bau aus den Daten eingesetzt |
| `_src/pipeline/aktualisieren.py` | Datenlauf: OpenStreetMap + Routing → `_daten/orte/*.json` |
| `_src/build.py` | erzeugt alle Seiten aus Konfiguration und Daten |
| `_src/check_site.py` | Website-Check (live oder `--dir .`) |
| `_src/make_logo.py` | Logo, Favicon, Touch-Icon |
| `.github/workflows/datenlauf.yml` | wöchentlicher Datenlauf mit automatischer Veröffentlichung |
| `.github/workflows/website-check.yml` | wöchentlicher Live-Check, Prüfung bei jedem Push |

## Lokal arbeiten

```
python _src/pipeline/aktualisieren.py          # alle Daten holen (dauert, Server sparsam nutzen)
python _src/pipeline/aktualisieren.py kiel     # nur einen Anker
python _src/build.py
python _src/check_site.py --dir .
```

## Regeln

- Eine Finder-Seite erscheint nur, wenn genug Daten da sind (`SCHWELLEN` in `nischen.py`), sonst leitet sie auf die Übersicht.
- Anker-`id` nie ändern, sie ist Teil der Adresse.
- Google-Tag lädt nur nach Einwilligung im Banner. Sonst keine externen Skripte, Schriften oder Kartendienste.
- Kartendaten © OpenStreetMap-Mitwirkende (ODbL); Hinweis steht im Seitenfuß und unter jeder Skizze.
