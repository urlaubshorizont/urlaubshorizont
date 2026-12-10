"""Erzeugt die Website urlaubsweiser.de aus Konfiguration (_src/config/) und Daten (_daten/orte/).

Aufruf (im Projektordner):  python _src/build.py
Daten vorher holen/aktualisieren:  python _src/pipeline/aktualisieren.py
Ausgabe: alle Seiten im Projektordner. _src/ und _daten/ werden nicht veröffentlicht.
"""
import datetime as dt
import html
import json
import math
import os
import shutil
import sys
import urllib.parse
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
DATEN = os.path.join(OUT, "_daten", "orte")
sys.path.insert(0, os.path.join(HERE, "config"))
from seite import SITE  # noqa: E402
from nischen import NISCHEN, ANKER, SCHWELLEN, WEGE  # noqa: E402
import texte  # noqa: E402
from ratgeber import RATGEBER  # noqa: E402
from reiseziele import ZIELE, REGIONEN  # noqa: E402

E = html.escape
CSS = open(os.path.join(HERE, "style.css"), encoding="utf-8").read()
_BILDER_DATEI = os.path.join(OUT, "_daten", "bilder.json")
BILDER = json.load(open(_BILDER_DATEI, encoding="utf-8")) if os.path.exists(_BILDER_DATEI) else {}


def bild(*schluessel):
    """Erstes vorhandene Kopfbild zu den Schlüsseln (z. B. "kreuzfahrt-hamburg", dann "ort:Hamburg")."""
    for k in schluessel:
        b = BILDER.get(k)
        if b and os.path.exists(os.path.join(OUT, b["gross"])):
            return b
    return None


def bildfeld(schluessel, nische=None, root="", cls="bildfeld", ersatz=()):
    """Bild für Kachel oder Hotelzeile. Ohne Bild ein Platzhalter mit dem Anlass-Zeichen;
    data-bild nennt den Schlüssel, unter dem das Bild später in _daten/bilder.json eingetragen wird."""
    b = bild(schluessel, *ersatz)
    if b:
        v = "?v=" + "".join(c for c in b.get("abruf", "") if c.isdigit())
        return (f'<img class="{cls}" src="{root}{b["klein"]}{v}" alt="{E(b.get("alt", ""))}" loading="lazy" decoding="async" '
                f'title="Foto: {E(b["fotograf"])}, {E(b["quelle"])}" style="object-position:{E(b.get("pos", "center"))}">')
    n = f" n-{nische}" if nische else ""
    return (f'<span class="{cls} platzhalter{n}" data-bild="{E(schluessel)}" aria-hidden="true">'
            f'{symbol(nische or "", "platz-symbol")}</span>')


def bildnachweise():
    """Abschnitt fürs Impressum: alle verwendeten Bilder mit Motiv, Fotograf, Quelle und Lizenz."""
    if not BILDER:
        return ""
    zeilen = []
    for k, b in sorted(BILDER.items(), key=lambda x: x[1]["alt"]):
        foto = (f'<a href="{E(b["fotograf_url"])}" rel="noopener">{E(b["fotograf"])}</a>' if b.get("fotograf_url")
                else E(b["fotograf"]))
        lizenz = (f'<a href="{E(b["lizenz_url"])}" rel="noopener">{E(b["lizenz"])}</a>' if b.get("lizenz_url")
                  else E(b["lizenz"]))
        zeilen.append(f'<li>{E(b["alt"])}: Foto {foto}, <a href="{E(b["seite"])}" rel="noopener">{E(b["quelle"])}</a>, '
                      f'{lizenz}, verkleinert und zugeschnitten</li>')
    return '<h2 id="bildnachweise">Bildnachweise</h2><ul>' + "".join(zeilen) + "</ul>"


def kopf_band(klasse, innen, b, root):
    """Farbiges Band; mit Bild als abgedunkelter Hintergrund samt Bildnachweis."""
    if not b:
        return f'<section class="band {klasse}"><div class="innen">{innen}</div></section>'
    foto = (f'<a href="{E(b["fotograf_url"])}" rel="noopener">{E(b["fotograf"])}</a>' if b.get("fotograf_url")
            else E(b["fotograf"]))
    lizenz = (f'<a href="{E(b["lizenz_url"])}" rel="noopener">{E(b["lizenz"])}</a>' if b.get("lizenz_url")
              else E(b["lizenz"]))
    v = "?v=" + "".join(c for c in b.get("abruf", "") if c.isdigit())   # neue Version = neue Adresse, kein alter Cache
    seite = " text-rechts" if b.get("text") == "rechts" else ""   # Motiv links im Bild: Text und Abdunklung rechts
    return (f'<section class="band {klasse} mit-bild{seite}">'
            f'<img class="kopfbild" src="{root}{b["gross"]}{v}" srcset="{root}{b["klein"]}{v} 900w, {root}{b["gross"]}{v} 1800w" '
            f'sizes="100vw" alt="{E(b["alt"])}" title="Foto: {E(b["fotograf"])}, {E(b["quelle"])}, {E(b["lizenz"])}" '
            f'fetchpriority="high" decoding="async" style="object-position:{E(b.get("pos", "center"))}">'
            f'<div class="innen">{innen}</div></section>')
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]
SPONSORED = 'rel="sponsored nofollow noopener" target="_blank"'


# ---------------------------------------------------------------- Farben und Zeichnungen
FARBE = {"flughafen": "#2F6FA3", "kreuzfahrt": "#2C6966", "event": "#B5485F",
         "wellness": "#7A5C99", "hund": "#9A6B2F", "strand": "#1F7FA0"}

SYMBOL = {
    "flughafen": '<path d="M21 12c0-1-.8-1.6-1.8-1.6h-4.7L9.6 3H7.7l2.6 7.4H5.6L4 8.2H2.6l1 3.8-1 3.8H4l1.6-2.2h4.7L7.7 21h1.9l4.9-7.4h4.7c1 0 1.8-.6 1.8-1.6z"/>',
    "kreuzfahrt": '<path d="M2.5 15h19l-2.6 4.5H5.4z"/><path d="M5.5 15v-3.5h13V15"/><path d="M8 11.5V8.5h7.5v3"/><path d="M12.5 8.5V5h2.2v3.5"/>',
    "event": '<path d="M2.5 19.5h19"/><path d="M4 19.5v-5C4 11 7.6 8.8 12 8.8s8 2.2 8 5.7v5"/><path d="M8.5 19.5v-4.2M12 19.5v-4.6M15.5 19.5v-4.2"/><path d="M4.5 10.5Q12 1.5 19.5 10.5"/>',
    "wellness": '<path d="M4 14h16v2.5a3.5 3.5 0 0 1-3.5 3.5h-9A3.5 3.5 0 0 1 4 16.5z"/><path d="M8.5 10.5c-1-1.3 1-2.2 0-3.5M12 10.5c-1-1.3 1-2.2 0-3.5M15.5 10.5c-1-1.3 1-2.2 0-3.5"/>',
    "hund": '<path d="M6 10.5 4 6l4 1.5h5L17 4v5.5l3 2.5-1.5 2.5H16l-1.5 6h-2.2l-.8-4H8.8l-1 4H5.6L6.5 14z"/>',
    "strand": '<path d="M3 12.5a9 9 0 0 1 18 0z"/><path d="M12 3.5v9M12 12.5l3 8"/><path d="M2.5 20.5c2-1.3 4-1.3 6 0s4 1.3 6 0 4-1.3 6.5 0"/>',
    "reisezeit": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/>',
}


