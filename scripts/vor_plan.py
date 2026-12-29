"""Track axes of the VOR rail plan (January 2026), in the plan's own coordinates.

Every corridor lists its stations in order, a reference axis and its lanes. A
lane is either an offset from the axis (positive = right of travel) or its own
polyline. Station symbols come from reference/ostregion/plan-symbols.json and
are matched to the names by their order along the corridor.
"""
PINK=['S1','S2','S3','S4','S7','R1','R3','R4','REX1','REX2','REX3','REX7','REX9','CJX9']
CORRIDORS=[]
def corridor(stations,axis,lanes,r=36,**kw):
    CORRIDORS.append(dict(stations=[s.strip() for s in stations.split('|')],axis=axis,lanes=[(l+({},))[:3] for l in lanes],r=r,**kw))
HBF='Südtiroler Platz Hauptbahnhof';MITTE='Landstraße (Wien Mitte)';STP='St. Pölten Hauptbahnhof';WRN='Wiener Neustadt Hauptbahnhof';MEI='Bahnhof Meidling'

# --- West
corridor('Linz/Donau Hauptbahnhof|Enns|Ennsdorf|St. Valentin',[(177,1124),(229.8,1124),(229.8,1230.9),(320.6,1230.9)],[('S',4.75),('REX',-4.75)],r=48)
corridor('St. Valentin|Herzograd|Ernsthofen|Dorf an der Enns|Ramingdorf-Haidershofen|Steyr-Münichholz|Steyr|Garsten',[(320.6,1233),(320.6,1244.6),(182.35,1382.9),(182.35,1441.6)],[('S',4.75),('REX',-4.75)],r=26)
corridor('St. Valentin|St. Pantaleon',[(317.9,1233),(317.9,1142.5)],[('REX',-4.75),('R',4.75)])
corridor('St. Valentin|Stadt Haag|St. Johann-Weistrach|St. Peter-Seitenstetten|Krenstetten-Biberbach|Aschbach|Mauer-Öhling|Amstetten',[(320.6,1226.3),(496.1,1226.3)],[('R',0)])
corridor('Amstetten|Blindenmarkt|Neumarkt/Ybbs-Karlsbach|Ybbs/Donau|Säusenstein|Krummnußbaum|Pöchlarn',[(496.1,1216.9),(629.9,1216.9)],[('CJX',0)])
corridor('Pöchlarn|Melk|Loosdorf/Melk|Groß Sierning|Markersdorf an der Pielach|Prinzersdorf|'+STP,[(629.9,1216.9),(770.4,1216.9)],[('CJX',0),('R',9.4)])
corridor('Pöchlarn|Erlauf|Petzenkirchen|Wieselburg|Mühling|Mühling-Plaika|Schauboden|Purgstall/Erlauf|Sölling|Saffen|Scheibbs',[(629.9,1225.1),(541.5,1313.5),(541.5,1592.9)],[('R',0)])
corridor('Amstetten|Greinsfurth|Ulmerfeld-Hausmening|Kröllendorf|Hilm-Kematen|Rosenau am Sonntagberg|Sonntagberg|Böhlerwerk an der Ybbs|Waidhofen/Ybbs|Waidhofen/Ybbs Stadt|Oberland OÖ|Gaflenz|Weyer/Enns',[(496.1,1226),(496.1,1271.9),(367.2,1400.8),(367.2,1582.7),(281.4,1668.5)],[('R',0)])
corridor('Waidhofen/Ybbs|Waidhofen/Ybbs Kupferschmiedgasse|Waidhofen/Ybbs Schillerpark|Waidhofen/Ybbs Lokalbahn|Waidhofen/Ybbs Vogelsang|Waidhofen/Ybbs Pestalozzistraße',[(367.2,1541.5),(387.3,1561.6),(387.3,1682.7)],[('R',0)],r=30)
corridor(STP+'|St. Pölten Alpenbahnhof-Kaiserwald|St. Pölten Bildungscampus|St. Pölten Porschestraße|St. Georgen am Steinfelde|Wilhelmsburg/Traisen|Kreisbach|Traisen|Traisen Markt|Marktl|Lilienfeld|Lilienfeld Krankenhaus|Schrambach',[(770.4,1227),(770.4,1641.3)],[('R',0)])
corridor('St. Pölten Alpenbahnhof-Kaiserwald|Ober-Grafendorf|Klangen|Weinburg|Kammerhof|Hofstetten-Grünau|Mainburg|Rabenstein|Steinklamm|Steinschal-Tradigist|Kirchberg an der Pielach|Schwerbach|Loich|Schwarzenbach an der Pielach|Frankenfels|Boding|Laubenbachmühle|Winterbach|Puchenstuben|Gösing|Annaberg-Reith|Wienerbruck-Josefsberg|Erlaufklause|Mitterbach|Mariazell',[(770.4,1307.2),(770.4,1314.6),(681.9,1403.1),(681.9,1617.1),(437.4,1861.6)],[('R',0)])
corridor('Traisen|Wiesenfeld-Schwarzenbach|St. Veit an der Gölsen|Rainfeld-Kleinzell|Rohrbach an der Gölsen|Hainfeld',[(770.4,1484.5),(770.4,1529.3),(964.7,1529.3)],[('R',0)],r=43)
corridor(STP+'|Pottenbrunn|Böheimkirchen|Kirchstetten|Ollersbach|Neulengbach|Neulengbach Stadt|Maria Anzbach|Eichgraben-Altlengbach|Rekawinkel|Dürrwien|Pressbaum|Tullnerbach-Pressbaum|Untertullnerbach|Purkersdorf Zentrum|Unterpurkersdorf|Purkersdorf-Sanatorium|Weidlingau|Hadersdorf|Wolf in der Au|Hütteldorf',[(770.4,1226.1),(1262,1226.1),(1275.6,1212.5),(1290.9,1212.5)],[('REX',0),('S',[(994.8,1235.6),(1290.9,1235.6)],dict(start='Eichgraben-Altlengbach'))],r=16)
corridor(STP+'|Tullnerfeld',[(770.4,1216.9),(786,1216.9),(1041.5,961.4),(1041.5,829.5),(1086.1,829.5)],[('CJX',0)],r=44)
corridor('Tullnerfeld|Hütteldorf',[(1086.1,829.5),(1103.8,829.5),(1256.5,982.2),(1256.5,1203),(1290.9,1203)],[('CJX',0)],r=26)
corridor('Hütteldorf|Penzing|Westbahnhof',[(1290.9,1235.6),(1326.6,1235.6),(1406.2,1156),(1519.9,1156)],[('S',0)],r=26)
corridor('Hütteldorf|Westbahnhof',[(1290.9,1212.5),(1316.9,1212.5),(1383.3,1146.1),(1519.9,1146.1)],[('REX',0),('CJX',[(1290.9,1203),(1313,1203),(1379.4,1136.6),(1519.9,1136.6)])],r=26)

