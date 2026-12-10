"""Nischen, Ankerpunkte und Qualitätsschwellen. Reine Konfiguration, keine Logik.

Ein Ankerpunkt ist der feste Ort, um den es geht (Terminal, Arena, Messe). Pro Anker entsteht
eine Finder-Seite, sobald die Qualitätsschwelle erreicht ist.

Felder je Anker:
  id        bleibt dauerhaft gleich, ist Teil der Adresse /<nische-slug>/<id>/
  name      Anzeigename, ort = Stadt
  punkte    ein oder mehrere Zielpunkte (z. B. mehrere Kreuzfahrtterminals):
            name, osm = Overpass-Filter zum Auffinden, lat/lon = Suchmitte (nur ungefähr;
            die genaue Lage und die Eingänge holt die Pipeline aus OpenStreetMap),
            terminal_namen = optionales Namensmuster der Passagierterminals (Flughafen)
  ohne      optional: Namen, die keine Unterkunft sind und ausgeblendet werden (z. B. Lounges in OSM als hotel)
  fakten    öffentlich recherchierte Fakten (Parkpreise, Anfahrt) mit quelle + stand; leer = kein Kasten
"""

# Qualitätsregel: Seite nur veröffentlichen, wenn genug Daten da sind.
SCHWELLEN = {
    "min_hotels": 5,            # Hotels mit Koordinaten im Radius
    "max_tabelle": 25,          # höchstens so viele Hotels in der Tabelle
    "min_gefunden_anker": True, # Anker muss in OSM gefunden werden
}

# Wege: Je Hotel werden Fußweg und Autofahrt berechnet. Angezeigt wird zuerst der Fußweg, wenn er kürzer ist als
# die Autostrecke und höchstens fuss_vorrang_max_min Minuten dauert (niemand fährt zum Terminal gegenüber Auto).
# In Fuß-Nischen (Kreuzfahrt, Event) steht der Fußweg immer vorn, sofern er plausibel ist.
# Unplausibel (verworfen): Route länger als plausibel_faktor × Luftlinie + plausibel_puffer_m oder langsamer als
# plausibel_min_kmh (z. B. Fährverbindung mit Wartezeit im Fußrouting).
WEGE = {
    "fuss_vorrang_max_min": 15,
    "plausibel_faktor": 4,
    "plausibel_puffer_m": 1500,
    "plausibel_min_kmh": 2,
}

NISCHEN = {
    "flughafen": {
        "slug": "hotels-am-flughafen",
        "titel": "Hotels am Flughafen",
        "kurz": "Für alle, die vor einem frühen Flug in der Nähe übernachten oder das Auto während des Urlaubs am Hotel lassen wollen.",
        "h1": "Hotels am {name}",
        "seitentitel": "Hotels am {name}: Entfernung, Shuttle und Parken",
        "radius": 8000, "verkehr": "auto", "linie": "kern",
        "kriterien": [],        # Steffens Kriterien (Kasten „Darauf kommt es an“, neutral formuliert), leer = Kasten ausgeblendet
    },
    "kreuzfahrt": {
        "slug": "hotel-vor-der-kreuzfahrt",
        "titel": "Hotel vor der Kreuzfahrt",
        "kurz": "Wer schon am Vorabend anreist, findet hier die Hotels, die am nächsten an den Kreuzfahrtterminals liegen.",
        "h1": "Hotels nahe den Kreuzfahrtterminals in {ort}",
        "seitentitel": "Hotel vor der Kreuzfahrt in {ort}: nah am Terminal",
        "radius": 3000, "verkehr": "fuss", "linie": "kern",
        "kriterien": [],
    },
    "event": {
        "slug": "hotels-fuer-konzerte-und-messen",
        "titel": "Hotels für Konzerte und Messen",
        "kurz": "Hotels, von denen du nach dem Konzert oder dem Messetag zu Fuß zurückkommst.",
        "h1": "Hotels nahe {name} in {ort}",
        "seitentitel": "Hotels nahe {name}: zu Fuß zum Konzert oder zur Messe",
        "radius": 2500, "verkehr": "fuss", "linie": "kern",
        "kriterien": [],
    },
    "strand": {
        "slug": "hotels-am-strand",
        "titel": "Hotels am Strand",
        "kurz": "Hotels in klassischen Urlaubsorten, sortiert nach dem Fußweg zum nächsten Strand.",
        "h1": "Hotels am Strand in {name}",
        "seitentitel": "Hotels am Strand in {name}, {ort}: Fußweg zum Meer",
        "radius": 2000, "verkehr": "fuss", "nur_fuss": True, "linie": "kern",
        "kriterien": [],
    },
    # Zweite Linie: braucht Ausstattungsdaten aus Feeds (OpenStreetMap kennt z. B. „Whirlpool im Zimmer“ nicht).
    "wellness": {
        "slug": "wellness-zu-zweit",
        "titel": "Wellness zu zweit",
        "kurz": "Hotels nur für Erwachsene, mit Whirlpool oder Sauna im Zimmer und eigenem Spa.",
        "linie": "zweite", "quelle": "feed", "kriterien": [],
    },
    "hund": {
        "slug": "urlaub-mit-hund",
        "titel": "Urlaub mit Hund",
        "kurz": "Hotels, in denen Hunde willkommen sind, mit Zusatzkosten und Entfernung zum Strand.",
        "linie": "zweite", "quelle": "feed", "kriterien": [],
    },
}


