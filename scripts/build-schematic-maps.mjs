/**
 * Draw the town bus maps.
 * Usage: node scripts/build-schematic-maps.mjs [--search] [id ...]   (without IDs: all, in parallel)
 * --search tries several starts per map and remembers the best one (minutes instead of seconds).
 */
import { readFileSync, readdirSync, writeFileSync, mkdirSync } from "node:fs";
import { Worker, isMainThread, workerData, parentPort } from "node:worker_threads";
import { availableParallelism, cpus } from "node:os";
import { fileURLToPath } from "node:url";
import { distance, layout } from "./schematic-layout.mjs";
import { layTracks } from "./schematic-rail.mjs";
const root = new URL("../", import.meta.url);
const source = (id) => JSON.parse(readFileSync(new URL(`scripts/reference/schematic/${id}.json`, root)));
const WATER = 15;
// Towns look like the Vienna maps: thin blue buses, broad railway.
const TOWN = { bus: { step: 4, width: 2.2 }, rail: { step: 8.6, width: 6 }, symbol: 3.7, station: 5.6, colour: { bus: "#3f6fc4", rail: "#009ee3", BB: "#2f7fc1" } };
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9äöüßéáó]/g, "");
const round = (v) => Math.round(v * 100) / 100;

function prepare(data) {
  const names = Object.keys(data.stops), index = new Map(names.map((n, i) => [n, i])), count = names.length;
  const lat = names.reduce((s, n) => s + data.stops[n][1], 0) / names.length, k = Math.cos((lat * Math.PI) / 180);
  const flat = ([x, y]) => [x * k * 111320, -y * 110574];
  const geo = names.map((n) => flat(data.stops[n]));
  const P = geo;
  const between = (a, b) => Math.hypot(geo[a][0] - geo[b][0], geo[a][1] - geo[b][1]);
  // Branches of one line (1A and 1B in one colour) share a lane.
  const services = Object.entries(data.lines).map(([name, l]) => ({ name, mode: "bus", colour: l.colour, stops: l.stops.map((n) => index.get(n)) }));
  const lines = [];
  Object.entries(data.lines).forEach(([name, l], r) => {
    const own = l.edges.map((e) => e.map((n) => index.get(n)));
    let lane = lines.find((o) => l.colour && o.colour === l.colour && parseInt(o.name) === parseInt(name));
    if (!lane) lines.push((lane = { name, kind: "bus", colour: l.colour, stops: [], edges: [], members: [] }));
    lane.members.push(r); lane.stops.push(...services[r].stops); lane.edges.push(...own);
  });
  // An express edge follows the stops of other lines on (nearly) the same way.
  const key = (a, b) => (a < b ? `${a}-${b}` : `${b}-${a}`);
  for (let pass = 0; pass < 4; pass++) {
    const around = names.map(() => new Set());
    for (const l of lines) for (const [a, b] of l.edges) { around[a].add(b); around[b].add(a); }
    for (const l of lines) l.edges = l.edges.flatMap(([a, b]) => {
      const via = [...around[a]].filter((c) => c !== b && around[b].has(c) && between(a, c) + between(c, b) < 1.12 * between(a, b) + 15)
        .sort((c, d) => between(a, c) + between(c, b) - between(a, d) - between(d, b))[0];
      return via === undefined ? [[a, b]] : [[a, via], [via, b]];
    });
  }
  // One direction often skips a stop of the other: no second track beside it.
  for (const l of lines) for (let again = true; again;) {
    const has = (a, b) => l.edges.some(([c, d]) => (a === c && b === d) || (a === d && b === c));
    const k = l.edges.findIndex(([a, b]) => names.some((_, c) => c !== a && c !== b && has(a, c) && has(c, b) && between(a, c) + between(c, b) < 1.5 * between(a, b) + 60));
    again = k >= 0; if (again) l.edges.splice(k, 1);
  }
  // Trains: one broad line for all of them, a second one for the Badner Bahn.
  const typical = lines.flatMap((l) => l.edges.map(([a, b]) => between(a, b))).sort((a, b) => a - b)[Math.floor(lines.reduce((s, l) => s + l.edges.length, 0) * 0.4)];
  const point = (p) => { P.push(p); names.push(`~${P.length}`); if (P !== geo) geo.push(p); return P.length - 1; };
  const chains = [];
  for (const kind of ["rail", "BB"]) {
    const own = Object.entries(data.rail?.lines ?? {}).filter(([n]) => (n === "BB") === (kind === "BB"));
    if (!own.length) continue;
    const line = { name: kind, kind, stops: [], edges: [], members: [] };
    for (const [name, stops] of own) { line.members.push(services.length); services.push({ name, mode: "rail", kind, stops: stops.map((n) => index.get(n)) }); line.stops.push(...services.at(-1).stops); }
    const join = (nodes, by, toward) => { nodes.slice(1).forEach((b, i) => line.edges.push([nodes[i], b])); chains.push({ nodes, by, exit: toward !== undefined, toward, line: lines.length }); };
    for (const [from, to, group, by] of data.rail.tracks) if (group === kind) {
      const a = index.get(from), b = index.get(to), n = Math.min(3, Math.floor(between(a, b) / (3.5 * typical)));
      join([a, ...Array.from({ length: n }, (_, i) => point([0, 1].map((d) => geo[a][d] + ((geo[b][d] - geo[a][d]) * (i + 1)) / (n + 1)))), b], by);
    }
    // Where a track leaves the map: a dotted stub towards the next station.
    const stubs = [];
    for (const [from, to, group, by] of data.rail.exits) if (group === kind) {
      const a = index.get(from), q = flat(to), t = Math.atan2(q[1] - geo[a][1], q[0] - geo[a][0]), twin = stubs.find((s) => s.a === a && Math.cos(s.t - t) > 0.9);
      if (twin) { chains.find((x) => x.nodes.at(-1) === twin.v).by.push(...by); continue; }
      const v = point([geo[a][0] + 1.5 * typical * Math.cos(t), geo[a][1] + 1.5 * typical * Math.sin(t)]);
      stubs.push({ a, t, v }); join([a, v], [...by], t);
    }
    lines.push(line);
  }
  const edges = [], edgeOf = new Map();
  lines.forEach((l, r) => {
    for (const [a, b] of l.edges) {
      const id = key(a, b);
      if (!edgeOf.has(id)) { edgeOf.set(id, edges.length); edges.push({ a: Math.min(a, b), b: Math.max(a, b), lines: [] }); }
      const e = edges[edgeOf.get(id)]; if (!e.lines.includes(r)) e.lines.push(r);
    }
  });
  return { data, names, P, flat, lines, services, edges, edgeOf, count, chains, style: TOWN };
}

