# Stadtbusse außerhalb Wiens

14 Städte in Niederösterreich und im Burgenland haben eine eigene Karte (`src/data/towns/`). Die Anordnung ist selbst berechnet und keinem gedruckten Plan nachgezeichnet.

## Quellen

- Linienwege, Haltestellen, Lage der Bahnhöfe und Flüsse: © OpenStreetMap-Mitwirkende, [ODbL](https://www.openstreetmap.org/copyright), Stand 27.12.2026. Das gilt auch für die daraus abgeleiteten Dateien in `scripts/reference/schematic/` und `src/data/towns/`.
- Bahnlinien: `ostregion.json`.

## Erzeugung

```sh
python3 scripts/import-town-buses.py routes.json rivers.json stations.json
node scripts/build-schematic-maps.mjs            # oder nur einzelne: … krems baden
node scripts/build-schematic-maps.mjs --search   # nach neuen Daten: mehrere Varianten je Karte probieren (einige Minuten)
```

`import-town-buses.py` schreibt eine kompakte Netzbeschreibung nach `scripts/reference/schematic/`, `build-schematic-maps.mjs` berechnet daraus mit `schematic-layout.mjs` die Karte und legt die Bahn mit `schematic-rail.mjs` um fremde Haltestellen herum (nur waagrechte, senkrechte und 45-Grad-Strecken, parallele Linien nebeneinander). Das Ergebnis ist bei gleichen Eingaben immer gleich; die beste Variante je Karte steht in `scripts/reference/schematic-seeds.json`. In Wiener Neustadt zählen nur Fahrten über mindestens 60 % des Linienwegs, sonst überwiegen Schul- und Einschubkurse.

Die drei Eingabedateien sind Antworten der Overpass API:

```
[out:json][timeout:80];
(area["ISO3166-2"="AT-3"];area["ISO3166-2"="AT-1"];)->.a;
relation["type"="route"]["route"="bus"]["name"~"^(LUP |Stadtbus |Citybus |Stadtverkehr |Mattersburger Autobus )"](area.a)->.r;
.r out body;
node(r.r); out body;
way(r.r); out geom;
```

```
[out:json][timeout:80];
(area["ISO3166-2"="AT-3"];area["ISO3166-2"="AT-1"];)->.a;
relation["type"="route"]["route"="bus"]["name"~"^(LUP |Stadtbus |Citybus |Stadtverkehr |Mattersburger Autobus )"](area.a)->.r;
node(r.r)->.n;
way["waterway"="river"]["name"](around.n:900);
out geom;
```

```
[out:json][timeout:50];
(area["ISO3166-2"="AT-3"];area["ISO3166-2"="AT-1"];area["ISO3166-2"="AT-9"];)->.a;
(node["railway"~"^(station|halt)$"]["name"](area.a);node["railway"="tram_stop"]["name"](47.98,16.2,48.13,16.36););
out body;
```
