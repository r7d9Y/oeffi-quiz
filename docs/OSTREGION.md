# Wien und Umland

Die regionale Auswahl enthält das Bahnnetz Wien, Niederösterreich und Burgenland mit den grenzüberschreitenden Endpunkten des VOR-Plans. U-Bahn, S-Bahn, R, REX, CJX und die vollständige Badner Bahn gehören zur Standardauswahl; die Wiener Straßenbahnen sind optional. Die Auswahl „Wien“ verwendet weiterhin die bisherige Stadtkarte.

## Quellen und zeitliche Einordnung

- [VOR Bahnnetz Wien – Niederösterreich – Burgenland](https://www.vor.at/fileadmin/CONTENT/Downloads/Plaene/Bahnnetz_Plaene/SCHIENENNETZ_W-N-B_2025_1195x850mm_RZ.pdf): Aufdruck **Stand Jänner 2026**, trotz Dateiname 2025. Begrenzung des dargestellten Netzes und schematische äußere Anordnung.
- [ÖBB Sollfahrplan GTFS](https://data.oebb.at/de/datensaetze~soll-fahrplan-gtfs~): Jahresdatensatz 2026, Gültigkeit 14.12.2025–12.12.2026, CC BY 4.0. Stationsnamen und geordnete Haltemuster. Varianten werden vereinigt; die Karte ist kein tagesaktueller Fahrplan.
- [Mariazellerbahn](https://www.mariazellerbahn.at/) und [Citybahn Waidhofen](https://www.citybahn.at/): ergänzte Privatbahnabschnitte, zusammen mit dem VOR-Plan.
- Wiener Lokalbahn und Stadtkarte: siehe bestehende Quellen in `VIENNA-2025.md` und `BIM-LINIENPRUEFUNG.md`.

## Daten und Erzeugung

`scripts/reference/ostregion/gtfs-candidates.json` enthält die ausgewählten GTFS-Haltemuster. `plan-stations.json` enthält geprüfte Zuordnungen von Stationsnamen zu Symbolen des VOR-Plans. `supplement.json` ergänzt Privatbahnen, Grenzabschnitte und Badner-Bahn-Anker.

```sh
python3 scripts/build-ostregion.py
npm test
npm run validate:data
npm run build
```

Der Generator erzeugt `src/data/networks/ostregion.json` und die Linienübersicht `ostregion-audit.json`. Express-Verbindungen werden entlang gemeinsamer Abschnitte geführt, damit ausgelassene Halte keine diagonalen Abkürzungen erzeugen.

`scripts/ostregion_geometry.py` vereinfacht zusammenhängende äußere Strecken und projiziert ihre Stationsmarker auf dieselbe Geometrie. So erzeugen versetzte Symbole paralleler Gleise im Ausgangsplan keine kleinen Zickzackstücke. Die Reihenfolge südlich von Baden, die Anschlüsse bei Süßenbrunn/Gerasdorf, Purkersdorf und Flughafen sind ausdrücklich korrigiert. Alte solide Fortsetzungsstummel werden an den Anschlüssen durch Linien bis zur tatsächlichen Grenzstation ersetzt. Die Wiener Stationspositionen und Umsteigesymbole bleiben erhalten.

Die Regressionstests prüfen Netzvalidität, regionale Endpunkte, optionale Straßenbahnen, sämtliche neuen Stationsanschlüsse, Markerabstände, die südliche Stationsreihenfolge und die geraden Übergänge ins Umland.