# --- Danube valley
corridor(STP+'|St. Pölten Traisenpark/P+R Nord|Viehofen|Oberradlberg|Unterradlberg|Herzogenburg',[(770.4,1227),(779.9,1206),(779.9,986.7)],[('S',0),('R',[(770.4,1227),(770.4,986.7)])],r=20)
corridor('Herzogenburg|Herzogenburg Stadt|Getzersdorf/Traisen|Traismauer|Gemeinlebarn|Sitzenberg-Reidling|Trasdorf|Moosbierbaum-Heiligeneich|Atzenbrugg|Michelhausen|Tullnerfeld',[(779.9,986.7),(779.9,957.8),(920.5,817.2),(1086.1,817.2)],[('S',0)])
corridor('Herzogenburg|Herzogenburg-Wielandsthal|Statzendorf|Paudorf|Furth-Göttweig|Furth-Palt|Krems',[(770.4,986.7),(770.4,638.2),(815.7,638.2)],[('R',0)],r=42)
corridor('Krems|Rohrendorf bei Krems|Gedersdorf|Hadersdorf/Kamp',[(815.7,628.7),(961.8,628.7)],[('REX',0),('R',9.5)])
corridor('Hadersdorf/Kamp|Etsdorf-Straß|Wagram-Grafenegg|Fels am Wagram|Kirchberg am Wagram|Absdorf-Hippersdorf',[(961.8,628.7),(1253.9,628.7)],[('REX',0)])
corridor('Sigmundsherberg|Breiteneich bei Horn|Horn|Rosenburg|Kamegg|Gars-Thunau|Buchberg/Kamp|Plank am Kamp|Altenhof/Kamp|Stiefern|Schönberg/Kamp|Zöbing|Langenlois|Gobelsburg|Hadersdorf/Kamp',[(763.7,349.7),(763.7,374.7),(1027.2,638.2),(961.8,638.2)],[('R',0)],r=15)
corridor('Gmünd|Pürbach-Schrems|Hirschbach bei Gmünd|Vitis|Schwarzenau|Allentsteig|Göpfritz an der Wild|Irnfritz|Hötzelsdorf-Geras|Sigmundsherberg|Eggenburg|Limberg-Maissau|Ziersdorf|Großweikersdorf|Absdorf-Hippersdorf',[(317.9,592.9),(380.4,592.9),(623.6,349.7),(972.1,349.7),(1253.9,631.5)],[('REX',0)])
corridor('Tullnerfeld|Tulln Stadt',[(1086.1,817.2),(1118.8,817.2),(1198.2,737.8),(1233.3,737.8)],[('S',0,dict(routes=['S40'])),('S',-9.5,dict(routes=['S4']))],r=30)
corridor('Tulln Stadt|Absdorf-Hippersdorf',[(1233.3,728.2),(1248.3,728.2),(1248.3,640),(1253.9,632.4)],[('S',0)],r=15)
corridor('Tulln|Absdorf-Hippersdorf',[(1277.8,728.4),(1257.8,728.4),(1257.8,632.4)],[('REX',0)],r=18)
corridor('Tulln Stadt|Tulln|Langenlebarn|Muckendorf-Wipfing|Zeiselmauer-Königstetten|St. Andrä-Wördern|Greifenstein-Altenberg|Höflein/Donau|Kritzendorf|Unterkritzendorf|Klosterneuburg-Kierling|Klosterneuburg-Weidling|Nußdorf|Heiligenstadt|Spittelau|Franz-Josefs-Bahnhof',[(1233.3,737.8),(1583.9,737.8),(1628.5,782.4),(1628.5,937.4)],[('S',0),('REX',-9.5,dict(start='Tulln')),('R',9.5,dict(start='St. Andrä-Wördern'))],r=34)
corridor('Absdorf-Hippersdorf|Gaisruck|Hausleiten|Stockerau',[(1253.9,628.7),(1385,628.7),(1391,625.8),(1445.9,625.8)],[('S',0)],r=10)