function build(id, seed, moves) {
  const g = prepare(source(id)), { data, names, P, lines, edges } = g;
  const at = names.map(() => []); edges.forEach((e, i) => { at[e.a].push(i); at[e.b].push(i); });
  const { style, count } = g, step = (r) => style[lines[r].kind === "bus" ? "bus" : "rail"].step;
  const broad = (i) => edges[i].lines.reduce((s, r) => s + step(r), 0), isRail = (i) => edges[i].lines.every((r) => lines[r].kind !== "bus");
  const nodes = names.map((_, v) => ({ x: P[v][0], y: P[v][1], bend: v >= count && at[v].length > 1,
    radius: v >= count ? 3 : Math.max(at[v].some(isRail) ? style.station : style.symbol, ...at[v].map((i) => (broad(i) / 2) * (at[v].filter((j) => broad(j) > 12).length > 2 ? 1.25 : 1) + 1)) }));
  const turns = [];
  names.forEach((_, v) => at[v].forEach((e, i) => at[v].slice(0, i).forEach((f) => {
    const shared = edges[e].lines.filter((l) => edges[f].lines.includes(l) && (at[v].filter((h) => edges[h].lines.includes(l)).length === 2)).length;
    if (shared) turns.push({ node: v, e, f, weight: 1.6 * (1 + 0.35 * (shared - 1)) * (isRail(e) && isRail(f) ? 3 : 1) });
  })));
  const drawn = edges.map((e, i) => ({ a: e.a, b: e.b, width: broad(i), loose: isRail(i) }));
  const rivers = [];
  for (const river of data.rivers) {
    // Keep one point about every stop distance, bends included.
    const pts = river.path.map(g.flat), typical = edges.map((e) => Math.hypot(P[e.a][0] - P[e.b][0], P[e.a][1] - P[e.b][1])).filter((_, i) => !isRail(i)).sort((a, b) => a - b)[Math.floor(edges.filter((_, i) => !isRail(i)).length * 0.4)];
    const step = 1.6 * typical, kept = [pts[0]];
    for (const p of pts.slice(1)) for (let d; (d = Math.hypot(p[0] - kept.at(-1)[0], p[1] - kept.at(-1)[1])) > step;) {
      const q = kept.at(-1), t = Math.min(1, (1.02 * step) / d); kept.push([q[0] + (p[0] - q[0]) * t, q[1] + (p[1] - q[1]) * t]);
    }
    if (kept.length < 3) continue;
    // Only the part near the stops, with some room at both ends.
    const near = kept.map((p, i) => i).filter((i) => P.some((q) => Math.hypot(q[0] - kept[i][0], q[1] - kept[i][1]) < 5 * typical));
    if (!near.length) continue;
    kept.splice(Math.min(...[near.at(-1) + 7, kept.length])); kept.splice(0, Math.max(0, near[0] - 6));
    // A side arm starts and ends in the main river.
    const main = rivers.find((r) => r.name === river.into), joint = ([x, y]) => main.chain.reduce((a, b) => (Math.hypot(nodes[a].x - x, nodes[a].y - y) < Math.hypot(nodes[b].x - x, nodes[b].y - y) ? a : b));
    const chain = kept.map(([x, y], i) => (main && (i === 0 || i === kept.length - 1) ? joint([x, y]) : nodes.push({ x, y, radius: WATER / 2 - 2, water: true }) - 1));
    chain.slice(1).forEach((b, i) => { drawn.push({ a: chain[i], b, width: WATER, water: true }); if (i) turns.push({ node: chain[i], e: drawn.length - 2, f: drawn.length - 1, weight: 1.1 }); });
    // The ends run out of the map in their real direction, rounded to 45 degrees.
    const run = (a, b) => (Math.round(Math.atan2(kept.at(b)[1] - kept.at(a)[1], kept.at(b)[0] - kept.at(a)[0]) / (Math.PI / 4)) * Math.PI) / 4;
    rivers.push({ name: river.name, chain, ends: main ? null : [run(Math.min(4, kept.length - 1), 0), run(Math.max(-5, -kept.length), -1)] });
  }
  const placed = layout({ nodes, edges: drawn, turns }, { seed, moves });
  return { g, at, rivers, placed };
}

