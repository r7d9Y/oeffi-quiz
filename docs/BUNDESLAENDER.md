# Karten der Bundesländer

`src/data/lands/<land>.json` enthält je Bundesland die Karten `rapid` (alle Bahnhöfe), `trams` (dazu Bims, Bergbahnen und Schiffe, nur wo es Bims gibt) und `buses` (alles samt Bushaltestellen).

```bash
python3 scripts/build-land.py vorarlberg
```

Mit `--rail`, `--trams` oder `--buses` wird nur diese Karte neu gerechnet, mit `--draw` bleibt die Lage der Haltestellen und nur die Linien werden neu gezeichnet. Ein voller Lauf dauert rund zehn Minuten, weil mehrere Varianten gerechnet werden und die beste gewinnt. Zwischenergebnisse liegen in `tmp/land/<land>/`.

Benötigt werden Python mit numpy, scipy und shapely, g++ und im Projektordner die Fahrplandaten der [Mobilitätsverbünde](https://data.mobilitaetsverbuende.at/): der Datensatz des Verbunds und jener der Eisenbahnen (`*_gtfs_evu_*.zip`). Grenze und Gewässer kommen von OpenStreetMap und werden beim ersten Lauf geladen.

## Regeln

- Gezeigt werden alle Haltestellen innerhalb des Bundeslands, die eine Linie im Fahrplan anfährt. Wo eine Linie die Grenze überschreitet, deuten Punkte an, dass sie weiterfährt.
- S, REX, R und Fernzüge liegen nebeneinander. Fernzüge erscheinen nur dort, wo kein Nahverkehrszug fährt.
- Eine Bushaltestelle am Bahnhof und der Bahnhof sind eine Station.
- Stadtbusse sind heller als Regionalbusse; welche Betreiber dazu zählen, steht in der Konfiguration.
- Namen werden ausgeschrieben.
- Bims, Bergbahnen und Schiffe liegen neben Bahn und Bus. Skilifte fehlen.

## Ergänzungen zum Fahrplan

`scripts/land/special/<land>.json` enthält Bergbahnen und Schiffe mit Stationen und Quelle. Buslinien, die kein Verbund veröffentlicht, stehen in einer eigenen Datei und werden mit `osm_lines` eingebunden, bisher der Walserbus im Kleinwalsertal (OpenStreetMap). Liegt ein Halt jenseits der Grenze, geht die Linie dort gepunktet weiter.

Pöstlingbergbahn und Museumstramway haben dort die Art `tram` und sind rot wie die anderen Bims. Museumsbahnen haben dort die Art `train` und werden wie Regionalzüge gezeichnet. Bahnhöfe, die der Fahrplan wegen einer Sperre auslässt, stehen in `config.py` unter `rail_add`, zum Beispiel Mittersill–Krimml.

Führt der Fahrplan eine Bim als Bahn, bekommt sie in `config.py` unter `rail_gtfs` die Art `T`, bisher die Traunseetram in Gmunden. Sie ist dann rot und fehlt auf der Karte `rapid`.

Führt der Fahrplan mehrere Orte als eine Haltestelle, trennt sie `platforms` in `config.py` nach Steigen, zum Beispiel die drei Halte am Pichlinger See in Linz.

## Ein weiteres Bundesland

1. In `scripts/land/config.py` einen Eintrag anlegen: Datensatz, Grenze, Gewässer, Stadtbus-Betreiber und Abkürzungen, die sich nicht von selbst auflösen lassen.
2. `python3 scripts/build-land.py <land>` ausführen.
3. Das Land in `LANDS` (`src/data/catalog.js`) und in `tests/lands.test.js` eintragen.

## Aufbau

| Datei | Aufgabe |
| --- | --- |
| `scripts/land/data.py` | Fahrpläne, Grenze und Gewässer lesen; Linien an der Grenze abschneiden |
| `scripts/land/layout.py` | Städte entzerren, auf 45°-Winkel bringen (rechnet mit `scripts/region/layout.cpp`) |
| `scripts/region/lanes.py`, `towns.py`, `tidy.py`, `exits.py` | gemeinsam mit der Ostregion: Gleise nebeneinander, Stadtbusse, letzte Konflikte, Andeutungen am Rand |
| `src/domain/lands.js` | macht daraus das Netz für das Quiz |

## Seen und Nebenflüsse

`river` in `config.py` ist der Hauptfluss, er wird mit den Haltestellen angeordnet. Seen (`scripts/land/lakes.json`) und Nebenflüsse (`rivers` in `config.py`, Verläufe in `scripts/land/rivers.json`) werden erst danach gezeichnet: Sie folgen den Haltestellen in ihrer Nähe und halten zu jeder Abstand. Schiffe fahren am Ufer entlang. Nebenflüsse sind weniger als ein Drittel so breit wie der Hauptfluss. Findet ein See an seiner Stelle keinen Platz, sucht er sich in der Nähe einen, auf derselben Seite des Hauptflusses. Alle Umrisse stammen aus OpenStreetMap.

`--draw` übernimmt die gespeicherte Anordnung nur, wenn sie zu den heutigen Haltestellen passt (`tmp/land/<land>/*.names`); sonst wird neu angeordnet.
