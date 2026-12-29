"""What differs between the Bundesländer."""
LANDS = {
    "vorarlberg": dict(
        rivers=("Ill", "Bregenzer Ach"),
        name="Vorarlberg", iso="AT-8", lat=47.25, box=(46.8, 9.4, 47.62, 10.3), gtfs="*_gtfs_flex_vmobil_*.zip",
        # Town buses are lighter than regional buses.
        sources=["Schiffsfahrplan Bodensee 2026"],
        osm_lines=["walserbus.json"], # the Kleinwalsertal is only linked to Germany and in no timetable file
        town=r"Stadtbus|Ortsbus Lech|OB amKumma",
        lines={"SK": "Schulbus", "SKA": "Skibus Au", "WS": "Skibus Warth"},
        river=("Rhein", r"^Rhein$", (47.1, 47.53)), lake=("Bodensee", 47.47, 47.60, 9.56, 9.80),
        # Water that goes on beyond the map: the lake to the west, the river to the south.
        beyond=dict(lake=(-1, 0), river=(0, 1)),
        # Trains that stop only once inside the border, and the way they take.
        through=[("REX7", "Bregenz", "Lochau-Hörbranz"), ("REX7", "Bregenz", "Lustenau")],
        names={
            "Dornbirn Bartle-Zumtobel-Str.": "Dornbirn Bartle-Zumtobel-Straße", "Dornbirn Dr.-W.-Zumtobel-Str.": "Dornbirn Dr.-Walter-Zumtobel-Straße",
            "Dornbirn H. Achmühlerstraße": "Dornbirn Hintere Achmühlerstraße", "Dornbirn J.-G.-Ulmer-Straße": "Dornbirn Johann-Georg-Ulmer-Straße",
            "Dornbirn Treffpunkt A.d.Ach": "Dornbirn Treffpunkt an der Ach", "Bregenz M.-Gaismayr-Straße": "Bregenz Michael-Gaismayr-Straße",
            "Hohenems H.-Büchele-Straße": "Hohenems Hermann-Büchele-Straße", "Rankweil K.-Moosbrugger-Straße": "Rankweil Kaspar-Moosbrugger-Straße",
            "Rankweil M.-Rheinberger-Str.": "Rankweil Michl-Rheinberger-Straße", "Wolfurt K.-Doppelmayr-Str.": "Wolfurt Konrad-Doppelmayr-Straße",
            "Götzis H-B-Str/Appenzeller Str": "Götzis Hans-Berchtold-Straße/Appenzeller Straße", "Götzis Ringstr./Appenzellerstr": "Götzis Ringstraße/Appenzeller Straße",
            "Bludenz Hl. Kreuzkirche": "Bludenz Heilig-Kreuz-Kirche", "Bludenz Polytechn. Lehrgang": "Bludenz Polytechnischer Lehrgang",
            "Nenzing Kindergarten/Sen.heim": "Nenzing Kindergarten/Seniorenheim", "Nenzing Sportplatz/Bahnunterf.": "Nenzing Sportplatz/Bahnunterführung",
            "Rankweil L190/Betr.geb. Nord": "Rankweil L190/Betriebsgebiet Nord", "Wald Göttschlig Abzw. Sonnenkopfb.": "Wald Göttschlig Abzweigung Sonnenkopfbahn",
            "Innerbraz Abz. Schwimmbadweg": "Innerbraz Abzweigung Schwimmbadweg", "Alberschw. Fischbach Unterrain": "Alberschwende Fischbach Unterrain",
        }),
    "steiermark": dict(
        rivers=("Enns", "Mürz"),
        name="Steiermark", iso="AT-6", lat=47.2, box=(46.55, 13.5, 47.9, 16.2), gtfs="*_gtfs_flex_verbundlinie_*.zip", rail_gtfs=["*_gtfs_flex_verbundlinie_*.zip"],
        # Graz, Leoben, Bruck-Kapfenberg-Trofaiach, Aichfeld, Schladming and the lines called Citybus or Stadtverkehr
        town=r"^Graz Linien|^Klinikbus|^Stadtwerke Leoben|^Mürztaler Verkehrsgesellschaft mbH \| \d\d? |\| 965[A-D]? \||Citybus|Stadtverkehr|Aichfeldbus",
        lines={"LKH": "Klinikbus", "KAI": "Skibus Kaiserau", "MIT": "Skibus Tauplitzalm", "RVB": "Nightrace", "HAB": "Nightrace", "PHB": "Nightrace", "BWP": "Wanderbus", "Event": "Eventbus"},
        fit_river=True, # the Mur keeps close to its way, so that Graz is not squeezed on one bank
        detour=1.7, # trains that skip stations stay on the tracks, even where these make a bend
        ic_exits=("Neumarkt", "Weststeiermark"), # only long-distance trains go on from here
        not_tram="MT", tram_skip=[("Graz Alte Poststraße", "Graz Daungasse/Hauptbahnhof")], # a few trips of 6 and 16 leave out Köflacher Gasse
        no_stop="Tarifpunkt", river=("Mur", r"^Mur( / Mura)?$", (46.5, 47.6)), beyond=dict(river=((-1, 0), (1, 0))),
        rules=[
            (r"\bNr\.(?=\d)", "Nr. "), (r" STB(?= Bahnhof|$)", ""), (r"^Himberg Haltestelle.*", "Himberg Bahnhof"), (r"^Deutschlandsberg Stadtbahnhof$", "Deutschlandsberg Stadt Bahnhof"),
            (r"\bAbzw\b\.?", "Abzweigung"), (r"\bb\. ?(?=[A-ZÄÖÜ])", "bei "), (r"\bKfh\b", "Kaufhaus"), (r"\bin Stmk\b", "in Steiermark"), (r"\bEKZ\b", "Einkaufszentrum"), (r"\bIG\b", "Industriegebiet"), (r"^Lamberg Kh ", "Lamberg "), (r"\bFa\.(?=\S)", "Firma "), (r"\bDr\.(?=[A-Z])", "Dr. "),
            (r"\ba\.O\.", "am Offenegg"), (r"\ba\.H\.", "am Hauenstein"), (r"\bo\.D\.", "ob Draßling"), (r"\ba\.d\. ?(?=[A-Z])", "an der "),
            (r"^(\S+)/(Mur|Raab|Safen|Sulm|Lafnitz|Rittschein|Feistritz|Laßnitz|Stiefing|Laming|Ybbs|Rax|Hasel|Enns)\b", r"\1 an der \2"),
            (r"^(\S+)/(Ottersbach|Saßbach|Gnasbach|Auersbach|Waasen|Wechsel|Traubenberg|See|Römerbach|Pyhrn)\b", r"\1 am \2"),
            (r"^(\S+)/Haide\b", r"\1 in der Haide"), (r"^(\S+)/Schwarzautal\b", r"\1 im Schwarzautal"), (r"^Pichl/Schladming\b", "Pichl bei Schladming"),
        ],
        names={
            "Graz Ostbahnhof": "Graz Ostbahnhof-Messe", "Graz Andreas-Hofer-Platz/Joanneumsvt./tim": "Graz Andreas-Hofer-Platz/Joanneumsviertel/tim", "Graz Dreierschützengasse/H.-List-Halle": "Graz Dreierschützengasse/Helmut-List-Halle",
            "Graz VS Stattegger Straße": "Graz Volksschule Stattegger Straße", "Götzendorf bei Pöls B.-Neuper-Siedlung": "Götzendorf bei Pöls Brigitte-Neuper-Siedlung", "Münichtal Abzw Leopoldst. See": "Münichtal Abzweigung Leopoldsteiner See",
            "Krautgarten ehem Radmer Bhf": "Krautgarten ehemaliger Bahnhof Radmer", "Gleinalmtunnel Südp. Pyhrnautobahn A9": "Gleinalmtunnel Südportal Pyhrnautobahn A9", "Pyhrnautobahn A9 Nordp. Gleinalmtunnel": "Pyhrnautobahn A9 Nordportal Gleinalmtunnel",
        }),
    "oberoesterreich": dict(
        rivers=("Inn", "Traun", "Obere Traun", "Enns"),
        name="Oberösterreich", iso="AT-4", lat=48.1, box=(47.45, 12.7, 48.8, 15.05),
        # Linz has a file of its own; the neighbours run lines to places like Mondsee, Weyer and Sandl.
        gtfs=["*_gtfs_ooevv_*.zip", "*_gtfs_esg_*.zip", "*_gtfs_flex_salzburgverkehr_*.zip", "*_gtfs_vor_*.zip", "*_gtfs_flex_verbundlinie_*.zip"],
        # Local railways that are missing in the file of the railways: number -> name and kind (T is a tram), None leaves a line out.
        rail_gtfs={"*_gtfs_ooevv_*.zip": {"143": ("LILO", "R"), "160": ("Vorchdorferbahn", "R"), "161": ("Traunseetram", "T"), "180": ("Atterseebahn", "R")},
                   "*_gtfs_flex_salzburgverkehr_*.zip": {"LEX11": ("LEX11", "REX")}},
        town=r"Linz Linien|Wels Linien|Stadtbetriebe Steyr",
        town_lines=r"^(51[123]|63[1-4]|72[1-9]) |CITYBUS|Stadtbus|^657 Ortsverkehr",
        not_tram="50", # the Pöstlingbergbahn is in special/oberoesterreich.json
        skip=r"SE", # replaces trams for the time of building works
        lines={},
        river=("Donau", r"^Donau$", (48.1, 48.7)),
        onward=[("Summerau", "R3", 48.6533, 14.4418)], # to Horní Dvořiště: the timetable ends at the border
        beyond=dict(river=((-1, 0), (1, 0))), detour=1.5, no_stop=r"^TP ", # only the point where the timetable changes to the neighbouring railway
        through=[("REX1", "Linz Hauptbahnhof", "Enns"), ("S1", "Linz Ebelsberg", "Enns"), ("R70", "Obertraun-Dachsteinhöhlen", "Obertraun Koppenbrüllerhöhle")],
        rules=[
            (r"^Linz/Donau\b", "Linz"), (r"\bin OÖ\b", "in Oberösterreich"), (r" \(?OÖ\)?(?= |$)", ""),
            (r"^Leonding Leonding\b", "Leonding"), (r"^Traun Traun\b", "Traun"), (r"^Edlbach/Pyhrn", "Edlbach am Pyhrn"),
            (r"^([^/ ]+(?: [^/ ]+){0,2})/(Mühl|Vöckla|Krems|Traun|Rodl|Polsenz|Trattnach|Pram|Steyr|Enns|Gusen|Donau|Enknach|Aschach|Mattig|Pyhrnbahn)(?= |$|-)", r"\1 an der \2"),
            (r"^([^/ ]+(?: [^/ ]+){0,2})/(Inn|Engelbach|Attersee|Mondsee|Traunsee|Irrsee|Wolfgangsee|Grabensee|Fillmannsbach|Innbach|Hallstätter See|Pyhrn)(?= |$)", r"\1 am \2"),
            (r"^([^/ ]+)/Riedmark(?= |$)", r"\1 in der Riedmark"), (r"^([^/ ]+)/(Arbesbach|Gaflenz|Feldkirchen)(?= |$)", r"\1 bei \2"), (r"/Freist(adt|\.)", " bei Freistadt"),
            (r"\bb\. ?(?=[A-ZÄÖÜ])", "bei "), (r"\bSalzk\.", "Salzkammergut"), (r"M\.-Pacher", "Michael-Pacher"), (r"\bAbzw\b\.?", "Abzweigung"), (r"\bBahnh?st\b\.?", "Bahnhaltestelle"),
            (r"bf\b(?<=Schafbergbf)", "bahnhof"), (r"\bEKZ\b", "Einkaufszentrum"), (r"\bUniversität\b(?<=JKU I Universität)", "Universität"), (r"\bJKU I ", "JKU | "), (r"\behem\.", "ehemaliger"),
            (r"\(AK\)", "(Arbeiterkammer)"), (r"\bNr\.(?=\d)", "Nr. "), (r"\bFa\.(?=\w)", "Firma "),
        ],
        # One stop of the timetable, but three places around the lake; the names are from OpenStreetMap.
        platforms={"at:44:41028:0:0": "Linz Pichlinger See Nordseite", "at:44:41028:0:1": "Linz Pichlinger See Nordseite", "at:44:41028:0:2": "Linz Pichlinger See Nordseite",
                   "at:44:41028:0:40": "Linz Pichlinger See Wiener Straße", "at:44:41028:0:41": "Linz Pichlinger See Wiener Straße",
                   "at:44:41028:0:42": "Linz Pichlinger See Schwaigaustraße", "at:44:41028:0:43": "Linz Pichlinger See Schwaigaustraße"},
        # trams: the names Linz Linien use themselves
        names={"Linz/Donau Hinsenkampplatz (Rudolfstraße)": "Linz Rudolfstraße", "Linz/Donau WIFI": "Linz WIFI/LINZ AG"}),
    "salzburg": dict(
        rivers=("Enns", "Saalach"),
        name="Salzburg", iso="AT-5", lat=47.5, box=(46.9, 12.0, 48.1, 14.05),
        gtfs=["*_gtfs_flex_salzburgverkehr_*.zip", "*_gtfs_ooevv_*.zip", "*_gtfs_flex_verbundlinie_*.zip", "*_gtfs_flex_vvt_*.zip", "*_gtfs_kaerntnerlinien_*.zip"],
        rail_gtfs={"*_gtfs_flex_salzburgverkehr_*.zip": {"LEX11": ("LEX11", "REX")}, "*_gtfs_flex_verbundlinie_*.zip": {}},
        # The line beyond Mittersill is closed after a flood; its stations are from OpenStreetMap.
        rail_add={"R33": [("Mittersill", 47.28366, 12.48108), ("Rettenbach", 47.28155, 12.44987), ("Hollersbach im Pinzgau", 47.27841, 12.41581), ("Hollersbach im Pinzgau Panoramabahn", 47.27926, 12.40483),
                          ("Dorf-Pass Thurn", 47.27729, 12.38858), ("Mühlbach im Pinzgau", 47.27299, 12.37415), ("Wenns", 47.27234, 12.35449), ("Bramberg", 47.26969, 12.34461), ("Bramberg Steinach", 47.26739, 12.33801),
                          ("Habachtal-Weyerhof", 47.2571, 12.31846), ("Neukirchen am Großvenediger Vorstadl", 47.25268, 12.29818), ("Neukirchen am Großvenediger", 47.25106, 12.28218), ("Sulzbachtäler", 47.24249, 12.26062),
                          ("Rosental", 47.24363, 12.24517), ("Wald im Pinzgau", 47.24375, 12.22797), ("Wald im Pinzgau Lahnsiedlung", 47.23993, 12.20688), ("Krimml", 47.2346, 12.1964)]},
        stations={"Puch bei Hallein Urstein (FH)": "Puch Urstein (FH)"},
        tracks=[("Bad Gastein", "Böckstein"), ("Steindorf bei Straßwalchen", "Straßwalchen")],
        no_track=[("Neumarkt am Wallersee", "Straßwalchen"), ("Salzburg Gnigl", "Salzburg Hauptbahnhof"), ("Salzburg Hauptbahnhof", "Salzburg-Süd")],
        through=[("IC", "Bad Gastein", "Böckstein"), ("R3", "Salzburg Taxham Europark", "Salzburg Liefering")], ic_exits=("Böckstein",),
        town=r"OBus\)|^Albus \||\| 4[134] \||\| (51|52|53|55|60|61|62|70|71|73) \||Citybus|Stadtverkehr|Stadtbus",
        skip=r"R\d+|S\d+", lines={"SAZ": "Skibus Zauchensee", "SKI": "Skibus", "Ski": "Skibus", "TirS": "Skibus", "PHB": "Nightrace", "HAB": "Nightrace"},
        river=("Salzach", r"^Salzach$", (47.1, 48.2)), beyond=dict(river=(0, -1)),
        towns=r"Golling|Puch|St\. Georgen|Oberndorf|Berndorf|Neumarkt|Hof|Mühlbach|Schwarzach|St\. Veit|Wald|Neukirchen|Altenmarkt|Eben|St\. Martin|St\. Johann|St\. Andrä|St\. Margarethen|St\. Michael|Bruck",
        rules=[
            (r"\bAbzw\b\.?", "Abzweigung"), (r"-v\.-", "-von-"), (r"\bb\. ?(?=[A-ZÄÖÜ])", "bei "), (r"\bFa\. ?(?=\S)", "Firma "), (r"\bEKZ\b", "Einkaufszentrum"), (r"\bNr\.(?=\d)", "Nr. "), (r"^Sbg\.? ", "Salzburg "), (r"\bMedizin\.", "Medizinisches"),
            (r"\(Bf\)", "(Bahnhof)"), (r"^Gries\b", "Gries im Pinzgau"), (r"^Steindorf\b(?! bei)", "Steindorf bei Straßwalchen"), (r"\bCampingpl\.", "Campingplatz"), (r"\bOrtmitte\b", "Ortsmitte"), (r"\bDr\. ?(?=Karl-Renner)", "Dr.-"), (r"\bF\.-Hanusch", "Ferdinand-Hanusch"), (r"^Ried/Wolfgangsee\b|^Ried\b(?!/)", "Ried am Wolfgangsee"), (r"^Neumarkt/Wallersee\b", "Neumarkt am Wallersee"),
        ],
        names={"Almdorf Königsleiten H.Hofmann/Alpina": "Almdorf Königsleiten Ferienhaus Hofmann/Alpina", "Schönfeld Dr.-J.-Mehrl-Hütte": "Schönfeld Dr.-Josef-Mehrl-Hütte"}),
    "kaernten": dict(
        rivers=("Gail", "Möll"),
        name="Kärnten", iso="AT-2", lat=46.75, box=(46.3, 12.6, 47.2, 15.2),
        gtfs=["*_gtfs_kaerntnerlinien_*.zip", "*_gtfs_flex_vvt_*.zip", "*_gtfs_flex_verbundlinie_*.zip"],
        # Klagenfurt, Villach and the town lines of Spittal, Feldkirchen, St. Veit, Wolfsberg and Althofen
        town=r"^KMG Klagenfurt[^|]*\| (?!66 )|^Dr\. Richard - Villach|\| (11|12|41|42|43|68|69|81|82|83|85|86|87|625) \|",
        lines={"Event": "Eventbus", "Skibus A": "Skibus Bad Kleinkirchheim A", "Skibus B/Z": "Skibus Bad Kleinkirchheim B/Z", "Bahnhofshuttle Weissensee": "Bahnhofshuttle Weißensee", "Nightline": "Nightline Mölltal"},
        no_stop="Staatsgrenze", river=("Drau", r"^Drau", (46.3, 47.2)), beyond=dict(river=((-1, 0), (1, 0))),
        rules=[
            (r"\bim L\.", "im Lavanttal"), (r"\bi\. ?L\.", "im Lesachtal"), (r"\bin Ktn\b\.?", "in Kärnten"), (r"\ba\.d\. ?(?=[A-ZÄÖÜ])", "an der "), (r"\bb\. ?(?=[A-ZÄÖÜ])", "bei "),
            (r"/(Glan|Gail|Gurk|Drau)\b", r" an der \1"), (r"/(Wörthersee|Ossiacher See|Millstätter See|Faaker See|Längsee)\b", r" am \1"), (r"/Urbaner See\b", " am Urbaner See"),
            (r"/(Straßburg|Ebenthal)\b", r" bei \1"), (r"/Rosental\b", " im Rosental"), (r"^Pörlinghofweg/St\. ?Veit Glan", "Pörlinghofweg/St. Veit an der Glan"),
            (r"\bAbzw\b\.?", "Abzweigung"), (r"\bBahnhst\b\.?", "Bahnhaltestelle"), (r"\bG[hH]\b\.?", "Gasthaus"), (r"\bFa\.(?=\S)", "Firma "), (r"\bDr\.(?=[A-Z])", "Dr. "), (r"\bNr\.(?=\d)", "Nr. "),
        ],
        names={"St.Oswald Drau": "St. Oswald an der Drau", "St.Martin-Sittich Bahnhst (Bundesstraße)": "St. Martin-Sittich Bahnhaltestelle"},
        rail_gtfs={"*_gtfs_evu_*.zip": {"620-K": ("R", "R")}}, # Bleiburg - Maribor
        ic_exits=("Friesach", "Mallnitz-Obervellach", "St. Paul im Lavanttal")),
    "tirol": dict(
        rivers=("Drau", "Lech"),
        name="Tirol", iso="AT-7", lat=47.2, box=(46.6, 10.05, 47.8, 13.0),
        gtfs=["*_gtfs_flex_vvt_*.zip", "*_gtfs_flex_vmobil_*.zip", "*_gtfs_flex_salzburgverkehr_*.zip", "*_gtfs_kaerntnerlinien_*.zip"], # the neighbours: 760 over the Arlberg, 690 to Leogang, 101 to Carinthia
        rail_gtfs={"*_gtfs_flex_vvt_*.zip": {"DZ": None, "ZB1": ("Zillertalbahn", "R")}}, # DZ is the steam train
        # The Außerfern railway belongs to the German timetable: stations from OpenStreetMap, between Griesen and Pfronten-Steinach.
        rail_extra=[("RB60", "R", [("Ehrwald-Zugspitzbahn", 47.40956, 10.91359), ("Lermoos", 47.40538, 10.87886), ("Lähn", 47.41973, 10.8335), ("Bichlbach-Berwang", 47.42133, 10.79334),
                    ("Bichlbach Almkopfbahn", 47.42776, 10.77681), ("Heiterwang-Plansee", 47.4423, 10.74848), ("Reutte in Tirol Schulzentrum", 47.48978, 10.72499), ("Reutte in Tirol", 47.49308, 10.72164),
                    ("Pflach", 47.51389, 10.71817), ("Musau", 47.53151, 10.67276), ("Ulrichsbrücke-Füssen", 47.54299, 10.66449), ("Vils Stadt", 47.54965, 10.63195)], (47.47819, 10.94612), (47.56616, 10.57449))],
        no_stop=r"^TP ", ic_exits=("Kufstein",), through=[("REX4", "Sillian", "Weitlanbrunn")],
        apart=((46.6, 12.05, 47.16, 13.0), dict(bahn=.27, bim=.2, alle=.12)), # Osttirol moves north, closer to the rest of the Land
        # Innsbruck and the lines inside of Kufstein, Wörgl, Schwaz, Hall, Telfs, Imst, Landeck, Reutte, Kitzbühel, Jenbach and Lienz
        town=r"^IVB|^Busreisen Tirol GmbH \| \d \||\| \dS? \| (Kufstein|Schwaz|Telfs|Imst|Kitzbühel|Jenbach|Landeck Zentrum|Landeck Bahnhof|Hall i\. ?T\.( Bahnhof)?|Reutte Bahnhof|Bad Kreckelmoos|Gaimberg|Amlach|Lienz Falk\S+)\b *(:|-)|\| 1 \| Landeck - Zams|\| \dS \| |\| \d \| .*Lienz Bahnhof",
        lines={},
        line_names=[ # agency | number | route: numbers and letters of ski buses need the name of their valley
            (r"Paznaun.* \| (\d+) \| Skibus.*", r"Skibus Paznaun \1"), (r"Paznaun.* \| (\d+) \| (Kappl|Ischgl):.*", r"\2 \1"),
            (r"Bergbahnen Hochzillertal.* \| (\S+) \| .*", r"Skibus Hochzillertal \1"), (r"Fügen Bergbahn.* \| (\S+) \| .*", r"Skibus Fügen \1"),
            (r"Zillertal Arena \| (\S+) \| .*", r"Skibus Zillertal Arena \1"), (r"Zillertaler Verkehrsbetriebe AG \| ([12A-H]\d?(?: .*)?) \| .*", r"Skibus Mayrhofen \1"),
            (r"Wilder Kaiser Skibus \| (\S+) \| .*", r"Skibus Wilder Kaiser \1"), (r".* \| (\S+) \| (?:Skishow|Nachtbus) St?\..*", r"St. Anton \1"), (r".* \| (\S+) \| Skishow.*", r"Skishow St. Anton \1"),
            (r"Österreichische Postbus AG \| (\S+) \| (?:Zentrumsshuttle|St\. Jakob|Mooserkreuz|Nasserein|Untergand|Verwall|Pettneu .*|Flirsch - (?:Pettneu|Schnann).*|St\. Anton a\. A\. - Pettneu Well.*)", r"St. Anton \1"),
            (r"ARGE Tiroler Zugspitzbahn.* \| 7 \| .*", "Schulbus Ehrwald"), (r"(?:ARGE Tiroler Zugspitzbahn|Tyroltours).* \| (\d) \| .*", r"Zugspitz Arena \1"),
            (r"Deutschmann.* \| (\S+) \| .*", r"Skibus Schlick \1"), (r"Ötztaler.* \| (44|5\d|6[0-2]) \| .*", r"Skibus Sölden \1"), (r"TVB Tiroler Oberland.*", "Skibus Kaunertal"),
            (r".* \| NIED \| .*", "Skibus Niederthai"), (r"Verkehrsverbund Tirol.* \| (\S+) \| Ski.*", r"Skibus Oetz \1"), (r".* \| (Blau|Gelb) \| Ortsverkehr: Seefeld.*", r"Seefeld \1"),
            (r"Auderer.* \| (Grün|Rot) \| .*", r"Pitztal \1"), (r".* \| MÜHXI \| .*", "Dorftaxi Matrei"), (r".* \| S \| Schülerverkehr: Lienz.*", "Schulbus Lienz"), (r".* \| Achenkirch \| .*", "Skibus Achenkirch"),
            (r".* \| TirS \| .*", "Skibus Hochfilzen"),
        ],
        river=("Inn", r"^Inn$", (46.86, 47.68)), beyond=dict(river=[(-1, 1), (0, -1)]), smooth=85, # the narrow Inn valley needs a calm river
        rules=[
            (r"\bi\. ?T\.", "in Tirol"), (r"\bi\. ?P\.", "im Pitztal"), (r"\bi\. ?Z\.", "im Zillertal"), (r"\bi\. ?D\.", "in Defereggen"), (r"\bRied i\. ?O\.", "Ried im Oberinntal"), (r"\bi\. ?O\.", "in Osttirol"),
            (r"\bi\. ?St\.", "im Stubaital"), (r"\bi\. ?S\.", "im Sellrain"), (r"\bi\. ?Br\.", "im Brixental"), (r"\bi\. ?Th\.", "im Thale"), (r"\bi\. ?A\.", "im Alpbachtal"), (r"\bi\. ?I\.", "im Inntal"),
            (r"\bi\. ?H\.", "in Haus"), (r"\bi\. ?W\.", "im Walde"), (r"\ba\. ?I\.", "am Inn"), (r"\ba\. ?(Z\.|Ziller\b)", "am Ziller"), (r"\ba\. ?W\. ?K\.", "am Wilden Kaiser"), (r"\ba\. ?Br\.", "am Brenner"),
            (r"\bKals a\. ?G\.", "Kals am Großglockner"), (r"\bPrägraten a\. ?G\.", "Prägraten am Großvenediger"), (r"\ba\. ?R\.", "am Rofan"), (r"\ba\. ?L\.", "am Lech"), (r"\ba\. ?P\.", "am Pillersee"),
            (r"\bb\. ?Kb\.", "bei Kitzbühel"), (r"\bb\. ?S\.", "bei Seefeld"), (r"\bb\. ?I\.", "bei Imst"), (r"\bb\. ?L\.", "bei Landeck"),
            (r"\b(Eben|Maurach) a\. ?A\.", r"\1 am Achensee"), (r"^Fügenberg, ", "Fügenberg "), (r"^PflachReuttener", "Pflach Reuttener"), (r"\bStr\.und\b", "Straße und"), (r"/ (?=Schulstraße)", "/"),
            (r"\bDr\. Ing Paul", "Dr.-Ing. Paul"), (r"\bBlaase\b", "Blaas"), (r"\bProf Dengel", "Prof. Dengel"), (r"\bSt-Mang", "St.-Mang"),
            (r"/A\.-Hofer", "/Andreas-Hofer"), (r"\bMaurach b\. ?B\.", "Maurach bei Buch"), (r"\bAbzw\b\.?", "Abzweigung"), (r"\bApp\.", "Appartement"), (r"\bHnr\.", "Hausnummer"), (r"\bEKZ\b", "Einkaufszentrum"), (r"\bVS\b", "Volksschule"), (r"\bVZ\b", "Veranstaltungszentrum"),
            (r"\bF\. ?Grillparzer", "Franz Grillparzer"), (r"\bF\. ?Raimund", "Ferdinand Raimund"), (r"\bJ\. ?Nestroy", "Johann Nestroy"), (r"\bL\. ?Anzengruber", "Ludwig Anzengruber"), (r"\bM\. ?Pacher", "Michael Pacher"),
        ],
        names={}),
}
