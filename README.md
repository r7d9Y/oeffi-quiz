# Öffi-Quiz

Ein Kartenquiz zum öffentlichen Verkehr in ganz Österreich: Eine Station wird genannt, du suchst sie auf der Karte. Mit Karten für Wien, die Ostregion und sechs weitere Bundesländer, gebaut mit Vue 3 und Vite.

**Spielen: https://r7d9y.github.io/oeffi-quiz/**

**Neu hier? → [Anleitung zum lokalen Starten](LOKAL-STARTEN.md)**

```sh
npm ci
npm run dev
```

Die im Terminal angezeigte Adresse im Browser öffnen, normalerweise http://127.0.0.1:5173/. Node.js mit npm wird benötigt; empfohlen ist eine unterstützte LTS-Version. Kein Backend, Benutzerkonto oder API-Schlüssel erforderlich.

## Spielen

- In den Einstellungen oben rechts Gebiet, Netz und Schwierigkeit wählen.
- Karte zoomen und verschieben (am Handy mit zwei Fingern); Stationen antippen, anklicken oder per Tab und Enter auswählen. Liegen Stationen für den Finger zu eng, zoomt der Tipp zuerst hinein.
- **Standard:** 3/2/1/0 Punkte bei 0/1/2/3 oder mehr Fehlversuchen. **Schwierig:** doppelte Punkte, dafür ohne Anzeige der Linien. **Lernmodus:** ohne Punkte.
- Hinweise und Überspringen ergeben keine Punkte.
- **Stationen pro Runde:** alle (Standard), 10, 25 oder 50, zufällig ausgewählt.
- **Fehler üben:** Nach einer Runde lassen sich die Stationen wiederholen, die nicht auf Anhieb gelungen sind.
- Eine angefangene Runde geht nach dem Neuladen weiter. Sie bleibt wie die Einstellungen und Ergebnisse nur lokal im Browser gespeichert.
- **Bestleistungen:** Alle abgeschlossenen Runden werden gespeichert, verglichen wird je Karte, Schwierigkeit und Rundenlänge. Ab 1.100 Runden fallen die 100 schlechtesten weg, die beste Runde jeder Karte bleibt immer.

## Als App

Die Seite lässt sich als App installieren: in Chrome und Edge über „Als App installieren“ in den Einstellungen, am iPhone in Safari über „Teilen“ → „Zum Home-Bildschirm“. Die App lädt alle Karten auf das Gerät und läuft auch ohne Internet. Nach jedem Push auf `main` holt sie sich die neue Version von selbst. Welche gerade läuft, steht in den Einstellungen unter „Quellen und Lizenz“.

## Karten

Anzahl der Stationen je Gebiet und Netz:

| Gebiet | Schnellverbindungen | mit Bims | mit Bussen |
| --- | ---: | ---: | ---: |
| Wien | 142 | 490 | 1.693 |
| Ostregion | 612 | 948 | 10.728 |
| Kärnten | 97 | – | 2.884 |
| Oberösterreich | 272 | 415 | 5.042 |
| Salzburg | 131 | – | 2.395 |
| Steiermark | 210 | 321 | 7.012 |
| Tirol | 115 | 219 | 3.681 |
| Vorarlberg | 40 | – | 1.803 |

- **Wien:** U-Bahn, S-Bahn und Badner Bahn, dazu alle Bims und 119 Stadtbuslinien. Nur hier gibt es auch die **Nachtlinien** (680 Stationen): 32 N-Linien mit U-Bahn, S-Bahn und Badner Bahn.
- **Ostregion:** Wien, Niederösterreich und Burgenland, soweit die Stationen im VOR-Tarifgebiet liegen, mit S-Bahn, Regionalzügen, Wachaubahn, Reblaus-Express, dem Heidenreichsteiner Ast der Waldviertelbahn und auf Wunsch allen Regional- und Stadtbussen.
- **Bundesländer:** alle Bahnhöfe mit ihren Zügen, dazu Bims (Oberösterreich, Steiermark, Tirol), Busse, Bergbahnen und Schiffe. Skilifte fehlen.
- Punkte am Ende einer Linie zeigen, dass sie über den Kartenrand hinaus weiterfährt. Aktuelle Sperren und Umleitungen sind nicht berücksichtigt.
- Auf der Schnellverbindungskarte von Wien hat die Badner Bahn nur die Stationen des offiziellen Plans bis Vösendorf-Siebenhirten, auf den anderen Karten alle.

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
- `src/domain/`: Quizregeln, Netzvalidierung, Filter, Aufbau der Netze und Speicherung.
- `src/sw.js`: Service Worker für Offline-Betrieb und Updates; `vite.config.js` trägt beim Build die Dateinamen ein.
- `src/data/networks/`: Netzpakete mit Stationen, Linien und Kartengeometrie.
- `src/data/extensions/`: Bims, Busse und Nachtlinien für Wien, Busse der Ostregion.
- `src/data/lands/`: Karten der Bundesländer.
- `src/data/catalog.js`: registrierte Netze; bis auf die Startkarte von Wien werden alle erst bei Auswahl geladen.
- `scripts/`: Datenimport, Kartengeneratoren und Prüfwerkzeuge; `build-images.py` zeichnet App-Symbole und Vorschaubild.
- `tests/`: automatisierte Tests.
- `docs/`: Quellen, Datenstände und technische Erläuterungen.

