"""Klassische Urlaubsziele in Europa, im Nahen Osten und in Afrika. Reine Konfiguration, keine Logik.

Je Ziel:
  slug      Teil der Adressen /reiseziele/<slug>/ und /reisezeit/<slug>/ (nie ändern)
  name      Anzeigename, land, region ("Europa", "Naher Osten", "Afrika")
  klima     (lat, lon) Bezugspunkt für die Klimawerte (nächste Wetterstation, sonst ERA5-Land; Wasser aus ERA5)
  orte      Strandorte: id (Teil der Adresse /hotels-am-strand/<ziel>-<id>/), name, lat/lon = ungefähre Mitte
            des Hotelviertels am Strand. Die Strände selbst holt die Pipeline aus OpenStreetMap (natural=beach).

Ein Strandort wird erst veröffentlicht, wenn die Qualitätsschwelle erreicht ist und die Daten geprüft sind.
"""

REGIONEN = ["Europa", "Naher Osten", "Afrika"]


def _o(id_, name, lat, lon):
    return {"id": id_, "name": name, "lat": lat, "lon": lon}


ZIELE = [
    # ---------------------------------------------------------------- Spanien
    {"slug": "mallorca", "name": "Mallorca", "land": "Spanien", "region": "Europa", "klima": (39.57, 2.65),
     "orte": [_o("playa-de-palma", "Playa de Palma", 39.5230, 2.7460),
              _o("alcudia", "Alcúdia", 39.8380, 3.1300),
              _o("cala-millor", "Cala Millor", 39.5970, 3.3840)]},
    {"slug": "ibiza", "name": "Ibiza", "land": "Spanien", "region": "Europa", "klima": (38.91, 1.43),
     "orte": [_o("platja-den-bossa", "Platja d'en Bossa", 38.8850, 1.4050),
              _o("sant-antoni", "Sant Antoni de Portmany", 38.9800, 1.3020)]},
    {"slug": "teneriffa", "name": "Teneriffa", "land": "Spanien", "region": "Europa", "klima": (28.06, -16.72),
     "orte": [_o("playa-de-las-americas", "Playa de las Américas", 28.0620, -16.7330),
              _o("puerto-de-la-cruz", "Puerto de la Cruz", 28.4160, -16.5480)]},
    {"slug": "gran-canaria", "name": "Gran Canaria", "land": "Spanien", "region": "Europa", "klima": (27.76, -15.57),
     "orte": [_o("playa-del-ingles", "Playa del Inglés", 27.7570, -15.5710),
              _o("puerto-rico", "Puerto Rico", 27.7880, -15.7100)]},
    {"slug": "fuerteventura", "name": "Fuerteventura", "land": "Spanien", "region": "Europa", "klima": (28.50, -13.86),
     "orte": [_o("corralejo", "Corralejo", 28.7280, -13.8660),
              _o("costa-calma", "Costa Calma", 28.1600, -14.2280)]},
    {"slug": "lanzarote", "name": "Lanzarote", "land": "Spanien", "region": "Europa", "klima": (28.95, -13.60),
     "orte": [_o("puerto-del-carmen", "Puerto del Carmen", 28.9220, -13.6650),
              _o("playa-blanca", "Playa Blanca", 28.8620, -13.8290)]},
    {"slug": "costa-del-sol", "name": "Costa del Sol", "land": "Spanien", "region": "Europa", "klima": (36.62, -4.50),
     "orte": [_o("torremolinos", "Torremolinos", 36.6200, -4.5000),
              _o("marbella", "Marbella", 36.5080, -4.8850)]},
    {"slug": "costa-brava", "name": "Costa Brava", "land": "Spanien", "region": "Europa", "klima": (41.70, 2.84),
     "orte": [_o("lloret-de-mar", "Lloret de Mar", 41.6990, 2.8450)]},
    # ---------------------------------------------------------------- Portugal
    {"slug": "algarve", "name": "Algarve", "land": "Portugal", "region": "Europa", "klima": (37.09, -8.25),
     "orte": [_o("albufeira", "Albufeira", 37.0870, -8.2500),
              _o("praia-da-rocha", "Praia da Rocha", 37.1180, -8.5360)]},
    # ---------------------------------------------------------------- Griechenland
    {"slug": "kreta", "name": "Kreta", "land": "Griechenland", "region": "Europa", "klima": (35.32, 25.39),
     "orte": [_o("hersonissos", "Hersonissos", 35.3180, 25.3880),
              _o("chania", "Chania", 35.5170, 24.0170)]},
    {"slug": "rhodos", "name": "Rhodos", "land": "Griechenland", "region": "Europa", "klima": (36.34, 28.20),
     "orte": [_o("faliraki", "Faliraki", 36.3400, 28.2050)]},
    {"slug": "kos", "name": "Kos", "land": "Griechenland", "region": "Europa", "klima": (36.85, 27.15),
     "orte": [_o("kardamena", "Kardamena", 36.7830, 27.1450)]},
    {"slug": "korfu", "name": "Korfu", "land": "Griechenland", "region": "Europa", "klima": (39.62, 19.90),
     "orte": [_o("sidari", "Sidari", 39.7920, 19.7000)]},
    # ---------------------------------------------------------------- Italien, Malta, Kroatien, Bulgarien, Zypern
    {"slug": "sizilien", "name": "Sizilien", "land": "Italien", "region": "Europa", "klima": (37.82, 15.25),
     "orte": [_o("giardini-naxos", "Giardini Naxos", 37.8260, 15.2700)]},
    {"slug": "sardinien", "name": "Sardinien", "land": "Italien", "region": "Europa", "klima": (39.14, 9.50),
     "orte": [_o("villasimius", "Villasimius", 39.1400, 9.5200)]},
    {"slug": "malta", "name": "Malta", "land": "Malta", "region": "Europa", "klima": (35.90, 14.48),
     "orte": [_o("st-julians", "St. Julian's", 35.9200, 14.4900)]},
    {"slug": "dalmatien", "name": "Dalmatien", "land": "Kroatien", "region": "Europa", "klima": (43.30, 17.02),
     "orte": [_o("makarska", "Makarska", 43.2960, 17.0170)]},
    {"slug": "bulgarische-schwarzmeerkueste", "name": "Bulgarische Schwarzmeerküste", "land": "Bulgarien",
     "region": "Europa", "klima": (42.70, 27.70),
     "orte": [_o("sonnenstrand", "Sonnenstrand", 42.6950, 27.7100),
              _o("goldstrand", "Goldstrand", 43.2840, 28.0430)]},
    {"slug": "zypern", "name": "Zypern", "land": "Zypern", "region": "Europa", "klima": (34.98, 33.98),
     "orte": [_o("ayia-napa", "Ayia Napa", 34.9830, 34.0000),
              _o("paphos", "Paphos", 34.7550, 32.4150)]},
    # ---------------------------------------------------------------- Türkei
    {"slug": "tuerkische-riviera", "name": "Türkische Riviera", "land": "Türkei", "region": "Europa", "klima": (36.85, 30.85),
     "orte": [_o("lara", "Lara", 36.8500, 30.8700),
              _o("belek", "Belek", 36.8550, 31.0600),
              _o("side", "Side", 36.7670, 31.3900),
              _o("alanya", "Alanya", 36.5430, 31.9950)]},
    {"slug": "tuerkische-aegaeis", "name": "Türkische Ägäis", "land": "Türkei", "region": "Europa", "klima": (37.04, 27.43),
     "orte": [_o("bodrum", "Bodrum", 37.0350, 27.4300),
              _o("marmaris", "Marmaris", 36.8500, 28.2700)]},
    # ---------------------------------------------------------------- Naher Osten
    {"slug": "dubai", "name": "Dubai", "land": "Vereinigte Arabische Emirate", "region": "Naher Osten", "klima": (25.08, 55.15),
     "orte": [_o("jumeirah-beach", "Jumeirah Beach Residence", 25.0780, 55.1330)]},
    {"slug": "abu-dhabi", "name": "Abu Dhabi", "land": "Vereinigte Arabische Emirate", "region": "Naher Osten",
     "klima": (24.47, 54.37),
     "orte": [_o("corniche", "Corniche", 24.4760, 54.3400)]},
    {"slug": "oman", "name": "Oman", "land": "Oman", "region": "Naher Osten", "klima": (23.60, 58.45),
     "orte": [_o("maskat", "Maskat (Qurum)", 23.6150, 58.4750)]},
    {"slug": "akaba", "name": "Akaba", "land": "Jordanien", "region": "Naher Osten", "klima": (29.53, 35.01),
     "orte": [_o("akaba", "Akaba", 29.5250, 35.0000)]},
    # ---------------------------------------------------------------- Afrika
    {"slug": "aegypten-rotes-meer", "name": "Ägypten (Rotes Meer)", "land": "Ägypten", "region": "Afrika", "klima": (27.20, 33.80),
     "orte": [_o("hurghada", "Hurghada", 27.2000, 33.8350),
              _o("el-gouna", "El Gouna", 27.3950, 33.6780),
              _o("makadi-bay", "Makadi Bay", 26.9850, 33.9050),
              _o("sharm-el-sheikh", "Sharm el-Sheikh (Naama Bay)", 27.9120, 34.3300),
              _o("marsa-alam", "Marsa Alam (Port Ghalib)", 25.5300, 34.6400)]},
    {"slug": "tunesien", "name": "Tunesien", "land": "Tunesien", "region": "Afrika", "klima": (36.40, 10.60),
     "orte": [_o("djerba", "Djerba (Midoun)", 33.8300, 11.0300),
              _o("hammamet", "Hammamet", 36.3950, 10.5900),
              _o("sousse", "Sousse", 35.8400, 10.6300)]},
    {"slug": "marokko", "name": "Marokko (Agadir)", "land": "Marokko", "region": "Afrika", "klima": (30.42, -9.60),
     "orte": [_o("agadir", "Agadir", 30.4150, -9.6050)]},
    {"slug": "kapverden", "name": "Kapverden", "land": "Kap Verde", "region": "Afrika", "klima": (16.60, -22.90),
     "orte": [_o("santa-maria", "Santa Maria (Sal)", 16.5980, -22.9050)]},
    {"slug": "mauritius", "name": "Mauritius", "land": "Mauritius", "region": "Afrika", "klima": (-20.01, 57.58),
     "orte": [_o("grand-baie", "Grand Baie", -20.0070, 57.5800)]},
    {"slug": "sansibar", "name": "Sansibar", "land": "Tansania", "region": "Afrika", "klima": (-5.73, 39.30),
     "orte": [_o("nungwi", "Nungwi", -5.7270, 39.2950)]},
    {"slug": "kenia", "name": "Kenia (Diani Beach)", "land": "Kenia", "region": "Afrika", "klima": (-4.31, 39.58),
     "orte": [_o("diani-beach", "Diani Beach", -4.3100, 39.5800)]},
]