def _t(name, osm, lat, lon):
    return {"name": name, "osm": osm, "lat": lat, "lon": lon}


TERMINAL = 'nwr["aeroway"="terminal"]'

ANKER = [
    # ---- Flughäfen (Suchmitte = Terminalbereich)
    {"id": "hamburg", "nische": "flughafen", "name": "Flughafen Hamburg", "ort": "Hamburg", "code": "HAM",
     "punkte": [{**_t("Terminals", TERMINAL, 53.6316, 9.9886), "terminal_namen": r"^Terminal [12]$"}],
     "fakten": {"html": "<p>Für Urlaubsparker empfiehlt der Flughafen die Parkhäuser P1 und P2 direkt an den Terminals "
                        "sowie das Parkhaus P8-9 („Holiday“). Die Preise hängen von Reisezeit und Buchungszeitpunkt ab.</p>",
                "quelle": "https://www.hamburg-airport.de/en/transport-parking/parking/long-stay",
                "quelle_name": "Hamburg Airport", "stand": "Dezember 2026"}},
    {"id": "frankfurt", "nische": "flughafen", "name": "Flughafen Frankfurt", "ort": "Frankfurt am Main", "code": "FRA",
     "punkte": [_t("Terminals", TERMINAL, 50.0510, 8.5720)]},
    {"id": "muenchen", "nische": "flughafen", "name": "Flughafen München", "ort": "München", "code": "MUC", "ohne": ["VIP Wing"],
     "punkte": [_t("Terminals", TERMINAL, 48.3537, 11.7860)]},
    {"id": "duesseldorf", "nische": "flughafen", "name": "Flughafen Düsseldorf", "ort": "Düsseldorf", "code": "DUS",
     "punkte": [_t("Terminals", TERMINAL, 51.2790, 6.7660)]},
    {"id": "berlin", "nische": "flughafen", "name": "Flughafen Berlin Brandenburg", "ort": "Berlin", "code": "BER",
     "punkte": [_t("Terminals", TERMINAL, 52.3650, 13.5100)]},
    {"id": "stuttgart", "nische": "flughafen", "name": "Flughafen Stuttgart", "ort": "Stuttgart", "code": "STR",
     "punkte": [_t("Terminals", TERMINAL, 48.6900, 9.1920)]},
    {"id": "koeln-bonn", "nische": "flughafen", "name": "Flughafen Köln/Bonn", "ort": "Köln", "code": "CGN",
     "punkte": [_t("Terminals", TERMINAL, 50.8790, 7.1220)]},
    {"id": "hannover", "nische": "flughafen", "name": "Flughafen Hannover", "ort": "Hannover", "code": "HAJ",
     "punkte": [_t("Terminals", TERMINAL, 52.4600, 9.6850)]},
    {"id": "nuernberg", "nische": "flughafen", "name": "Flughafen Nürnberg", "ort": "Nürnberg", "code": "NUE",
     "punkte": [_t("Terminals", TERMINAL, 49.4990, 11.0780)]},
    {"id": "bremen", "nische": "flughafen", "name": "Flughafen Bremen", "ort": "Bremen", "code": "BRE",
     "punkte": [_t("Terminals", TERMINAL, 53.0475, 8.7870)]},
    {"id": "leipzig-halle", "nische": "flughafen", "name": "Flughafen Leipzig/Halle", "ort": "Leipzig", "code": "LEJ",
     "punkte": [_t("Terminals", TERMINAL, 51.4240, 12.2360)]},
    {"id": "dortmund", "nische": "flughafen", "name": "Flughafen Dortmund", "ort": "Dortmund", "code": "DTM",
     "punkte": [_t("Terminals", TERMINAL, 51.5180, 7.6120)]},

    # ---- Kreuzfahrthäfen (je Hafen eine Seite, Entfernung zu jedem Terminal)
    {"id": "hamburg", "nische": "kreuzfahrt", "name": "Kreuzfahrtterminals Hamburg", "ort": "Hamburg",
     "punkte": [_t("Cruise Center Steinwerder", 'nwr["name"~"Steinwerder",i]["name"~"Cruise",i]', 53.5370, 9.9620),
                _t("Cruise Center Altona", 'nwr["name"~"Altona",i]["name"~"Cruise",i]', 53.5440, 9.9310),
                _t("Cruise Center HafenCity", 'nwr["name"~"HafenCity",i]["name"~"Cruise",i]', 53.5420, 9.9980)]},
    {"id": "kiel", "nische": "kreuzfahrt", "name": "Kreuzfahrtterminals Kiel", "ort": "Kiel",
     "punkte": [_t("Ostseekai", 'nwr["name"~"Ostseekai"]', 54.3260, 10.1410),
                _t("Norwegenkai", 'nwr["name"~"Norwegenkai"]', 54.3160, 10.1380),
                _t("Ostuferhafen", 'nwr["name"="Ostuferhafen"]["landuse"]', 54.3344, 10.1744)]},
    {"id": "warnemuende", "nische": "kreuzfahrt", "name": "Kreuzfahrtterminal Warnemünde", "ort": "Rostock-Warnemünde",
     "punkte": [_t("Warnemünde Cruise Center", 'nwr["name"~"Cruise Center|Passagierkai",i]', 54.1790, 12.0900)]},
    {"id": "bremerhaven", "nische": "kreuzfahrt", "name": "Columbus Cruise Center Bremerhaven", "ort": "Bremerhaven",
     "punkte": [_t("Columbus Cruise Center", 'nwr["name"~"Columbus",i]', 53.5600, 8.5560)]},

    # ---- Arenen und Messen
    {"id": "lanxess-arena-koeln", "nische": "event", "name": "LANXESS arena", "ort": "Köln",
     "punkte": [_t("LANXESS arena", 'nwr["name"~"LANXESS arena",i]', 50.9384, 6.9830)],
     "fakten": {"html": "<p>Die Arena liegt direkt am Bahnhof Köln Messe/Deutz; eine Fußgängerbrücke führt zum Eingang Nord. "
                        "Die vier Arena-Parkhäuser (P1 bis P4, Einfahrtshöhe 1,90 m) kosten regulär 2 € pro Stunde. "
                        "Bei öffentlichen Veranstaltungen gibt es den Arena-Tarif von 9 €, gültig bis 3 Stunden nach Veranstaltungsende.</p>",
                "quelle": "https://www.koeln.de/lanxess-arena/lanxess-arena-parken-und-anfahrt-mit-dem-pkw/",
                "quelle_name": "koeln.de", "stand": "Mai 2026"}},
    {"id": "barclays-arena-hamburg", "nische": "event", "name": "Barclays Arena", "ort": "Hamburg",
     "punkte": [_t("Barclays Arena", 'nwr["name"~"Barclays Arena",i]', 53.5890, 9.8990)]},
    {"id": "uber-arena-berlin", "nische": "event", "name": "Uber Arena", "ort": "Berlin",
     "punkte": [_t("Uber Arena", 'nwr["name"~"Uber Arena",i]', 52.5054, 13.4433)]},
    {"id": "olympiahalle-muenchen", "nische": "event", "name": "Olympiahalle München", "ort": "München",
     "punkte": [_t("Olympiahalle", 'nwr["name"~"Olympiahalle",i]', 48.1747, 11.5503)]},
    {"id": "westfalenhallen-dortmund", "nische": "event", "name": "Westfalenhallen", "ort": "Dortmund",
     "punkte": [_t("Westfalenhallen", 'nwr["name"~"^Westfalenhalle"]["building"]', 51.4950, 7.4570)]},
    # Arenen der 20 größten Städte (Stand 10.12.2026). Ohne eigene Seite: Duisburg und Wuppertal (keine große
    # Konzerthalle), Dresden (Konzerte in der Messe), Frankfurt (Festhalle liegt auf dem Messegelände, siehe Messe
    # Frankfurt), Hannover (ZAG arena neben dem Messegelände), München (SAP Garden neben der Olympiahalle).
    {"id": "psd-bank-dome-duesseldorf", "nische": "event", "name": "PSD Bank Dome", "ort": "Düsseldorf",
     "punkte": [_t("PSD Bank Dome", 'nwr["name"="PSD Bank Dome"]["leisure"]', 51.2721, 6.8114)]},
    {"id": "schleyer-halle-stuttgart", "nische": "event", "name": "Hanns-Martin-Schleyer-Halle", "ort": "Stuttgart",
     "punkte": [_t("Hanns-Martin-Schleyer-Halle", 'nwr["name"~"Schleyer-Halle",i]', 48.7940, 9.2268)]},
    {"id": "quarterback-arena-leipzig", "nische": "event", "name": "QUARTERBACK Immobilien ARENA", "ort": "Leipzig",
     "punkte": [_t("QUARTERBACK Immobilien ARENA", 'nwr["name"~"QUARTERBACK",i]', 51.3429, 12.3547)]},
    {"id": "grugahalle-essen", "nische": "event", "name": "Grugahalle", "ort": "Essen",
     "punkte": [_t("Grugahalle", 'nwr["name"~"Grugahalle",i]', 51.4290, 7.0040)]},
    {"id": "oevb-arena-bremen", "nische": "event", "name": "ÖVB-Arena", "ort": "Bremen",
     "punkte": [_t("ÖVB-Arena", 'nwr["name"="ÖVB-Arena"]', 53.0867, 8.8169)]},
    {"id": "arena-nuernberg", "nische": "event", "name": "PSD Bank Nürnberg ARENA", "ort": "Nürnberg",
     "punkte": [_t("PSD Bank Nürnberg ARENA", 'nwr["name"~"Nürnberg ARENA",i]["leisure"]', 49.4276, 11.1229)]},
    {"id": "jahrhunderthalle-bochum", "nische": "event", "name": "Jahrhunderthalle Bochum", "ort": "Bochum",
     "punkte": [_t("Jahrhunderthalle", 'nwr["name"~"Jahrhunderthalle",i]', 51.4800, 7.2050)]},
    {"id": "seidensticker-halle-bielefeld", "nische": "event", "name": "Seidensticker Halle", "ort": "Bielefeld",
     "punkte": [_t("Seidensticker Halle", 'nwr["name"="Seidensticker Halle"]', 52.0257, 8.5511)]},
    {"id": "telekom-dome-bonn", "nische": "event", "name": "Telekom Dome", "ort": "Bonn",
     "punkte": [_t("Telekom Dome", 'nwr["name"="Telekom Dome"]', 50.7051, 7.0604)]},
    {"id": "halle-muensterland", "nische": "event", "name": "MCC Halle Münsterland", "ort": "Münster",
     "punkte": [_t("Halle Münsterland", 'nwr["name"~"Halle Münsterland",i]', 51.9510, 7.6390)]},
    {"id": "messe-duesseldorf", "nische": "event", "name": "Messe Düsseldorf", "ort": "Düsseldorf",
     "punkte": [_t("Messe Düsseldorf", 'nwr["name"~"Messe Düsseldorf",i]', 51.2614, 6.7400)]},
    {"id": "messe-frankfurt", "nische": "event", "name": "Messe Frankfurt", "ort": "Frankfurt am Main",
     "punkte": [_t("Messe Frankfurt", 'nwr["name"~"Messe Frankfurt",i]', 50.1117, 8.6475)]},
    {"id": "messe-hannover", "nische": "event", "name": "Messegelände Hannover", "ort": "Hannover",
     "punkte": [_t("Messegelände", 'nwr["name"~"Messegelände|Deutsche Messe",i]', 52.3210, 9.8050)]},
    {"id": "messe-muenchen", "nische": "event", "name": "Messe München", "ort": "München",
     "punkte": [_t("Messe München", 'nwr["name"~"Messe München",i]', 48.1360, 11.6950)]},
]


# Strandorte aus der Reiseziel-Liste: je Ort ein Anker, Ziel sind alle Strände (natural=beach) im Umkreis
from reiseziele import ZIELE  # noqa: E402

for _z in ZIELE:
    for _o in _z["orte"]:
        ANKER.append({"id": f"{_z['slug']}-{_o['id']}", "nische": "strand", "name": _o["name"], "ort": _z["name"],
                      "ziel": _z["slug"], "land": _z["land"],
                      "punkte": [{"name": "Strand", "art": "strand", "osm": 'nwr["natural"="beach"]',
                                  "lat": _o["lat"], "lon": _o["lon"]}]})
