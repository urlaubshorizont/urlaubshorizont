"""Erzeugt alle Logo-Dateien von Urlaubsweiser (Entwurf B: freistehender Wegweiser mit Sonne und Reiseweg).

Aufruf (im Projektordner):  python _src/make_logo.py
Braucht: pip install fonttools brotli uharfbuzz pillow

Ausgabe (veröffentlicht):
  logo/logo.svg              Zeichen + Schriftzug, dunkel (für helle Flächen)
  logo/logo-hell.svg         Zeichen + Schriftzug, hell (für dunkle Flächen)
  logo/zeichen.svg           nur das Zeichen
  logo/zeichen-512.png       Profilbild (Pinterest, Social Media)
  favicon.svg                Browser-Tab (vereinfacht für 16 px)
  apple-touch-icon.png       180 × 180 für Handy-Startbildschirme
Ausgabe (privat): _agent/fonts/*.ttf für die Pin-Grafiken.

Schriftzug: Atkinson Hyperlegible Bold (SIL Open Font License), in Pfade umgewandelt, damit das Logo
überall gleich aussieht. „Urlaubs“ in Dunkelblau, „weiser“ in Magenta.
"""
import io
import math
import os

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONTS = os.path.join(ROOT, "fonts")
NAME = "Urlaubsweiser"

PAPER, INK, MAG, MAG_HELL = "#F4F7F6", "#0F2D3F", "#A8235F", "#E0679B"

# ---------------------------------------------------------------- Zeichen (Raster 64 × 64)
# Koordinaten möglichst auf Vielfachen von 4: Bei 48 px Höhe (Kopfleiste) liegen die Kanten dann auf ganzen Pixeln.
# Pfosten, oberes Schild nach rechts (Dunkelblau), unteres Schild nach links (Magenta), Sonne oben rechts,
# Sockel und ein gestrichelter Reiseweg, der zum Wegweiser führt.
PFOSTEN = (28, 8, 32, 56)
SCHILD_OBEN = [(12, 12), (40, 12), (48, 20), (40, 28), (12, 28)]
SCHILD_UNTEN = [(52, 32), (22, 32), (16, 38), (22, 44), (52, 44)]
SONNE = (55, 8, 5)
SOCKEL = (20, 56, 40, 56)
WEG = ((4, 58), (14, 58), (16, 48), (28, 52))


def mark_svg(fg=INK, akzent=MAG, weg=True):
    x0, y0, x1, y1 = PFOSTEN
    pts = lambda P: " ".join(f"{x:g},{y:g}" for x, y in P)
    (a, b_, c, d) = WEG
    w = (f'<path d="M{a[0]} {a[1]} C {b_[0]} {b_[1]}, {c[0]} {c[1]}, {d[0]} {d[1]}" fill="none" stroke="{fg}" '
         f'stroke-width="2.4" stroke-dasharray="3 3" stroke-linecap="round" opacity=".6"/>') if weg else ""
    return (w + f'<circle cx="{SONNE[0]}" cy="{SONNE[1]}" r="{SONNE[2]}" fill="{akzent}"/>'
            f'<rect x="{x0}" y="{y0}" width="{x1 - x0:g}" height="{y1 - y0:g}" rx="1.2" fill="{fg}"/>'
            f'<polygon points="{pts(SCHILD_OBEN)}" fill="{fg}"/>'
            f'<polygon points="{pts(SCHILD_UNTEN)}" fill="{akzent}"/>'
            f'<line x1="{SOCKEL[0]}" y1="{SOCKEL[1]}" x2="{SOCKEL[2]}" y2="{SOCKEL[3]}" stroke="{fg}" '
            f'stroke-width="3" stroke-linecap="round"/>')


def favicon_svg():
    """Für 16 px: helle runde Fläche (auch in dunklen Tabs sichtbar), ohne Reiseweg, Formen etwas größer."""
    return (f'<rect width="64" height="64" rx="14" fill="{PAPER}"/>'
            f'<g transform="translate(32 33) scale(1.08) translate(-32 -33)">{mark_svg(weg=False)}</g>')