# --- Excursion trains, not on the VOR plan. The Wachaubahn stays on the left bank of the Danube.
corridor('Krems|Krems Campus-Kunstmeile|Stein-Mautern|Unterloiben|Dürnstein-Oberloiben|Weißenkirchen in der Wachau|Wösendorf-Joching|Spitz an der Donau|Schwallenbach|Willendorf in der Wachau|Aggsbach Markt|Grimsing|Emmersdorf an der Donau|Weitenegg',[(815.7,628.7),(706.3,628.7),(545,790),(545,931),(643,1029),(643,1120)],[('R',0)],symbols=False,fixed={'Weitenegg':(643,1120)})
corridor('Retz|Hofern bei Retz|Niederfladnitz|Pleissing-Waschbach|Weitersfeld|Hessendorf Anglerparadies|Langau bei Horn|Geras-Kottaun|Zissersdorf bei Horn|Drosendorf',[(1397,400.4),(1130,400.4),(1040,310.4)],[('R',0)],symbols=False,fixed={'Drosendorf':(1040,310.4)})
corridor('Alt-Nagelberg|Alt-Nagelberg Firma Ergo|Langegg|Aalfang|Heidenreichstein',[(317.9,520),(317.9,490),(387.9,420)],[('R',0)],r=22,symbols=False,fixed={'Alt-Nagelberg':(317.9,520),'Heidenreichstein':(387.9,420)})

