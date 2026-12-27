/**
 * Lay railway tracks between fixed stops: octilinear, few bends, around all
 * stops they do not serve, crossing bus lines rather than covering them.
 */
import { PITCH, distance } from "./schematic-layout.mjs";
const DIRS = Array.from({ length: 8 }, (_, d) => [Math.round(Math.cos((d * Math.PI) / 4)), Math.round(Math.sin((d * Math.PI) / 4))]);
const turn = (a, b) => { const d = Math.abs(a - b) % 8; return Math.min(d, 8 - d); };
const BEND = [0, 2.5, 9, 40, 400];
/**
 * chains: [{nodes: [first, ...bends, last], exit, toward (angle of an exit)}], obstacles: [{node, points, reach}],
 * buses: [{a: [x, y], b: [x, y], width}], at: node → [x, y].  Returns one list of points per chain;
 * an exit that has to leave a dense centre first also gets a dotted end (`dotted`).
 */
export function layTracks(chains, obstacles, buses, at) {
  const all = [...obstacles.flatMap((o) => o.points), ...chains.flatMap((c) => c.nodes.map(at))];
  const [left, right, top, bottom] = [0, 0, 1, 1].map((k, i) => Math[i % 2 ? "max" : "min"](...all.map((p) => p[k])) / PITCH);
  // Exits stay visible on large maps too.
  const reach = Math.min(14, Math.max(7, Math.round(Math.max(right - left, bottom - top) * 0.08))), slant = Math.round(reach * 0.71), edge = Math.max(12, reach + 3);
  const x0 = Math.floor(left) - edge, y0 = Math.floor(top) - edge;
  const w = Math.ceil(right) + edge - x0, h = Math.ceil(bottom) + edge - y0;
  const cellOf = ([x, y]) => (Math.round(y / PITCH) - y0) * w + Math.round(x / PITCH) - x0, pointOf = (c) => [((c % w) + x0) * PITCH, (Math.floor(c / w) + y0) * PITCH];
  const around = (points, reach, act) => {
    const xs = points.map((p) => p[0]), ys = points.map((p) => p[1]);
    for (let y = Math.ceil((Math.min(...ys) - reach) / PITCH); y <= (Math.max(...ys) + reach) / PITCH; y++) for (let x = Math.ceil((Math.min(...xs) - reach) / PITCH); x <= (Math.max(...xs) + reach) / PITCH; x++) act((y - y0) * w + x - x0, x * PITCH, y * PITCH);
  };
  const blocked = Array.from({ length: w * h }, () => null), along = new Float32Array(w * h * 4);
  for (const o of obstacles) around(o.points, o.reach + 6, (c, x, y) => {
    const d = Math.min(...o.points.map((p, i) => { const q = o.points[(i + 1) % o.points.length]; return distance(x, y, ...p, ...q); }));
    if (d < o.reach + 6) (blocked[c] ??= []).push([o.node, d < o.reach ? 260 : 6 * (1 - (d - o.reach) / 6)]);
  });
  const cover = (a, b, reach, cost) => {
    const dir = ((Math.round(Math.atan2(b[1] - a[1], b[0] - a[0]) / (Math.PI / 4)) % 4) + 4) % 4;
    around([a, b], reach, (c, x, y) => { if (distance(x, y, ...a, ...b) < reach) along[c * 4 + dir] += cost; });
  };
  for (const b of buses) cover(b.a, b.b, b.width / 2 + 4.5, 4);
  const leaving = new Map(), done = [];
  const leave = (v, d) => { if (!leaving.has(v)) leaving.set(v, []); leaving.get(v).push(d); };
  // A track should run straight through a station; two never share one way out.
  const start = (v, d) => { const used = leaving.get(v) ?? []; return used.reduce((s, u) => s + (turn(u, d) === 0 ? 120 : turn(u, d) === 1 ? 25 : 0), 0) + (used.length ? Math.min(...used.map((u) => 4 - turn(u, d))) * 3 : 0); };
  const hit = (c, ends) => (blocked[c] ?? []).reduce((s, [node, cost]) => s + (ends.includes(node) ? 0 : cost), 0);
  const length = (c) => c.nodes.slice(1).reduce((s, v, i) => s + Math.hypot(at(v)[0] - at(c.nodes[i])[0], at(v)[1] - at(c.nodes[i])[1]), 0);
  const order = chains.map((c, i) => i).sort((a, b) => Number(Boolean(chains[a].exit)) - Number(Boolean(chains[b].exit)) || length(chains[a]) - length(chains[b]));
  const load = (c, d, n) => { const [x, y] = DIRS[d]; let s = 0; for (let i = 0; i < n; i++) { c += y * w + x; s += along[c * 4 + (d % 4)]; } return s; };
  for (const k of order) {
    const { nodes, exit } = chains[k], from = nodes[0], to = nodes.at(-1); let guide = nodes.map(at), away = null;
    if (exit) {
      const real = (chains[k].toward / (Math.PI / 4) + 8) % 8;
      const best = DIRS.map(([x, y], d) => {
        let c = cellOf(guide[0]), stops = 0, cost = start(from, d) + 14 * Math.min(Math.abs(real - d), 8 - Math.abs(real - d)); const n = x && y ? slant : reach;
        for (let i = 0; i < n; i++) { c += y * w + x; stops += hit(c, [from]); cost += Math.min(60, hit(c, [from])) + along[c * 4 + (d % 4)]; }
        return { d, cost, stops, busy: stops + load(cellOf(guide[0]), d, n), end: pointOf(c) };
      }).sort((a, b) => a.cost - b.cost)[0];
      // Too crowded here: run on in the real direction to the first free spot and end there.
      if (best.busy > 15 || Math.min(Math.abs(real - best.d), 8 - Math.abs(real - best.d)) > 1.6) {
        const here = cellOf(guide[0]), sector = (a) => Math.min(Math.abs(real - a), 8 - Math.abs(real - a)), spots = [];
        for (let dy = -60; dy <= 60; dy++) for (let dx = -60; dx <= 60; dx++) {
          const far = Math.hypot(dx, dy), off = sector((Math.atan2(dy, dx) / (Math.PI / 4) + 8) % 8); if (far < 8 || far > 60 || off > 0.8) continue;
          DIRS.forEach(([x, y], d) => {
            if (sector(d) > 1.1) return;
            const length = x && y ? slant : reach, cx = (here % w) + dx, cy = Math.floor(here / w) + dy, ex = cx + length * x, ey = cy + length * y;
            if (Math.min(cx, cy, ex, ey) < 0 || Math.max(cx, ex) >= w || Math.max(cy, ey) >= h) return;
            for (let i = 0; i <= length; i++) { const q = (cy + i * y) * w + cx + i * x; if (hit(q, []) || along.subarray(q * 4, q * 4 + 4).some((v) => v > 0)) return; }
            spots.push({ d, cost: far + 8 * off + 6 * sector(d), at: pointOf(cy * w + cx), end: pointOf(ey * w + ex) });
          });
        }
        spots.sort((a, b) => a.cost - b.cost);
        away = spots[0] ?? null;
      }
      if (!away) { leave(from, best.d); done[k] = [guide[0], best.end]; cover(guide[0], best.end, 11, 8); continue; }
      guide = [guide[0], away.at];
    }
    const goal = cellOf(guide.at(-1)), [gx, gy] = [goal % w, Math.floor(goal / w)], cost = new Float64Array(w * h * 8).fill(Infinity), back = new Int32Array(w * h * 8).fill(-1), closed = new Uint8Array(w * h * 8);
    const rest = (c) => { const dx = Math.abs((c % w) - gx), dy = Math.abs(Math.floor(c / w) - gy); return Math.max(dx, dy) + 0.41 * Math.min(dx, dy); };
    const heap = [], push = (f, s) => { let i = heap.push([f, s]) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
    const pop = () => { const top = heap[0], last = heap.pop(); if (heap.length) { heap[0] = last; for (let i = 0; ;) { let m = 2 * i + 1; if (m >= heap.length) break; if (m + 1 < heap.length && heap[m + 1][0] < heap[m][0]) m++; if (heap[i][0] <= heap[m][0]) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return top; };
    const ends = [from, to], first = cellOf(guide[0]);
    DIRS.forEach((_, d) => { const s = first * 8 + d; cost[s] = start(from, d); push(cost[s] + rest(first), s); });
    let final = -1;
    while (heap.length) {
      const [, s] = pop(); if (closed[s]) continue; closed[s] = 1;
      const c = s >> 3, d = s & 7; if (c === goal) { final = s; break; }
      for (let e = 0; e < 8; e++) {
        if (c === first ? e !== d : turn(d, e) > 2) continue;
        const [x, y] = DIRS[e], nx = (c % w) + x, ny = Math.floor(c / w) + y; if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
        const n = ny * w + nx, p = pointOf(n), stray = Math.min(...guide.slice(1).map((q, i) => distance(...p, ...guide[i], ...q)));
        const next = cost[s] + (x && y ? 1.41 : 1) + BEND[turn(d, e)] + hit(n, ends) + (n === goal ? 0 : along[n * 4 + (e % 4)]) + 0.02 * Math.min(stray / PITCH, 25) + (n !== goal ? 0 : away ? BEND[turn(e, away.d)] : start(to, (e + 4) % 8));
        if (next < cost[n * 8 + e]) { cost[n * 8 + e] = next; back[n * 8 + e] = s; push(next + rest(n), n * 8 + e); }
      }
    }
    const states = []; for (let s = final; s >= 0; s = back[s]) states.unshift(s);
    const cells = states.map((s) => pointOf(s >> 3));
    leave(from, states[1] & 7); if (!away) leave(to, ((final & 7) + 4) % 8);
    const path = cells.filter((p, i) => !i || i === cells.length - 1 || (cells[i + 1][0] - p[0] !== p[0] - cells[i - 1][0] || cells[i + 1][1] - p[1] !== p[1] - cells[i - 1][1]));
    path.slice(1).forEach((p, i) => cover(path[i], p, 11, 8)); done[k] = path;
    if (away) { path.dotted = [path.at(-1), away.end]; cover(...path.dotted, 11, 8); }
  }
  return done;
}
