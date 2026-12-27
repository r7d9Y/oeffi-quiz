"""Bring the network of a Bundesland onto a grid with 45° angles.

Same method as the Ostregion map (scripts/region), only without a city plan in the middle:
relax, pull dense towns apart, smooth the water, then simulated annealing in layout.cpp.
"""
import collections, heapq, math, os, subprocess, sys
import numpy as np
from multiprocessing.pool import ThreadPool
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from scipy.spatial import Delaunay, cKDTree
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
SPACE, NEAR, GRID = 40, 32, 6

def thin(edges, pos):
    """drop express connections that only skip stops in between"""
    near = collections.defaultdict(dict)
    for a, b in edges: near[a][b] = near[b][a] = math.dist(pos[a], pos[b])
    def around(a, b, limit):
        heap, best = [(0, a)], {a: 0}
        while heap:
            c, p = heapq.heappop(heap)
            if p == b: return True
            if c > best[p]: continue
            for n, d in near[p].items():
                if {p, n} != {a, b} and c + d <= limit and c + d < best.get(n, 1e18): best[n] = c + d; heapq.heappush(heap, (c + d, n))
    for a, b in sorted(edges, key=lambda e: (-math.dist(pos[e[0]], pos[e[1]]), e)):
        d = near[a][b]; limit = d * 1.25 + 60 if d < 1500 else d * 1.6 if d < 4000 else d * 3 + 4000
        if len(near[a]) > 1 and len(near[b]) > 1 and around(a, b, limit): del near[a][b], near[b][a]
    return sorted((a, b) for a in near for b in near[a] if a < b)

def solve(n, rows, w, target, pin, pull):
    a, b = rows.T; r = range(n)
    M = coo_matrix((np.r_[w, w, -w, -w, np.full(n, pull)], (np.r_[a, b, a, b, r], np.r_[a, b, b, a, r])), shape=(n, n)).tocsc()
    rhs = pin * pull
    np.add.at(rhs, a, -(w[:, None] * target)); np.add.at(rhs, b, w[:, None] * target); return splu(M).solve(rhs)

def octilinear(points):
    P = [(round(x / GRID) * GRID, round(y / GRID) * GRID) for x, y in points]; out = [P[0]]
    for (ax, ay), (bx, by) in zip(P, P[1:]):
        dx, dy = bx - ax, by - ay; m = min(abs(dx), abs(dy)); sx, sy = np.sign(dx) * m, np.sign(dy) * m; c = (ax + sx, ay + sy)
        if len(out) > 1:
            px, py = out[-1][0] - out[-2][0], out[-1][1] - out[-2][1]
            bend = lambda q: -(px * (q[0] - ax) + py * (q[1] - ay)) / (math.hypot(px, py) * math.hypot(q[0] - ax, q[1] - ay) + 1e-9) if q != (ax, ay) else 1
            c = min((c, (bx - sx, by - sy)), key=bend)
        for p in (c, (bx, by)):
            if p != out[-1]: out.append((float(p[0]), float(p[1])))
    return out

def fitted(way, stops, step=12, wide=84):
    """river at 45 degrees that stays close to its way, passes between the stops and has few bends (shortest path on a grid)"""
    line = LineString(way); tree = cKDTree(stops); near = {}; D = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]; bend = (0, 60, 260)
    def cell(c): # cost per length, how far along the river
        if c not in near:
            p = Point(c[0] * step, c[1] * step); d = line.distance(p); s = tree.query((p.x, p.y))[0]
            near[c] = ((d / 22) ** 2 + 5 * max(0, 1 - s / 26) + .15, line.project(p)) if d <= wide else None
        return near[c]
    at = lambda p: (round(p[0] / step), round(p[1] / step)); a, b = at(way[0]), at(way[-1]); todo = [(0, a, -1)]; cost = {(a, -1): 0}; back = {}
    while todo:
        c, p, d = heapq.heappop(todo)
        if c > cost[p, d]: continue
        if p == b: break
        for k, (dx, dy) in enumerate(D):
            turn = 0 if d < 0 else min((k - d) % 8, (d - k) % 8); q = (p[0] + dx, p[1] + dy)
            if turn > 2 or not cell(q) or abs(cell(q)[1] - cell(p)[1]) > 70: continue
            n = c + bend[turn] + (cell(p)[0] + cell(q)[0]) / 2 * step * math.hypot(dx, dy)
            if n < cost.get((q, k), 1e18): cost[q, k] = n; back[q, k] = (p, d); heapq.heappush(todo, (n, q, k))
    else: return None
    out = [(p, d)]
    while out[-1] in back: out.append(back[out[-1]])
    out = [(float(x * step), float(y * step)) for (x, y), _ in out[::-1]]
    return [out[0], *[q for p, q, r in zip(out, out[1:], out[2:]) if (q[0] - p[0], q[1] - p[1]) != (r[0] - q[0], r[1] - q[1])], out[-1]]