/** Neighbouring lanes in an order that crosses as rarely as possible. */
function orderLanes(edges, at, X, Y) {
  const order = edges.map((e) => [...e.lines]);
  const heading = (i, v) => { const o = edges[i].a === v ? edges[i].b : edges[i].a; return Math.atan2(Y[o] - Y[v], X[o] - X[v]); };
  // Lanes seen when leaving v along edge i, from left to right.
  const seen = (i, v) => (edges[i].a === v ? order[i] : [...order[i]].reverse());
  const conflicts = (v) => {
    let c = 0;
    for (const i of at[v]) {
      const lanes = seen(i, v), turn = (j) => { let d = heading(j, v) - heading(i, v); while (d <= 0) d += 2 * Math.PI; return d; };
      for (let p = 0; p < lanes.length; p++) for (let q = p + 1; q < lanes.length; q++) for (const j of at[v]) if (j !== i && edges[j].lines.includes(lanes[p])) for (const k of at[v]) if (k !== i && edges[k].lines.includes(lanes[q])) {
        if (j === k) { const s = seen(j, v); if (s.indexOf(lanes[p]) < s.indexOf(lanes[q])) c += 1; }
        // Clockwise on screen: the right lane should take the exit that comes first.
        else if (turn(j) > turn(k)) c += 0;
        else c += 1;
      }
    }
    return c;
  };
  const score = (i) => conflicts(edges[i].a) + conflicts(edges[i].b);
  const flip = (v) => at[v].length;
  for (let round = 0, better = true; round < 60 && better; round++) {
    better = false;
    edges.forEach((e, i) => {
      if (e.lines.length < 2) return;
      let best = score(i), keep = order[i];
      const tries = [[...keep].reverse()];
      for (let p = 0; p < keep.length; p++) for (let q = 0; q < keep.length; q++) if (p !== q) { const o = [...keep]; o.splice(q, 0, ...o.splice(p, 1)); tries.push(o); }
      for (const o of tries) { order[i] = o; const s = score(i); if (s < best) { best = s; keep = o; better = true; } }
      order[i] = keep;
    });
    // A whole straight run may need the same change on every edge at once.
    if (!better) for (const start of edges.keys()) {
      const group = [start], same = [...edges[start].lines].sort().join();
      if (edges[start].lines.length < 2) continue;
      for (let k = 0; k < group.length; k++) for (const v of [edges[group[k]].a, edges[group[k]].b]) for (const j of at[v]) if (!group.includes(j) && [...edges[j].lines].sort().join() === same) group.push(j);
      if (group.length < 2 || Math.min(...group) !== start) continue;
      const spots = [...new Set(group.flatMap((i) => [edges[i].a, edges[i].b]))], sum = () => spots.reduce((s, v) => s + conflicts(v), 0);
      let best = sum(); const old = group.map((i) => order[i]);
      const n = old[0].length; let done = false;
      // Orient all edges of the run alike, then try each order for the entire run.
      const sign = new Map([[start, 1]]);
      for (const i of group) for (const v of [edges[i].a, edges[i].b]) for (const j of at[v]) if (group.includes(j) && !sign.has(j)) sign.set(j, sign.get(i) * ((edges[i].a === v) === (edges[j].a === v) ? -1 : 1));
      const base = old[0], tries = [base, [...base].reverse()];
      for (let p = 0; p < n; p++) for (let q = 0; q < n; q++) if (p !== q) { const o = [...base]; o.splice(q, 0, ...o.splice(p, 1)); tries.push(o); }
      let winner = null;
      for (const o of tries) { for (const i of group) order[i] = sign.get(i) > 0 ? [...o] : [...o].reverse(); const s = sum(); if (s < best) { best = s; winner = group.map((i) => order[i]); done = true; } }
      group.forEach((i, k) => { order[i] = (winner ?? old)[k]; }); if (done) better = true;
    }
  }
  return { order, crossings: at.reduce((s, _, v) => s + (flip(v) ? conflicts(v) : 0), 0) / 2 };
}

