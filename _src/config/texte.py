"""Textbausteine. Platzhalter in {geschweiften Klammern} füllt build.py bei jedem Bau aus den Daten,
damit Zahlen immer zum aktuellen Datenstand passen.

Stimme (Briefing): Tabellen und Fakten neutral. Einleitungen, Kriterien, Empfehlungen in Ich-Form
(Steffen als kuratierende Stimme). Nie erfundene Erlebnisse mit einzelnen Hotels.
"""

STARTSEITE = {
    "titel": "Hotels in der Nähe von Flughafen, Kreuzfahrtterminal, Arena und Messe",
    "lead": ("Ich vergleiche Hotels danach, wie weit sie vom Terminal, vom Hafen oder von der Halle entfernt sind. "
             "Fußweg und Fahrzeit sind aus Kartendaten berechnet, nicht aus Angaben der Hotels übernommen."),
    "spaeter": "Seiten zu {liste} sind in Arbeit.",
    "methode": ("Alle Hotels stammen aus OpenStreetMap, jede Seite nennt ihren Datenstand. "
                "Gezeigt werden alle Unterkünfte im Umkreis, nicht nur eine Auswahl."),
}

# Einleitung je Nische. Verfügbare Platzhalter: {name} {ort} {anzahl} {radius_km} {naechstes}
# {naechstes_weg} {in_reichweite} {reichweite_min} {terminals}
INTRO = {
    "flughafen": [
        "Rund um den {name} habe ich {anzahl} Hotels und Pensionen im Umkreis von {radius_km} km gefunden. "
        "Am nächsten liegt {naechstes} ({naechstes_weg}). {in_reichweite} Unterkünfte erreichst du in höchstens "
        "{reichweite_min} Minuten zu Fuß oder mit dem Auto.",
        "Liegt ein Hotel in Laufweite, zeige ich zuerst den Fußweg, sonst die Fahrzeit zum Terminal. Für frühe Flüge zählt vor allem der kurze Weg; "
        "ob ein Hotel Parken für die Urlaubsdauer oder einen Shuttle anbietet, steht beim jeweiligen Angebot.",
    ],
    "kreuzfahrt": [
        "Wer am Vorabend anreist, schläft vor dem Einschiffen entspannter. Rund um {terminals} in {ort} habe ich "
        "{anzahl} Unterkünfte im Umkreis von {radius_km} km gefunden. Am nächsten liegt {naechstes} ({naechstes_weg}).",
        "{in_reichweite} Unterkünfte liegen höchstens {reichweite_min} Minuten zu Fuß vom nächsten Terminal entfernt. "
        "Die Gehzeiten sind berechnet; mit Koffer solltest du etwas mehr Zeit einplanen.",
    ],
    "event": [
        "Nach dem Konzert oder einem langen Messetag will niemand lange unterwegs sein. Im Umkreis von {radius_km} km "
        "um {name} in {ort} habe ich {anzahl} Unterkünfte gefunden. Am nächsten liegt {naechstes} ({naechstes_weg}).",
        "{in_reichweite} davon erreichst du in höchstens {reichweite_min} Minuten zu Fuß. Bei großen Konzerten und "
        "Messen sind gerade diese Hotels früh ausgebucht.",
    ],
}

REICHWEITE_MIN = {"flughafen": 15, "kreuzfahrt": 20, "event": 20}

METHODE_KURZ = ("So habe ich verglichen: Alle Unterkünfte stammen aus OpenStreetMap, die Wege berechnet der "
                "Routenplaner von routing.openstreetmap.de ({verkehr}). Sterne stehen nur dort, wo sie in den Kartendaten "
                "eingetragen sind. Preise folgen, sobald die Partnerdaten angebunden sind.")

UEBER_MICH = """
<p class="lead">Ich bin Steffen und betreibe Urlaubshorizont nebenbei. Wenn ich vor einem Flug, einer Kreuzfahrt
oder einem Konzert ein Hotel suche, will ich vor allem wissen, wie weit es bis zum Ziel ist. Genau das zeigt diese Seite.</p>
<h2>Wie ich vergleiche</h2>
<p>Jede Seite gehört zu einem festen Ort: einem Flughafen, einem Kreuzfahrtterminal, einer Arena oder einem Messegelände.
Für diesen Ort sammle ich alle Hotels und Pensionen im Umkreis und berechne den Weg dorthin, zu Fuß oder mit dem Auto.</p>
<h2>Datenquellen</h2>
<ul>
  <li><strong>Hotels und Lage:</strong> OpenStreetMap (© OpenStreetMap-Mitwirkende, Lizenz ODbL)</li>
  <li><strong>Wege und Gehzeiten:</strong> berechnet mit routing.openstreetmap.de (FOSSGIS e.&nbsp;V.)</li>
  <li><strong>Preise und Buchung:</strong> folgen über Partnerprogramme; Preise sind dann immer ein Richtwert mit Datum</li>
</ul>
<h2>Wie oft die Daten aktualisiert werden</h2>
<p>Die Kartendaten werden regelmäßig automatisch neu abgerufen. Jede Seite zeigt, von wann ihre Daten stammen.
Fällt ein Ort unter eine Mindestzahl an Hotels, nehme ich die Seite automatisch offline.</p>
<h2>Was ich nicht tue</h2>
<p>Ich schreibe keine erfundenen Erfahrungsberichte. Wenn ich eigene Kriterien nenne, ist das meine allgemeine Sicht;
ob ein Hotel sie erfüllt, steht in den Daten, nicht in einem Erlebnisbericht.</p>
<h2>Wie sich die Seite finanziert</h2>
<p>Links zu Buchungsportalen können Affiliate-Links sein. Buchst du darüber, bekomme ich eventuell eine Provision.
Für dich ändert sich am Preis nichts, und die Provision entscheidet nicht darüber, welche Hotels in der Tabelle stehen.</p>
"""