# --- North
corridor('Unterretzbach|Retz|Zellerndorf|Platt|Guntersdorf|Hetzmannsdorf-Wullersdorf|Hollabrunn|Breitenwaida|Göllersdorf|Schönborn-Mallebarn|Höbersdorf|Sierndorf bei Stockerau|Oberolberndorf|Stockerau',[(1406.4,383.5),(1406.4,625.8),(1445.9,625.8)],[('REX',9.4),('S',0,dict(start='Hollabrunn'))],r=36)
corridor('Stockerau|Spillern|Leobendorf-Burg Kreuzenstein|Korneuburg|Bisamberg|Langenzersdorf|Strebersdorf|Jedlersdorf|Brünner Straße|Floridsdorf',[(1445.9,625.8),(1758.3,625.8),(1874.75,742.25),(1841.5,775.5)],[('S',0),('REX',9.5),('R',-9.9)],r=22)
corridor('Floridsdorf|Siemensstraße|Leopoldau|Süßenbrunn|Deutsch-Wagram|Helmahof|Strasshof|Silberwald|Gänserndorf',[(1841.5,775.5),(1869.7,747.3),(2250.7,747.3),(2304,694)],[('S',0),('REX',9.5),('R',19)],r=20)
corridor('Gänserndorf|Weikendorf-Dörfles|Tallesbrunn|Angern/March|Stillfried|Dürnkrut|Jedenspeigen|Sierndorf an der March|Drösing|Hohenau/March|Rabensburg|Bernhardsthal',[(2306.8,704.5),(2370.3,641),(2370.3,378.2)],[('REX',0)],r=34)
corridor('Laa/Thaya|Kottingneusiedl|Staatz|Enzersdorf bei Staatz|Frättingsdorf|Hörersdorf|Siebenhirten (NÖ) Haltestelle|Mistelbach Stadt|Mistelbach|Paasdorf|Ladendorf|Neubau-Kreuzstetten|Niederkreuzstetten|Hautzendorf|Schleinbach|Ulrichskirchen|Wolkersdorf|Obersdorf|Seyring|Kapellerfeld|Gerasdorf|Leopoldau',[(1954.2,323.1),(1954.2,483.3),(2155.5,684.6),(2094.4,745.7)],[('S',4.75),('REX',-4.75)],r=36)
corridor('Gänserndorf|Oberweiden|Marchegg',[(2310.1,700.9),(2310.1,765.6),(2492.6,948.1),(2492.6,1193.4),(2441,1245)],[('S',0)],r=30)