function hull(points) {
  const p = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]), turn = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (list) => { const h = []; for (const q of list) { while (h.length > 1 && turn(h.at(-2), h.at(-1), q) <= 1e-6) h.pop(); h.push(q); } h.pop(); return h; };
  return p.length < 2 ? p : [...half(p), ...half([...p].reverse())];
}
/** Outline around points at distance r, with round corners. */
function capsule(points, r, always) {
  let h = hull(points.filter((p, i) => points.findIndex((q) => Math.hypot(p[0] - q[0], p[1] - q[1]) < 0.05) === i));
  if (h.length < 2) return always ? `M${round(h[0][0] - r)} ${round(h[0][1])} a${r} ${r} 0 1 1 ${2 * r} 0 a${r} ${r} 0 1 1 ${-2 * r} 0 Z` : null;
  // Lanes from several directions: the tightest upright or diagonal rectangle.
  if (h.length > 2) {
    const boxes = [0, Math.PI / 4].map((t) => {
      const c = Math.cos(t), s = Math.sin(t), u = h.map(([x, y]) => x * c + y * s), v = h.map(([x, y]) => y * c - x * s);
      const [a, b, d, e] = [Math.min(...u), Math.max(...u), Math.min(...v), Math.max(...v)];
      return { area: (b - a + 2 * r) * (e - d + 2 * r), points: [[a, d], [b, d], [b, e], [a, e]].map(([p, q]) => [p * c - q * s, p * s + q * c]) };
    }).sort((a, b) => a.area - b.area);
    if (Math.min(boxes[0].area, boxes[1].area) > 0) h = hull(boxes[0].points);
  }
  const parts = h.map((a, i) => { const b = h[(i + 1) % h.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = ((b[1] - a[1]) / l) * r, ny = (-(b[0] - a[0]) / l) * r; return [[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny]]; });
  return parts.map(([a, b], i) => `${i ? `A${r} ${r} 0 0 1 ` : "M"}${round(a[0])} ${round(a[1])} L${round(b[0])} ${round(b[1])}`).join(" ") + ` A${r} ${r} 0 0 1 ${round(parts[0][0][0])} ${round(parts[0][0][1])} Z`;
}
function smooth(points, radius) {
  let d = `M${round(points[0][0])} ${round(points[0][1])}`;
  points.slice(1, -1).forEach((p, i) => {
    const cut = (q) => { const l = Math.hypot(q[0] - p[0], q[1] - p[1]), t = Math.min(radius, l / 2) / (l || 1); return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]; };
    const a = cut(points[i]), b = cut(points[i + 2]); d += ` L${round(a[0])} ${round(a[1])} Q${round(p[0])} ${round(p[1])} ${round(b[0])} ${round(b[1])}`;
  });
  return `${d} L${round(points.at(-1)[0])} ${round(points.at(-1)[1])}`;
}

