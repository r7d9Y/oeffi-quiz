# 8. Smaller rivers of the Ostregion, drawn between the stops of the finished map (like in the other Bundesländer).
#    python3 scripts/region/rivers.py, needs tmp/region of the last build; running it again replaces them.
import collections, json, math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/"
sys.path[:0] = [ROOT + "scripts/land", ROOT + "scripts/region"]
import numpy as np
import shapely
from shapely.geometry import LineString
import lanes, streams
NAMES = ("Enns", "Ybbs", "Traisen", "Kamp", "Leitha")
S, OUT = ROOT + "tmp/region", ROOT + "src/data/extensions/region-buses.json"
pack, net = json.load(open(OUT)), json.load(open(S + "/netb.json")); N = net["n"]; KX = math.cos(math.radians(47.95)) * 111320
drawn = {**{s[0]: (s[1], s[2]) for s in pack["stops"]}, **{k: tuple(v[:2]) for k, v in pack["stations"].items()}}; size = {k: v[2] for k, v in pack["stations"].items()}
key = [m.get("rail") or m.get("name") for m in net["meta"][:N]]; use = [i for i in range(N) if key[i] in drawn]; print("Halte", len(use), "ohne Platz", N - len(use))
real = [net["geo"][i] for i in use] + net["cityGeo"]; place = [drawn[key[i]] for i in use] + net["cityPos"]; radius = [size.get(key[i], 3) for i in use] + [6] * len(net["cityPos"])
with open(ROOT + "scripts/region/water.py") as code: known = dict(S=S, math=math, collections=collections, json=json, LineString=LineString); exec(code.read(), known)
class Land: # everything within a few kilometres of a stop
    border = shapely.union_all(shapely.buffer(shapely.points(real), 5000, quad_segs=2))
    flat = staticmethod(lambda lon, lat: (lon * KX, -lat * 110574))
old = [w for w in pack["water"] if "river" not in w]; course = lambda w: LineString(lanes.read(w["path"]))
main = max((w for w in old if w["width"] > 20), key=lambda w: course(w).length); waters = [(known["real"]["donau"], course(main))]
ways = [p for r in [*pack["roads"], *pack["tracks"], *pack["rail"]] for p in ([lanes.read("M" + q) for q in r["path"].replace(",", " ").split("M")[1:]]) if len(p) > 1]
lower = {} # of a river that leaves the map and comes back only the part next to the Danube
for r in streams.load(Land, NAMES, 6000): lower[r[0]] = min(r, lower.get(r[0], r), key=lambda r: r[1].distance(waters[0][0]))
found = streams.fit(list(lower.values()), real, place, radius, ways, waters, 4000)
pack["water"] = old + [dict(path=lanes.text(way), width=streams.WIDTH, river=name) for name, way in found]
print({n: len(w) for n, w in found}); json.dump(pack, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
