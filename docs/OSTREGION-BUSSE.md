# Ostregion mit allen Bussen

Die Auswahl „Ostregion · Schnellverbindungen/Bims/Busse“ zeigt alle Haltestellen auf einer Karte: 8.583 Halte der Regional- und Stadtbusse, 430 Bahnhöfe und Badner-Bahn-Stationen außerhalb Wiens und die 1.693 Stationen der Wiener Buskarte.

## Quellen

- [Fahrplandaten der Mobilitätsverbünde Österreich](https://data.mobilitaetsverbuende.at/) für 2027: VOR-Busse (alle Fahrten des Jahres) und Bahnhöfe. Der Download braucht ein Konto; die beiden ZIP-Dateien liegen nur lokal im Projektordner.
- [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL): Donau, March, Thaya, Neusiedler See; Enns, Ybbs, Traisen, Kamp und Leitha (`scripts/land/rivers.json`, eingezeichnet von `scripts/region/rivers.py`).

Anrufsammeltaxis, Schienenersatz und die neun Halte der Linien B1 und B2 in Graz sind nicht enthalten. Abkürzungen im Fahrplan werden ausgeschrieben („Abzw.“ → „Abzweigung“, „Weiden/See“ → „Weiden am See“).

## Erzeugung

```sh
python3 scripts/build-region-map.py
```

Braucht numpy, scipy, shapely und g++ und dauert einige Minuten. Die Schritte liegen in `scripts/region/`:

1. `timetable.py` liest alle Fahrten, `graph.py` verfolgt jede Linie entlang ihres echten Wegs und verbindet alle Halte, an denen sie vorbeikommt.
2. `names.py` schreibt Namen aus und legt Bushalte mit Bahnhöfen und mit den Stationen der Wiener Karte zusammen.
3. `network.py` entfernt Expressverbindungen, die nur Zwischenhalte überspringen, und ordnet alles um die unveränderte Wiener Karte an. `spread.py` zieht dichte Orte auseinander und begradigt die Flüsse.
4. `layout.cpp` bringt die Strecken in waagrechte, senkrechte und 45-Grad-Richtung (simuliertes Abkühlen in Kacheln).
5. `pack.py` löst letzte Konflikte (`tidy.py`), zeichnet die Fortsetzungen über die Region hinaus (`exits.py`), legt S-Bahn, REX, CJX und R nebeneinander (`lanes.py`), trennt die Straßen der Stadtbusse von jenen der dunkleren Regionalbusse (`towns.py`) und schreibt `src/data/extensions/region-buses.json`.

`tests/region.test.js` prüft: Alle Halte sind da, haben volle Namen und mindestens eine Linie; keine Strecke läuft schräg oder durch einen fremden Halt; kein Halt liegt im Wasser; keine Bahnlinie hat eine Lücke.

## Darstellung

Über 10.000 Halte einzeln zu zeichnen wäre zu langsam. `TransitMap.vue` zeichnet deshalb nur den sichtbaren Ausschnitt, aus der Ferne als einfache Punkte und erst aus der Nähe als einzelne Symbole. Ein Klick in der Übersicht zoomt heran.