function draw({ g, at, rivers, placed }) {
  const { data, names, lines, style, count, chains } = g, X = placed.x, Y = placed.y;
  // Bus lines first; the railway is laid around them afterwards.
  const edges = g.edges.map((e) => ({ ...e, lines: e.lines.filter((r) => lines[r].kind === "bus") })).filter((e) => e.lines.length);
  at = names.map(() => []); edges.forEach((e, i) => { at[e.a].push(i); at[e.b].push(i); });
  const { order, crossings } = orderLanes(edges, at, X, Y);
  const region = data.id, stopId = names.map((n) => `${data.id}:stop:${slug(n)}`);
  const services = g.services, routeId = services.map((l) => `${data.id}:route:${l.name}`);
  const idsOf = (r) => lines[r].members.map((m) => routeId[m]);
  const colours = lines.map((l) => style.colour[l.kind]);
  // Edge ends on their lanes, measured across the direction a → b.
  const look = (r) => style[lines[r].kind === "bus" ? "bus" : "rail"], broad = (i) => order[i].reduce((s, r) => s + look(r).step, 0);
  const lane = (i, r) => { let o = -broad(i) / 2; for (const q of order[i]) { if (q === r) return o + look(r).step / 2; o += look(q).step; } };
  const body = edges.map((e) => {
    const a = [X[e.a], Y[e.a]], b = [X[e.b], Y[e.b]], dx = b[0] - a[0], dy = b[1] - a[1], ax = Math.abs(dx), ay = Math.abs(dy);
    if (Math.min(ax, ay, Math.abs(ax - ay)) < 0.1) return [a, b];
    const d = Math.min(ax, ay), m = ax > ay ? [a[0] + Math.sign(dx) * (ax - d), a[1]] : [a[0], a[1] + Math.sign(dy) * (ay - d)];
    return [a, m, b];
  });
  const unit = (p, q) => { const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1; return [(q[0] - p[0]) / l, (q[1] - p[1]) / l]; };
  const meet = (p, u, q, v) => { const c = u[0] * v[1] - u[1] * v[0]; if (Math.abs(c) < 0.05) return null; const t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / c; return [p[0] + u[0] * t, p[1] + u[1] * t]; };
  const offset = (i, r) => {
    const o = lane(i, r), pts = body[i], u = pts.slice(1).map((q, k) => unit(pts[k], q));
    return pts.map((p, k) => { const s = u[Math.max(0, k - 1)], t = u[Math.min(u.length - 1, k)], a = [p[0] - s[1] * o, p[1] + s[0] * o], b = [p[0] - t[1] * o, p[1] + t[0] * o]; return k && k < pts.length - 1 ? meet(a, s, b, t) ?? a : a; });
  };
  const paths = edges.map((e, i) => new Map(e.lines.map((r) => [r, offset(i, r)])));
  const ports = names.map(() => []), links = [];
  names.forEach((_, v) => {
    for (const r of new Set(at[v].flatMap((i) => edges[i].lines))) {
      const own = at[v].filter((i) => edges[i].lines.includes(r)), end = (i) => (edges[i].a === v ? 0 : paths[i].get(r).length - 1), get = (i) => paths[i].get(r)[end(i)];
      const served = lines[r].stops.includes(v);
      if (own.length === 2) {
        const [i, j] = own, p = get(i), q = get(j), pi = paths[i].get(r), pj = paths[j].get(r);
        const m = meet(p, unit(p, pi[end(i) ? end(i) - 1 : 1]), q, unit(q, pj[end(j) ? end(j) - 1 : 1]));
        const limit = Math.max(broad(i), broad(j)) + 1;
        if (m && Math.hypot(m[0] - X[v], m[1] - Y[v]) < limit) { pi[end(i)] = m; pj[end(j)] = m; if (served) ports[v].push(m); continue; }
      }
      const spots = own.map(get); if (served) ports[v].push(...spots);
      spots.slice(1).forEach((p) => { if (Math.hypot(p[0] - spots[0][0], p[1] - spots[0][1]) > 0.1) links.push({ r, path: [spots[0], p] }); });
    }
  });
  const segments = [];
  edges.forEach((e, i) => { for (const [r, p] of paths[i]) {
    segments.push({ id: `${i}-${lines[r].name}`, path: smooth(p, 9), routeIds: idsOf(r), stopIds: [stopId[e.a], stopId[e.b]], color: colours[r], width: look(r).width });
  } });
  links.forEach(({ r, path }, i) => segments.push({ id: `link-${i}`, path: smooth(path, 0), routeIds: idsOf(r), color: colours[r], width: look(r).width }));
  // Trains stop in the middle of the symbol.
  const railStops = new Set(lines.filter((l) => l.kind !== "bus").flatMap((l) => l.stops));
  for (const v of railStops) ports[v].push([X[v], Y[v]]);
  const obstacles = ports.slice(0, count).map((points, node) => ({ node, points: hull(points), reach: (railStops.has(node) ? style.station : style.symbol) + 5 }));
  const buses = edges.flatMap((e, i) => body[i].slice(1).map((b, k) => ({ a: body[i][k], b, width: broad(i) })));
  const railways = chains.length ? layTracks(chains, obstacles, buses, (v) => [X[v], Y[v]]) : [];
  const dots = { dash: [0.1, 9.5], continuation: true };
  chains.forEach(({ nodes, by, exit, line }, i) => {
    const way = railways[i], base = { routeIds: idsOf(line).filter((id) => by.some((n) => id.endsWith(`:${n}`))), color: colours[line], width: style.rail.width };
    segments.push({ id: `rail-${i}`, path: smooth(way, 9), ...base, ...(!exit && { stopIds: [stopId[nodes[0]], stopId[nodes.at(-1)]] }), ...(exit && !way.dotted && dots) });
    if (way.dotted) segments.push({ id: `rail-${i}-end`, path: smooth(way.dotted, 9), ...base, ...dots });
  });
  const positions = {}, stationShapes = {};
  names.slice(0, count).forEach((_, v) => {
    const xs = ports[v].map((p) => p[0]), ys = ports[v].map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    positions[stopId[v]] = { x: round((x0 + x1) / 2), y: round((y0 + y1) / 2) };
    const station = railStops.has(v), r = station ? style.station : style.symbol;
    const path = capsule(ports[v], r, station);
    if (path) stationShapes[stopId[v]] = { path, width: round(x1 - x0 + 2 * r), height: round(y1 - y0 + 2 * r), interchange: true, ...(station && { major: true }) };
  });
  const near = rivers.flatMap((r) => r.chain.map((v) => ({ x: X[v], y: Y[v] }))).filter((p) => Object.values(positions).some((q) => Math.hypot(p.x - q.x, p.y - q.y) < 95));
  const margin = 34, all = [...Object.values(positions), ...railways.flatMap((r) => [...r, ...(r.dotted ?? [])]).map(([x, y]) => ({ x, y })), ...near], left = Math.min(...all.map((p) => p.x)) - margin, top = Math.min(...all.map((p) => p.y)) - margin;
  const box = [left, top, Math.max(...all.map((p) => p.x)) + margin - left, Math.max(...all.map((p) => p.y)) + margin - top].map(round);
  const backgroundPaths = rivers.map((r, i) => {
    const pts = r.chain.map((v) => [X[v], Y[v]]), centre = [box[0] + box[2] / 2, box[1] + box[3] / 2];
    // In the real direction if possible, never back across the map or through stops.
    const out = (p, t) => {
      const away = Math.atan2(p[1] - centre[1], p[0] - centre[0]), spots = Object.values(positions), far = (u) => [p[0] + Math.cos(u) * 600, p[1] + Math.sin(u) * 600];
      const rate = (u) => 1 - Math.cos(u - t) + (Math.cos(u - away) > 0.35 ? 0 : 3) + (spots.some((q) => distance(q.x, q.y, ...p, ...far(u)) < WATER / 2 + 8) ? 9 : 0);
      return far([0, 1, 2, 3, 4, 5, 6, 7].map((k) => (k * Math.PI) / 4).sort((u, v) => rate(u) - rate(v))[0]);
    };
    return { id: `${slug(r.name)}-${i}`, path: smooth(r.ends ? [out(pts[0], r.ends[0]), ...pts, out(pts.at(-1), r.ends[1])] : pts, 24), width: WATER };
  });
  const network = {
    schemaVersion: 1, id: `town-${data.id}`, name: data.name,
    source: { title: "OpenStreetMap", url: "https://www.openstreetmap.org/copyright", attribution: "© OpenStreetMap-Mitwirkende, ODbL; Bahnlinien: ÖBB, CC BY" },
    regions: [{ id: region, name: data.name }],
    stops: names.slice(0, count).map((n, v) => ({ id: stopId[v], name: n, regionIds: [region] })),
    routes: services.map((l, r) => ({ id: routeId[r], name: l.name, mode: l.mode, color: colours[lines.findIndex((o) => o.members.includes(r))], regionIds: [region], stopIds: l.stops.map((v) => stopId[v]) })),
    map: { viewBox: box, stopRadius: style.symbol, backgroundPaths, positions, stationShapes, segments,
      routePaths: Object.fromEntries(services.map((_, r) => [routeId[r], segments.filter((s) => s.routeIds.includes(routeId[r])).map((s) => s.path).join(" ")])) },
  };
  return { network, crossings };
}

