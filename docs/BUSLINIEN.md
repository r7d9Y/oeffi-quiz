# Wiener Stadtbuslinien

Die Option „Schnellverbindungen/Bims/Busse“ gibt es nur für das Gebiet Wien. Sie ergänzt 119 Tageslinien (A und B) und rund 1.200 zusätzliche Haltestellen. Rufbusse ohne Fahrplandaten und der Friedhofsbus fehlen; die Nachtlinien haben eine [eigene Karte](NACHTLINIEN.md).

## Quellen

- Haltestellen und Haltefolgen: [GTFS der Wiener Linien](https://www.wienerlinien.at/ogd_realtime/doku/ogd/gtfs/gtfs.zip), Datenquelle Stadt Wien – Wiener Linien, CC BY 4.0, Betriebstag 19.1.2027.
- Anordnung: Gesamtnetzplan Tag der Wiener Linien, Datenstand September 2026 (© Wiener Linien). Die Prüfsummen beider Dateien stehen in `src/data/extensions/vienna-buses.json`.

## Erzeugung

```sh
pip install pymupdf shapely
python3 scripts/import-vienna-buses.py Gesamtnetzplan_Tag.pdf gtfs.zip
```

Das Skript (etwa eine halbe bis zwei Minuten) liest die Vektorformen des Plans: Linienzüge werden zu Mittellinien, gestrichelte und gepunktete zu durchgehenden Linien, Haltestellensymbole zu Stationen. Für die Namen verfolgt es jede Linie in Fahrtrichtung durch die Zeichnung und vergleicht die abgekürzten Beschriftungen. Je Richtung zählen die häufigste Haltefolge und alle weiteren mit mindestens 12 % der Fahrten.

`scripts/reference/vienna-buses.json` enthält die händisch geprüften Ausnahmen:

- `sameStop`: Fahrplannamen, die als eine Station gelten; `existingStops`: Namen vorhandener Stationen; `planLabels`: abweichende Schreibweisen im Plan.
- `symbolOwners`, `splitSymbols`: Zuordnung mehrdeutiger Symbole.
- `handPlaced`: Haltestellen, die der Plan nicht zeigt (Citybusse 1A, 2A, 3A, Rufbusse 44B und 49B, Wildgarten). Sie liegen in der richtigen Reihenfolge auf ihrer Linie, die genaue Stelle ist geschätzt.

Aktuelle Sperren im Plan werden ignoriert: U- und S-Bahn behalten die Führung der Bim-Karte.

## In der App

`extendWithBuses` baut daraus ein eigenes Netz mit eigener Karte (`map.dense`), die anderen Netze bleiben unverändert. Die Daten werden erst geladen, wenn jemand die Option wählt. `positions[id].also` nennt weitere Symbole derselben Station, die ebenfalls angetippt werden können.
