# Öffi-Quiz

Ein Kartenquiz für Wien und das Umland, gebaut mit Vue 3 und Vite.

**Spielen: https://r7d9y.github.io/oeffi-quiz/**

**Neu hier? → [Anleitung zum lokalen Starten](LOKAL-STARTEN.md)**

```sh
npm ci
npm run dev
```

Die im Terminal angezeigte Adresse im Browser öffnen, normalerweise http://127.0.0.1:5173/. Node.js mit npm wird benötigt; empfohlen ist eine unterstützte LTS-Version. Kein Backend, Benutzerkonto oder API-Schlüssel erforderlich.

## Spielen

- **Gebiet:** Wien, Ostregion (laut VOR-Bahnnetzplan, nur Stationen im VOR-Tarifgebiet) oder eines der Bundesländer Kärnten, Oberösterreich, Salzburg, Steiermark, Tirol und Vorarlberg.
- **Netz:** Schnellverbindungen, Schnellverbindungen/Bims oder Schnellverbindungen/Bims/Busse (in Wien mit allen 119 Stadtbuslinien, in der Ostregion mit allen rund 10.700 Haltestellen auf einer Karte), oder nur in Wien die Nachtlinien (32 N-Linien, U-Bahn, S-Bahn und Badner Bahn). Die Badner Bahn gehört zu den Schnellverbindungen (auf der Schnellverbindungskarte von Wien mit den Stationen des offiziellen Plans bis Vösendorf-Siebenhirten, sonst mit allen), im Umland auch die Regionalzüge. In den Bundesländern gibt es alle Züge oder alle Züge und Busse, in Oberösterreich, der Steiermark und Tirol dazwischen auch die Bims.
- Karte zoomen und verschieben (am Handy mit zwei Fingern); Stationen antippen, anklicken oder per Tab und Enter auswählen. Liegen Stationen für den Finger zu eng, zoomt der Tipp zuerst hinein.
- Standard: 3/2/1/0 Punkte bei 0/1/2/3 oder mehr Fehlversuchen. Schwer: doppelte Punkte. Lernen: ohne Punkte.
- Hinweise und Überspringen ergeben keine Punkte. Einstellungen und die letzten 20 abgeschlossenen Runden bleiben lokal im Browser gespeichert.

## Prüfen und bauen

```sh
npm test
npm run validate:data
npm run build
npm run preview
```

Der Build liegt anschließend in `dist`. Für Änderungen an den Netzwerkdaten stehen Python-Generatoren bereit; Python ist zum normalen Spielen nicht nötig.

## Projektstruktur

- `src/App.vue`: Spieloberfläche, Einstellungen und Ergebnisse.
- `src/components/TransitMap.vue`: SVG-Karte, Zoom und Stationsauswahl.
- `src/domain/viewport.js`: Kartenausschnitt, Zoomgrenzen und Tipp-Erkennung.
- `src/domain/`: Quizregeln, Netzvalidierung, Filter und Speicherung.
- `src/data/networks/`: Netzpakete mit Stationen, Linien und Kartengeometrie.
- `src/data/catalog.js`: registrierte Netze.
- `scripts/`: Datenimport, Kartengeneratoren und Prüfwerkzeuge.
- `tests/`: automatisierte Tests.
- `docs/`: Quellen, Datenstände und technische Erläuterungen.

## Quellen und Erweiterungen

- [Regionales Bahnnetz und Erzeugung](docs/OSTREGION.md)
- [Ostregion mit allen Bussen](docs/OSTREGION-BUSSE.md)
- [Karten der Bundesländer](docs/BUNDESLAENDER.md)
- [Wiener Schnellverbindungsplan für 2025](docs/VIENNA-2025.md)
- [Straßenbahn-Linienprüfung und Quellen](docs/BIM-LINIENPRUEFUNG.md)
- [Wiener Stadtbuslinien: Quellen und Erzeugung](docs/BUSLINIEN.md)
- [Datenmodell für zusätzliche Verkehrsmittel und Regionen](docs/NETWORKS.md)

Das Quiz stellt ein schematisches Netz dar, keine Live-Fahrplanauskunft. Die Stadtkarte basiert auf dem Plan für 2025 (ergänzt um Lina-Loos-Platz und die S1 bis Liesing nach dem Plan vom September 2026); das Umland verwendet den VOR-Plan mit Aufdruck Jänner 2026 und ÖBB-Haltemuster aus dem Jahresdatensatz 2026. Details und Quellenangaben stehen in den verlinkten Dokumenten.

Die mitgelieferte `package-lock.json` hält die Abhängigkeiten für eine reproduzierbare Installation fest. `node_modules` wird durch `npm ci` lokal erzeugt.

## Veröffentlichung

Jeder Push auf `main` wird getestet, gebaut und über GitHub Pages veröffentlicht (`.github/workflows/deployment.yml`).

## Copyright und Lizenz

Ursprüngliches Projekt: Copyright © 2026 Mathias Fontain, [fontainm/ubahnquiz](https://github.com/fontainm/ubahnquiz).
Öffi-Quiz ist eine stark veränderte Version davon (seit September 2026, r7d9Y): neue Oberfläche und Quizlogik, S-Bahn, Straßenbahnen, Stadtbusse, Badner Bahn und Regionalzüge der Ostregion.

Der Code steht unter der GNU General Public License v3, siehe [LICENSE](LICENSE).

Daten (bearbeitet, vereinfacht und schematisiert):

- Haltestellen und Haltefolgen der Straßenbahnen, der Stadtbusse und der Badner Bahn: Datenquelle Stadt Wien – Wiener Linien und Wiener Lokalbahnen, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de).
- Haltestellen und Haltefolgen der Bahn: [ÖBB Sollfahrplan GTFS](https://data.oebb.at/de/datensaetze~soll-fahrplan-gtfs~), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de).
- Die schematische Anordnung orientiert sich an den Netzplänen von Wiener Linien (© Wiener Linien) und VOR. Diese Pläne sind nicht Teil der GPL-Lizenz.

Inoffizielles Projekt ohne Verbindung zu Mathias Fontain, Wiener Linien, Wiener Lokalbahnen, ÖBB oder VOR.