def sample(line, step): n = max(2, round(line.length / step) + 1); return [line.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, n)]

def settle(P, G, N0, F, R, edges, lines):
    """Lines without a connection to the rest have drifted: they go back next to the stops they are close to in reality."""
    group = list(range(F))
    def root(i):
        while group[i] != i: group[i] = group[group[i]]; i = group[i]
        return i
    for a, b in edges: group[root(a)] = root(b)
    parts = collections.defaultdict(list)
    for i in range(F): parts[root(i)].append(i)
    parts = sorted(parts.values(), key=len, reverse=True); fixed = list(parts[0]); steps = sorted(((x, y) for x in range(-90, 91) for y in range(-90, 91)), key=lambda s: math.hypot(*s))
    for part in parts[1:]:
        stops = [i for i in part if i < N0]; base = [i for i in fixed if i < N0]; tree = cKDTree(G[base]); move, total = np.zeros(2), 0
        for i in stops:
            for d, j in zip(*tree.query(G[i], 4)):
                j = base[j]; d = max(d, 1); move += (P[j] + (G[i] - G[j]) / d * SPACE * 1.15 * np.clip(d / 600, .8, 30) ** .4 - P[i]) / d; total += 1 / d
        move /= total; others = set(part); known = STRtree([Point(P[i]) for i in base])
        ways = [LineString([P[a], P[b]]) for a, b in edges if a not in others]; net = STRtree([*ways, *map(LineString, lines.values())]); own = [(a, b) for a, b in edges if a in others]
        wide = [*[4] * len(ways), *[20 if k == "river" else 6 for k in lines]]; pools = [Polygon(l).buffer(0) for k, l in lines.items() if k == "lake"]
        if np.hypot(*move) > 60:
            for x, y in steps:
                at = np.round((P[stops[0]] + move) / GRID) * GRID + np.array([x, y]) * GRID - P[stops[0]]; spots = [Point(P[i] + at) for i in stops]
                if len(known.query(spots, predicate="dwithin", distance=26)[0]) or any(net.geometries[k].distance(p) < R[i] + wide[k] + 4 for i, p in zip(stops, spots) for k in net.query(p.buffer(40))) or any(l.contains(p) for l in pools for p in spots): continue
                new = [LineString([P[a] + at, P[b] + at]) for a, b in own]
                if new and (len(net.query(new, predicate="intersects")[0]) or len(known.query(new, predicate="dwithin", distance=12)[0])): continue
                P[part] += at; break
        fixed += part
    return P

def spiky(line):
    d = np.diff(np.array(line), axis=0); d = d[np.hypot(*d.T) > 1e-6]
    return bool(((d[1:] * d[:-1]).sum(1) < -1e-6).any())