## Quellen und Erweiterungen

- [Regionales Bahnnetz und Erzeugung](docs/OSTREGION.md)
- [Ostregion mit allen Bussen](docs/OSTREGION-BUSSE.md)
- [Karten der Bundesländer](docs/BUNDESLAENDER.md)
- [Wiener Schnellverbindungsplan für 2025](docs/VIENNA-2025.md)
- [Straßenbahn-Linienprüfung und Quellen](docs/BIM-LINIENPRUEFUNG.md)
- [Wiener Stadtbuslinien: Quellen und Erzeugung](docs/BUSLINIEN.md)
- [Wiener Nachtlinien](docs/NACHTLINIEN.md)
- [Datenmodell für zusätzliche Verkehrsmittel und Regionen](docs/NETWORKS.md)

Das Quiz stellt ein schematisches Netz dar, keine Live-Fahrplanauskunft. Datenstand:

- **Wien:** Schnellverbindungsplan für 2025, ergänzt um Lina-Loos-Platz und die S1 bis Liesing nach dem Plan vom September 2026; Stadtbusse und Nachtlinien nach den Gesamtnetzplänen vom September 2026 und dem Fahrplan vom Jänner 2027.
- **Bahn in der Ostregion:** VOR-Plan mit Aufdruck Jänner 2026 und ÖBB-Haltemuster aus dem Jahresdatensatz 2026; Ausflugsbahnen nach den VOR-Fahrplandaten für 2027.
- **Regionalbusse der Ostregion und alle Bundesländer:** Fahrplandaten der Mobilitätsverbünde für 2027.

Die Kartendaten aktualisieren sich nicht von selbst; nach einem Fahrplanwechsel müssen die Daten neu eingelesen werden. Details und Quellenangaben stehen in den verlinkten Dokumenten.

Die mitgelieferte `package-lock.json` hält die Abhängigkeiten für eine reproduzierbare Installation fest. `node_modules` wird durch `npm ci` lokal erzeugt.

## Veröffentlichung

Jeder Push auf `main` wird getestet, gebaut und über GitHub Pages veröffentlicht (`.github/workflows/deployment.yml`).

## Copyright und Lizenz

Ursprüngliches Projekt: Copyright © 2026 Mathias Fontain, [fontainm/ubahnquiz](https://github.com/fontainm/ubahnquiz).
Öffi-Quiz ist eine stark veränderte Version davon (seit September 2026, r7d9Y): neue Oberfläche und Quizlogik, S-Bahn, Straßenbahnen, Busse, Nachtlinien und Badner Bahn, die gesamte Ostregion sowie Karten für sechs weitere Bundesländer.

Der Code steht unter der GNU General Public License v3, siehe [LICENSE](LICENSE).

Daten (bearbeitet, vereinfacht und schematisiert):

- Haltestellen und Haltefolgen der Wiener Straßenbahnen, Stadtbusse und Nachtlinien und der Badner Bahn: Datenquelle Stadt Wien – Wiener Linien und Wiener Lokalbahnen, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de).
- Haltestellen und Haltefolgen der Bahn in der Ostregion: [ÖBB Sollfahrplan GTFS](https://data.oebb.at/de/datensaetze~soll-fahrplan-gtfs~), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de).
- Regionalbusse der Ostregion sowie Züge, Bims und Busse der Bundesländer: Datenquelle Mobilitätsverbünde Österreich OG – [data.mobilitaetsverbuende.at](https://data.mobilitaetsverbuende.at/).
- Gewässer, Landesgrenzen, Walserbus sowie die meisten Bergbahnen, Schiffe und Museumsbahnen: [© OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright), ODbL. Einzelne Quellen stehen in `scripts/land/special/`.
- Schiffe ab Bregenz: Schiffsfahrplan Bodensee 2026.
- Die schematische Anordnung orientiert sich an den Netzplänen von Wiener Linien (© Wiener Linien) und VOR. Diese Pläne sind nicht Teil der GPL-Lizenz.

Inoffizielles Projekt ohne Verbindung zu Mathias Fontain, Wiener Linien, Wiener Lokalbahnen, ÖBB, VOR oder den anderen Verkehrsverbünden.