# --- Vienna
corridor('Floridsdorf|Handelskai|Traisengasse|Praterstern|'+MITTE+'|Rennweg|Quartier Belvedere|'+HBF+'|Matzleinsdorfer Platz|'+MEI,[(1842,775.8),(1760.7,857.1),(1863,959.4),(1863,1325.5),(1812.4,1376.1),(1519.9,1376.1)],[('PINK',0,dict(routes=PINK))],r=22)
corridor('Matzleinsdorfer Platz|'+MEI,[(1616.8,1388.3),(1519.9,1388.3)],[('S',0,dict(routes=['S80']))])
corridor(HBF+'|Matzleinsdorfer Platz',[(1728.1,1388.3),(1616.8,1388.3)],[('S',0,dict(routes=['S80']))])
corridor(HBF+'|'+MEI,[(1728.1,1407.2),(1519.9,1407.2)],[('REX',0),('S',-9.5,dict(routes=['S60']))])
corridor(HBF+'|Simmering',[(1728.1,1397.8),(1993.3,1397.8)],[('S',-9.5,dict(routes=['S80'])),('R',0,dict(routes=['R81'])),('REX',9.5,dict(routes=['REX8','REX81']))])
corridor(HBF+'|Grillgasse|Kledering',[(1728.1,1416.7),(1901.7,1416.7),(1976.5,1491.5)],[('S',0,dict(routes=['S60'])),('REX',-9.5),('R',9.5)],r=30)
corridor('Simmering|Haidestraße|Praterkai|Stadlau|Erzherzog-Karl-Straße|Hirschstetten|Aspern Nord',[(1993.3,1402.7),(2172.1,1223.9),(2172.1,952.9),(2354,952.9)],[('R',0),('S',-9.5),('REX',9.5)],r=30)
corridor('Aspern Nord|Raasdorf|Glinzendorf|Siebenbrunn-Leopoldsdorf|Untersiebenbrunn|Schönfeld-Lassee|Breitensee NÖ|Marchegg',[(2354,957.6),(2441,957.6),(2441,1245)],[('R',-4.75),('REX',4.75)],r=44)
corridor('Rennweg|St. Marx (Vienna Biocenter)|Geiselbergstraße|Zentralfriedhof|Kaiserebersdorf|Schwechat|Mannswörth|Flughafen Wien|Fischamend|Maria Ellend|Haslau an der Donau|Regelsbrunn|Wildungsmauer|Petronell-Carnuntum|Bad Deutsch-Altenburg|Hainburg/Donau Kulturfabrik|Hainburg/Donau Personenbhf.|Hainburg/Donau Ungartor/B9|Wolfsthal',[(1861.5,1298.4),(2009.3,1446.2),(2516.8,1446.2)],[('S',4.75),('REX',-4.75)],r=34)
corridor('Hütteldorf|Speising|'+MEI,[(1290.9,1235.6),(1343.4,1235.6),(1343.4,1318.8),(1412.9,1388.3),(1519.9,1388.3)],[('S',0)],r=24)
corridor('Handelskai|Heiligenstadt|Oberdöbling|Krottenbachstraße|Gersthof|Hernals|Ottakring|Breitensee|Penzing|Hütteldorf',[(1766.3,836.5),(1737,807.2),(1533.4,807.2),(1388.1,952.5),(1388.1,1157.9),(1323.1,1222.9),(1290.9,1222.9)],[('S45',0)],r=30)
corridor('Leopoldau|Großfeldsiedlung|Aderklaaer Straße|Rennbahnweg|Kagraner Platz|Kagran|Alte Donau|Kaisermühlen-VIC|Donauinsel|Vorgartenstraße|Praterstern|Nestroyplatz|Schwedenplatz|Stephansplatz|Karlsplatz|Taubstummengasse|'+HBF+'|Keplerplatz|Reumannplatz|Troststraße|Altes Landgut|Alaudagasse|Neulaa|Oberlaa',[(2104.6,753.4),(1728.1,1129.9),(1728.1,1475.5),(1788.9,1536.3)],[('U1',0)],r=24)
corridor('Seestadt|Aspern Nord|Hausfeldstraße|Lina-Loos-Platz|Aspernstraße|Donauspital|Hardeggasse|Stadlau|Donaustadtbrücke|Donaumarina|Stadion|Krieau|Messe Prater|Praterstern|Taborstraße|Schottenring|Schottentor|Rathaus|Volkstheater|Museumsquartier|Karlsplatz',[(2372,1042),(2372,978.8),(2316.3,978.8),(2253,1042.1),(2190.9,1042.1),(2072.1,1160.9),(1903.8,992.5),(1714,992.5),(1645.3,1061.2),(1645.3,1195.2),(1681.8,1231.7),(1728.1,1231.7)],[('U2',0)],r=18)
corridor('Ottakring|Kendlerstraße|Hütteldorfer Straße|Johnstraße|Schweglerstraße|Westbahnhof|Zieglergasse|Neubaugasse|Volkstheater|Herrengasse|Stephansplatz|Stubentor|'+MITTE+'|Rochusgasse|Kardinal-Nagl-Platz|Schlachthausgasse|Erdberg|Gasometer|Zippererstraße|Enkplatz|Simmering',[(1388.1,1008),(1519.2,1139.1),(1883.7,1139.1),(1993.3,1248.7),(1993.3,1395.7)],[('U3',0)],r=20)
corridor('Heiligenstadt|Spittelau|Friedensbrücke|Roßauer Lände|Schottenring|Schwedenplatz|'+MITTE+'|Stadtpark|Karlsplatz|Kettenbrückengasse|Pilgramgasse|Margaretengürtel|Längenfeldgasse|Meidling Hauptstraße|Schönbrunn|Hietzing|Braunschweiggasse|Unter St. Veit|Ober St. Veit|Hütteldorf',[(1649.7,807.8),(1649.7,899.2),(1831.1,1080.6),(1831.1,1192.9),(1779,1245),(1290.9,1245)],[('U4',0)],r=26)
corridor('Floridsdorf|Neue Donau|Handelskai|Dresdner Straße|Jägerstraße|Spittelau|Nußdorfer Straße|Währinger Straße Volksoper|Michelbeuern-AKH|Alser Straße|Josefstädter Straße|Thaliastraße|Burggasse Stadthalle|Westbahnhof|Gumpendorfer Straße|Längenfeldgasse|Niederhofstraße|'+MEI+'|Tscherttegasse|Am Schöpfwerk|Alterlaa|Erlaaer Straße|Perfektastraße|Siebenhirten',[(1830.3,764.6),(1722.6,872.3),(1618.2,872.3),(1519.9,970.6),(1519.9,1384.4),(1377.6,1526.7)],[('U6',0)],r=24)
corridor('Oper/Karlsplatz|Karlsplatz|Resselgasse|Paulanergasse|Mayerhofgasse|Johann-Strauß-Gasse|Laurenzgasse|Kliebergasse|Matzleinsdorfer Platz|Eichenstraße|Marx-Meidlinger-Straße|Flurschützstraße|Aßmayergasse|Dörfelstraße|'+MEI+'|Schedifkaplatz|Schöpfwerk|Gutheil-Schoder-Gasse|Inzersdorf Lokalbahn|Neu Erlaa|Schönbrunner Allee|Vösendorf-Siebenhirten|Vösendorf Shopping City Süd|Maria Enzersdorf Südstadt|Wiener Neudorf|Griesfeld|Neu Guntramsdorf|Guntramsdorf Lokalbahn|Eigenheimsiedlung|Möllersdorf Lokalbahn|Traiskirchen Lokalbahn|Tribuswinkel-Josefsthal|Pfaffstätten-Rennplatz|Baden Melkergründe|Baden Landesklinikum|Baden Leesdorf|Baden Viadukt|Baden Josefsplatz',[(1752.4,1231.4),(1619,1364.8),(1502,1364.8),(1502,1545.4),(1364.4,1683),(1217.5,1683)],[('BB',0)],r=16,symbols=False,fixed={'Oper/Karlsplatz':(1752.4,1231.4),'Karlsplatz':(1733.5,1250.3),'Matzleinsdorfer Platz':(1616.8,1366),MEI:(1519.9,1364.8),'Schedifkaplatz':(1502,1408),'Schönbrunner Allee':(1502,1530),'Wiener Neudorf':(1447.5,1599.9),'Guntramsdorf Lokalbahn':(1418,1629.4),'Traiskirchen Lokalbahn':(1378,1669.4),'Baden Leesdorf':(1290,1683),'Baden Viadukt':(1236,1683),'Baden Josefsplatz':(1217.5,1683)})

