# Ostregion

Die regionale Auswahl enthält das Bahnnetz Wien, Niederösterreich und Burgenland, so weit VOR-Tickets gelten. Stationen, die der VOR-Plan grau als „Weiterführender Streckenverlauf“ zeigt (etwa Bratislava, Znojmo, Hegyeshalom), und die dort nicht eingezeichneten Linzer Vororte sind über `outsideVor` in `supplement.json` ausgeschlossen. Linz Hbf, Enns, Steyr, Garsten, Sopron und Deutschkreutz sind im Plan regulär enthalten. U-Bahn, S-Bahn, R, REX, CJX und die vollständige Badner Bahn gehören zur Standardauswahl; die Wiener Straßenbahnen sind optional. Die Auswahl „Wien“ verwendet weiterhin die bisherige Stadtkarte.

## Quellen und zeitliche Einordnung

- [VOR Bahnnetz Wien – Niederösterreich – Burgenland](https://www.vor.at/fileadmin/CONTENT/Downloads/Plaene/Bahnnetz_Plaene/SCHIENENNETZ_W-N-B_2025_1195x850mm_RZ.pdf): Aufdruck **Stand Jänner 2026**, trotz Dateiname 2025. Begrenzung des dargestellten Netzes und schematische äußere Anordnung.
- [ÖBB Sollfahrplan GTFS](https://data.oebb.at/de/datensaetze~soll-fahrplan-gtfs~): Jahresdatensatz 2026, Gültigkeit 14.12.2025–12.12.2026, CC BY 4.0. Stationsnamen und geordnete Haltemuster. Varianten werden vereinigt; die Karte ist kein tagesaktueller Fahrplan.
- [Mariazellerbahn](https://www.mariazellerbahn.at/) und [Citybahn Waidhofen](https://www.citybahn.at/): ergänzte Privatbahnabschnitte, zusammen mit dem VOR-Plan.
- [Wiener-Linien-Gesamtnetzplan](https://www.wienerlinien.at/documents/11594409/36896905/Gesamtnetzplan_Tag.pdf/a80dd909-430a-fd2d-3d33-0c96497efc04): Vorbild für die Darstellung der Straßenbahnen.
- Wiener Lokalbahn und Stadtkarte: siehe bestehende Quellen in `VIENNA-2025.md` und `BIM-LINIENPRUEFUNG.md`.

## Daten und Erzeugung

`scripts/reference/ostregion/gtfs-candidates.json` enthält die ausgewählten GTFS-Haltemuster. `plan-stations.json` enthält geprüfte Zuordnungen von Stationsnamen zu Symbolen des VOR-Plans. `supplement.json` ergänzt Privatbahnen und Planstationen.

```sh
python3 scripts/build-ostregion.py
npm test
npm run validate:data
npm run build
```

Sperren und Umleitungen sind bewusst nicht abgebildet. `scripts/import-regular-service.py` wertet den Zeitraum 15.12.2025–31.1.2026 vor den im VOR-Plan genannten Sperren aus und schreibt nach `irregular-stops.json`, welche Halte eine Linie mit weniger als 10 % ihrer Züge bedient. Der Generator lässt diese Zuordnungen weg, sofern keine andere Linie dort hält. In Wien legt der Schnellverbindungsplan die Halte der S-Bahn und des REX7 fest; Ausnahmen laut VOR-Plan stehen in `planStops`.

Der Generator erzeugt `src/data/networks/ostregion.json` und die Linienübersicht `ostregion-audit.json`. Er braucht wegen der Bim-Anordnung knapp eine Minute.

## Aufbau der Karte

- `scripts/vor_plan.py` beschreibt jede Strecke des VOR-Plans: Stationen in ihrer Reihenfolge, Achse und parallele Spuren (S-Bahn blau, R hellgrau, REX dunkelgrau, CJX violett). Koordinaten sind jene des Plans.
- `plan-symbols.json` enthält Lage und Größe der Stationssymbole. `scripts/vor_layout.py` ordnet sie den Namen entlang der Strecke zu und bricht ab, wenn Anzahl oder Reihenfolge nicht passen, ein Symbol doppelt vergeben wird oder übrig bleibt.
- Jedes Haltemuster wird entlang dieser Strecken verfolgt. Ausgelassene Halte erzeugen dadurch keine Abkürzungen.
- `planAdditions` in `supplement.json` ergänzt Stationen, die der Plan zeigt, der Fahrplandatensatz aber nicht (Himberg, Neufeld, Müllendorf, Draßburg, Baumgarten) oder nur unter anderen Linien führt (St. Pantaleon).
- Wachaubahn, Reblaus-Express und der Ast Alt-Nagelberg–Heidenreichstein der Waldviertelbahn stehen nicht im VOR-Plan. Ihre Halte (VOR-Fahrplandaten 2027) sind in `supplement.json` ergänzt, ihre Lage ist in `vor_plan.py` frei gewählt.
- `scripts/tram_layout_regional.py` ordnet die Straßenbahnen im Stil des Wiener-Linien-Gesamtnetzplans an: waagrecht, senkrecht oder in 45 Grad, gemeinsame Strecken nebeneinander. `scripts/tram_warp.py` liefert dafür die Ausgangslage.
- `python3 scripts/check-parallel.py` prüft, dass keine Straßenbahn unter einer parallelen U-Bahn, S-Bahn oder der Badner Bahn verschwindet.

Die Regressionstests prüfen Netzvalidität, Endpunkte, Stationsreihenfolge, Spurabstände, Lage jeder Station auf ihrer Strecke und Symbolabstände.

## Donaukanal und Bims

Der VOR-Plan enthält keine Bims, sein Donaukanal liegt deshalb quer über ihren Haltestellen. `build-ostregion.py` zeichnet den Kanal daher als eigene Linie (`CANAL`) neben der U4. Haltestellen direkt am Ufer oder an der Bahn stehen in `AT`, Linienwege mit fester Führung in `VIA` (beides in `tram_layout_regional.py`). `scripts/check-layout.py` prüft das Ergebnis.