def symbol(nische, cls="symbol"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{SYMBOL.get(nische, "")}</svg>')


# ---------------------------------------------------------------- Format-Hilfen
def km(m):
    if m >= 1000 and m % 1000 == 0:
        return f"{m // 1000} km"
    if m < 1000:
        return f"{int(round(m / 10.0) * 10)} m"
    return f"{m / 1000:.1f} km".replace(".", ",")


def datum(iso):
    d = dt.datetime.strptime(iso[:10], "%Y-%m-%d")
    return f"{d.day}. {MONATE[d.month - 1]} {d.year}"


def modus(verkehr):
    return "zu Fuß" if verkehr == "fuss" else "mit dem Auto"


def weg(w, standard):
    """Angezeigter Weg nach der Regel WEGE (nischen.py): Fußweg vorn, wenn er kürzer ist als die Autostrecke und
    höchstens fuss_vorrang_max_min dauert; in Fuß-Nischen immer, sofern vorhanden.
    Ergebnis: {verkehr, m, min, luft, alt} (verkehr None = nur Luftlinie)."""
    if not w:
        return None
    if "fuss" not in w and "auto" not in w:  # älteres Datenformat: ein Weg je Punkt
        if w.get("minuten"):
            return {"verkehr": w.get("verkehr", standard), "m": w["weg_m"], "min": w["minuten"],
                    "luft": w["luftlinie_m"], "alt": None}
        return {"verkehr": None, "m": None, "min": None, "luft": w["luftlinie_m"], "alt": None}
    f, a = w.get("fuss"), w.get("auto")
    if f and (standard == "fuss" or not a or (f["m"] <= a["m"] and f["min"] <= WEGE["fuss_vorrang_max_min"])):
        return {"verkehr": "fuss", "m": f["m"], "min": f["min"], "luft": w["luftlinie_m"], "ziel": f.get("ziel"),
                "alt": {"verkehr": "auto", **a} if a else None}
    if a:
        return {"verkehr": "auto", "m": a["m"], "min": a["min"], "luft": w["luftlinie_m"],
                "alt": {"verkehr": "fuss", **f} if f else None}
    return {"verkehr": None, "m": None, "min": None, "luft": w["luftlinie_m"], "alt": None}


def weg_laenge(w, standard):
    """Sortierschlüssel: Länge des angezeigten Wegs, sonst Luftlinie."""
    r = weg(w, standard)
    return (r["m"] or r["luft"]) if r else 10 ** 9


def weg_kurz(w, standard):
    r = weg(w, standard)
    if not r:
        return "keine Angabe"
    if r["min"]:
        return f"{r['min']} Min. {modus(r['verkehr'])}"
    return f"{km(r['luft'])} Luftlinie"


def weg_html(w, standard):
    r = weg(w, standard)
    if not r:
        return "keine Angabe"
    if not r["min"]:
        return f"{km(r['luft'])}<small>Luftlinie</small>"
    out = f"{r['min']} Min.<small>{km(r['m'])} {modus(r['verkehr'])}</small>"
    if r.get("ziel"):
        out += f"<small>bis {E(r['ziel'])}</small>"
    if standard == "auto" and r["verkehr"] == "fuss" and r["alt"]:
        out += f"<small>Auto: {r['alt']['min']} Min.</small>"
    return out


def bester_weg(h, standard="auto"):
    ws = [w for w in h["wege"] if w]
    return min(ws, key=lambda w: weg_laenge(w, standard)) if ws else None


def minuten(h, standard):
    """Minuten für die Reichweite: in Fuß-Nischen nur Fußwege, sonst der angezeigte Weg."""
    werte = []
    for w in h["wege"]:
        if not w:
            continue
        if standard == "fuss" and ("fuss" in w or "auto" in w):
            if w.get("fuss"):
                werte.append(w["fuss"]["min"])
        else:
            r = weg(w, standard)
            if r and r["min"]:
                werte.append(r["min"])
    return min(werte) if werte else None


def erreichbar(standard):
    return "zu Fuß" if standard == "fuss" else "zu Fuß oder mit dem Auto"


def sterne(h):
    if not h.get("sterne"):
        return ""
    s = h["sterne"]
    return ("★" * int(s)) + ("½" if s % 1 else "")


# ---------------------------------------------------------------- Seitenrahmen
GATE = """
<style>html.gate body>*:not(#gate){display:none!important}
#gate{max-width:22rem;margin:18vh auto;padding:0 1rem;font-family:"Atkinson Hyperlegible",system-ui,sans-serif;color:#0F2D3F}
#gate h1{font-family:"Brygada 1918",Georgia,serif;font-size:1.6rem;margin:0 0 .5rem}
#gate input{width:100%;box-sizing:border-box;font:inherit;padding:.7rem;border:1px solid #CDDBDF;border-radius:6px;margin:.8rem 0}
#gate button{font:inherit;font-weight:700;padding:.7rem 1.2rem;border:0;border-radius:6px;background:#0F2D3F;color:#F4F7F6;cursor:pointer}
#gate .err{color:#A8235F;min-height:1.4em;margin:.5rem 0 0}</style>
<script>(function(){var H="__HASH__",K="uh_gate";
function ok(){try{return localStorage.getItem(K)===H}catch(e){return false}}
if(ok())return;var d=document.documentElement;d.classList.add("gate");
document.addEventListener("DOMContentLoaded",function(){
var f=document.createElement("form");f.id="gate";
f.innerHTML='<h1>Urlaubsweiser</h1><p>Diese Seite ist noch in Vorbereitung.</p>'+
'<label for="gate-pw">Passwort</label><input id="gate-pw" type="password" autocomplete="current-password" required>'+
'<button type="submit">Weiter</button><p class="err" role="alert"></p>';
document.body.prepend(f);var i=f.querySelector("input");i.focus();
f.addEventListener("submit",function(ev){ev.preventDefault();
crypto.subtle.digest("SHA-256",new TextEncoder().encode(i.value)).then(function(b){
var x=Array.from(new Uint8Array(b)).map(function(n){return n.toString(16).padStart(2,"0")}).join("");
if(x===H){try{localStorage.setItem(K,H)}catch(e){}d.classList.remove("gate");f.remove();}
else{f.querySelector(".err").textContent="Falsches Passwort.";i.select();}});});});})();</script>""".replace(
    "__HASH__", SITE.get("password_sha256", ""))

# Google-Tag erst nach Einwilligung. Ohne Klick auf „Akzeptieren“ wird nichts von Google geladen.
# „Ablehnen“ nach vorheriger Zustimmung löscht die Google-Cookies und lädt die Seite neu (Widerruf).
CONSENT_JS = """<script>(function(){var ID="__ID__",K="uh_einwilligung";
function get(){try{return localStorage.getItem(K)}catch(e){return null}}
function set(v){try{localStorage.setItem(K,v)}catch(e){}}
function laden(){if(window.__uhGtm)return;window.__uhGtm=1;window.dataLayer=window.dataLayer||[];
window.gtag=function(){dataLayer.push(arguments)};gtag("js",new Date());
var s=document.createElement("script");s.async=true;s.src="https://www.googletagmanager.com/gtm.js?id="+ID;document.head.appendChild(s);}
function loeschen(){document.cookie.split(";").forEach(function(c){var n=c.split("=")[0].trim();
if(/^(_ga|_gid|_gat|_gcl)/.test(n)){var h=location.hostname.replace(/^www\\./,"");
["","; domain="+h,"; domain=."+h].forEach(function(d){document.cookie=n+"=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/"+d;});}});}
if(get()==="ja")laden();
document.addEventListener("DOMContentLoaded",function(){var b=document.getElementById("consent");if(!b)return;
var v=get();if(v!=="ja"&&v!=="nein")b.hidden=false;
b.querySelector(".ja").addEventListener("click",function(){set("ja");b.hidden=true;laden();});
b.querySelector(".nein").addEventListener("click",function(){var vorher=get();set("nein");b.hidden=true;
if(vorher==="ja"){loeschen();location.reload();}});
document.querySelectorAll("[data-einwilligung]").forEach(function(x){x.addEventListener("click",function(){b.hidden=false;b.querySelector(".ja").focus();});});
});})();</script>"""

CONSENT_HTML = """
<div class="consent" id="consent" role="dialog" aria-labelledby="consent-h" hidden>
  <p id="consent-h"><strong>Google Analytics erlauben?</strong> Damit lässt sich auswerten, welche Seiten gelesen werden.
  Dabei setzt Google Cookies und verarbeitet Daten auch in den USA. Ohne Zustimmung wird nichts geladen.
  Mehr in der <a href="/datenschutz/">Datenschutzerklärung</a>.</p>
  <div class="knoepfe"><button type="button" class="nein">Ablehnen</button><button type="button" class="ja">Akzeptieren</button></div>
</div>"""


def nav_link(href, label, active):
    cur = ' aria-current="page"' if active else ""
    return f'<a href="{href}"{cur}>{label}</a>'


AKTIVE = set()   # Nischen mit mindestens einer veröffentlichten Finder-Seite (wird in main gesetzt)
# Buchungsportale (Partner). check_site.py prüft damit, dass diese Links als „sponsored“ gekennzeichnet sind.
PARTNER_DOMAINS = ("booking.com", "expedia.de", "expedia.com", "hotels.com", "check24.de", "holidayextras.com",
                   "agoda.com", "trivago.de", "hrs.de", "hotel.de")


def kern_nischen():
    return [(k, n) for k, n in NISCHEN.items() if n.get("linie") == "kern" and k in AKTIVE]


PEXELS = (' Fotos bereitgestellt von <a href="https://www.pexels.com" rel="noopener">Pexels</a> (Photos provided by Pexels).'
          if any(b.get("quelle") == "Pexels" for b in BILDER.values()) else "")


def page(path, title, desc, body, active="", index=True, jsonld=None, farbe=None, teilen=None):
    depth = path.count("/")
    root = "../" * depth
    gtag = SITE.get("google_tag")
    head_first = CONSENT_JS.replace("__ID__", gtag) if gtag else ""
    if SITE.get("private"):
        robots = '<meta name="robots" content="noindex, nofollow">' + GATE
    else:
        robots = "" if index else '<meta name="robots" content="noindex, follow">'
    canonical = SITE["url"] + "/" + (path[:-len("index.html")] if path.endswith("index.html") else path)
    verify = (f'<meta name="p:domain_verify" content="{E(SITE["pinterest_verify"])}">'
              if SITE.get("pinterest_verify") else "")
    og_bild = ""
    if teilen and teilen.get("teilen"):   # Vorschaubild beim Teilen (WhatsApp, Pinterest, Facebook)
        og_bild = (f'<meta property="og:image" content="{SITE["url"]}/{teilen["teilen"]}">'
                   f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
                   f'<meta property="og:image:alt" content="{E(teilen["alt"])}">'
                   f'<meta name="twitter:card" content="summary_large_image">')
    ld = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>'
                 for x in (jsonld or []))
    bereich = "anlass" if active in NISCHEN else active
    nav = "".join(nav_link(f"{root}{href}", label, bereich == key) for key, href, label in HAUPTNAV)
    foot_nischen = "".join(f'<a href="{root}{n["slug"]}/">{E(n["titel"])}</a>' for k, n in kern_nischen())
    pin = (f'<a href="{E(SITE["pinterest"])}" rel="noopener" target="_blank">Pinterest</a>'
           if SITE.get("pinterest") else "")
    einw = '<button type="button" class="linkbtn" data-einwilligung>Cookie-Einstellungen</button>' if gtag else ""
    return f"""<!doctype html>
<html lang="de">
<head>
{head_first}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{robots}
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE['name']}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="de_DE">
{og_bild}
{verify}
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{root}apple-touch-icon.png">
<meta name="theme-color" content="#0F2D3F">
<style>
{CSS}
</style>
{ld}
</head>
<body class="n-{farbe or active or 'none'}">
<a class="skip" href="#inhalt">Zum Inhalt springen</a>
<div class="kopfleiste"><header class="site">
  <a class="brand" href="{root}"><img src="{root}logo/logo-hell.svg" alt="{SITE['name']}" width="211" height="48"></a>
  <nav aria-label="Hauptnavigation">{nav}</nav>
</header></div>
<main id="inhalt">
{body}
</main>
<footer class="site"><div class="innen">
  <div class="foot-grid">
    <div>
      <p class="foot-brand"><img src="{root}logo/logo-hell.svg" alt="{SITE['name']}" width="176" height="40"></p>
      <p class="note">{E(SITE['claim'])}.</p>
      <p class="note">Kartendaten © <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap-Mitwirkende</a>, Wege berechnet mit routing.openstreetmap.de.{PEXELS}</p>
    </div>
    <nav aria-label="Anlässe">{foot_nischen}</nav>
    <nav aria-label="Rechtliches">
      <a href="{root}ratgeber/">Ratgeber</a>
      <a href="{root}ueber-mich/">Über mich</a>
      <a href="{root}impressum/">Impressum</a>{f'<a href="{root}impressum/#bildnachweise">Bildnachweise</a>' if BILDER else ""}
      <a href="{root}datenschutz/">Datenschutz</a>
      {einw}
      {pin}
    </nav>
  </div>
  <p class="note disclosure">Links zu Buchungsportalen können Affiliate-Links sein. Bei einer Buchung darüber erhält Urlaubsweiser eventuell eine Provision. Für dich ändert sich am Preis nichts.</p>
  <p class="copy">© {SITE['year']} {SITE['name']}</p>
</div></footer>
{CONSENT_HTML if gtag else ""}
</body>
</html>
"""


NAV_LABEL = {"flughafen": "Flughafen", "kreuzfahrt": "Kreuzfahrt", "event": "Konzerte & Messen", "strand": "Strand"}
HAUPTNAV = [("reiseziele", "reiseziele/", "Reiseziele"), ("anlass", "hotels-nach-anlass/", "Hotels nach Anlass"),
            ("ratgeber", "ratgeber/", "Ratgeber"), ("about", "ueber-mich/", "Über mich")]


