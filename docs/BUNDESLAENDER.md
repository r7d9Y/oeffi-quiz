# Karten der Bundesländer

`src/data/lands/<land>.json` enthält je Bundesland zwei Karten: `rapid` (alle Bahnhöfe) und `buses` (Bahnhöfe und alle Bushaltestellen).

```bash
python3 scripts/build-land.py vorarlberg
```

Mit `--rail` oder `--buses` wird nur eine der beiden Karten neu gerechnet, mit `--draw` bleibt die Lage der Haltestellen und nur die Linien werden neu gezeichnet. Ein voller Lauf dauert rund zehn Minuten, weil mehrere Varianten gerechnet werden und die beste gewinnt. Zwischenergebnisse liegen in `tmp/land/<land>/`.

Benötigt werden Python mit numpy, scipy und shapely, g++ und im Projektordner die Fahrplandaten der [Mobilitätsverbünde](https://data.mobilitaetsverbuende.at/): der Datensatz des Verbunds und jener der Eisenbahnen (`*_gtfs_evu_*.zip`). Grenze und Gewässer kommen von OpenStreetMap und werden beim ersten Lauf geladen.

## Regeln

- Gezeigt werden alle Haltestellen innerhalb des Bundeslands, die eine Linie im Fahrplan anfährt. Wo eine Linie die Grenze überschreitet, deuten Punkte an, dass sie weiterfährt.
- S, REX, R und Fernzüge liegen nebeneinander. Fernzüge erscheinen nur dort, wo kein Nahverkehrszug fährt.
- Eine Bushaltestelle am Bahnhof und der Bahnhof sind eine Station.
- Stadtbusse sind heller als Regionalbusse; welche Betreiber dazu zählen, steht in der Konfiguration.
- Namen werden ausgeschrieben.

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
