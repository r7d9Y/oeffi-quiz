# Wiener Nachtlinien

Die Option „Nachtlinien“ hat ein eigenes Netz (`src/data/extensions/vienna-night.json`): die 32 N-Linien samt Rufbussen und dazu U-Bahn, S-Bahn und Badner Bahn, wie sie in den Nächten vor Samstagen, Sonntagen und Feiertagen fahren.

## Quellen

- Anordnung: Gesamtnetzplan Nacht der Wiener Linien, Datenstand September 2026 (© Wiener Linien). Die PDF gehört nicht ins Repository, ihre Prüfsumme steht in der Netzdatei.
- Haltestellen und Haltefolgen der N-Linien: [GTFS der Wiener Linien](https://www.wienerlinien.at/ogd_realtime/doku/ogd/gtfs/gtfs.zip), Datenquelle Stadt Wien – Wiener Linien, CC BY 4.0, Betriebstage 19.1.2027 (Dienstag) und 23.1.2027 (Samstag).

## Erzeugung

```sh
pip install pymupdf shapely
python3 scripts/import-vienna-night.py Gesamtnetzplan_Nacht.pdf gtfs.zip
```

`scripts/plan_drawing.py` liest den Plan wie bei den [Stadtbussen](BUSLINIEN.md). Die Farben der Busse folgen dem Plan: Dunkelblau jede Nacht, Hellblau Montag bis Freitag, Rosa Samstag, Sonntag und Feiertag. `scripts/reference/vienna-night.json` enthält die händisch geprüften Ausnahmen und die nachts fahrenden S-Bahn-Linien.

Im Plan eingezeichnete Sperren werden ignoriert: Stammstrecke und Verbindungsbahn sind durchgehend gezeichnet. Die S7 fährt im Plan wegen der Sperre über den Hauptbahnhof; hier folgt sie ihrer normalen Strecke über Rennweg und St. Marx, wie sie der Tagesplan zeigt (`diverted`). Punkte zeigen, wo Züge über den Kartenrand hinaus weiterfahren (`lineEnds`). Zwei Halte aus dem Fahrplan fehlen, weil der Plan sie nicht zeigt (`notInPlan`).