def svg_doc(w, h, inner, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" role="img" aria-label="{title}">'
            f'<title>{title}</title>{inner}</svg>\n')


# ---------------------------------------------------------------- Schriftzug
def atkinson_bold():
    f = TTFont(os.path.join(FONTS, "atkinson-hyperlegible-latin-700-normal.woff2"))
    f.flavor = None
    return f


def text_paths(font, text, size):
    """Formt den Text mit HarfBuzz (Kerning, Ligaturen) und gibt SVG-Pfaddaten + Breite zurück."""
    buf = io.BytesIO()
    font.save(buf)
    data = buf.getvalue()
    upm = font["head"].unitsPerEm
    hbf = hb.Font(hb.Face(hb.Blob(data)))
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    hb.shape(hbf, b, {"kern": True, "liga": True})
    glyphs = font.getGlyphSet()
    order = font.getGlyphOrder()
    s = size / upm
    x = 0
    parts = []
    for info, pos in zip(b.glyph_infos, b.glyph_positions):
        pen = SVGPathPen(glyphs)
        # y nach unten (SVG), Grundlinie bei 0
        glyphs[order[info.codepoint]].draw(TransformPen(pen, (s, 0, 0, -s, (x + pos.x_offset) * s, -pos.y_offset * s)))
        parts.append(pen.getCommands())
        x += pos.x_advance
    return " ".join(p for p in parts if p), x * s


def write(path, content, mode="w"):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, mode, **({} if "b" in mode else {"encoding": "utf-8", "newline": "\n"})) as f:
        f.write(content)
    print("geschrieben:", path)


