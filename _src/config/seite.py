# Grundeinstellungen der Website. Logik steht in build.py, Nischen in nischen.py.
SITE = {
    "name": "Urlaubsweiser",
    "domain": "urlaubsweiser.de",
    "url": "https://urlaubsweiser.de",
    "claim": "Hotels für den Anlass: Flughafen, Kreuzfahrt, Konzert und Messe",
    "autor": "Steffen",           # Vorname in Texten; voller Name nur im Impressum
    "email": "info@urlaubsweiser.de",
    "pinterest": "https://de.pinterest.com/Urlaubsweiser/",              # Profil-Link, leer = kein Link
    "pinterest_verify": "",       # Meta-Tag-Code von Pinterest zur Domain-Bestätigung
    # Google-Tag (Tag Manager). Lädt NUR nach Einwilligung im Banner (TDDDG § 25). Leer = kein Tag, kein Banner.
    "google_tag": "GTM-WSHGZLHQ",
    "year": 2026,
    "datenschutz_stand": "Dezember 2026",   # bei Änderungen der Datenschutzerklärung anpassen
    # Vorschau-Modus: Passwortabfrage auf jeder Seite + für Suchmaschinen gesperrt (noindex).
    # Nur ein Sichtschutz, KEIN echter Schutz (Inhalte stehen im öffentlichen Repo).
    # Zum Freischalten: "private": False, bauen, pushen.
    "private": False,
    "password_sha256": "9bfc806be3be0739d914cfd34ca7e18e1ac8a0faaa7bcd526034322fb211816a",
}
