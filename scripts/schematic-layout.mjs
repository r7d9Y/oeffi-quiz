/**
 * Octilinear layout: places stops so that lines run horizontally, vertically
 * or at 45 degrees, evenly spaced, without touching foreign stops.
 * Simulated annealing on a grid, starting from the geographic arrangement.
 */
export const PITCH = 7, SPACING = 28;
export function random(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const side = (ax, ay, bx, by, cx, cy) => (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
export function crosses(ax, ay, bx, by, cx, cy, dx, dy) {
  return side(ax, ay, bx, by, cx, cy) * side(ax, ay, bx, by, dx, dy) < 0 &&
    side(cx, cy, dx, dy, ax, ay) * side(cx, cy, dx, dy, bx, by) < 0;
}
export function distance(px, py, ax, ay, bx, by) {
  const u = bx - ax, v = by - ay, t = Math.max(0, Math.min(1, ((px - ax) * u + (py - ay) * v) / (u * u + v * v || 1)));
  return Math.hypot(px - ax - t * u, py - ay - t * v);
}
/**
 * nodes: [{x, y, radius, water, bend}], y down, any scale; edges: [{a, b, width, water, loose}];
 * loose edges (railway) may have any length; bends are points without a stop.
 * turns: [{node, e, f, weight}] pairs of edges that a line follows one after the other.
 */
export function layout({ nodes, edges, turns }, { seed = 1, moves = 1e6, anchor = 0.02 } = {}) {
  const N = nodes.length, E = edges.length, next = random(seed);
  const A = Int32Array.from(edges, (e) => e.a), B = Int32Array.from(edges, (e) => e.b);
  const at = nodes.map(() => []), turnsAt = nodes.map(() => []);
  edges.forEach((e, i) => { at[e.a].push(i); at[e.b].push(i); });
  turns.forEach((t) => turnsAt[t.node].push(t));
  const R = Float64Array.from(nodes, (n) => n.radius), W = Float64Array.from(edges, (e) => e.width / 2);
  const dirX = new Float64Array(E), dirY = new Float64Array(E), want = new Float64Array(E);
  const real = edges.map((e) => Math.hypot(nodes[e.b].x - nodes[e.a].x, nodes[e.b].y - nodes[e.a].y) || 1e-9);
  const typical = [...real].filter((_, i) => !edges[i].water && !edges[i].loose).sort((a, b) => a - b)[Math.floor(E * 0.4)] || 1;
  edges.forEach((e, i) => {
    dirX[i] = (nodes[e.b].x - nodes[e.a].x) / real[i]; dirY[i] = (nodes[e.b].y - nodes[e.a].y) / real[i];
    want[i] = e.water ? SPACING * 1.6 : e.loose ? SPACING * Math.min(2.2, Math.max(1.1, real[i] / typical)) : Math.max(SPACING, R[e.a] + R[e.b] + 12) * Math.min(1.7, Math.max(1, (real[i] / typical) ** 0.35));
  });
  // Even spacing first: every edge keeps its direction and gets its wanted length.
  const X = Float64Array.from(nodes, (n) => (n.x / typical) * SPACING), Y = Float64Array.from(nodes, (n) => (n.y / typical) * SPACING);
  for (let round = 0; round < 3000; round++) for (let v = 0; v < N; v++) {
    let sx = 0, sy = 0, w = 0;
    for (const i of at[v]) {
      const s = A[i] === v ? -1 : 1, o = A[i] === v ? B[i] : A[i], k = edges[i].water ? 0.2 : edges[i].loose ? 0.05 : 1;
      sx += k * (X[o] + s * dirX[i] * want[i]); sy += k * (Y[o] + s * dirY[i] * want[i]); w += k;
    }
    if (w) { X[v] = sx / w; Y[v] = sy / w; }
  }
  const soft = (i) => nodes[i].water || nodes[i].bend || (at[i].length && at[i].every((e) => edges[e].loose));
  // Rivers keep their side of the stops: carry them along with the closest stops.
  const homeX = Float64Array.from(X), homeY = Float64Array.from(Y);
  const land = nodes.map((n, i) => i).filter((i) => !soft(i));
  nodes.forEach((n, i) => {
    if (!soft(i)) return;
    let w = 0, x = 0, y = 0;
    for (const j of land) {
      const k = 1 / (Math.hypot(n.x - nodes[j].x, n.y - nodes[j].y) / typical + 0.3) ** 3;
      w += k; x += k * (homeX[j] + ((n.x - nodes[j].x) / typical) * SPACING * 0.9); y += k * (homeY[j] + ((n.y - nodes[j].y) / typical) * SPACING * 0.9);
    }
    homeX[i] = x / w; homeY[i] = y / w;
  });
  for (let i = 0; i < N; i++) { X[i] = Math.round(homeX[i] / PITCH) * PITCH; Y[i] = Math.round(homeY[i] / PITCH) * PITCH; }
  const mayCross = new Uint8Array(E * E);
  for (let i = 0; i < E; i++) for (let j = 0; j < i; j++) {
    const a = nodes[A[i]], b = nodes[B[i]], c = nodes[A[j]], d = nodes[B[j]];
    if (crosses(a.x, a.y, b.x, b.y, c.x, c.y, d.x, d.y)) mayCross[i * E + j] = mayCross[j * E + i] = 1;
  }
  const loose = nodes.map((_, i) => soft(i));
  const inSet = new Uint8Array(N), edgeIn = new Uint8Array(E);
  // Spatial index, so that every move only looks at its surroundings.
  const CELL = 42, MASK = 127, cells = (n) => Array.from({ length: n }, () => []);
  const nodeCells = cells((MASK + 1) ** 2), edgeCells = cells((MASK + 1) ** 2);
  const maxR = Math.max(...R), maxW = Math.max(...W), stamp = new Int32Array(E), nodeStamp = new Int32Array(N); let tick = 0;
  const cell = (v) => Math.floor(v / CELL), slot = (cx, cy) => (cx & MASK) * (MASK + 1) + (cy & MASK);
  function overEdge(i, act) {
    const x0 = cell(Math.min(X[A[i]], X[B[i]])), x1 = cell(Math.max(X[A[i]], X[B[i]])), y0 = cell(Math.min(Y[A[i]], Y[B[i]])), y1 = cell(Math.max(Y[A[i]], Y[B[i]]));
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) act(edgeCells[slot(x, y)], i);
  }
  const put = (list, i) => { list.push(i); }, take = (list, i) => { const k = list.indexOf(i); if (k >= 0) { list[k] = list[list.length - 1]; list.pop(); } };
  function index(set, act) {
    tick++;
    for (const v of set) {
      act(nodeCells[slot(cell(X[v]), cell(Y[v]))], v);
      for (const i of at[v]) if (stamp[i] !== tick) { stamp[i] = tick; overEdge(i, act); }
    }
  }
  index(X.map((_, i) => i), put);
  function look(table, marks, x0, y0, x1, y1, visit) {
    const mark = ++tick;
    for (let x = cell(x0); x <= cell(x1); x++) for (let y = cell(y0); y <= cell(y1); y++) {
      const list = table[slot(x, y)];
      for (let k = 0; k < list.length; k++) if (marks[list[k]] !== mark) { marks[list[k]] = mark; visit(list[k]); }
    }
  }
  const angle = (i, v) => { const s = A[i] === v ? 1 : -1; return Math.atan2(s * (Y[B[i]] - Y[A[i]]), s * (X[B[i]] - X[A[i]])); };
  function edgeCost(i) {
    const dx = X[B[i]] - X[A[i]], dy = Y[B[i]] - Y[A[i]], l = Math.hypot(dx, dy), k = edges[i].water ? 0.3 : 1;
    if (l < 1) return 1000;
    const miss = (l - want[i]) / SPACING; let c = (edges[i].loose && miss > 0 ? 0.05 : k) * (miss < 0 ? 9 * miss * miss : 2.2 * miss * miss + 0.5 * miss);
    if (miss < -0.3) c += 25 * -miss;
    const ax = Math.abs(dx), ay = Math.abs(dy), off = Math.min(ax, ay, Math.abs(ax - ay)) / l;
    if (off > 1e-6) c += k * (5 + 30 * off);
    const turn = Math.acos(Math.max(-1, Math.min(1, (dx * dirX[i] + dy * dirY[i]) / l))) / (Math.PI / 4);
    return c + (edges[i].loose ? 0.5 : k * 1.5) * turn * turn;
  }
  function nodeCost(v) {
    let c = 0;
    for (const t of turnsAt[v]) {
      let d = Math.abs(angle(t.e, v) - angle(t.f, v)); if (d > Math.PI) d = 2 * Math.PI - d;
      const bend = (Math.PI - d) / (Math.PI / 4);
      c += t.weight * (bend < 0.01 ? 0 : bend <= 1 ? 1 + 1.2 * bend : bend <= 2 ? 2.2 + 2.6 * (bend - 1) : 4.8 + 9 * (bend - 2));
    }
    const own = at[v];
    for (let i = 1; i < own.length; i++) for (let j = 0; j < i; j++) {
      let d = Math.abs(angle(own[i], v) - angle(own[j], v)); if (d > Math.PI) d = 2 * Math.PI - d;
      if (d < 0.77) c += 14 + 40 * (0.785 - d);
    }
    return c + (nodes[v].water ? 0.35 : nodes[v].bend ? 0.03 : loose[v] ? 0.12 : anchor) * (Math.abs(X[v] - homeX[v]) + Math.abs(Y[v] - homeY[v])) / PITCH;
  }
  let strict = 1; // clearances count more towards the end
  const nearNode = (v, w) => {
    const need = R[v] + R[w] + 11, dx = X[v] - X[w], dy = Y[v] - Y[w];
    if (Math.abs(dx) >= need || Math.abs(dy) >= need) return 0;
    const d = Math.hypot(dx, dy); return d < need ? (nodes[v].water && nodes[w].water ? 1 : strict * (16 + 70 * (1 - d / need))) : 0;
  };
  const nearEdge = (v, i) => {
    if (nodes[v].water && edges[i].water) return 0;
    const a = A[i], b = B[i], need = R[v] + W[i] + 6, x = X[v], y = Y[v];
    if (Math.min(X[a], X[b]) - x >= need || x - Math.max(X[a], X[b]) >= need || Math.min(Y[a], Y[b]) - y >= need || y - Math.max(Y[a], Y[b]) >= need) return 0;
    const d = distance(x, y, X[a], Y[a], X[b], Y[b]); return d < need ? strict * (18 + 50 * (1 - d / need)) * (edges[i].loose || edges[i].water ? 2 : 1) : 0;
  };
  const crossing = (i, j) => {
    const a = A[i], b = B[i], c = A[j], d = B[j];
    if (Math.max(X[a], X[b]) < Math.min(X[c], X[d]) || Math.max(X[c], X[d]) < Math.min(X[a], X[b]) ||
        Math.max(Y[a], Y[b]) < Math.min(Y[c], Y[d]) || Math.max(Y[c], Y[d]) < Math.min(Y[a], Y[b])) return 0;
    if (a === c || a === d || b === c || b === d) return 0;
    if (!crosses(X[a], Y[a], X[b], Y[b], X[c], Y[c], X[d], Y[d])) return 0;
    const river = edges[i].water || edges[j].water;
    return mayCross[i * E + j] ? (river ? 0 : 9) : 110;
  };
  /** Everything that depends on the position of the given nodes. */
  function cost(set) {
    let c = 0; const touched = [], around = new Set();
    for (const v of set) inSet[v] = 1;
    for (const v of set) for (const i of at[v]) if (!edgeIn[i]) { edgeIn[i] = 1; touched.push(i); around.add(A[i]).add(B[i]); }
    for (const v of around) c += nodeCost(v);
    for (const v of set) {
      if (!at[v].length) c += nodeCost(v);
      const x = X[v], y = Y[v], p = R[v] + maxR + 11, q = R[v] + maxW + 6;
      look(nodeCells, nodeStamp, x - p, y - p, x + p, y + p, (w) => { if (!inSet[w]) c += nearNode(v, w); });
      look(edgeCells, stamp, x - q, y - q, x + q, y + q, (i) => { if (A[i] !== v && B[i] !== v && !(inSet[A[i]] && inSet[B[i]])) c += nearEdge(v, i); });
    }
    for (const i of touched) {
      c += edgeCost(i);
      const x0 = Math.min(X[A[i]], X[B[i]]), x1 = Math.max(X[A[i]], X[B[i]]), y0 = Math.min(Y[A[i]], Y[B[i]]), y1 = Math.max(Y[A[i]], Y[B[i]]), p = W[i] + maxR + 6;
      look(nodeCells, nodeStamp, x0 - p, y0 - p, x1 + p, y1 + p, (w) => { if (!inSet[w] && A[i] !== w && B[i] !== w) c += nearEdge(w, i); });
      look(edgeCells, stamp, x0, y0, x1, y1, (j) => { if (!edgeIn[j]) c += crossing(i, j); });
    }
    for (const v of set) inSet[v] = 0;
    for (const i of touched) edgeIn[i] = 0;
    return c;
  }
  const neighbour = (v, i) => (A[i] === v ? B[i] : A[i]);
  function branch(v, i, limit) {
    const out = [neighbour(v, i)], seen = new Set([v, out[0]]);
    for (let k = 0; k < out.length; k++) for (const j of at[out[k]]) {
      const w = neighbour(out[k], j);
      if (w === v && j !== i) return null;
      if (!seen.has(w)) { seen.add(w); out.push(w); if (out.length > limit) return null; }
    }
    return out;
  }
  function straightRun(v) {
    const out = [v], seen = new Set(out), first = at[v][Math.floor(next() * at[v].length)], a = angle(first, v);
    for (let k = 0; k < out.length && out.length < 14; k++) for (const j of at[out[k]]) {
      const w = neighbour(out[k], j), d = Math.abs(Math.sin(angle(j, out[k]) - a));
      if (d < 0.05 && !seen.has(w)) { seen.add(w); out.push(w); }
    }
    return out;
  }
  const hot = 9, cold = 0.06;
  for (let m = 0; m < moves; m++) {
    const done = m / moves, T = hot * (cold / hot) ** done;
    const v = Math.floor(next() * N), kind = next(); let set = [v];
    if (at[v].length && kind < 0.05) set = branch(v, at[v][Math.floor(next() * at[v].length)], done < 0.5 ? 40 : 16) ?? [v];
    else if (at[v].length && kind < 0.13) set = straightRun(v);
    strict = done < 0.4 ? 1 : done < 0.7 ? 2 : 4;
    const reach = done < 0.3 ? 5 : next() < 0.15 ? 8 : done < 0.7 ? 3 : 2;
    let dx = Math.round((next() * 2 - 1) * reach) * PITCH, dy = Math.round((next() * 2 - 1) * reach) * PITCH;
    if (set.length === 1 && kind > 0.85 && at[v].length === 2) {  // between its neighbours
      const p = neighbour(v, at[v][0]), q = neighbour(v, at[v][1]);
      dx = Math.round((X[p] + X[q]) / 2 / PITCH) * PITCH - X[v]; dy = Math.round((Y[p] + Y[q]) / 2 / PITCH) * PITCH - Y[v];
    }
    if (!dx && !dy) continue;
    const before = cost(set);
    const move = (x, y) => { index(set, take); for (const w of set) { X[w] += x; Y[w] += y; } index(set, put); };
    move(dx, dy);
    const change = cost(set) - before;
    if (change > 0 && next() >= Math.exp(-change / T)) move(-dx, -dy);
  }
  strict = 2;
  let total = 0, bent = 0, close = 0, wrong = 0;
  for (let i = 0; i < E; i++) {
    total += edgeCost(i); const ax = Math.abs(X[B[i]] - X[A[i]]), ay = Math.abs(Y[B[i]] - Y[A[i]]);
    if (!edges[i].water && Math.min(ax, ay, Math.abs(ax - ay)) > 0.1) bent++;
    for (let j = 0; j < i; j++) { const c = crossing(i, j); total += c; wrong += c >= 100; }
    for (let v = 0; v < N; v++) if (v !== A[i] && v !== B[i]) { const c = nearEdge(v, i); total += c; close += c > 0; }
  }
  for (let v = 0; v < N; v++) { total += nodeCost(v); for (let w = 0; w < v; w++) { const c = nearNode(v, w); total += c; close += c > 5; } }
  return { x: [...X], y: [...Y], total, bent, close, wrong };
}
