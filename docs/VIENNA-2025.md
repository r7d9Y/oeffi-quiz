# Vienna reference: 2025

The reference is the Wiener Linien **Schnellverbindungsplan**, with the printed data date **Dezember 2024**, distributed by WienTourismus for the following year:

[Official plan hosted by WienTourismus (PDF)](https://www.wien.info/resource/blob/379792/38f484f6d8bbfa0daace24cecd4b8065/plan-zum-download-en-data.pdf)

The plan's attribution reads © Wiener Linien. The JSON records its source URL and SHA-256. The import uses schematic line geometry and station locations; it excludes branding, legends, typography and service icons. Stephansplatz's church illustration frame is replaced with a simple interchange symbol.

## Coverage

- U1, U2, U3, U4, U6: 98 unique stops.
- S1, S2, S3, S4, S7, S40, S45, S50, S60, S80: 55 unique stops.
- Historical reference: 138 unique stops (15 shared by both modes). The current quiz adds Lina-Loos-Platz, for 139.
- All individually marked U-Bahn/S-Bahn stops in the reference are included, including Gerasdorf, Purkersdorf-Sanatorium, Schwechat, Mannswörth and Flughafen Wien. Gerasdorf is selectable in both regions because it is the northern S2 endpoint on the Vienna rapid-transit plan.
- The distant destination labels Tulln, Stockerau, Mistelbach/Laa, Gänserndorf/Marchegg, Eichgraben-Altlengbach, Mödling/Wiener Neustadt, Bruck an der Leitha and Wolfsthal indicate continuations, not additional stations in this quiz.
- The reference's Badner Bahn and CAT are outside this U-Bahn/S-Bahn dataset.
- Lina-Loos-Platz opened on 19 January 2026 between Hausfeldstraße and Aspernstraße. It is added to the current U2 quiz sequence while the 2025 reference PDF remains the historical base.

These are **historical map memberships**, not a timetable or a statement about present-day service. The plan uses simplified corridors and does not encode every train's stopping pattern. Lina-Loos-Platz and S1 to Liesing are the explicit current-network supplements.

## Important route distinctions

S1 ends at Bahnhof Meidling in the 2025 reference. The quiz follows the [September 2026 plan](https://www.wienerlinien.at/documents/11594409/36896905/SVP.pdf/f3500c0a-9f83-582d-6906-5021bf2c25bd?t=1788521119973), where S1 continues to Liesing with S2, S3 and S4. S2 runs from Liesing and north via Leopoldau to Gerasdorf. S3/S4 continue north via Brünner Straße, Jedlersdorf and Strebersdorf. S7 leaves the shared trunk at Rennweg and follows St. Marx, Geiselbergstraße, Zentralfriedhof, Kaiserebersdorf, Schwechat and Mannswörth to the airport.

S40 serves Franz-Josefs-Bahnhof, Spittelau, Heiligenstadt and Nußdorf. S50 runs from Westbahnhof via Penzing/Hütteldorf to Purkersdorf-Sanatorium. S60's depicted path joins Blumental, Meidling, Hauptbahnhof, Grillgasse and Kledering; it does not stop at Matzleinsdorfer Platz in this diagram. S80 includes Speising, Matzleinsdorfer Platz, Simmering, Haidestraße, Praterkai and the eastern branch to Aspern Nord.

## Reproducing the import

With Python and `pdfplumber` installed:

```sh
python scripts/import-vienna-2025.py /path/to/plan-zum-download-en-data.pdf
npm run validate:data
npm test
npm run build
```

The script verifies the exact reference PDF hash before applying its curated marker-to-station mapping. A different PDF must be reviewed and its mapping updated deliberately. Stable station IDs from the existing pack are retained by name.

`map.segments` describes rendered tracks independently of service IDs. A shared pink trunk segment references several services and is painted once. Lime S45 segments and the pink trunk have fine crossbars; other S-Bahn routes are thin cyan lines, with dotted segments outside the reference fare zone. `map.stationShapes` preserves interchange connections across parallel tracks. The original light/dark theme remains, with neutral geometry in hard mode.

The regression suite checks the complete S-Bahn station inventory, all ten services, critical branch memberships, default combined rapid-transit selection, additive tram selection, and segment references.

## Optional tram / Wiener Lokalbahn extension

`src/data/extensions/vienna-trams.json` adds 29 tram lines (including 12 and 27) and the full Badner Bahn (BB), for **510 unique stops in the combined quiz**. The rapid-transit pool of the city consists of U/S and the ten BB stations printed on the September 2026 plan (Karlsplatz, Matzleinsdorfer Platz, Meidling to Vösendorf-Siebenhirten); all other maps have every BB stop. `scripts/build-rapid-badnerbahn.py` places them on the map and writes `src/data/extensions/vienna-badnerbahn.json`. The tram snapshot uses **Monday, 15 December 2025**, selected from the official [Wiener Linien GTFS](https://www.wienerlinien.at/ogd_realtime/doku/ogd/gtfs/gtfs.zip). The exact downloaded ZIP SHA-256 and selected service date are recorded in the extension. Data attribution: Stadt Wien – Wiener Linien / Wiener Lokalbahnen, CC BY. The feed includes WLB directly.

The importer applies calendar dates and exceptions, then selects the most frequent stopping pattern for each direction of every tram line, avoiding rare depot runs. Both directions are combined so one-way stops remain available. Shared physical stops/platform names are merged; rapid-transit IDs are preserved, and explicitly matched interchange aliases are normalized. It is a historical quiz snapshot, not live travel information. The original rapid-transit reference is from the beginning of 2025; the additional tram network is from December 2025.

BB has 38 quiz stops, including the direction-specific Karlsplatz stop, and continues beyond Vienna via Vösendorf, Wiener Neudorf, Guntramsdorf, Traiskirchen and Baden Josefsplatz. The [WLB timetable valid from 6 April 2025](https://www.wlb.at/o/document/wlb_neu_ab-6-4-2025-11-03-2025-1-) was also checked for the full stop sequence. Vösendorf-Siebenhirten and all following southern stops belong to **Umland**. Rodaun remains in Vienna.

The optional map uses separately reviewed source coordinates from the official full-network plan of January 2026. The extension of line 18 follows the September 2026 plan and the city's opening announcement. Its eight additional quiz locations include Viehmarktgasse and Baumgasse from the restored section beyond St. Marx, plus six new locations beyond Schlachthausgasse; the seventh new halt, Stadion U, shares the existing U2 quiz station. The resulting map deliberately combines the historical rapid-transit pool with the requested newer 18 extension.

The renderer switches the complete layout when trams are enabled. It does not force hundreds of tram stops into the sparse rapid-only schematic. `scripts/reference/vienna-full-plan.json` stores reviewed anchors, source corridors, water polygons and interchange shapes. `scripts/build-combined-map.py` connects every ordered stop pair through those corridors, including separate interchange ports and the directional Stadion terminal loop. BB's southern continuation has regular schematic spacing.

Rebuild from the curated source geometry with Python 3 (stdlib only):

```sh
python3 scripts/build-combined-map.py
python3 scripts/check-layout.py
python3 scripts/render-route-audit.py
npm run validate:data
npm test
npm run build
```

The GTFS importer additionally requires NumPy and the original ZIP for reproducibility. It reapplies `scripts/reference/vienna-line18-2026.json` and builds the combined map. A changed stop inventory fails the anchor check rather than silently inventing positions.

### Danube correction

The PDF importer had treated the inner land contour between Danube and Donaukanal as a separate filled water polygon. Those contours are now reunited in one even-odd SVG path: Leopoldstadt and Brigittenau remain land in both themes. The fix is in the importer as well as the generated data, so a reimport preserves it.

## Full-plan tram geometry and region framing

See [the line-by-line audit and source links](BIM-LINIENPRUEFUNG.md). All 29 tram lines plus BB were rendered separately and checked against their ordered patterns and source corridors. The regression checks reject coincident station centres, tram symbols overlapping rapid-transit capsules, station centres in water and tram crossings of the Alte Donau. Legitimate Donau/Donaukanal bridges remain.

Tram segments carry endpoint `stopIds`. `mapView` uses those references for region-aware rendering: both endpoints outside Vienna are omitted; a crossing edge becomes a short dashed continuation. In the Vienna view, BB ends visually after Schönbrunner Allee with a “BB → Baden” indication. “Ostregion” restores the full route to Baden.
