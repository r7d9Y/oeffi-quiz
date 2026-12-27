"""What differs between the Bundesländer."""
LANDS = {
    "vorarlberg": dict(
        name="Vorarlberg", iso="AT-8", lat=47.25, box=(46.8, 9.4, 47.62, 10.3), gtfs="*_gtfs_flex_vmobil_*.zip",
        # Town buses are lighter than regional buses.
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
}
