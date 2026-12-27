#!/usr/bin/env python3
"""Build src/data/extensions/region-buses.json: every regional bus stop around the Vienna map.

Needs the two timetable downloads of data.mobilitaetsverbuende.at in the project folder,
numpy, scipy and shapely, and g++.  See docs/OSTREGION-BUSSE.md.
"""
import os, subprocess, sys, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE, WORK = ROOT + "/scripts/region", ROOT + "/tmp/region"
WATER = """[out:json][timeout:80][bbox:47.4,14.4,48.9,17.3];
way["waterway"="river"]["name"~"^(Donau|Dunaj|Dunaj / Donau|Donau / Dunaj|March|Morava|March / Morava|Morava / March|Thaya|Dyje|Dyje / Thaya|Thaya / Dyje)$"];
out geom;
relation["natural"="water"]["name"~"Neusiedler See"];
out geom;"""
def run(*command):
    print("→", os.path.basename(command[1] if command[0] == sys.executable else command[0]), flush=True)
    subprocess.run(command, check=True)
def step(name, *arguments):
    run(sys.executable, f"{HERE}/{name}.py", WORK, *arguments)
os.makedirs(WORK, exist_ok=True)
if not os.path.exists(WORK + "/region-water.json"):
    request = urllib.request.Request("https://overpass-api.de/api/interpreter",
        urllib.parse.urlencode({"data": WATER}).encode(), {"User-Agent": "transit-map-builder/1.0"})
    with urllib.request.urlopen(request, timeout=120) as answer, open(WORK + "/region-water.json", "wb") as out:
        out.write(answer.read())
step("timetable"); step("graph"); step("names")
step("network", "0.4", "0.1", "b", "40")
step("spread", "netb.json")
if "--prepare" in sys.argv:
    sys.exit()
run("g++", "-O3", "-march=native", "-std=c++17", "-pthread", "-o", WORK + "/layout", HERE + "/layout.cpp")
threads = str(max(1, (os.cpu_count() or 4) - 3))
run(WORK + "/layout", WORK + "/anneal.in", WORK + "/long.out", "40", "300", threads, "8")
run(WORK + "/layout", WORK + "/anneal.in", WORK + "/final.out", "0", "120", threads, "8", "3", WORK + "/long.out", "32")
step("pack", ROOT + "/src/data/extensions/region-buses.json", "final.out", "spread.json", "anneal.in")
step("rivers")