def arrange(places, roads, rails, water, work, tag, size, sweeps=40, moves=300, repair=32, reuse=False, smooth=55, fit=False):
    """places: geographic points; roads, rails: index pairs; returns stop positions, rail bends and water on the map"""
    G = [tuple(p) for p in places]; N0 = len(G); chains = {}
    step = 1500 if roads else 4000 # as far apart as the stops, so that the water keeps its shape next to them
    for k, line in water.items():
        pts = sample(line, step) if k == "river" else sample(LineString(line.simplify(300).exterior.coords), max(step, 2500))[:-1]
        chains[k] = list(range(len(G), len(G) + len(pts))); G += pts
    G = np.array(G); N = len(G); wet = [e for k, c in chains.items() for e in [*zip(c, c[1:]), *([(c[-1], c[0])] if k == "lake" else [])]]
    pairs = lambda l: np.array(l, int).reshape(-1, 2); net = np.r_[pairs(roads), pairs(rails), pairs(wet)]
    T = Delaunay(G + np.random.default_rng(1).normal(0, .5, G.shape)).simplices
    D = np.unique(np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [0, 2]]], 1), axis=0); D = D[np.hypot(*(G[D[:, 0]] - G[D[:, 1]]).T) < 25000]
    rows = np.r_[net, D]; vec = G[rows[:, 1]] - G[rows[:, 0]]; l = np.maximum(np.hypot(*vec.T), 1); want = SPACE * 1.15 * np.clip(l / 600, .8, 30) ** .4; nn = len(net)
    w = np.r_[np.where(l[:len(roads)] < 4000, 1, .1), np.full(len(rails), .12 if roads else 1), np.full(len(wet), .3), .1 * np.minimum(1, (900 if roads else 6000) / l[nn:])]
    cross = lambda u, v: u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; area = lambda X: np.sign(cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])); s0 = area(G); best = None
    pin = (G - G.mean(0)) * np.median(want / l)
    for _ in range(16 if roads else 1):
        q = solve(N, rows, w, vec / l[:, None] * want[:, None], pin, 1e-6); flipped = area(q) != s0; bad = np.zeros(N, bool); bad[np.unique(T[flipped])] = True
        w[nn:] *= np.where(bad[D].any(1), 1.6, 1)
        if best is None or flipped.sum() < best[0]: best = (flipped.sum(), q)
    # The few stations of a railway map keep their real places, only towns are pulled apart.
    X, gap = (best[1], NEAR) if roads else (pin / np.median(want / l) * 46 / np.median(l[:nn - len(wet)]), 46); iswet = np.zeros(N, bool); iswet[N0:] = True
    for it in range(36): # pull dense towns apart, keep the shape
        dm = gap * min(1, .4 + it * .03); T2 = Delaunay(X + np.random.default_rng(2).normal(0, .01, X.shape)).simplices
        E = np.unique(np.sort(np.r_[T2[:, [0, 1]], T2[:, [1, 2]], T2[:, [0, 2]]], 1), axis=0); r = np.r_[E, net]; v = X[r[:, 1]] - X[r[:, 0]]; ln = np.maximum(np.hypot(*v.T), 1e-3)
        need = np.where(iswet[r].any(1), np.where(iswet[r].all(1), 0, dm * .8), dm); f = np.clip(need / ln, 1, 1.5); X = solve(N, r, 1 / (ln * f) ** 2 * np.where(f > 1, 3, 1), v * f[:, None], X, 1e-7)
    lines = {}
    for k, c in chains.items():
        P = [tuple(X[i]) for i in c]
        if k == "lake": P.append(P[0])
        P = np.array(LineString(P).simplify(smooth).coords)
        while k == "river" and len(P) > 3: # where the towns next to it are pulled apart the river can fold back on itself
            v = P[1:] - P[:-1]; v /= np.maximum(np.hypot(*v.T), 1e-6)[:, None]; turn = (v[:-1] * v[1:]).sum(1)
            if turn.min() > -.3: break
            P = np.delete(P, turn.argmin() + 1, 0)
        tol = smooth; lines[k] = octilinear(P)
        while k == "river" and tol < 400 and spiky(lines[k]): tol *= 1.3; lines[k] = octilinear(np.array(LineString(P).simplify(tol).coords)) # a narrow bend would lie on top of itself
    if fit and roads and "river" in lines:
        way = fitted([tuple(X[i]) for i in chains["river"]], X[:N0])
        if way and LineString(way).is_simple: lines["river"] = way
    if len(lines) == 2: # the river ends in the lake
        for end in (0, -1):
            if water["river"].coords and water["lake"].distance(Point(water["river"].coords[end])) < 2500:
                p = np.array(lines["river"][end]); s = LineString(lines["lake"]); q = np.array(s.interpolate(s.project(Point(p))).coords[0]); q += (q - p) / (np.hypot(*(q - p)) or 1) * 12
                way = octilinear([p, q])[1:]; lines["river"] = lines["river"] + way if end else way[::-1] + lines["river"]
    # rails get bend points on long stretches
    Z, ZG, tracks = [*map(tuple, X[:N0])], [*map(tuple, G[:N0])], []
    for a, b in rails:
        k = max(0, round(math.dist(X[a], X[b]) / 70) - 1); c = [a]
        for j in range(k):
            t = (j + 1) / (k + 1); c.append(len(Z)); Z.append(tuple(X[a] * (1 - t) + X[b] * t)); ZG.append(tuple(G[a] * (1 - t) + G[b] * t))
        tracks.append([*c, b])
    Z, ZG = np.array(Z), np.array(ZG); F = len(Z); allE = pairs([*roads, *[e for c in tracks for e in zip(c, c[1:])]]); nb = len(roads)
    real = [LineString([ZG[a], ZG[b]]) for a, b in allE]; i, j = STRtree(real).query(real, predicate="crosses"); crossing = [(int(a), int(b)) for a, b in zip(i, j) if a < b]
    count = lambda g: 0 if g.is_empty else len(getattr(g, "geoms", [g])); bow = {} # bend points of tracks whose straight line only cuts off a bow of the river
    if "river" in water: bow = {j: c[0] for c in tracks for j in c[1:-1] if count(LineString([ZG[c[0]], ZG[c[-1]]]).intersection(water["river"])) % 2 == 0}
    # every stop starts on its real side of the water
    if "river" in lines:
        rl, ml = water["river"], LineString(lines["river"])
        def side(line, p): # sign of the nearest piece; at a bend the piece that faces the point more
            C = np.array(line.coords); A, U = C[:-1], C[1:] - C[:-1]; n = np.maximum((U ** 2).sum(1), 1e-9); q = np.array(p) - A; t = np.clip((q * U).sum(1) / n, 0, 1); d = np.hypot(*(q - U * t[:, None]).T)
            k = np.where(d < d.min() + 1e-6 * (1 + d.min()))[0]; off = (U[k, 0] * q[k, 1] - U[k, 1] * q[k, 0]) / np.sqrt(n[k]); j = k[np.argmax(abs(off))]
            return np.sign(off[np.argmax(abs(off))]), A[j], U[j] / math.sqrt(n[j])
        for i in range(F):
            d = ml.distance(Point(Z[i])); inner = lambda line, p: 1e-6 < line.project(Point(p), normalized=True) < 1 - 1e-6
            if d < 300 and inner(rl, ZG[i]) and inner(ml, Z[i]) and (side(rl, ZG[bow.get(i, i)])[0] != side(ml, Z[i])[0] or d < 17):
                want_ = side(rl, ZG[bow.get(i, i)])[0]; p = np.array(ml.interpolate(ml.project(Point(Z[i]))).coords[0]); u = side(ml, Z[i])[2]
                for f in (1, 1.6, 2.4):
                    z = p + np.array([-u[1], u[0]]) * want_ * (24 + min(d, 60) * .3 + (i * 7 % 5) * 3) * f
                    if side(ml, z)[0] == want_ and ml.distance(Point(z)) > 16: break
                else: z = Z[i] if side(ml, Z[i])[0] == want_ and d > 9 else z
                Z[i] = z
    if "lake" in lines:
        lake = Polygon(lines["lake"]).buffer(0); shore = LineString(lines["lake"])
        for i in range(F):
            p = Point(Z[i])
            if lake.contains(p) or shore.distance(p) < 12:
                s = np.array(shore.interpolate(shore.project(p)).coords[0]); u = s - Z[i] if lake.contains(p) else Z[i] - s; Z[i] = s + u / (np.hypot(*u) or 1) * (18 + i * 7 % 13)
    need = [count(g.intersection(water["river"])) % 2 if "river" in water and not (a in bow or b in bow) else 0 for g, (a, b) in zip(real, allE.tolist())]
    at = collections.defaultdict(list); turns = []; rail_turn = 6 if roads else 2.6 # straight railways through all the buses
    for i, (u, v) in enumerate(allE): at[u].append((i, v)); at[v].append((i, u))
    for v, around in at.items():
        for kind in (0, 1):
            k = [(i, o, math.atan2(*(ZG[o] - ZG[v])[::-1])) for i, o in around if (i >= nb) == bool(kind)]; used = set()
            for d, i, j in sorted((abs(math.pi - abs(math.remainder(x[2] - y[2], 2 * math.pi))), x[0], y[0]) for p, x in enumerate(k) for y in k[:p]):
                if i in used or j in used or (len(k) > 2 and d > 1.2): continue
                used |= {i, j}; turns.append((v, i, j, (rail_turn if kind else 1.8) if len(k) == 2 else (.8 * rail_turn if kind else 1.1)))
    ln = np.maximum(np.hypot(*(ZG[allE[:, 1]] - ZG[allE[:, 0]]).T), 1); dirs = (ZG[allE[:, 1]] - ZG[allE[:, 0]]) / ln[:, None]; wish = np.where(np.arange(len(allE)) < nb, 36 * np.clip(ln / 600, .9, 8) ** .25, 45)
    R = [size[i] if i < N0 else 1 for i in range(F)]; path = f"{work}/{tag}"
    with open(path + ".in", "w") as f:
        f.write(f"{F} {F} {len(allE)} {nb} {len(turns)} {len(crossing)} 0 {sum(len(c) - 1 for c in lines.values())}\n")
        f.writelines(f"{x} {y} {r}\n" for (x, y), r in zip(Z, R))
        f.writelines(f"{a} {b} {dirs[i][0]} {dirs[i][1]} {wish[i]} {need[i]} 0 0\n" for i, (a, b) in enumerate(allE))
        f.writelines("%d %d %d %g\n" % t for t in turns); f.writelines("%d %d\n" % c for c in crossing)
        for k, c in lines.items(): f.writelines(f"{a[0] + .37} {a[1] + .21} {b[0] + .37} {b[1] + .21} {0 if k == 'river' else 2}\n" for a, b in zip(c, c[1:]))
    program = work + "/layout"; source = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../region/layout.cpp")
    if not os.path.exists(program) or os.path.getmtime(program) < os.path.getmtime(source): subprocess.run(["g++", "-O3", "-march=native", "-std=c++17", "-pthread", "-o", program, source], check=True)
    if not (reuse and os.path.exists(path + ".out") and len(np.loadtxt(path + ".out")) == F): # --draw keeps the places and only draws again
        threads = os.environ.get("LAND_THREADS") or str(max(1, ((os.cpu_count() or 4) - 2) // 4) if roads else 2)
        def attempt(job):
            hot, seed = job; out = f"{path}.{hot}.{seed}"; first = out + ".long"
            with open(out + ".log", "w") as log:
                subprocess.run([program, path + ".in", first, str(sweeps), str(moves), threads, str(hot), str(seed)], check=True, stdout=log)
                subprocess.run([program, path + ".in", out, "0", "120", threads, "8", "3", first, str(repair)], check=True, stdout=log)
            Q = np.loadtxt(out); v = Q[allE[:, 1]] - Q[allE[:, 0]]; m = np.maximum(np.hypot(*v.T), 1e-6); u = np.abs(v); own = np.arange(len(allE)) >= nb
            off = ((1 - (v * dirs).sum(1) / m) ** 1.5)[own].sum(); bent = (np.minimum(np.minimum(u[:, 0], u[:, 1]), abs(u[:, 0] - u[:, 1])) > .15); bent = bent.sum() + 3 * bent[own].sum()
            river_ = LineString(lines["river"]) if "river" in lines else LineString()
            wrong = sum(count(LineString([Q[a], Q[b]]).intersection(river_)) % 2 != need[i] for i, (a, b) in enumerate(allE)) if "river" in lines else 0
            close = len(cKDTree(Q[:N0]).query_pairs(20 if not roads else 12)); corners = sum(1 - (v[i] * (1 if allE[i][1] == w else -1)) @ (v[j] * (-1 if allE[j][1] == w else 1)) / (m[i] * m[j]) for w, i, j, _ in turns if i >= nb)
            segs = [LineString([Q[a], Q[b]]) for a, b in allE]; i, j = STRtree(segs).query(segs, predicate="crosses"); extra = len({(int(a), int(b)) for a, b in zip(i, j) if a < b} - set(crossing))
            wet = 0 if roads or "river" not in lines else sum(river_.distance(Point(q)) < 24 for q in Q[:N0]) # stations in the river
            wade = 0 if roads or "river" not in lines else sum(LineString([Q[a], Q[b]]).intersection(river_.buffer(15)).length for a, b in allE[nb:]) / 30 # along the river, but not in it
            return round(float(wade + wet * 15 + off * 4 + bent * 2 + wrong * 20 + close * 5 + corners * 3 + extra * (3 if roads else 15) + (m[own] > 130).sum()), 2), wrong, int(bent), round(float(corners), 1), extra, out
        jobs = [(8, seed) for seed in range(1, 1 + int(os.environ.get("LAND_TRIES", 3)))] if roads else [(hot, seed) for hot in (1, 2, 3.5, 6) for seed in range(1, 1 + int(os.environ.get("LAND_SEEDS", 5)))] # several tries, the best one wins
        with ThreadPool(int(os.environ.get("LAND_POOL", 3 if roads else 6))) as pool: tries = pool.map(attempt, jobs, chunksize=1)
        print(tag, "beste", sorted(tries)[:3], flush=True); os.replace(min(tries)[-1], path + ".out")
        for t in tries:
            for old in (t[-1], t[-1] + ".long", t[-1] + ".log"):
                if os.path.exists(old): os.remove(old)
    P = settle(np.loadtxt(path + ".out"), G, N0, F, R, allE.tolist(), lines)
    return np.round(P, 1), R, allE.tolist(), need, tracks, lines