// Small towns get more attempts; the best one counts.
const seeds = (stops) => Array.from({ length: stops > 400 ? 3 : stops > 100 ? 5 : 8 }, (_, i) => i + 1);
if (!isMainThread) {
  const { id, seed, moves } = workerData, result = build(id, seed, moves), { network, crossings } = draw(result), p = result.placed;
  parentPort.postMessage({ id, seed, network, score: p.total + crossings, report: `${p.bent} bent, ${p.close} tight, ${p.wrong} wrong crossings, ${crossings} lane crossings, cost ${Math.round(p.total)}` });
} else {
  const search = process.argv.includes("--search"), named = process.argv.slice(2).filter((a) => a !== "--search");
  const seedFile = new URL("scripts/reference/schematic-seeds.json", root), known = JSON.parse(readFileSync(seedFile));
  const ids = named.length ? named : readdirSync(new URL("scripts/reference/schematic/", root)).map((f) => f.replace(".json", ""));
  const size = (id) => Object.keys(source(id).stops).length;
  const starts = (id) => (!search && known[id] ? [known[id]] : seeds(size(id)));
  const jobs = ids.sort((a, b) => size(b) - size(a)).flatMap((id) => starts(id).map((seed) => ({ id, seed, moves: size(id) > 400 ? 1.9e6 : Math.max(2.5e5, 5000 * size(id)) })));
  const left = new Map(ids.map((id) => [id, starts(id).length])), best = new Map(); let running = 0; const limit = Math.max(1, Math.floor((availableParallelism?.() ?? cpus().length) * 0.6));
  mkdirSync(new URL("src/data/towns/", root), { recursive: true });
  const save = (id) => {
    const { network, report, seed } = best.get(id);
    writeFileSync(new URL(`src/data/towns/${id}.json`, root), JSON.stringify(network) + "\n");
    known[id] = seed;
    writeFileSync(seedFile, JSON.stringify(known, Object.keys(known).sort(), 1) + "\n");
    console.log(`${network.name} (${id}): ${network.stops.length} stops, ${network.routes.length} lines, seed ${seed}: ${report}`);
  };
  await new Promise((resolve, reject) => {
    const launch = () => {
      if (!jobs.length && !running) return resolve();
      while (running < limit && jobs.length) {
        running++;
        const w = new Worker(fileURLToPath(import.meta.url), { workerData: jobs.shift() });
        w.on("message", (m) => { left.set(m.id, left.get(m.id) - 1); if (!best.has(m.id) || m.score < best.get(m.id).score || (m.score === best.get(m.id).score && m.seed < best.get(m.id).seed)) best.set(m.id, m); if (!left.get(m.id)) save(m.id); });
        w.on("error", reject); w.on("exit", () => { running--; launch(); });
      }
    };
    launch();
  });
}