def write(path, content):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def weiterleitung(path, ziel, text):
    write(path, f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><title>Weiterleitung | {SITE['name']}</title>
<meta name="robots" content="noindex"><link rel="canonical" href="{ziel}">
<meta http-equiv="refresh" content="0; url={ziel}"></head>
<body><p>{E(text)} <a href="{ziel}">Weiter</a>.</p></body></html>
""")


# ---------------------------------------------------------------- Daten
def lade_orte():
    """Alle Anker mit Daten. veroeffentlicht = Qualitätsschwelle erreicht."""
    orte = []
    for a in ANKER:
        n = NISCHEN[a["nische"]]
        if n.get("quelle") == "feed":
            continue
        p = os.path.join(DATEN, f"{a['nische']}-{a['id']}.json")
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        punkte = [x for x in d["punkte"] if x.get("gefunden")]
        hotels = [h for h in d["hotels"] if bester_weg(h) and h["name"] not in a.get("ohne", [])]
        hotels.sort(key=lambda h: weg_laenge(bester_weg(h, d["verkehr"]), d["verkehr"]))
        ok = len(punkte) > 0 and len(hotels) >= SCHWELLEN["min_hotels"]
        orte.append({"a": a, "n": n, "d": d, "punkte": d["punkte"], "hotels": hotels,
                     "url": f"{n['slug']}/{a['id']}/", "ok": ok})
    return orte


def buchen_link(h, ort):
    """Bis zur Freigabe der Partnerprogramme: Booking-Suche nach Hotelname + Ort (ohne Tracking).
    Später hat ein Programm-Link aus dem Feed (h['programme']) Vorrang."""
    if h.get("programme"):
        p = h["programme"][0]
        return p["link"], f"Bei {p['programm']}"
    q = urllib.parse.quote(f"{h['name']}, {ort}")
    return f"https://www.booking.com/searchresults.de.html?ss={q}", "Bei Booking.com"


# ---------------------------------------------------------------- Karte (SVG, ohne externe Kacheln)
def karten_rahmen(o, hotels):
    """Ausschnitt und Projektion der Karte. Wird auch von pipeline/kartengrund.py genutzt (gleicher Ausschnitt)."""
    W, H = 640, 440
    pts = [p for p in o["punkte"] if p.get("gefunden")]
    lat0 = sum(p["lat_osm"] for p in pts) / len(pts)
    lon0 = sum(p["lon_osm"] for p in pts) / len(pts)
    kx = math.cos(math.radians(lat0)) * 111320
    ky = 110540

    def xy(lat, lon):
        return (lon - lon0) * kx, (lat - lat0) * ky
    alle = [xy(p["lat_osm"], p["lon_osm"]) for p in pts] + [xy(h["lat"], h["lon"]) for h in hotels]
    xs, ys = [p[0] for p in alle], [p[1] for p in alle]
    pad = 40
    span_x = max(max(xs) - min(xs), 400)
    span_y = max(max(ys) - min(ys), 300)
    s = min((W - 2 * pad) / span_x, (H - 2 * pad) / span_y)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    def px(x, y):
        return W / 2 + (x - cx) * s, H / 2 - (y - cy) * s

    def bbox(rand=0.0):
        """(süd, west, nord, ost) des Ausschnitts, rand = Zuschlag je Seite als Anteil."""
        hx, hy = W / 2 / s * (1 + rand), H / 2 / s * (1 + rand)
        return (lat0 + (cy - hy) / ky, lon0 + (cx - hx) / kx, lat0 + (cy + hy) / ky, lon0 + (cx + hx) / kx)
    return {"W": W, "H": H, "s": s, "pts": pts, "alle": alle, "xy": xy, "px": px, "bbox": bbox, "mitte": (cx, cy),
            "breite_m": W / s}


def karten_grund(o, hotels):
    """Schreibt karte.svg neben die Seite, wenn Kartendaten da sind. Gibt die relative Adresse zurück."""
    grund = lade_grund(o)
    if not grund:
        return None
    write(o["url"] + "karte.svg", grund_svg(karten_rahmen(o, hotels), grund))
    return "karte.svg?v=" + "".join(c for c in grund["abruf"] if c.isdigit())


def karte(o, hotels, grund=None):
    r = karten_rahmen(o, hotels)
    W, H, s, pts, alle, xy, px = r["W"], r["H"], r["s"], r["pts"], r["alle"], r["xy"], r["px"]
    teile = [f'<rect width="{W}" height="{H}" fill="#F3F6F7"/>']
    if grund:
        teile.append(f'<image href="{grund}" x="0" y="0" width="{W}" height="{H}"/>')
    farbe = FARBE.get(o["a"]["nische"], "#2C6966")
    # Entfernungsringe um den ersten Punkt
    p0 = px(*xy(pts[0]["lat_osm"], pts[0]["lon_osm"]))
    max_r = max(math.hypot(x - xy(pts[0]["lat_osm"], pts[0]["lon_osm"])[0], y - xy(pts[0]["lat_osm"], pts[0]["lon_osm"])[1])
                for x, y in alle)
    ringe = [r for r in (250, 500, 1000, 2000, 3000, 5000, 8000) if r <= max_r * 1.05][-3:]
    for r in ringe:
        teile.append(f'<circle cx="{p0[0]:.1f}" cy="{p0[1]:.1f}" r="{r * s:.1f}" fill="none" stroke="#4F7F99" stroke-opacity=".75" stroke-width="1.5" stroke-dasharray="5 4"/>')
        teile.append(f'<text x="{p0[0] + r * s * 0.707 + 4:.1f}" y="{p0[1] - r * s * 0.707 - 4:.1f}" font-size="11" font-weight="600" fill="#33505F" font-family="system-ui, sans-serif" paint-order="stroke" stroke="#fff" stroke-width="3" stroke-linejoin="round">{km(r)}</text>')
    for i, h in enumerate(hotels, 1):
        x, y = px(*xy(h["lat"], h["lon"]))
        teile.append(f'<g><circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{farbe}" stroke="#fff" stroke-width="1.5"/>'
                     f'<text x="{x:.1f}" y="{y + 3.5:.1f}" font-size="10" text-anchor="middle" fill="#fff" font-family="system-ui, sans-serif" font-weight="700">{i}</text>'
                     f'<title>{i}. {E(h["name"])}</title></g>')
    for p in pts:
        x, y = px(*xy(p["lat_osm"], p["lon_osm"]))
        teile.append(f'<rect x="{x - 7:.1f}" y="{y - 7:.1f}" width="14" height="14" fill="#0F2D3F" transform="rotate(45 {x:.1f} {y:.1f})"/>'
                     f'<text x="{x + 12:.1f}" y="{y + 4:.1f}" font-size="12" font-weight="700" fill="#0F2D3F" font-family="system-ui, sans-serif" paint-order="stroke" stroke="#F3F6F7" stroke-width="3">{E(p["name"])}</text>')
    svg = (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{"Karte" if grund else "Lageskizze"}: {E(o["a"]["name"])} und die {len(hotels)} nächsten Unterkünfte">'
           + "".join(teile) + "</svg>")
    unter = ("Ringe: Luftlinie. Kartendaten © OpenStreetMap-Mitwirkende (ODbL)." if grund else
             "Lageskizze, nicht maßstabsgetreu im Detail. Ringe: Luftlinie. Kartendaten © OpenStreetMap-Mitwirkende.")
    return f'<figure class="karte">{svg}<figcaption>{unter}</figcaption></figure>'


# ---------------------------------------------------------------- Kartengrund (aus pipeline/kartengrund.py)
KARTEN = os.path.join(OUT, "_daten", "karten")
GRUND_STIL = {   # Zeichenreihenfolge = Reihenfolge hier
    "gruen": ("flaeche", "#DCE8D3", None),
    "strand": ("flaeche", "#F2E4BC", None),
    "vorfeld": ("flaeche", "#E2E4E7", None),
    "wasser": ("flaeche", "#C6DDEA", None),
    "fluss": ("linie", "#C6DDEA", 2.4),
    "rollweg": ("linie", "#D2D6DA", ("m", 23, 1.2)),
    "rollbahn": ("linie", "#BDC4CA", ("m", 45, 3)),
    "bahn": ("linie", "#AEB6BC", 1.1),
    "nebenstrasse": ("strasse", "#FFFFFF", (1.3, "#DDE1E4", 2.1)),
    "strasse": ("strasse", "#FFFFFF", (2.0, "#D2D7DB", 3.0)),
    "hauptstrasse": ("strasse", "#FFFFFF", (2.8, "#C9CFD4", 4.0)),
    "autobahn": ("strasse", "#F6DCAA", (3.4, "#DDB878", 4.8)),
}
LAND, MEER = "#F1EFE9", "#C6DDEA"


def lade_grund(o):
    p = os.path.join(KARTEN, f"{o['a']['nische']}-{o['a']['id']}.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def pfad(punkte, zu):
    """SVG-Pfad mit relativen Schritten, eine Nachkommastelle."""
    out, lx, ly = [], None, None
    for i, (la, lo) in enumerate(punkte):
        x, y = zu(la, lo)
        x, y = round(x, 1), round(y, 1)
        if i == 0:
            out.append(f"M{x:g} {y:g}")
        else:
            dx, dy = round(x - lx, 1), round(y - ly, 1)
            if dx == 0 and dy == 0:
                continue
            out.append(f"l{dx:g} {dy:g}")
        lx, ly = x, y
    return "".join(out)


def linie_im_rechteck(pts, x0, y0, x1, y1):
    """Polylinie (Meter, y nach Norden) auf das Rechteck kürzen; Schnittpunkte liegen genau auf dem Rand."""
    teile, akt = [], []
    for p, q in zip(pts, pts[1:]):
        t0, t1 = 0.0, 1.0
        dx, dy = q[0] - p[0], q[1] - p[1]
        ok = True
        for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
            if pp == 0:
                if qq < 0:
                    ok = False
                    break
            else:
                t = qq / pp
                if pp < 0:
                    t0 = max(t0, t)
                else:
                    t1 = min(t1, t)
        if not ok or t0 > t1:
            if akt:
                teile.append(akt)
                akt = []
            continue
        a = (p[0] + t0 * dx, p[1] + t0 * dy)
        b = (p[0] + t1 * dx, p[1] + t1 * dy)
        if not akt:
            akt = [a]
        akt.append(b)
        if t1 < 1.0:
            teile.append(akt)
            akt = []
    if akt:
        teile.append(akt)
    return [t for t in teile if len(t) >= 2]


def bis_zum_rand(k, x0, y0, x1, y1):
    """Küstenlinien enden manchmal knapp vor dem Bildrand (Abruf endet am Datenausschnitt).
    Liegt ein offenes Ende nahe am Rand, die Linie gerade bis über den Rand verlängern."""
    if len(k) < 2 or k[0] == k[-1]:
        return k
    grenze = max(x1 - x0, y1 - y0) * 0.06

    def raus(p):
        x, y = p
        if not (x0 < x < x1 and y0 < y < y1):
            return None
        abst = [(x - x0, (x0 - 1, y)), (x1 - x, (x1 + 1, y)), (y - y0, (x, y0 - 1)), (y1 - y, (x, y1 + 1))]
        d, q = min(abst)
        return q if d <= grenze else None
    a, b = raus(k[0]), raus(k[-1])
    return ([a] if a else []) + list(k) + ([b] if b else [])


def meer_flaechen(kueste, x0, y0, x1, y1):
    """Meer aus Küstenlinien (Land links, Meer rechts). Gibt (Meer-Polygone, Inseln, Hintergrund ist Meer) zurück
    oder None, wenn die Linien nicht sauber am Rand enden (dann nur Linie zeichnen)."""
    w, h = x1 - x0, y1 - y0
    eps = max(w, h) * 1e-6

    def t_von(p):   # Umfang im Uhrzeigersinn ab links oben (y nach Norden)
        x, y = p
        if abs(y - y1) <= eps:
            return x - x0
        if abs(x - x1) <= eps:
            return w + (y1 - y)
        if abs(y - y0) <= eps:
            return w + h + (x1 - x)
        if abs(x - x0) <= eps:
            return 2 * w + h + (y - y0)
        return None
    ecken = [(0.0, (x0, y1)), (w, (x1, y1)), (w + h, (x1, y0)), (2 * w + h, (x0, y0))]
    U = 2 * (w + h)
    offen, inseln = [], []
    for k in kueste:
        if len(k) < 4 and math.hypot(k[0][0] - k[-1][0], k[0][1] - k[-1][1]) <= eps * 10:
            continue   # winzige geschlossene Ringe (Felsen aus 2 Punkten) ohne Fläche
        if len(k) >= 4 and math.hypot(k[0][0] - k[-1][0], k[0][1] - k[-1][1]) <= eps * 10:
            if all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in k):
                inseln.append(k)
                continue
        k = bis_zum_rand(k, x0, y0, x1, y1)
        for teil in linie_im_rechteck(k, x0, y0, x1, y1):
            te, tx = t_von(teil[0]), t_von(teil[-1])
            if te is None or tx is None:
                return None
            offen.append({"pts": teil, "te": te, "tx": tx})
    # geschlossene Ringe: Insel (Land innen, gegen den Uhrzeigersinn) oder Meer innen (im Uhrzeigersinn)
    land = [r for r in inseln if flaeche_m(r) > 0]
    see = [r for r in inseln if flaeche_m(r) <= 0]
    if not offen:
        return see, land, bool(land)
    polys, frei = [], list(range(len(offen)))
    while frei:
        start = frei.pop(0)
        poly, akt = list(offen[start]["pts"]), start
        for _ in range(len(offen) + 1):
            t = offen[akt]["tx"]
            # nächster Eintritt im Uhrzeigersinn
            kand = sorted(((offen[j]["te"] - t) % U, j) for j in frei + [start])
            d, nxt = kand[0]
            for et, ep in sorted(ecken, key=lambda e: (e[0] - t) % U):
                if 0 < (et - t) % U < d:
                    poly.append(ep)
            if nxt == start:
                break
            frei.remove(nxt)
            poly += offen[nxt]["pts"]
            akt = nxt
        polys.append(poly)
    return polys + see, land, False


def kuesten_verbinden(linien):
    """Küstenstücke, deren Ende genau auf den Anfang eines anderen trifft, zu einer Linie verbinden."""
    linien = [[tuple(p) for p in l] for l in linien if len(l) >= 2]
    while True:
        anfang = {l[0]: i for i, l in enumerate(linien)}
        for i, l in enumerate(linien):
            j = anfang.get(l[-1])
            if j is not None and j != i:
                l.extend(linien[j][1:])
                del linien[j]
                break
        else:
            return linien


def flaeche_m(pts):
    return sum(pts[i - 1][0] * p[1] - p[0] * pts[i - 1][1] for i, p in enumerate(pts)) / 2


def grund_svg(r, grund):
    """Kartengrund als eigenes SVG im Format der Karte (gleiche Projektion wie die Punkte darauf)."""
    W, H, s, xy, px = r["W"], r["H"], r["s"], r["xy"], r["px"]

    def zu(la, lo):
        return px(*xy(la, lo))
    e = grund["ebenen"]
    teile = [f'<rect width="{W}" height="{H}" fill="{LAND}"/>']
    # Meer: Rechteck etwas größer als das Bild, damit am Rand nichts blitzt
    rx, ry = W / 2 / s * 1.02, H / 2 / s * 1.02
    cx, cy = r["mitte"]
    x0, x1, y0, y1 = cx - rx, cx + rx, cy - ry, cy + ry
    kueste_m = [[xy(la, lo) for la, lo in k] for k in kuesten_verbinden(e.get("kueste", []))]

    def zu_m(p):
        return px(*p)

    def pfad_m(pts, zu_):
        return "M" + "L".join(f"{round(zu_(p)[0], 1):g} {round(zu_(p)[1], 1):g}" for p in pts) + "Z"
    meer = meer_flaechen(kueste_m, x0, y0, x1, y1) if kueste_m else ([], [], False)
    if meer is not None:
        polys, inseln, alles_meer = meer
        if alles_meer:
            teile.append(f'<rect width="{W}" height="{H}" fill="{MEER}"/>')
        if polys:
            teile.append(f'<path fill="{MEER}" d="{"".join(pfad_m(p, zu_m) for p in polys)}"/>')
        if inseln:
            teile.append(f'<path fill="{LAND}" d="{"".join(pfad_m(p, zu_m) for p in inseln)}"/>')
    # Meer noch einmal über die Grünflächen legen (Schutzgebiete reichen oft ins Meer), Inseln als Löcher
    meer_teile = []
    if meer is not None and (meer[0] or meer[2]):
        polys, inseln, alles_meer = meer
        d = (f"M0 0H{W}V{H}H0Z" if alles_meer else "") + "".join(pfad_m(p, zu_m) for p in polys + inseln)
        meer_teile = [f'<path fill="{MEER}" fill-rule="evenodd" d="{d}"/>']
    for name, (art, farbe, breite) in GRUND_STIL.items():
        feat = e.get(name) or []
        if not feat:
            continue
        if art == "flaeche":
            d = "".join(pfad(ring, zu) + "Z" for feld in feat for ring in feld)
            teile.append(f'<path fill="{farbe}" fill-rule="evenodd" d="{d}"/>')
            if name == "gruen" and meer_teile:
                teile += meer_teile   # Schutzgebiete reichen oft ins Meer: Meer über Grün legen
            continue
        d = "".join(pfad(l, zu) for l in feat)
        if art == "strasse":
            b, rand, b_rand = breite
            teile.append(f'<path fill="none" stroke="{rand}" stroke-width="{b_rand}" stroke-linecap="round" stroke-linejoin="round" d="{d}"/>')
            teile.append(f'<path fill="none" stroke="{farbe}" stroke-width="{b}" stroke-linecap="round" stroke-linejoin="round" d="{d}"/>')
        else:
            b = max(breite[2], breite[1] * s) if isinstance(breite, tuple) else breite
            teile.append(f'<path fill="none" stroke="{farbe}" stroke-width="{b:.1f}" stroke-linecap="round" stroke-linejoin="round" d="{d}"/>')
    if meer is None and e.get("kueste"):
        d = "".join(pfad(l, zu) for l in e["kueste"])
        teile.append(f'<path fill="none" stroke="#9DC3D8" stroke-width="1.5" d="{d}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            + "".join(teile) + "</svg>")


# ---------------------------------------------------------------- Finder-Seite
def tipps(o, hotels, verkehr):
    out, gesehen = [], set()
    pts = o["punkte"]
    gefunden = [i for i, p in enumerate(pts) if p.get("gefunden")]
    if len(gefunden) > 1:
        for i in gefunden:
            h = min(hotels, key=lambda h: weg_laenge(h["wege"][i], verkehr))
            out.append((f"Am nächsten zu {pts[i]['name']}", h, weg_kurz(h["wege"][i], verkehr)))
            gesehen.add(h["id"])
    else:
        out.append(("Kürzester Weg", hotels[0], weg_kurz(bester_weg(hotels[0], verkehr), verkehr)))
        gesehen.add(hotels[0]["id"])
    vier = next((h for h in hotels if (h.get("sterne") or 0) >= 4 and h["id"] not in gesehen), None)
    if vier:
        out.append(("Nächstes Hotel mit 4+ Sternen", vier, weg_kurz(bester_weg(vier, verkehr), verkehr)))
        gesehen.add(vier["id"])
    kette = next((h for h in hotels if h.get("marke") and h["id"] not in gesehen), None)
    if kette:
        out.append(("Nächstes Markenhotel", kette, f"{weg_kurz(bester_weg(kette, verkehr), verkehr)}, {kette['marke']}"))
    return "".join(f'<div><dt>{E(l)}</dt><dd>{E(h["name"])}<span>{E(t)}</span></dd></div>' for l, h, t in out)


def faq(o, hotels, verkehr, reich_min, n_reich):
    a, nische = o["a"], o["a"]["nische"]
    pts = o["punkte"]
    gef = [i for i, p in enumerate(pts) if p.get("gefunden")]
    qa = []
    if len(gef) > 1:
        teile = []
        for i in gef:
            h = min(hotels, key=lambda h: weg_laenge(h["wege"][i], verkehr))
            teile.append(f"{pts[i]['name']}: {h['name']} ({weg_kurz(h['wege'][i], verkehr)})")
        qa.append((f"Welche Hotels liegen am nächsten an den Kreuzfahrtterminals in {a['ort']}?", "; ".join(teile) + "."))
    else:
        h = hotels[0]
        ziel = {"flughafen": f"am {a['name']}", "event": f"an {a['name']}",
                "strand": f"am Strand in {a['name']}"}.get(nische, f"an {a['name']}")
        qa.append((f"Welches Hotel liegt am nächsten {ziel}?",
                   f"{h['name']}, {weg_kurz(bester_weg(h, verkehr), verkehr)} entfernt (berechnet)."))
    qa.append(("Wie viele Hotels gibt es in der Nähe?",
               f"Im Umkreis von {km(o['d']['radius_m'])} liegen {len(hotels)} Unterkünfte mit Namen in den Kartendaten, "
               f"davon {n_reich} in höchstens {reich_min} Minuten {erreichbar(verkehr)}."))
    if nische == "flughafen":
        nah = [h for h in hotels if bester_weg(h)["luftlinie_m"] <= 1000]
        qa.append(("Gibt es Hotels direkt am Terminal?",
                   (f"Ja, {len(nah)} Unterkünfte liegen weniger als 1 km Luftlinie von den Terminals entfernt, "
                    f"zum Beispiel {nah[0]['name']}.") if nah else
                   f"Nein, die nächste Unterkunft ({hotels[0]['name']}) liegt mehr als 1 km Luftlinie entfernt."))
        qa.append(("Kann das Auto während des Urlaubs am Hotel parken?",
                   "Viele Flughafenhotels bieten Pakete aus Übernachtung, Parken für die Reisedauer und Shuttle an "
                   "(„Park, Sleep & Fly“). Ob und zu welchen Bedingungen, ist je Hotel verschieden und steht beim jeweiligen Angebot."))
    elif nische == "kreuzfahrt":
        qa.append(("Von welchem Terminal legt das Schiff ab?",
                   "Das Terminal steht in den Reiseunterlagen der Reederei. Die Tabelle zeigt die Gehzeit zu jedem Terminal, "
                   "das in den Kartendaten eingetragen ist."))
    elif nische == "strand":
        direkt = [h for h in hotels if (minuten(h, verkehr) or 99) <= 2]
        qa.append(("Welche Hotels liegen direkt am Strand?",
                   (f"{len(direkt)} Unterkünfte sind höchstens 2 Minuten zu Fuß vom Strand entfernt, zum Beispiel "
                    + ", ".join(h["name"] for h in direkt[:3]) + ".") if direkt else
                   f"Keine Unterkunft liegt höchstens 2 Minuten zu Fuß vom Strand entfernt. Am nächsten: {hotels[0]['name']}."))
        qa.append(("Gibt es einen hoteleigenen Strand?",
                   "Das steht nicht in den Kartendaten. Ob ein Hotel einen eigenen Strandabschnitt mit Liegen hat, "
                   "steht beim jeweiligen Angebot."))
    elif nische == "event":
        drei = ", ".join(f"{h['name']} ({weg_kurz(bester_weg(h, verkehr), verkehr)})" for h in hotels[:3])
        qa.append(("Geht es nach der Veranstaltung zu Fuß zurück ins Hotel?",
                   f"Bei {n_reich} Unterkünften dauert der Fußweg höchstens {reich_min} Minuten. Am kürzesten: {drei}."))
    qa.append(("Wie aktuell sind die Angaben?",
               f"Die Kartendaten stammen vom {datum(o['d']['abruf'])}. Preise und freie Zimmer siehst du beim Buchungsportal."))
    return qa


def baue_finder(o, alle):
    a, n, d = o["a"], o["n"], o["d"]
    verkehr = d["verkehr"]
    hotels = o["hotels"][:SCHWELLEN["max_tabelle"]]
    pts = o["punkte"]
    gef = [i for i, p in enumerate(pts) if p.get("gefunden")]
    reich_min = texte.REICHWEITE_MIN[a["nische"]]
    n_reich = sum(1 for h in o["hotels"] if (minuten(h, verkehr) or 999) <= reich_min)
    h0 = o["hotels"][0]
    werte = {"name": a["name"], "ort": a["ort"], "anzahl": len(o["hotels"]), "radius_km": km(d["radius_m"]).replace(" km", ""),
             "naechstes": h0["name"], "naechstes_weg": weg_kurz(bester_weg(h0, verkehr), verkehr),
             "in_reichweite": n_reich, "reichweite_min": reich_min,
             "terminals": " und ".join(", ".join(pts[i]["name"] for i in gef).rsplit(", ", 1))}
    def zahl_satz(t):
        # „0 Unterkünfte liegen“ und „1 Unterkünfte liegen“ grammatisch glätten
        if n_reich == 0:
            t = t.replace("0 Unterkünfte liegen", "Keine Unterkunft liegt").replace("0 Unterkünfte sind", "Keine Unterkunft ist")
            t = t.replace("0 davon sind", "Keine davon ist")
        elif n_reich == 1:
            t = t.replace("1 Unterkünfte liegen", "Eine Unterkunft liegt").replace("1 Unterkünfte sind", "Eine Unterkunft ist")
            t = t.replace("1 davon sind", "Eine davon ist")
        return t
    intro = "".join(f"<p>{E(zahl_satz(t.format(**werte)))}</p>" for t in texte.INTRO[a["nische"]])

    # Tabelle
    kopf_wege = "".join(f'<th scope="col">{"Weg" if len(gef) == 1 else E(pts[i]["name"])}</th>' for i in gef)
    zeilen = ""
    for nr, h in enumerate(hotels, 1):
        link, label = buchen_link(h, a["ort"])
        links = f'<a class="buchen" href="{E(link)}" {SPONSORED}>{E(label)}</a>'   # keine Hotel-Websites (Direktbuchung)
        info = ", ".join(x for x in (h["typ"], sterne(h), h.get("marke") or "") if x)
        zellen = "".join(f'<td class="weg">{weg_html(h["wege"][i], verkehr)}</td>' for i in gef)
        zeilen += (f'<tr><td class="nr">{nr}</td><td class="hotel"><div class="hotel-zeile">'
                   f'{bildfeld("hotel:" + h["id"], a["nische"], "../../", "hotelbild") if bild("hotel:" + h["id"]) else ""}<div>{E(h["name"])}<small>{E(info)}</small>'
                   f'{"<small>" + E(h["adresse"]) + "</small>" if h.get("adresse") else ""}</div></div></td>{zellen}'
                   f'<td class="links">{links}</td></tr>')

    kriterien = ""
    if n.get("kriterien"):
        kriterien = (f'<div class="box"><h2>Darauf kommt es an: {E(n["titel"])}</h2><ul>'
                     + "".join(f"<li>{E(k)}</li>" for k in n["kriterien"]) + "</ul></div>")
    fakten = ""
    if a.get("fakten"):
        f = a["fakten"]
        fakten = (f'<div class="box"><h2>Gut zu wissen</h2>{f["html"]}'
                  f'<p class="note">Quelle: <a href="{E(f["quelle"])}" rel="noopener">{E(f["quelle_name"])}</a>, Stand {E(f["stand"])}</p></div>')

    qa = faq(o, o["hotels"], verkehr, reich_min, n_reich)
    faq_html = "".join(f"<dt>{E(q)}</dt><dd>{E(r)}</dd>" for q, r in qa)

    verwandt = [x for x in alle if x["ok"] and x is not o and (x["a"]["ort"] == a["ort"] or x["a"]["nische"] == a["nische"])]
    verwandt.sort(key=lambda x: (x["a"]["ort"] != a["ort"], x["a"]["name"]))
    verw_html = "".join(f'<li><a href="../../{x["url"]}">{E(x["a"]["name"])}{"" if x["a"]["nische"] == a["nische"] else " (" + E(NAV_LABEL[x["a"]["nische"]]) + ")"}</a></li>'
                        for x in verwandt[:10])
    if hat_hub(a["ort"]):
        verw_html = f'<li><a href="../../reiseziele/{ziel_slug(a["ort"])}/">Alle Seiten zu {E(a["ort"])}</a></li>' + verw_html
    if klima_von(a["ort"]):
        verw_html = f'<li><a href="../../reisezeit/{ziel_slug(a["ort"])}/">Reisezeit und Klima: {E(a["ort"])}</a></li>' + verw_html
    verw_html += "".join(f'<li><a href="../../ratgeber/{g["slug"]}/">{E(g["titel"])}</a></li>'
                         for g in RATGEBER if g["nische"] in (a["nische"], None))

    methode = texte.METHODE_KURZ.format(verkehr="Fußweg und Autofahrt")
    titel_h1 = n["h1"].format(name=a["name"], ort=a["ort"])
    titel_seo = n["seitentitel"].format(name=a["name"], ort=a["ort"])
    body = f"""
{kopf_band("kopf", f"""
  <p class="crumbs"><a href="../../">Start</a> / <a href="../">{E(n['titel'])}</a></p>
  <div class="titel">{symbol(a["nische"])}<h1>{E(titel_h1)}</h1></div>
  <p class="stand">{len(o['hotels'])} Unterkünfte im Umkreis von {km(d['radius_m'])}, Datenstand {datum(d['abruf'])}</p>
""", bild(f"{a['nische']}-{a['id']}", f"ort:{a['ort']}"), "../../")}
<section class="finder-kopf">
  <div class="prose">{intro}</div>
  <div class="finder-grid">
    {karte(o, hotels, karten_grund(o, hotels))}
    <div><h2 class="sr">Auf einen Blick</h2><dl class="kurz">{tipps(o, o['hotels'], verkehr)}</dl>{kriterien}{fakten}</div>
  </div>
</section>

<section aria-labelledby="h-vergleich">
  <div class="section-head"><h2 id="h-vergleich">Alle Unterkünfte im Vergleich</h2>
  <p class="note">Sortiert nach Weglänge{", Fußweg zuerst, wenn er kürzer ist als die Autofahrt" if verkehr == "auto" else ""}{"" if len(o["hotels"]) <= len(hotels) else f", die {len(hotels)} nächsten von {len(o['hotels'])}"}. Nummern wie auf der Karte.</p></div>
  <div class="table-wrap"><table class="vergleich">
    <thead><tr><th scope="col">Nr.</th><th scope="col">Unterkunft</th>{kopf_wege}<th scope="col">Ansehen</th></tr></thead>
    <tbody>{zeilen}</tbody>
  </table></div>
  <p class="note">{E(methode)}</p>
</section>

<section class="prose" aria-labelledby="h-faq">
  <h2 id="h-faq">Häufige Fragen</h2>
  <dl class="faq">{faq_html}</dl>
</section>
{f'<section aria-labelledby="h-verw"><h2 id="h-verw">Passende Seiten</h2><ul class="verwandt">{verw_html}</ul></section>' if verw_html else ""}
"""
    url_abs = f"{SITE['url']}/{o['url']}"
    jsonld = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Start", "item": SITE["url"] + "/"},
            {"@type": "ListItem", "position": 2, "name": n["titel"], "item": f"{SITE['url']}/{n['slug']}/"},
            {"@type": "ListItem", "position": 3, "name": a["name"], "item": url_abs}]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in qa]},
        {"@context": "https://schema.org", "@type": "ItemList", "name": titel_h1, "numberOfItems": len(hotels),
         "itemListElement": [{"@type": "ListItem", "position": i, "item": {
             "@type": "Hotel" if h["typ"] == "Hotel" else "LodgingBusiness", "name": h["name"],
             **({"address": h["adresse"]} if h.get("adresse") else {}),
             "geo": {"@type": "GeoCoordinates", "latitude": h["lat"], "longitude": h["lon"]}}}
             for i, h in enumerate(hotels, 1)]},
    ]
    desc = (f"{len(o['hotels'])} Unterkünfte nahe {a['name']} im Vergleich: berechnete "
            f"{'Gehzeit' if verkehr == 'fuss' else 'Geh- und Fahrzeit'}, Lage auf der Karte, nächstes Hotel: {h0['name']}.")
    write(o["url"] + "index.html", page(o["url"] + "index.html", f"{titel_seo} | {SITE['name']}", desc, body,
                                         a["nische"], jsonld=jsonld))


def baue_nische(key, n, orte):
    eigene = sorted([o for o in orte if o["ok"] and o["a"]["nische"] == key], key=lambda o: o["a"]["name"])
    if not eigene:
        return False
    liste = "".join(
        orts_zeile(o, "") for o in eigene)
    body = f"""
{kopf_band("kopf", f"""
  <p class="crumbs"><a href="../">Start</a></p>
  <div class="titel">{symbol(key)}<h1>{E(n['titel'])}</h1></div>
  <p class="lead">{E(n['kurz'])}</p>
""", bild(f"nische:{key}"), "../")}
<section class="plain">
  <ul class="orte">{liste}</ul>
</section>"""
    write(f"{n['slug']}/index.html", page(f"{n['slug']}/index.html", f"{n['titel']}: alle Orte im Vergleich | {SITE['name']}",
                                          f"{n['titel']}: {n['kurz']} {len(eigene)} Orte mit berechneten Wegen.", body, key))
    return True


# ---------------------------------------------------------------- Startseite und Textseiten
def orts_zeile(o, pfad):
    v = o["d"]["verkehr"]
    return (f'<li><div><a href="{pfad}{o["a"]["id"]}/">{E(o["a"]["name"])}</a>'
            f'<small>{len(o["hotels"])} Unterkünfte, am nächsten: {E(o["hotels"][0]["name"])}</small></div>'
            f'<span class="mono">{E(weg_kurz(bester_weg(o["hotels"][0], v), v))}</span></li>')


def anlass_boxen(orte, aktive, root="", max_orte=5):
    teile, anzahl = "", 0
    for k, n in NISCHEN.items():
        eigene = sorted([o for o in orte if o["ok"] and o["a"]["nische"] == k], key=lambda o: o["a"]["name"])
        if k in aktive and eigene:
            anzahl += 1
            if max_orte < len(eigene):   # kurze Kacheln: die Orte mit den meisten Hotels
                eigene = sorted(sorted(eigene, key=lambda o: -len(o["hotels"]))[:max_orte], key=lambda o: o["a"]["name"])
            pf = f'{root}{n["slug"]}/'
            teile += (f'<li class="anlass n-{k}">{bildfeld("anlass:" + k, k, root, ersatz=("nische:" + k,))}<div class="anlass-kopf">{symbol(k)}<h2><a href="{pf}">{E(n["titel"])}</a></h2></div>'
                      f'<p>{E(n["kurz"])}</p><ul class="orte">{"".join(orts_zeile(o, pf) for o in eigene[:max_orte])}</ul>'
                      f'<a class="alle" href="{pf}">Alle Orte ansehen</a></li>')
        # Anlässe ohne veröffentlichte Seiten erscheinen nicht (kein „Seiten in Arbeit“ auf der Live-Seite)
    zwei = " zwei" if anzahl % 2 == 0 else ""   # gerade Anzahl: 2 Kacheln je Zeile, keine halbe letzte Zeile
    return f'<ul class="anlaesse{zwei}">{teile}</ul>'


def ratgeber_liste(root, nur=None, ohne=None):
    return "".join(f'<li><div><a href="{root}ratgeber/{g["slug"]}/">{E(g["titel"])}</a><small>{E(g["kurz"])}</small></div></li>'
                   for g in RATGEBER if (nur is None or g["nische"] in nur) and g["slug"] != ohne)


def baue_start(orte, aktive):
    st = texte.STARTSEITE
    teile = anlass_boxen(orte, aktive, max_orte=2)
    # Startseite: die Ziele mit den meisten Hotels, kompakt als Kacheln; alle unter /reiseziele/
    gewicht = {ort: sum(len(o["hotels"]) for o in REISEZIELE[ort]) for ort in REISEZIELE}
    top = sorted(REISEZIELE, key=lambda o: (o not in ZIEL_NACH_NAME, -gewicht[o]))[:8]
    ziele = "".join(ziel_kachel(ort, "") for ort in top)
    body = f"""
{kopf_band("hero", f"""
  <h1>{E(st['titel'])}</h1>
  <p class="lead">{E(st['lead'])}</p>
""", bild("start"), "")}
<section class="start">
  {teile}
  <p class="note">{E(st['methode'])} <a href="ueber-mich/">Mehr zur Methode</a></p>
</section>
<section class="start-ziele">
  <div class="region-kopf"><h2>Reiseziele</h2><a href="reiseziele/">Alle {len(REISEZIELE)} Reiseziele</a></div>
  <ul class="ziele kompakt">{ziele}</ul>
</section>
<section class="start-ratgeber">
  <h2>Ratgeber</h2><ul class="orte">{ratgeber_liste("")}</ul>
</section>"""
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"], "url": SITE["url"] + "/",
           "inLanguage": "de-DE", "description": st["seo_beschreibung"]},
          {"@context": "https://schema.org", "@type": "Organization", "name": SITE["name"], "url": SITE["url"] + "/",
           "logo": SITE["url"] + "/logo/zeichen-512.png",
           "sameAs": [x for x in (SITE.get("pinterest"),) if x]}]
    write("index.html", page("index.html", st["seo_titel"], st["seo_beschreibung"], body, "home",
                             jsonld=ld, teilen=bild("start")))


def baue_textseiten():
    about = f'<section class="plain prose"><h1>Über mich</h1>{texte.UEBER_MICH}<h2>Kontakt</h2><p><a href="mailto:{SITE["email"]}">{SITE["email"]}</a></p></section>'
    write("ueber-mich/index.html", page("ueber-mich/index.html", f"Über mich | {SITE['name']}",
          "Wer hinter Urlaubsweiser steckt, welche Datenquellen genutzt werden und wie verglichen wird.", about, "about"))
    weiterleitung("ueber-uns/index.html", f"{SITE['url']}/ueber-mich/", "Diese Seite heißt jetzt „Über mich“.")

    imp = f"""
<section class="plain prose legal">
  <h1>Impressum</h1>
  <h2>Angaben gemäß § 5 DDG</h2>
  <p>Steffen Witte<br>Wilhelmstraße 25b<br>25336 Elmshorn<br>Deutschland</p>
  <h2>Kontakt</h2>
  <p>E-Mail: <a href="mailto:{SITE['email']}">{SITE['email']}</a></p>
  <h2>Umsatzsteuer</h2>
  <p>Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.</p>
  <h2>Verantwortlich für den Inhalt</h2>
  <p>Steffen Witte, Anschrift wie oben</p>
  <h2>Kartendaten</h2>
  <p>Hotel- und Kartendaten © <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap-Mitwirkende</a>, verfügbar unter der Open Database License (ODbL).</p>
{bildnachweise()}
  <h2>Haftung für Links</h2>
  <p>Diese Website enthält Links zu externen Websites Dritter, auf deren Inhalte kein Einfluss besteht. Für die Inhalte der verlinkten Seiten ist stets der jeweilige Anbieter verantwortlich.</p>
</section>"""
    write("impressum/index.html", page("impressum/index.html", f"Impressum | {SITE['name']}", "Impressum", imp))

    gtag = SITE.get("google_tag")
    google = f"""
  <h2>Google Tag Manager und Google Analytics (nur mit Einwilligung)</h2>
  <p>Wenn du im Banner auf „Akzeptieren“ klickst, lädt diese Website den Google Tag Manager der Google Ireland Limited,
  Gordon House, Barrow Street, Dublin 4, Irland. Darüber kann Google Analytics eingebunden werden, um die Nutzung der
  Website statistisch auszuwerten (z. B. aufgerufene Seiten, ungefähre Herkunft, Gerät). Dabei werden Cookies bzw.
  ähnliche Technologien auf deinem Gerät gespeichert und ausgelesen sowie deine gekürzte IP-Adresse und Nutzungsdaten
  an Google übermittelt; eine Übermittlung in die USA ist möglich. Google ist unter dem EU-US Data Privacy Framework
  zertifiziert (Angemessenheitsbeschluss, Art. 45 DSGVO).</p>
  <p>Rechtsgrundlage ist deine Einwilligung (Art. 6 Abs. 1 lit. a DSGVO, § 25 Abs. 1 TDDDG). Ohne Einwilligung wird
  nichts von Google geladen. Deine Entscheidung speichert die Website lokal in deinem Browser (localStorage), damit das
  Banner nicht bei jedem Aufruf erscheint. Du kannst die Einwilligung jederzeit über
  <button type="button" class="linkbtn" data-einwilligung>Cookie-Einstellungen</button> (auch im Seitenfuß) widerrufen;
  dabei werden die Google-Cookies dieser Website gelöscht.</p>
  <p>Weitere Informationen: <a href="https://policies.google.com/privacy" rel="noopener">Datenschutzerklärung von Google</a>.</p>""" if gtag else ""
    ds = f"""
<section class="plain prose legal">
  <h1>Datenschutzerklärung</h1>
  <h2>Verantwortlicher</h2>
  <p>Verantwortlich ist der Betreiber dieser Website. Name und Anschrift findest du im <a href="../impressum/">Impressum</a>. E-Mail: <a href="mailto:{SITE['email']}">{SITE['email']}</a></p>
  <h2>Hosting</h2>
  <p>Diese Website wird bei GitHub Pages gehostet, einem Dienst der GitHub, Inc., USA. Beim Aufruf der Seiten verarbeitet GitHub technisch notwendige Daten, insbesondere die IP-Adresse, Datum und Uhrzeit des Zugriffs sowie Browserinformationen, um die Website auszuliefern und ihre Sicherheit zu gewährleisten. Rechtsgrundlage ist Art. 6 Abs. 1 lit. f DSGVO; das berechtigte Interesse liegt in einer sicheren und zuverlässigen Bereitstellung der Website. Dabei kann eine Übermittlung in die USA stattfinden. GitHub ist unter dem EU-US Data Privacy Framework zertifiziert; die Übermittlung stützt sich auf den Angemessenheitsbeschluss der EU-Kommission (Art. 45 DSGVO).</p>
  <h2>Schriften und Karten</h2>
  <p>Die Website nutzt die Schriften deines Geräts und lädt keine Schriften von fremden Servern. Die Lageskizzen werden aus OpenStreetMap-Daten vorab erzeugt; beim Aufruf werden keine Kartendienste Dritter kontaktiert.</p>
  {google}
  <h2>Links zu Buchungsportalen</h2>
  <p>Diese Website enthält Links zu Buchungsportalen, die Affiliate-Links sein können. Erst wenn du einen solchen Link anklickst, wirst du zur Website des Anbieters weitergeleitet. Dort kann der Anbieter beziehungsweise ein Partnernetzwerk Cookies oder ähnliche Technologien einsetzen, um eine Buchung zuzuordnen. Dafür ist der jeweilige Anbieter verantwortlich; es gelten dessen Datenschutzhinweise.</p>
  <h2>Deine Rechte</h2>
  <p>Du hast das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit sowie Widerspruch gegen die Verarbeitung (Art. 15 bis 21 DSGVO) und kannst eine erteilte Einwilligung jederzeit mit Wirkung für die Zukunft widerrufen. Außerdem kannst du dich bei einer Datenschutz-Aufsichtsbehörde beschweren.</p>
  <p>Stand: {SITE['datenschutz_stand']}</p>
</section>"""
    write("datenschutz/index.html", page("datenschutz/index.html", f"Datenschutz | {SITE['name']}", "Datenschutzerklärung", ds))

    notfound = """
<section class="plain">
  <h1>Hier geht's nicht weiter</h1>
  <p class="lead">Diese Seite gibt es nicht (mehr). Auf der Startseite findest du alle Anlässe.</p>
  <p><a class="btn" href="/">Zur Startseite</a></p>
</section>"""
    write("404.html", page("404.html", f"Seite nicht gefunden | {SITE['name']}", "Seite nicht gefunden", notfound))


# ---------------------------------------------------------------- Ratgeber, Reiseziele, Hotels nach Anlass
REISEZIELE = {}   # Ort/Ziel -> veröffentlichte Finder-Seiten (wird in main gesetzt; Ziele mit Klimadaten auch ohne Seiten)
_UML = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "ae", "Ö": "oe", "Ü": "ue"})
ZIEL_NACH_NAME = {z["name"]: z for z in ZIELE}
KLIMA_DIR = os.environ.get("UW_KLIMA") or os.path.join(OUT, "_daten", "klima")   # UW_KLIMA nur zum Testen
KLIMA = {}        # Ziel-Slug -> Klimadaten (nur vollständige Dateien)
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember"]
MONAT_SLUG = [m.lower().translate(_UML) for m in MONATE]
_WMO = ('<a href="https://doi.org/10.25921/800j-vn07" rel="noopener">WMO-Klimanormalwerte 1991 bis 2020</a> '
        '(WMO-Mitgliedsstaaten, NOAA NCEI, CC0)')
_C3S = ('<a href="https://cds.climate.copernicus.eu/" rel="noopener">Copernicus Climate Change Service / ECMWF</a>, '
        'Lizenz <a href="https://creativecommons.org/licenses/by/4.0/deed.de" rel="noopener">CC BY 4.0</a>')
KLIMA_QUELLE = (f"Klimadaten: {_WMO} der nächsten Wetterstation; wo keine Station in der Nähe liegt, ERA5-Land. "
                f"Wassertemperatur: ERA5. ERA5 und ERA5-Land: {_C3S}, verändert: Monatsmittel 1991 bis 2020. "
                "Welche Quelle für ein Ziel gilt, steht auf seiner Klimaseite.")


def station_text(q):
    return f"Wetterstation {E(q['name'])} ({E(q['land'])}, {q['km']} km entfernt)"


def klima_quelle(k):
    """Quellenangabe für die Klimaseite eines Ziels."""
    t = k.get("temperatur_quelle") or {}
    s = k.get("sonne_quelle")
    if t.get("art") == "station":
        if t.get("regentage") == "era5":
            teile = [f"Temperatur und Niederschlag: {_WMO}, {station_text(t)}. Regentage: ERA5, weil die Station auch "
                     "Tage mit weniger als 1 mm mitzählt."]
        else:
            teile = [f"Temperatur, Niederschlag und Regentage: {_WMO}, {station_text(t)}."]
    else:
        teile = ["Temperatur, Niederschlag und Regentage: ERA5-Land, Mittel 1991 bis 2020 für den nächsten Landpunkt "
                 "im Raster von etwa 10 km. Für dieses Ziel gibt es keine passende Wetterstation in den WMO-Normalwerten."]
    if s and s.get("wmo_id") != t.get("wmo_id"):
        teile.append(f"Sonnenstunden: {_WMO}, {station_text(s)}.")
    elif not s:
        teile.append("Sonnenstunden: keine Messwerte einer Wetterstation in der Nähe, deshalb keine Angabe.")
    teile.append(f"Wassertemperatur: ERA5, Mittel 1991 bis 2020 der nächsten Meeres-Gitterzelle. ERA5 und ERA5-Land: {_C3S}, verändert.")
    return " ".join(teile)


BADEN_AB = 22     # Wassertemperatur in °C, ab der ein Monat als Badesaison gilt


def lade_klima():
    for z in ZIELE:
        p = os.path.join(KLIMA_DIR, f"{z['slug']}.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                k = json.load(f)
            if len(k.get("monate", [])) == 12:
                KLIMA[z["slug"]] = k


def ort_slug(ort):
    return "".join(c if c.isalnum() else "-" for c in ort.translate(_UML).lower()).strip("-").replace("--", "-")


def ziel_slug(ort):
    return ZIEL_NACH_NAME[ort]["slug"] if ort in ZIEL_NACH_NAME else ort_slug(ort)


def klima_von(ort):
    z = ZIEL_NACH_NAME.get(ort)
    return KLIMA.get(z["slug"]) if z else None


def hat_hub(ort):
    return len(REISEZIELE.get(ort, [])) + (1 if klima_von(ort) else 0) >= 2


def reiseziel_link(ort, root):
    """Ab zwei Bausteinen (Finder-Seiten, Klimatabelle) gibt es eine eigene Seite, sonst geht der Link direkt dorthin."""
    if hat_hub(ort):
        return f"{root}reiseziele/{ziel_slug(ort)}/"
    seiten = REISEZIELE.get(ort) or []
    return f"{root}{seiten[0]['url']}" if seiten else f"{root}reisezeit/{ziel_slug(ort)}/"


def anzahl(n, einzahl, mehrzahl):
    return f"einem {einzahl}" if n == 1 else f"{n} {mehrzahl}"


def zahl(x, stellen=0):
    if x is None:
        return "keine Angabe"
    return f"{x:.{stellen}f}".replace(".", ",")


def monatsliste(nummern):
    """[6, 7, 8, 9] -> „Juni bis September“; Lücken werden einzeln genannt."""
    if not nummern:
        return ""
    if len(nummern) == 12:
        return "ganzjährig"
    teile, start = [], nummern[0]
    for a, b in zip(nummern, nummern[1:] + [None]):
        if b != a + 1:
            teile.append(MONATE[start - 1] if start == a else f"{MONATE[start - 1]} bis {MONATE[a - 1]}")
            start = b
    return " und ".join(", ".join(teile).rsplit(", ", 1))


def klima_fakten(k):
    ms = k["monate"]
    warm = max(ms, key=lambda m: m["tag_max"])
    kalt = min(ms, key=lambda m: m["tag_max"])
    out = [f"Am wärmsten ist es im {MONATE[warm['monat'] - 1]} mit tagsüber im Mittel {zahl(warm['tag_max'])} °C, "
           f"am kühlsten im {MONATE[kalt['monat'] - 1]} mit {zahl(kalt['tag_max'])} °C."]
    wasser = [m for m in ms if m.get("wasser") is not None]
    if wasser:
        baden = [m["monat"] for m in wasser if m["wasser"] >= BADEN_AB]
        top = max(wasser, key=lambda m: m["wasser"])
        if baden:
            out.append(f"Das Meer hat von {monatsliste(baden)} im Mittel mindestens {BADEN_AB} °C "
                       f"(am wärmsten im {MONATE[top['monat'] - 1]} mit {zahl(top['wasser'])} °C)."
                       if len(baden) < 12 else f"Das Meer hat das ganze Jahr über im Mittel mindestens {BADEN_AB} °C.")
        else:
            out.append(f"Das Meer erreicht im Mittel höchstens {zahl(top['wasser'])} °C ({MONATE[top['monat'] - 1]}).")
    sonnig = [m for m in ms if m.get("sonne_h") is not None]
    if sonnig:
        s = max(sonnig, key=lambda m: m["sonne_h"])
        out.append(f"Die meiste Sonne gibt es im {MONATE[s['monat'] - 1]} mit {zahl(s['sonne_h'], 1)} Stunden am Tag.")
    return out


def klima_tabelle(k, monat_root=None):
    mit_sonne = any(m.get("sonne_h") is not None for m in k["monate"])
    zeilen = ""
    for m in k["monate"]:
        name = MONATE[m["monat"] - 1]
        if monat_root is not None:
            name = f'<a href="{monat_root}reisezeit/{MONAT_SLUG[m["monat"] - 1]}/">{name}</a>'
        zeilen += (f'<tr><th scope="row">{name}</th><td>{zahl(m["tag_max"])} °C</td><td>{zahl(m["nacht_min"])} °C</td>'
                   f'<td>{zahl(m.get("wasser"))}{" °C" if m.get("wasser") is not None else ""}</td>'
                   + (f'<td>{zahl(m.get("sonne_h"), 1)}{" h" if m.get("sonne_h") is not None else ""}</td>' if mit_sonne else "")
                   + f'<td>{zahl(m["regentage"])}</td></tr>')
    return ('<div class="tabelle"><table class="vergleich klima"><thead><tr><th scope="col">Monat</th>'
            '<th scope="col">Tag</th><th scope="col">Nacht</th><th scope="col">Wasser</th>'
            + ('<th scope="col">Sonne pro Tag</th>' if mit_sonne else "") + '<th scope="col">Regentage</th></tr></thead>'
            f'<tbody>{zeilen}</tbody></table></div>')


def baue_ratgeber(orte):
    urls = ["ratgeber/"]
    for g in RATGEBER:
        nk = g["nische"]
        pfad = f"ratgeber/{g['slug']}/index.html"
        titel = f'<div class="titel">{symbol(nk)}<h1>{E(g["titel"])}</h1></div>' if nk else f'<h1>{E(g["titel"])}</h1>'
        passend = sorted([o for o in orte if o["ok"] and (nk is None or o["a"]["nische"] == nk)], key=lambda o: o["a"]["name"])
        seiten = "".join(orts_zeile(o, f'../../{o["n"]["slug"]}/') for o in passend[:12])
        andere = ratgeber_liste("../../", ohne=g["slug"])
        quellen = ("<h2>Quellen</h2><ul>" + "".join(f'<li><a href="{E(u)}" rel="noopener">{E(q)}</a></li>' for q, u in g["quellen"])
                   + "</ul>") if g["quellen"] else ""
        body = f"""
{kopf_band("kopf", f'''
  <p class="crumbs"><a href="../../">Start</a> / <a href="../">Ratgeber</a></p>
  {titel}
  <p class="stand">Stand: {E(g["stand"])}</p>
''', None, "../../")}
<section class="plain prose">
{g["html"]}
{quellen}
</section>
{f'<section><h2>Passende Seiten</h2><ul class="orte">{seiten}</ul></section>' if seiten else ""}
<section><h2>Weitere Ratgeber</h2><ul class="orte">{andere}</ul></section>"""
        ld = [{"@context": "https://schema.org", "@type": "Article", "headline": g["titel"], "description": g["kurz"],
               "inLanguage": "de", "author": {"@type": "Person", "name": "Steffen", "url": f"{SITE['url']}/ueber-mich/"},
               "publisher": {"@type": "Organization", "name": SITE["name"], "url": SITE["url"]}}]
        write(pfad, page(pfad, f"{g['titel']} | {SITE['name']}", g["kurz"], body, "ratgeber", jsonld=ld, farbe=nk))
        urls.append(f"ratgeber/{g['slug']}/")
    body = f"""
{kopf_band("kopf", '''
  <p class="crumbs"><a href="../">Start</a></p>
  <h1>Ratgeber</h1>
  <p class="lead">Grundlagen rund um Hotels am Flughafen, vor der Kreuzfahrt und bei Konzerten und Messen.</p>
''', None, "../")}
<section class="plain"><ul class="orte">{ratgeber_liste("../")}</ul></section>"""
    write("ratgeber/index.html", page("ratgeber/index.html", f"Ratgeber | {SITE['name']}",
          "Grundlagen zu Park, Sleep & Fly, Hotels vor der Kreuzfahrt und Hotels bei Konzerten und Messen.", body, "ratgeber"))
    return urls


def gruppe_von(ort):
    z = ZIEL_NACH_NAME.get(ort)
    return z["region"] if z else "Städte in Deutschland"


def inhalt_text(ort):
    teile = []
    seiten = REISEZIELE.get(ort, [])
    strand = [o for o in seiten if o["a"]["nische"] == "strand"]
    andere = [o for o in seiten if o["a"]["nische"] != "strand"]
    if strand:
        teile.append(f"Hotels am Strand in {', '.join(o['a']['name'] for o in strand)}")
    teile += [o["a"]["name"] for o in andere]
    if klima_von(ort):
        teile.append("Klima und Reisezeit")
    return ", ".join(teile)


def klima_box(ort, root):
    k = klima_von(ort)
    if not k:
        return ""
    fakten = " ".join(klima_fakten(k))
    return (f'<li class="anlass n-reisezeit"><div class="anlass-kopf">{symbol("reisezeit")}<h2>Reisezeit und Klima</h2></div>'
            f'<p>{E(fakten)}</p><a class="alle" href="{root}reisezeit/{ziel_slug(ort)}/">Klimatabelle für alle Monate</a></li>')


def ziel_kachel(ort, root):
    """Kachel für ein Reiseziel (Übersicht Reiseziele und Startseite)."""
    seiten = sorted(REISEZIELE[ort], key=lambda o: (list(NISCHEN).index(o["a"]["nische"]), o["a"]["name"]))
    z = ZIEL_NACH_NAME.get(ort)
    zeichen = "".join(f'<span class="n-{k}">{symbol(k, "mini")}</span>'
                      for k in dict.fromkeys(o["a"]["nische"] for o in seiten))
    if klima_von(ort):
        zeichen += f'<span class="n-reisezeit">{symbol("reisezeit", "mini")}</span>'
    land = f'<span class="ziel-land">{E(z["land"])}</span>' if z else ""
    return (f'<li><a class="ziel" href="{reiseziel_link(ort, root)}">'
            f'{bildfeld("ziel:" + ort, seiten[0]["a"]["nische"] if seiten else "reisezeit", root, ersatz=("ort:" + ort, *(o["a"]["nische"] + "-" + o["a"]["id"] for o in seiten)))}'
            f'<span class="ziel-kopf"><strong>{E(ort)}</strong>{land}</span>'
            f'<span class="ziel-inhalt">{E(inhalt_text(ort))}</span>'
            f'<span class="ziel-zeichen">{zeichen}</span></a></li>')


def baue_reiseziele():
    urls = ["reiseziele/"]
    gueltig = set()
    gruppen = defaultdict(list)
    for ort in sorted(REISEZIELE):
        seiten = sorted(REISEZIELE[ort], key=lambda o: (list(NISCHEN).index(o["a"]["nische"]), o["a"]["name"]))
        z = ZIEL_NACH_NAME.get(ort)
        gruppen[gruppe_von(ort)].append(ziel_kachel(ort, "../"))
        if not hat_hub(ort):
            continue
        slug = ziel_slug(ort)
        gueltig.add(slug)
        boxen = ""
        for k in dict.fromkeys(o["a"]["nische"] for o in seiten):
            n = NISCHEN[k]
            eigene = [o for o in seiten if o["a"]["nische"] == k]
            boxen += (f'<li class="anlass n-{k}"><div class="anlass-kopf">{symbol(k)}<h2>{E(n["titel"])}</h2></div>'
                      f'<ul class="orte">{"".join(orts_zeile(o, f"../../{n["slug"]}/") for o in eigene)}</ul></li>')
        boxen += klima_box(ort, "../../")
        tipps_rg = ratgeber_liste("../../", nur={o["a"]["nische"] for o in seiten})
        if z:
            h1, lead = ort, "Hotels am Strand mit berechnetem Fußweg zum Meer und das Klima für jeden Monat."
            titel = f"{ort}: Strandhotels und beste Reisezeit | {SITE['name']}"
        else:
            namen = ", ".join(o["a"]["name"] for o in seiten)
            h1, lead = f"Hotels in {ort}", f"Unterkünfte nahe {namen}, mit berechnetem Fußweg und Fahrzeit."
            titel = f"Hotels in {ort}: Flughafen, Hafen, Arena und Messe | {SITE['name']}"
        body = f"""
{kopf_band("kopf", f'''
  <p class="crumbs"><a href="../../">Start</a> / <a href="../">Reiseziele</a></p>
  <h1>{E(h1)}</h1>
  <p class="lead">{E(lead)}</p>
''', bild(f"ort:{ort}"), "../../")}
<section class="start nah"><ul class="anlaesse">{boxen}</ul></section>
{f'<section><h2>Ratgeber</h2><ul class="orte">{tipps_rg}</ul></section>' if tipps_rg else ""}"""
        pfad = f"reiseziele/{slug}/index.html"
        write(pfad, page(pfad, titel, f"{ort}. {lead}", body, "reiseziele"))
        urls.append(f"reiseziele/{slug}/")
    base = os.path.join(OUT, "reiseziele")
    for name in os.listdir(base) if os.path.isdir(base) else []:
        if os.path.isdir(os.path.join(base, name)) and name not in gueltig:
            shutil.rmtree(os.path.join(base, name))
            print(f"Entfernt: reiseziele/{name}/")
    def anzahl_text(g):
        n = len(gruppen[g])
        return f"{n} {'Stadt' if n == 1 else 'Städte'}" if g == "Städte in Deutschland" else f"{n} {'Ziel' if n == 1 else 'Ziele'}"
    teile = "".join(f'<section class="region"><div class="region-kopf"><h2>{E(g)}</h2>'
                    f'<span class="anzahl">{anzahl_text(g)}</span></div>'
                    f'<ul class="ziele">{"".join(gruppen[g])}</ul></section>'
                    for g in REGIONEN + ["Städte in Deutschland"] if gruppen.get(g))
    body = f"""
{kopf_band("kopf", '''
  <p class="crumbs"><a href="../">Start</a></p>
  <h1>Reiseziele</h1>
  <p class="lead">Urlaubsziele mit Strandhotels und Klima, dazu Städte mit Hotels nahe Flughafen, Hafen, Arena und Messe.</p>
''', None, "../")}
<div class="regionen">{teile}</div>"""
    write("reiseziele/index.html", page("reiseziele/index.html", f"Reiseziele | {SITE['name']}",
          "Urlaubsziele in Europa, im Nahen Osten und in Afrika mit Strandhotels und Klima, dazu Städte in Deutschland.",
          body, "reiseziele"))
    return urls


def baue_reisezeit():
    """Klimaseite je Ziel, Monatsseiten („Wo ist es im März warm?“) und Übersicht. Nur Ziele mit Klimadaten."""
    base = os.path.join(OUT, "reisezeit")
    if not KLIMA:
        if os.path.isdir(base):
            shutil.rmtree(base)
            print("Entfernt: reisezeit/ (keine Klimadaten)")
        return []
    urls = ["reisezeit/"]
    ziele = [z for z in ZIELE if z["slug"] in KLIMA]
    for z in ziele:
        k = KLIMA[z["slug"]]
        ort = z["name"]
        strand = [o for o in REISEZIELE.get(ort, []) if o["a"]["nische"] == "strand"]
        links = "".join(orts_zeile(o, f'../../{o["n"]["slug"]}/') for o in strand)
        pfad = f"reisezeit/{z['slug']}/index.html"
        body = f"""
{kopf_band("kopf", f'''
  <p class="crumbs"><a href="../../">Start</a> / <a href="../">Reisezeit</a></p>
  <h1>Beste Reisezeit für {E(ort)}</h1>
  <p class="lead">Temperatur, Wasser{", Sonne" if k.get("sonne_quelle") else ""} und Regentage für jeden Monat, gemittelt über 1991 bis 2020.</p>
''', bild(f"ort:{ort}"), "../../")}
<section class="plain prose">{"".join(f"<p>{E(t)}</p>" for t in klima_fakten(k))}</section>
<section>
  <h2>Klimatabelle {E(ort)}</h2>
  {klima_tabelle(k, "../../")}
  <p class="note">Tag und Nacht: mittlere Höchst- und Tiefsttemperatur. Regentage: Tage mit mindestens 1 mm Niederschlag.
  {klima_quelle(k)}</p>
</section>
{f'<section><h2>Hotels am Strand in {E(ort)}</h2><ul class="orte">{links}</ul></section>' if links else ""}"""
        write(pfad, page(pfad, f"Reisezeit {ort}: Klima, Wassertemperatur und Sonne | {SITE['name']}",
                         f"Beste Reisezeit für {ort}: " + " ".join(klima_fakten(k)[:2]), body, "reisezeit"))
        urls.append(f"reisezeit/{z['slug']}/")

    monate_ok = len(ziele) >= SCHWELLEN.get("min_ziele_monat", 5)
    if monate_ok:
        for i, mname in enumerate(MONATE):
            werte = sorted(((z, KLIMA[z["slug"]]["monate"][i]) for z in ziele), key=lambda x: -x[1]["tag_max"])
            warm = [z["name"] for z, m in werte if m["tag_max"] >= 25]
            baden = [z["name"] for z, m in werte if (m.get("wasser") or 0) >= BADEN_AB]
            text = (f"Im {mname} sind es an {anzahl(len(warm), 'Ziel', 'Zielen')} von {len(werte)} tagsüber im Mittel mindestens 25 °C"
                    + (f", am wärmsten in {werte[0][0]['name']} mit {zahl(werte[0][1]['tag_max'])} °C." if warm else
                       f". Am wärmsten ist es in {werte[0][0]['name']} mit {zahl(werte[0][1]['tag_max'])} °C.")
                    + (f" Badewetter mit mindestens {BADEN_AB} °C Wassertemperatur gibt es in {anzahl(len(baden), 'Ziel', 'Zielen')}."
                       if baden else f" Kein Ziel erreicht im Mittel {BADEN_AB} °C Wassertemperatur."))
            zeilen = "".join(
                f'<tr><th scope="row"><a href="../{z["slug"]}/">{E(z["name"])}</a><small>{E(z["land"])}</small></th>'
                f'<td>{zahl(m["tag_max"])} °C</td><td>{zahl(m.get("wasser"))}{" °C" if m.get("wasser") is not None else ""}</td>'
                f'<td>{zahl(m.get("sonne_h"), 1)}{" h" if m.get("sonne_h") is not None else ""}</td><td>{zahl(m["regentage"])}</td></tr>'
                for z, m in werte)
            nav = " ".join(f'<a href="../{MONAT_SLUG[j]}/"{' aria-current="page"' if j == i else ""}>{MONATE[j][:3]}</a>'
                           for j in range(12))
            pfad = f"reisezeit/{MONAT_SLUG[i]}/index.html"
            body = f"""
{kopf_band("kopf", f'''
  <p class="crumbs"><a href="../../">Start</a> / <a href="../">Reisezeit</a></p>
  <h1>Wo ist es im {mname} warm?</h1>
  <p class="lead">{len(werte)} Urlaubsziele in Europa, im Nahen Osten und in Afrika im Vergleich, sortiert nach der Temperatur am Tag.</p>
''', None, "../../")}
<section class="plain prose"><p>{E(text)}</p><p class="monate">{nav}</p></section>
<section>
  <div class="tabelle"><table class="vergleich klima"><thead><tr><th scope="col">Ziel</th><th scope="col">Tag</th>
  <th scope="col">Wasser</th><th scope="col">Sonne pro Tag</th><th scope="col">Regentage</th></tr></thead>
  <tbody>{zeilen}</tbody></table></div>
  <p class="note">{KLIMA_QUELLE}</p>
</section>"""
            write(pfad, page(pfad, f"Wo ist es im {mname} warm? Urlaubsziele im Vergleich | {SITE['name']}",
                             text, body, "reisezeit"))
            urls.append(f"reisezeit/{MONAT_SLUG[i]}/")
    gueltig = {z["slug"] for z in ziele} | (set(MONAT_SLUG) if monate_ok else set())
    for name in os.listdir(base) if os.path.isdir(base) else []:
        if os.path.isdir(os.path.join(base, name)) and name not in gueltig:
            shutil.rmtree(os.path.join(base, name))
            print(f"Entfernt: reisezeit/{name}/")

    monate = ("<h2>Wo ist es wann warm?</h2><ul class=\"verwandt\">"
              + "".join(f'<li><a href="{MONAT_SLUG[j]}/">Urlaubsziele im {MONATE[j]}</a></li>' for j in range(12))
              + "</ul>") if monate_ok else ""
    gruppen = "".join(
        f'<h2>{E(g)}</h2><ul class="orte">'
        + "".join(f'<li><div><a href="{z["slug"]}/">{E(z["name"])}</a><small>{E(" ".join(klima_fakten(KLIMA[z["slug"]])[:1]))}</small></div>'
                  f'<span class="mono">{E(z["land"])}</span></li>' for z in ziele if z["region"] == g) + "</ul>"
        for g in REGIONEN if any(z["region"] == g for z in ziele))
    body = f"""
{kopf_band("kopf", '''
  <p class="crumbs"><a href="../">Start</a></p>
  <h1>Reisezeit</h1>
  <p class="lead">Klima für Urlaubsziele in Europa, im Nahen Osten und in Afrika: Temperatur, Wasser, Sonne und Regen für jeden Monat.</p>
''', None, "../")}
<section class="plain">{monate}{gruppen}<p class="note">{KLIMA_QUELLE}</p></section>"""
    write("reisezeit/index.html", page("reisezeit/index.html", f"Reisezeit: Klima für Urlaubsziele | {SITE['name']}",
          "Beste Reisezeit für Urlaubsziele in Europa, im Nahen Osten und in Afrika, mit Klimatabellen für jeden Monat.",
          body, "reisezeit"))
    return urls


def baue_anlass(orte, aktive):
    body = f"""
{kopf_band("kopf", '''
  <p class="crumbs"><a href="../">Start</a></p>
  <h1>Hotels nach Anlass</h1>
  <p class="lead">Hotels mit kurzen Wegen zum Flughafen, zum Kreuzfahrtterminal, zur Arena oder zur Messe.</p>
''', None, "../")}
<section class="start nah">{anlass_boxen(orte, aktive, "../")}</section>"""
    write("hotels-nach-anlass/index.html", page("hotels-nach-anlass/index.html", f"Hotels nach Anlass | {SITE['name']}",
          "Hotels nahe Flughafen, Kreuzfahrtterminal, Arena und Messe im Vergleich.", body, "anlass"))
    return ["hotels-nach-anlass/"]


def baue_technik(urls):
    write("CNAME", SITE["domain"] + "\n")
    sitemap_line = "" if SITE.get("private") else f"\nSitemap: {SITE['url']}/sitemap.xml\n"
    write("robots.txt", f"User-agent: *\nAllow: /\n{sitemap_line}")
    sm = "".join(f"  <url><loc>{SITE['url']}/{u}</loc></url>\n" for u in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n'
          f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n')


def aufraeumen(gueltig):
    """Entfernt erzeugte Finder-Ordner, die es nicht mehr gibt (z. B. Anker gelöscht)."""
    for k, n in NISCHEN.items():
        base = os.path.join(OUT, n["slug"])
        if not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            p = os.path.join(base, name)
            if os.path.isdir(p) and f"{n['slug']}/{name}/" not in gueltig:
                shutil.rmtree(p)
                print(f"Entfernt: {n['slug']}/{name}/")


if __name__ == "__main__":
    orte = lade_orte()
    AKTIVE.update(o["a"]["nische"] for o in orte if o["ok"])
    lade_klima()
    for o in orte:
        if o["ok"]:
            REISEZIELE.setdefault(o["a"]["ort"], []).append(o)
    for z in ZIELE:
        if z["slug"] in KLIMA:
            REISEZIELE.setdefault(z["name"], [])
    if KLIMA:
        HAUPTNAV.insert(1, ("reisezeit", "reisezeit/", "Reisezeit"))
    urls = ["", "ueber-mich/", "impressum/", "datenschutz/"]
    gueltig = set()
    for o in orte:
        if o["ok"]:
            baue_finder(o, orte)
            urls.append(o["url"])
        else:
            # Unter der Qualitätsschwelle: Adresse leitet auf die Übersicht (noindex), nicht in der Sitemap
            weiterleitung(o["url"] + "index.html", f"{SITE['url']}/{o['n']['slug']}/",
                          "Für diesen Ort gibt es gerade zu wenige Daten.")
            print(f"Unter Schwelle (ausgeblendet): {o['url']} ({len(o['hotels'])} Unterkünfte)")
        gueltig.add(o["url"])
    aktive = set()
    for k, n in kern_nischen():
        if baue_nische(k, n, orte):
            aktive.add(k)
            urls.insert(1, f"{n['slug']}/")
    aufraeumen(gueltig)
    baue_start(orte, aktive)
    baue_textseiten()
    urls += baue_anlass(orte, aktive) + baue_reiseziele() + baue_reisezeit() + baue_ratgeber(orte)
    baue_technik(urls)
    print(f"Fertig: {sum(o['ok'] for o in orte)} Finder-Seiten, {len(aktive)} Übersichten.")
