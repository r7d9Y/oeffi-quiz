# Einzelprüfung der Straßenbahnlinien

Geometrie: offizieller Wiener-Linien-Gesamtnetzplan Jänner 2026; Verlängerung der Linie 18 nach dem Plan September 2026. Haltefolgen: häufigstes GTFS-Muster je Richtung am 15.12.2025, mit gezielter Aktualisierung der 18 ab 05.09.2026.

Jede der folgenden Linien wurde als eigene Streckenansicht kontrolliert: Haltefolge beider Richtungen, durchgehende Verbindung auf den Quellkorridoren, Endschleifen und Gewässerquerungen. Gemeinsame Umsteigepunkte dürfen unterschiedliche Gleiszugänge haben. Die U-/S-Bahn-Ansicht ohne Bim verwendet weiter den Schnellverbindungsplan 2025.

Die interaktive Einzelansicht ist nicht eingecheckt. `python3 scripts/render-route-audit.py` erzeugt sie als `public/linienpruefung.html`.

Parallele Gleisspuren aus dem PDF werden für die Quizkarte zu gemeinsamen Mittellinien ausgerichtet. Kleine Importknicke werden entfernt; Bim-Marker sitzen auf ihren Strecken statt neben den ursprünglichen Drucksymbolen. Die Stationssymbole von Aspernstraße, Alaudagasse und Donauspital sind den tatsächlichen U-Bahn-Halten zugeordnet. Der gemeinsame Abschnitt der Linien 30/31 ab Brünner Straße ist gerade.

| Linie | Haltestellen gesamt | Hauptmuster | Ergebnis |
|---|---:|---|---|
| 1 | 30 | Prater, Hauptallee → Stefan-Fadinger-Platz | Haltefolge und Korridor geprüft |
| 10 | 21 | Dornbach → Unter St. Veit, Hummelgasse | Zuordnung Joachimsthalerplatz/Gutraterplatz und Reinlgasse korrigiert |
| 11 | 33 | Otto-Probst-Platz → Kaiserebersdorf, Zinnergasse | Haltefolge und Korridor geprüft |
| 12 | 25 | Hillerstraße → Josefstädter Straße | Haltefolge und Korridor geprüft |
| 18 | 27 | Burggasse Stadthalle → Stadion U, Handelskai | Verlängerung, sieben neue Halte ab Schlachthausgasse und gerichtete Endschleife enthalten |
| 2 | 36 | Dornbach → Friedrich-Engels-Platz | Haltefolge und Korridor geprüft |
| 25 | 20 | Aspern, Oberdorfstraße → Floridsdorf | Kagran–Siebeckstraße–Kagraner Brücke am Ufer; keine Querung der Alten Donau |
| 26 | 25 | Hausfeldstraße → Strebersdorf Meriangasse | Gemeinsamer Korridor mit 27 berücksichtigt |
| 27 | 28 | Aspern Nord → Strebersdorf Meriangasse | Ast Aspern Nord und gemeinsame Strecke mit 26 berücksichtigt |
| 30 | 12 | Floridsdorf → Stammersdorf | Haltefolge und Korridor geprüft |
| 31 | 25 | Schottenring → Stammersdorf | Haltefolge und Korridor geprüft |
| 37 | 15 | Schottentor → Döblinger Bad | Haltefolge und Korridor geprüft |
| 38 | 16 | Schottentor → Grinzing | Haltefolge und Korridor geprüft |
| 40 | 14 | Schottentor → Eckpergasse | Haltefolge und Korridor geprüft |
| 41 | 14 | Schottentor → Pötzleinsdorf | Haltefolge und Korridor geprüft |
| 42 | 11 | Schottentor → Antonigasse | Haltefolge und Korridor geprüft |
| 43 | 15 | Schottentor → Neuwaldegg | Haltefolge und Korridor geprüft |
| 44 | 15 | Schottentor → Maroltingergasse | Haltefolge und Korridor geprüft |
| 46 | 14 | Parlament/Volkstheater → Joachimsthalerplatz | Haltefolge und Korridor geprüft |
| 49 | 24 | Parlament/Volkstheater → Hütteldorf, Bujattigasse | Halte entlang der Hütteldorfer Straße und getrennte Kirchengasse |
| 5 | 25 | Praterstern → Westbahnhof | Haltefolge und Korridor geprüft |
| 52 | 18 | Westbahnhof → Baumgarten | Haltefolge und Korridor geprüft |
| 6 | 18 | Burggasse Stadthalle → Geiereckstraße | Haltefolge und Korridor geprüft |
| 60 | 26 | Westbahnhof → Rodaun | Haltefolge und Korridor geprüft |
| 62 | 28 | Oper/Karlsplatz → Lainz, Wolkersbergenstraße | Haltefolge und Korridor geprüft |
| 71 | 33 | Schottenring → Kaiserebersdorf, Zinnergasse | Haltefolge und Korridor geprüft |
| 9 | 19 | Gersthof, Wallrißstraße → Westbahnhof | Haltefolge und Korridor geprüft |
| BB | 38 | Oper/Karlsplatz → Baden Josefsplatz | Meidling durchgehend; 38 Halte bis Baden; kurzer Auslauf im Modus Wien |
| D | 32 | Absberggasse → Nußdorf, Beethovengang | Haltefolge und Korridor geprüft |
| O | 24 | Raxstraße → Bruno-Marek-Allee | Haltefolge und Korridor geprüft |

## Nachprüfbare Kontrollen

- `npm test`: Standardauswahl, Punkte, Regionsfilter, alle Richtungsfolgen und 18er-Endschleife.
- `python3 scripts/check-layout.py`: alle Stationszentren auf Land, Linienkontakt jedes Markers, Abstand der Symbole, kein Bim-Symbol auf einer U-/S-Bahn-Kapsel, keine Bim-Querung der Alten Donau und gerader Verlauf der 30 ab Brünner Straße. Zusätzlich auf der Karte „Wien und Umland“ und der Buskarte: keine Station im Wasser; auf den Bim-Karten endet keine Linie an einer Zwischenstation.
- `docs/tram-route-audit.json`: jeder Haltestellenabschnitt mit Referenzen auf die importierten Quellkorridore.
- `scripts/reference/vienna-full-plan.json`: überprüfbare Stationsanker, Originalgeometrie der Korridore und Gewässer; keine automatische Verdrängung ins nächste freie Kartenfeld.

## Quellen

- [Gesamtnetzplan Jänner 2026](https://www.wienerlinien.at/documents/2424499/7499660/Tagnetz_2026-01_v1_Website.pdf/b088668c-d079-f7e6-498f-d68433e68e22?t=1768568031637)
- [Gesamtnetzplan September 2026](https://tramwm.wienerlinien.at/documents/11594409/36896905/Gesamtnetzplan_Tag.pdf/a80dd909-430a-fd2d-3d33-0c96497efc04?t=1788513607980)
- [Stadt Wien: Verlängerung der 18 ab 5. September 2026](https://presse.wien.gv.at/presse/2026/08/24/linie-18-ab-5-september-faehrt-die-linie-18-bis-zur-u2-station-stadion)

Die Karte ist eine Quizdarstellung mit bewusst gemischtem Zeitstand, keine aktuelle Betriebsauskunft. Speising und die S80-Verbindung sowie der S7-Flughafenast bleiben aus dem 2025-Quiz erhalten; die Fortsetzung der Badner Bahn außerhalb des Gesamtplans ist schematisch ergänzt.