# --- South
corridor(MEI+'|Hetzendorf|Atzgersdorf|Liesing|Perchtoldsdorf|Brunn-Maria Enzersdorf|Mödling|Guntramsdorf Thallern|Gumpoldskirchen|Pfaffstätten|Baden|Bad Vöslau|Kottingbrunn|Leobersdorf|Sollenau|Felixdorf|Theresienfeld|Wiener Neustadt Nord|'+WRN,[(1519.9,1369),(1374.7,1369),(1257.8,1485.9),(1257.8,1846)],[('REX',0),('CJX',9),('S',-9.5)],r=30)
corridor(MEI+'|Blumental|Hennersdorf|Achau|Münchendorf|Ebreichsdorf|Wampersdorf|Pottendorf-Landegg|Ebenfurth',[(1520.2,1398),(1520.2,1455.5),(1622.6,1455.5),(1666.6,1499.5),(1666.6,1843.9),(1624.5,1843.9)],[('S',-4.75),('REX',4.75)],r=22)
corridor('Ebenfurth|Untereggendorf|Obereggendorf|Wiener Neustadt Civitas Nova|'+WRN,[(1624.5,1848.6),(1267.5,1848.6)],[('S',0)])
corridor('Ebenfurth|Neufeld an der Leitha|Müllendorf|Wulkaprodersdorf|Draßburg|Baumgarten (Bgld)|Sopron pályaudvar',[(1624.5,1839.2),(2251.3,1839.2),(2327.4,1915.3)],[('REX',0)],r=24)
corridor('Sopron pályaudvar|Deutschkreutz',[(2327.4,1915.3),(2327.4,1977.9),(2290.6,1977.9)],[('REX',0)],r=18)
corridor(WRN+'|Katzelsdorf|Neudörfl|Bad Sauerbrunn|Wiesen-Sigleß|Mattersburg Nord|Mattersburg|Marz-Rohrbach|Loipersbach-Schattendorf|Sopron pályaudvar',[(1278.1,1846),(1278.1,1911.1),(2327.4,1911.1)],[('R',0),('REX',9.4)],r=30)
corridor(WRN+'|Lanzenkirchen|Bad Erlach|Brunn an der Pitten|Pitten|Sautern-Schiltern|Seebenstein|Gleißenfeld|Scheiblingkirchen-Warth|Petersbaumgarten|Edlitz-Grimmenstein|Aspang Markt|Ausschlag-Zöbern|Tauchen-Schaueregg|Pinggau Markt|Friedberg',[(1257.4,1846),(1257.4,2026.8),(1739.2,2026.8)],[('REX',0),('R',-9.5,dict(end='Aspang Markt'))],r=48,ignore=[(1246.5,1906.8)])
corridor(WRN+'|St. Egyden/Stfd|Neunkirchen|Ternitz|Pottschach|Gloggnitz|Schlöglmühl|Payerbach-Reichenau',[(1249,1846),(1249,1897.6),(1171.4,1975.2)],[('CJX',0),('R',[(1267,1846),(1267,1894),(1178.2,1982.8)])],r=30)
corridor('Payerbach-Reichenau|Küb|Eichberg am Semmering|Klamm-Schottwien|Breitenstein|Wolfsbergkogel|Semmering',[(1178.2,1984),(1100.4,2061.8),(1059.4,2061.8)],[('R',0)],r=36)
corridor(WRN+'|*Fischauer Weiche',[(1262.3,1846),(1262.3,1870.15),(995,1870.15)],[('REX',4.75),('R',-4.75)],r=22,fixed={'*Fischauer Weiche':(995,1874.9)})
corridor('*Fischauer Weiche|Bad Fischau|Feuerwerksanstalt|Wöllersdorf|Wöllersdorf Marchgraben Bf|Piesting Harzwerk|Markt Piesting|Dreistetten|Oberpiesting|Wopfing|Waldegg|Waldegg-Dürnbach|Oed/Piesting|Miesenbach-Waidmannsfeld|Pernitz Ortmann|Pernitz Wipfelhofstraße/Bf.|Pernitz-Muggendorf|Pernitz Raimundviertel|Gutenstein',[(995,1870.15),(583.8,1870.15)],[('REX',4.75),('R',-4.75)],fixed={'*Fischauer Weiche':(995,1874.9)})
corridor('*Fischauer Weiche|Wiener Neustadt Anemonensee|Bad Fischau-Brunn|Brunn an der Schneebergbahn|Winzendorf|Urschendorf|Willendorf|Rothengrub|Unterhöflein|Grünbach/Schneeberg|Grünbach/Schneeberg Schule|Grünbach/Schneeberg Kohlenwerk|Pfennigbach|Puchberg am Schneeberg',[(995,1874.9),(981.9,1874.9),(924.8,1932),(673,1932)],[('R',0)],r=28,fixed={'*Fischauer Weiche':(995,1874.9)})
corridor('Leobersdorf|Wittmannsdorf|Enzesfeld-Lindabrunn|Hirtenberg|St. Veit an der Triesting|Berndorf/Triesting Fabrik|Berndorf Stadt|Pottenstein an der Triesting|Weissenbach-Neuhaus',[(1263.7,1745.1),(1115.4,1745.1),(1054,1683.7),(873.8,1683.7)],[('R',0)],r=36)
corridor('Kledering|Maria Lanzendorf|Laxenburg-Biedermannsdorf|Guntramsdorf Kaiserau|Möllersdorf Aspangbahn|Traiskirchen Aspangbahn|Trumau|Oberwaltersdorf|Tattendorf|Teesdorf|Sollenau',[(1969.8,1498.2),(2003.5,1531.9),(1939.9,1595.5),(1549.4,1595.5),(1383.6,1761.3),(1278.1,1761.3),(1278.1,1766.1)],[('R',0)],r=36)
corridor('Sollenau|Felixdorf',[(1278.1,1766.1),(1278.1,1783.7)],[('R',0,dict(routes=['R95']))])
corridor('Felixdorf|'+WRN,[(1278.1,1783.7),(1278.1,1846)],[('R',0,dict(routes=['R95']))])