# ---------------------------------------------------------------- PNG (Pillow)
def mark_png(size, pad=0.0, bg=None, fg=INK, akzent=MAG):
    """Zeichnet das Zeichen in hoher Auflösung und verkleinert es (glatte Kanten)."""
    k = 8
    S = size * k
    img = Image.new("RGBA", (S, S), bg or (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    u = S * (1 - 2 * pad) / 64
    off = S * pad

    def P(x, y):
        return (off + x * u, off + y * u)

    # gestrichelter Weg (Bézierkurve, abwechselnd 3 Einheiten Strich, 3 Lücke)
    a, b, c, e = WEG
    kurve = []
    for i in range(401):
        t = i / 400
        kurve.append(tuple((1 - t) ** 3 * a[j] + 3 * (1 - t) ** 2 * t * b[j] + 3 * (1 - t) * t ** 2 * c[j] + t ** 3 * e[j]
                           for j in range(2)))
    # Striche deckend auf eigener Ebene zeichnen, dann mit 60 % Deckkraft einblenden (sonst Streifen)
    ebene = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    de = ImageDraw.Draw(ebene)
    farbe = tuple(int(fg[k:k + 2], 16) for k in (1, 3, 5)) + (255,)
    lage, strich, striche = 0.0, [], []
    for p0, p1 in zip(kurve, kurve[1:]):
        lage += math.dist(p0, p1)
        if (lage % 6) < 3:
            strich.append(p1)
        elif strich:
            striche.append(strich)
            strich = []
    if strich:
        striche.append(strich)
    for st in striche:
        for q in st:  # Kreise entlang der Kurve stempeln: lückenlos, runde Enden wie im SVG
            de.ellipse([P(q[0] - 1.2, q[1] - 1.2), P(q[0] + 1.2, q[1] + 1.2)], fill=farbe)
    alpha = ebene.split()[3].point(lambda v: v * 6 // 10)
    ebene.putalpha(alpha)
    img.alpha_composite(ebene)
    sx, sy, r = SONNE
    d.ellipse([P(sx - r, sy - r), P(sx + r, sy + r)], fill=akzent)
    x0, y0, x1, y1 = PFOSTEN
    d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=1.2 * u, fill=fg)
    d.polygon([P(*q) for q in SCHILD_OBEN], fill=fg)
    d.polygon([P(*q) for q in SCHILD_UNTEN], fill=akzent)
    w = 3 * u
    d.line([P(SOCKEL[0], SOCKEL[1]), P(SOCKEL[2], SOCKEL[3])], fill=fg, width=round(w))
    for x in (SOCKEL[0], SOCKEL[2]):
        d.ellipse([P(x - 1.5, SOCKEL[1] - 1.5), P(x + 1.5, SOCKEL[1] + 1.5)], fill=fg)
    return img.resize((size, size), Image.LANCZOS)


def main():
    font = atkinson_bold()
    size = 30
    p1, w1 = text_paths(font, "Urlaubs", size)
    p2, w2 = text_paths(font, "weiser", size)
    x, baseline = 78, 42
    W = x + w1 + w2 + 2

    def wort(fg, akzent):
        return (f'<path transform="translate({x} {baseline})" fill="{fg}" d="{p1}"/>'
                f'<path transform="translate({x + w1:.2f} {baseline})" fill="{akzent}" d="{p2}"/>')

    write("logo/logo.svg", svg_doc(W, 64, mark_svg() + wort(INK, MAG), NAME))
    write("logo/logo-hell.svg", svg_doc(W, 64, mark_svg(fg=PAPER, akzent=MAG_HELL) + wort(PAPER, MAG_HELL), NAME))
    write("logo/zeichen.svg", svg_doc(64, 64, mark_svg(), NAME))
    write("favicon.svg", svg_doc(64, 64, favicon_svg(), NAME))

    buf = io.BytesIO()
    mark_png(512, pad=0.1, bg=PAPER).save(buf, "PNG", optimize=True)
    write("logo/zeichen-512.png", buf.getvalue(), "wb")
    buf = io.BytesIO()
    mark_png(180, pad=0.12, bg=PAPER).convert("RGB").save(buf, "PNG", optimize=True)
    write("apple-touch-icon.png", buf.getvalue(), "wb")
    # Pinterest-Profilbild: Pinterest schneidet rund zu, deshalb viel Rand; dunkelblau wie die Kopfleiste
    buf = io.BytesIO()
    mark_png(1000, pad=0.2, bg=INK, fg=PAPER, akzent=MAG_HELL).convert("RGB").save(buf, "PNG", optimize=True)
    write("logo/profilbild-pinterest.png", buf.getvalue(), "wb")

    # Statische TTF-Schriften für die Pin-Grafiken (Pillow liest kein woff2)
    out = os.path.join(ROOT, "_agent", "fonts")
    if os.path.isdir(os.path.join(ROOT, "_agent")):
        os.makedirs(out, exist_ok=True)
        f = TTFont(os.path.join(FONTS, "brygada-1918-latin-wght-normal.woff2"))
        f.flavor = None
        instantiateVariableFont(f, {"wght": 600}).save(os.path.join(out, "Brygada1918-SemiBold.ttf"))
        it = TTFont(os.path.join(FONTS, "brygada-1918-latin-wght-italic.woff2"))
        it.flavor = None
        instantiateVariableFont(it, {"wght": 400}).save(os.path.join(out, "Brygada1918-Italic.ttf"))
        for src, name in (("atkinson-hyperlegible-latin-400-normal", "AtkinsonHyperlegible-Regular"),
                          ("atkinson-hyperlegible-latin-700-normal", "AtkinsonHyperlegible-Bold"),
                          ("ibm-plex-mono-latin-400-normal", "IBMPlexMono-Regular")):
            f = TTFont(os.path.join(FONTS, src + ".woff2"))
            f.flavor = None
            f.save(os.path.join(out, name + ".ttf"))
        print("Pin-Schriften:", sorted(os.listdir(out)))


if __name__ == "__main__":
    main()
