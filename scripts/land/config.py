"""What differs between the Bundesländer."""
LANDS = {
    "vorarlberg": dict(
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
        name="Steiermark", iso="AT-6", lat=47.2, box=(46.55, 13.5, 47.9, 16.2), gtfs="*_gtfs_flex_verbundlinie_*.zip", rail_gtfs=["*_gtfs_flex_verbundlinie_*.zip"],
        # Graz, Leoben, Bruck-Kapfenberg-Trofaiach, Aichfeld, Schladming and the lines called Citybus or Stadtverkehr
        town=r"^Graz Linien|^Klinikbus|^Stadtwerke Leoben|^Mürztaler Verkehrsgesellschaft mbH \| \d\d? |\| 965[A-D]? \||Citybus|Stadtverkehr|Aichfeldbus",
        lines={"LKH": "Klinikbus", "KAI": "Skibus Kaiserau", "MIT": "Skibus Tauplitzalm", "RVB": "Nightrace", "HAB": "Nightrace", "PHB": "Nightrace", "BWP": "Wanderbus", "Event": "Eventbus"},
        ic_exits=("Neumarkt", "Weststeiermark"), # only long-distance trains go on from here
        not_tram="MT", no_stop="Tarifpunkt", river=("Mur", r"^Mur$", (46.5, 47.6)), beyond=dict(river=((-1, 0), (1, 0))),
        rules=[
            (r"\bAbzw\b\.?", "Abzweigung"), (r"\bb\. ?(?=[A-ZÄÖÜ])", "bei "), (r"\bKfh\b", "Kaufhaus"), (r"\bin Stmk\b", "in Steiermark"), (r"\bEKZ\b", "Einkaufszentrum"), (r"\bIG\b", "Industriegebiet"), (r"\bFa\.(?=\S)", "Firma "), (r"\bDr\.(?=[A-Z])", "Dr. "),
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
        name="Oberösterreich", iso="AT-4", lat=48.1, box=(47.45, 12.7, 48.8, 15.05),
        # Linz has a file of its own; the neighbours run lines to places like Mondsee, Weyer and Sandl.
        gtfs=["*_gtfs_ooevv_*.zip", "*_gtfs_esg_*.zip", "*_gtfs_flex_salzburgverkehr_*.zip", "*_gtfs_vor_*.zip", "*_gtfs_flex_verbundlinie_*.zip"],
        # Local railways that are missing in the file of the railways: number -> name and kind, None leaves a line out.
        rail_gtfs={"*_gtfs_ooevv_*.zip": {"143": ("LILO", "R"), "160": ("Vorchdorferbahn", "R"), "161": ("Traunseetram", "R"), "180": ("Atterseebahn", "R")},
                   "*_gtfs_flex_salzburgverkehr_*.zip": {"LEX11": ("LEX11", "REX")}},
        town=r"Linz Linien|Wels Linien|Stadtbetriebe Steyr",
        town_lines=r"^(51[123]|63[1-4]|72[1-9]) |CITYBUS|Stadtbus|^657 Ortsverkehr",
        no_stop=r"^TP ", # border points, not stations
        not_tram="50", # the Pöstlingbergbahn is a mountain railway
        skip=r"SE", # replaces trams for the time of building works
        lines={},
        river=("Donau", r"^Donau$", (48.1, 48.7)),
        beyond=dict(river=(1, 0)),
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
        names={}),
}