# --- East
corridor('Kledering|Lanzendorf-Rannersdorf|Himberg|Gramatneusiedl|Götzendorf|Trautmannsdorf/Leitha|Sarasdorf|Wilfleinsdorf|Bruck/Leitha',[(1976.5,1491.5),(2049.9,1564.9),(2349.4,1564.9)],[('S',0),('REX',-9.5)],r=34)
corridor('Bruck/Leitha|Parndorf Ort|Parndorf',[(2349.4,1555.4),(2440.7,1555.4)],[('REX',0),('R',-10.6)])
corridor('Parndorf|Neudorf bei Parndorf|Gattendorf|Pama|Kittsee',[(2440.7,1555.4),(2589.9,1555.4),(2607.4,1537.9)],[('REX',0)],r=36)
corridor('Parndorf|Zurndorf|Nickelsdorf',[(2440.7,1544.6),(2457.2,1544.6),(2549.7,1637.1)],[('R',0),('REX',9.4)],r=26)
corridor('Parndorf Ort|Neusiedl am See',[(2396.6,1555.4),(2436.9,1555.4),(2436.9,1645.7)],[('REX',0)],r=36)
corridor('Neusiedl am See|Jois|Winden am See|Breitenbrunn|Purbach am Neusiedler See|Donnerskirchen|Schützen am Gebirge Ruster Straße|Schützen am Gebirge|Eisenstadt Schule|Eisenstadt|Wulkaprodersdorf Rathausgasse|Wulkaprodersdorf',[(2437.7,1645.7),(2246.8,1836.6)],[('REX',0)])
corridor('Neusiedl am See|Neusiedl am See Bad|Weiden am See|Gols|Mönchhof-Halbturn|Frauenkirchen|St. Andrä am Zicksee|Wallern im Bgld|Pamhagen',[(2436.9,1645.7),(2436.9,1663.2),(2526.2,1752.5),(2526.2,1835.7)],[('REX',0)],r=34)
corridor('Jennersdorf|Mogersdorf',[(1904.3,2022.1),(1943,2022.1)],[('REX',0)])
