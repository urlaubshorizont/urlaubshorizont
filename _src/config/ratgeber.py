"""Ratgeber-Seiten: einmalig geschriebene Grundlagen, die auf die Finder-Seiten verlinken.

Regeln: allgemein formuliert (kein Ich, kein Wir), keine Gedankenstriche, keine erfundenen Zahlen, Preise oder Zeiten.
Konkrete Fakten nur mit Quelle (Feld "quellen"). Jede Seite hat einen Stand.

Felder: slug (Teil der Adresse /ratgeber/<slug>/, nie ändern), titel, kurz (Beschreibung), nische (Farbe, Symbol und
passende Finder-Seiten; None = allgemein), stand, html (Inhalt), quellen [(name, url)].
"""

RATGEBER = [
    {
        "slug": "park-sleep-fly",
        "titel": "Was ist Park, Sleep & Fly?",
        "kurz": "Was in einem Park, Sleep & Fly Angebot steckt, für wen es sich eignet und worauf es bei der Buchung ankommt.",
        "nische": "flughafen",
        "stand": "Dezember 2026",
        "html": """
<p class="lead">Park, Sleep & Fly verbindet drei Dinge: eine Übernachtung vor dem Abflug, einen Parkplatz für die
gesamte Reisedauer und den Weg zum Terminal. Wer früh fliegt und mit dem Auto anreist, spart sich damit eine
Nachtfahrt und die Parkplatzsuche am Flughafen.</p>
<h2>Was im Paket enthalten ist</h2>
<ul>
  <li><strong>Übernachtung</strong> in der Nacht vor dem Abflug, oft mit Frühstück oder einem Frühstückspaket für sehr frühe Flüge.</li>
  <li><strong>Parken</strong> am Hotel oder auf einem Partnerparkplatz, meist für eine feste Zahl an Tagen. Längere Reisen kosten in der Regel einen Aufpreis.</li>
  <li><strong>Transfer</strong> zum Terminal per Shuttlebus, Linienbus oder zu Fuß, wenn das Hotel direkt am Flughafen liegt.</li>
</ul>
<h2>Für wen es sich eignet</h2>
<p>Am meisten bringt das Paket bei frühen Abflügen und längerer Anfahrt. Wer zwei oder drei Stunden bis zum
Flughafen fährt, müsste für einen Flug am frühen Morgen mitten in der Nacht losfahren. Mit Übernachtung beginnt die
Reise ausgeschlafen. Bei kurzer Anfahrt und einem Flug am Nachmittag lohnt sich meist eher ein normaler Parkplatz.</p>
<h2>Worauf es bei der Buchung ankommt</h2>
<ul>
  <li><strong>Parkdauer:</strong> Wie viele Tage sind enthalten, was kostet jeder weitere Tag?</li>
  <li><strong>Shuttlezeiten:</strong> Fährt der Shuttle schon vor dem ersten Flug des Tages und auch bei der Rückkehr spät am Abend?</li>
  <li><strong>Weg zum Terminal:</strong> Liegt das Hotel in Laufweite, entfällt die Abhängigkeit vom Shuttle ganz.</li>
  <li><strong>Art des Parkplatzes:</strong> Parkhaus, Tiefgarage oder Freifläche, bewacht oder nicht.</li>
  <li><strong>Stornierung:</strong> Bis wann lässt sich das Paket kostenlos ändern, falls sich der Flug verschiebt?</li>
</ul>
<h2>Hotels am Flughafen finden</h2>
<p>Die Seiten zu den einzelnen Flughäfen zeigen alle Hotels im Umkreis mit berechnetem Fußweg und Fahrzeit zum
nächsten Terminaleingang. So lässt sich schnell erkennen, welche Hotels ohne Shuttle auskommen.</p>
""",
        "quellen": [],
    },
    {
        "slug": "hotel-vor-der-kreuzfahrt",
        "titel": "Warum sich ein Hotel vor der Kreuzfahrt lohnt",
        "kurz": "Gründe für eine Übernachtung vor dem Einschiffen und worauf es bei der Wahl des Hotels ankommt.",
        "nische": "kreuzfahrt",
        "stand": "Dezember 2026",
        "html": """
<p class="lead">Ein Kreuzfahrtschiff wartet nicht auf verspätete Gäste. Wer am Tag der Abfahrt anreist, hängt von
pünktlichen Zügen, freien Autobahnen und funktionierenden Anschlussflügen ab. Eine Übernachtung in Hafennähe nimmt
diesen Druck aus dem ersten Reisetag.</p>
<h2>Gründe für die Anreise am Vortag</h2>
<ul>
  <li><strong>Puffer bei Verspätungen:</strong> Ein ausgefallener Zug oder ein Stau kostet am Vortag nur Zeit, nicht die Reise.</li>
  <li><strong>Entspannter Start:</strong> Das Einschiffen beginnt oft schon am Vormittag oder Mittag. Wer in der Nähe übernachtet, kann ausgeschlafen und ohne Hektik zum Terminal.</li>
  <li><strong>Lange Anfahrt:</strong> Bei mehreren Stunden Anreise wird der Abfahrtstag sonst sehr lang.</li>
</ul>
<h2>Worauf es bei der Wahl des Hotels ankommt</h2>
<ul>
  <li><strong>Das richtige Terminal:</strong> Große Häfen haben mehrere Terminals, die weit auseinander liegen können. Welches gilt, steht in den Reiseunterlagen der Reederei.</li>
  <li><strong>Weg mit Gepäck:</strong> Ein Fußweg von zehn Minuten fühlt sich mit Koffern länger an. Für weitere Strecken lohnt sich ein Taxi.</li>
  <li><strong>Gepäck nach dem Check-out:</strong> Viele Hotels bewahren Koffer bis zur Abfahrt auf, wenn das Einschiffen erst später beginnt.</li>
  <li><strong>Parken:</strong> Wer mit dem Auto kommt, sollte vorab klären, ob das Hotel Parken für die Reisedauer anbietet oder ob ein Parkplatz am Terminal gebucht werden muss.</li>
</ul>
<h2>Hotels nahe den Terminals finden</h2>
<p>Die Seiten zu den Kreuzfahrthäfen zeigen für jedes Terminal die nächsten Hotels mit berechneter Gehzeit.</p>
""",
        "quellen": [],
    },
    {
        "slug": "kreuzfahrthaefen-deutschland",
        "titel": "Kreuzfahrthäfen in Deutschland im Überblick",
        "kurz": "Die wichtigsten deutschen Häfen für Kreuzfahrten mit ihren Terminals im Überblick.",
        "nische": "kreuzfahrt",
        "stand": "Dezember 2026",
        "html": """
<p class="lead">In Deutschland starten die meisten Kreuzfahrten in vier Häfen: Hamburg an der Elbe, Kiel und
Rostock-Warnemünde an der Ostsee und Bremerhaven an der Wesermündung. Hamburg und Kiel haben jeweils mehrere
Terminals, deshalb lohnt sich vor der Hotelwahl ein Blick in die Reiseunterlagen.</p>
<h2>Hamburg</h2>
<p>Hamburg hat drei Kreuzfahrtterminals: das Cruise Center Steinwerder auf der Südseite der Elbe, das Cruise Center
Altona am Nordufer und das Cruise Center HafenCity nahe der Innenstadt. Zwischen den Terminals liegen mehrere
Kilometer, teils auf unterschiedlichen Seiten der Elbe.</p>
<h2>Kiel</h2>
<p>In Kiel legen Kreuzfahrtschiffe vor allem am Ostseekai nahe der Innenstadt, am Norwegenkai am Ostufer der
Hörn und am Ostuferhafen weiter nördlich an. Der Ostseekai liegt in Laufweite vieler Innenstadthotels, für den
Ostuferhafen ist ein Taxi oder Bus sinnvoll.</p>
<h2>Rostock-Warnemünde</h2>
<p>Das Terminal in Warnemünde liegt direkt im Ostseebad, nahe dem Bahnhof Warnemünde und dem Alten Strom.</p>
<h2>Bremerhaven</h2>
<p>In Bremerhaven starten Kreuzfahrten am Columbus Cruise Center an der Columbuskaje.</p>
<h2>Hotels in Terminalnähe</h2>
<p>Für jeden Hafen gibt es eine eigene Seite mit allen Hotels im Umkreis und den berechneten Wegen zu jedem Terminal,
sobald genug Daten vorliegen.</p>
""",
        "quellen": [("Cruise Gate Hamburg", "https://www.cruisegate-hamburg.de/"),
                    ("Port of Kiel", "https://www.portofkiel.com/")],
    },
    {
        "slug": "hotel-fuer-konzert-und-messe",
        "titel": "Hotel für Konzert oder Messe richtig wählen",
        "kurz": "Warum Hotels zu großen Veranstaltungen früh ausgebucht sind und worauf es bei der Lage ankommt.",
        "nische": "event",
        "stand": "Dezember 2026",
        "html": """
<p class="lead">Bei großen Konzerten und Messen sind die Hotels in der Nähe oft schnell ausgebucht und deutlich
teurer als an normalen Tagen. Wer den Termin kennt, sollte früh schauen und die Lage genau prüfen.</p>
<h2>Warum Laufweite so viel ausmacht</h2>
<p>Nach dem Konzert verlassen tausende Menschen gleichzeitig die Halle. Bahnen und Busse sind dann überfüllt,
Taxis knapp. Ein Hotel in Laufweite macht den Heimweg unabhängig davon. Bei Messen spart die Nähe morgens Zeit,
wenn die Zufahrten voll sind.</p>
<h2>Worauf es bei der Buchung ankommt</h2>
<ul>
  <li><strong>Früh buchen:</strong> Zu Messezeiten steigen die Preise vieler Hotels stark. Ein kostenlos stornierbarer Tarif sichert ein Zimmer, ohne sich festzulegen.</li>
  <li><strong>Späte Ankunft:</strong> Wer erst nach der Veranstaltung eincheckt, sollte prüfen, ob die Rezeption nachts besetzt ist oder ein Check-in per Code möglich ist.</li>
  <li><strong>Weg zum Eingang:</strong> Große Hallen und Messegelände haben mehrere Eingänge. Die Gehzeit zum richtigen Eingang zählt, nicht die Entfernung zum Gelände.</li>
  <li><strong>Alternative mit Bahnanschluss:</strong> Ist in Laufweite nichts mehr frei, ist ein Hotel an einer direkten Bahnlinie die nächstbeste Wahl.</li>
</ul>
<h2>Hotels nahe Arenen und Messen finden</h2>
<p>Die Seiten zu den Veranstaltungsorten zeigen alle Hotels im Umkreis mit berechneter Gehzeit zum Eingang.</p>
""",
        "quellen": [],
    },
    {
        "slug": "parken-am-flughafen",
        "titel": "Parken am Flughafen im Vergleich",
        "kurz": "Die drei üblichen Möglichkeiten, das Auto während des Urlaubs abzustellen, im Vergleich.",
        "nische": "flughafen",
        "stand": "Dezember 2026",
        "html": """
<p class="lead">Wer mit dem Auto zum Flughafen fährt, hat meist drei Möglichkeiten: das Parkhaus des Flughafens,
ein Hotelpaket mit Parken oder einen Parkservice in der Umgebung. Welche passt, hängt von Reisedauer, Abflugzeit
und Anfahrt ab.</p>
<h2>Parkhaus am Terminal</h2>
<p>Die kürzesten Wege und keine Abhängigkeit von einem Shuttle. Dafür sind die Tagespreise direkt am Terminal oft
am höchsten. Viele Flughäfen bieten günstigere Langzeitparkplätze etwas weiter entfernt und Rabatte bei Buchung im
Voraus.</p>
<h2>Hotelpaket mit Parken</h2>
<p>Übernachtung, Parkplatz für die Reisedauer und Transfer in einem Preis. Besonders sinnvoll bei frühen Flügen und
langer Anfahrt. Mehr dazu im Ratgeber zu Park, Sleep & Fly.</p>
<h2>Parkservice in der Umgebung</h2>
<p>Private Anbieter parken das Auto auf eigenen Flächen in Flughafennähe und bringen die Reisenden per Shuttle zum
Terminal, manche holen das Auto auch direkt am Terminal ab (Valet). Oft günstig bei langen Reisen. Wichtig sind
Bewertungen, Versicherung und die Shuttlezeiten bei der Rückkehr.</p>
<h2>Kurz verglichen</h2>
<table class="vergleich">
  <thead><tr><th>Möglichkeit</th><th>Stärken</th><th>Zu beachten</th></tr></thead>
  <tbody>
    <tr><td>Parkhaus am Terminal</td><td>kürzester Weg, kein Shuttle</td><td>oft teuer bei langen Reisen</td></tr>
    <tr><td>Hotelpaket</td><td>Übernachtung inklusive, entspannter Start</td><td>Parkdauer begrenzt, Shuttlezeiten</td></tr>
    <tr><td>Parkservice</td><td>häufig günstig bei langer Dauer</td><td>Anbieter sorgfältig auswählen</td></tr>
  </tbody>
</table>
""",
        "quellen": [],
    },
    {
        "slug": "wie-wege-berechnet-werden",
        "titel": "Wie die Geh- und Fahrzeiten auf Urlaubshorizont berechnet werden",
        "kurz": "Datenquellen, Rechenweg und Grenzen der angezeigten Wege und Zeiten.",
        "nische": None,
        "stand": "Dezember 2026",
        "html": """
<p class="lead">Jede Finder-Seite zeigt für jedes Hotel, wie lange der Weg zum Terminal, zur Arena oder zur Messe
dauert. Diese Zeiten stammen nicht aus Hotelbeschreibungen, sondern werden aus offenen Kartendaten berechnet.</p>
<h2>Woher die Daten kommen</h2>
<ul>
  <li><strong>Hotels und Gebäude:</strong> OpenStreetMap, eine frei verfügbare Weltkarte, die von Freiwilligen gepflegt wird.</li>
  <li><strong>Wege und Zeiten:</strong> der Routenplaner von routing.openstreetmap.de, einmal für Fußwege und einmal für Autofahrten.</li>
</ul>
<h2>So wird gerechnet</h2>
<ul>
  <li>Ziel ist der <strong>nächstgelegene Eingang</strong> des Gebäudes, soweit er in den Kartendaten eingetragen ist, sonst die Gebäudemitte.</li>
  <li>Für jedes Hotel werden <strong>Fußweg und Autofahrt</strong> berechnet. Ist der Fußweg kürzer als die Autostrecke und dauert höchstens 15 Minuten, steht er an erster Stelle.</li>
  <li>Routen mit großen Umwegen oder unrealistisch langer Dauer, etwa über eine Fähre mit Wartezeit, werden verworfen. Dann steht nur die Luftlinie da.</li>
  <li>Die Daten werden regelmäßig automatisch neu abgerufen. Jede Seite nennt ihren Datenstand.</li>
</ul>
<h2>Grenzen</h2>
<p>Die Zeiten sind Richtwerte. Ampeln, Baustellen, Gedränge nach Veranstaltungen, Gepäck und Verkehr am Abreisetag
sind nicht eingerechnet. Für knappe Termine lohnt sich ein Puffer.</p>
""",
        "quellen": [("OpenStreetMap", "https://www.openstreetmap.org/copyright"),
                    ("routing.openstreetmap.de (FOSSGIS e. V.)", "https://routing.openstreetmap.de/")],
    },
]
