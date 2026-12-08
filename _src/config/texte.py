"""Textbausteine. Platzhalter in {geschweiften Klammern} füllt build.py bei jedem Bau aus den Daten,
damit Zahlen immer zum aktuellen Datenstand passen.

Stimme (Entscheidung 07.12.2026): alle Texte allgemein, ohne Ich und ohne Wir. Nur wo es nicht vermeidbar ist
(Über-mich-Seite), Ich-Form. Keine Gedankenstriche. Nie erfundene Erlebnisse mit einzelnen Hotels.
"""

STARTSEITE = {
    "titel": "Hotels mit kurzen Wegen",
    # Für Suchmaschinen und Vorschau beim Teilen (Title bis etwa 60 Zeichen, Beschreibung 140 bis 155)
    "seo_titel": "Hotels mit kurzen Wegen | Urlaubsweiser",
    "seo_beschreibung": ("Urlaubsweiser.de vergleicht Hotels nach dem Weg zum Strand, Flughafen, Kreuzfahrtterminal "
                         "oder zur Arena. Fußweg und Fahrzeit aus Kartendaten berechnet."),
    "lead": ("Urlaubsweiser.de vergleicht Hotels danach, wie weit sie vom Strand, Kreuzfahrtterminal, Flughafen oder "
             "einer Arena entfernt sind. Fußweg und Fahrzeit sind aus Kartendaten berechnet. "
             "Hier findest du dein passendes Hotel mit kurzen Wegen."),
    "methode": ("Alle Hotels stammen aus OpenStreetMap, jede Seite nennt ihren Datenstand. "
                "Gezeigt werden alle Unterkünfte im Umkreis, nicht nur eine Auswahl."),
}

# Einleitung je Nische. Verfügbare Platzhalter: {name} {ort} {anzahl} {radius_km} {naechstes}
# {naechstes_weg} {in_reichweite} {reichweite_min} {terminals}
INTRO = {
    "flughafen": [
        "Im Umkreis von {radius_km} km um den {name} gibt es {anzahl} Hotels und Pensionen. "
        "Am nächsten liegt {naechstes} ({naechstes_weg}). {in_reichweite} Unterkünfte sind in höchstens "
        "{reichweite_min} Minuten zu Fuß oder mit dem Auto erreichbar.",
        "Liegt ein Hotel in Laufweite, steht der Fußweg vorn, sonst die Fahrzeit zum Terminal. Für frühe Flüge zählt vor allem der kurze Weg; "
        "ob ein Hotel Parken für die Urlaubsdauer oder einen Shuttle anbietet, steht beim jeweiligen Angebot.",
    ],
    "kreuzfahrt": [
        "Wer am Vorabend anreist, schläft vor dem Einschiffen entspannter. Rund um {terminals} in {ort} gibt es "
        "{anzahl} Unterkünfte im Umkreis von {radius_km} km. Am nächsten liegt {naechstes} ({naechstes_weg}).",
        "{in_reichweite} Unterkünfte liegen höchstens {reichweite_min} Minuten zu Fuß vom nächsten Terminal entfernt. "
        "Die Gehzeiten sind berechnet; mit Koffer lohnt es sich, etwas mehr Zeit einzuplanen.",
    ],
    "event": [
        "Nach dem Konzert oder einem langen Messetag will niemand lange unterwegs sein. Im Umkreis von {radius_km} km "
        "um {name} in {ort} liegen {anzahl} Unterkünfte. Am nächsten liegt {naechstes} ({naechstes_weg}).",
        "{in_reichweite} davon sind in höchstens {reichweite_min} Minuten zu Fuß erreichbar. Bei großen Konzerten und "
        "Messen sind gerade diese Hotels früh ausgebucht.",
    ],
    "strand": [
        "In {name} ({ort}) liegen im Umkreis von {radius_km} km {anzahl} Hotels und Unterkünfte, die in den Kartendaten "
        "eingetragen sind. Am nächsten am Strand liegt {naechstes} ({naechstes_weg}).",
        "{in_reichweite} Unterkünfte liegen höchstens {reichweite_min} Minuten zu Fuß vom nächsten Strand entfernt. "
        "Gerechnet wird bis zum Rand des Strandes, wie er in OpenStreetMap eingezeichnet ist. Wege durch Hotelanlagen "
        "zum hoteleigenen Strand fehlen dort manchmal, dann ist der echte Weg kürzer als angegeben.",
    ],
}

REICHWEITE_MIN = {"flughafen": 15, "kreuzfahrt": 20, "event": 20, "strand": 5}

METHODE_KURZ = ("So entsteht der Vergleich: Alle Unterkünfte stammen aus OpenStreetMap, die Wege berechnet der "
                "Routenplaner von routing.openstreetmap.de ({verkehr}). Sterne stehen nur dort, wo sie in den Kartendaten "
                "eingetragen sind. Preise folgen, sobald die Partnerdaten angebunden sind.")

UEBER_MICH = """
<p class="lead">Ich bin Steffen und betreibe Urlaubsweiser nebenbei. Wenn ich vor einem Flug, einer Kreuzfahrt
oder einem Konzert ein Hotel suche, will ich vor allem wissen, wie weit es bis zum Ziel ist. Genau das zeigt diese Seite.</p>
<h2>Wie verglichen wird</h2>
<p>Jede Seite gehört zu einem festen Ort: einem Flughafen, einem Kreuzfahrtterminal, einer Arena oder einem Messegelände.
Für diesen Ort werden alle Hotels und Pensionen im Umkreis gesammelt und die Wege dorthin berechnet, zu Fuß und mit dem Auto.</p>
<h2>Datenquellen</h2>
<ul>
  <li><strong>Hotels und Lage:</strong> OpenStreetMap (© OpenStreetMap-Mitwirkende, Lizenz ODbL)</li>
  <li><strong>Wege und Gehzeiten:</strong> berechnet mit routing.openstreetmap.de (FOSSGIS e.&nbsp;V.)</li>
  <li><strong>Preise und Buchung:</strong> folgen über Partnerprogramme; Preise sind dann immer ein Richtwert mit Datum</li>
</ul>
<h2>Wie oft die Daten aktualisiert werden</h2>
<p>Die Kartendaten werden regelmäßig automatisch neu abgerufen. Jede Seite zeigt, von wann ihre Daten stammen.
Fällt ein Ort unter eine Mindestzahl an Hotels, geht die Seite automatisch offline.</p>
<h2>Was ich nicht tue</h2>
<p>Ich schreibe keine erfundenen Erfahrungsberichte. Wenn ich eigene Kriterien nenne, ist das meine allgemeine Sicht;
ob ein Hotel sie erfüllt, steht in den Daten, nicht in einem Erlebnisbericht.</p>
<h2>Wie sich die Seite finanziert</h2>
<p>Links zu Buchungsportalen können Affiliate-Links sein. Buchst du darüber, bekomme ich eventuell eine Provision.
Für dich ändert sich am Preis nichts, und die Provision entscheidet nicht darüber, welche Hotels in der Tabelle stehen.</p>
"""
