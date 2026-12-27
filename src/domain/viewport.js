/** Pure geometry of the map view: {x, y} is the centre in map units, zoom 1 shows the whole map. */
export const fitScale = ([, , w, h], size) =>
  Math.max(0.01, Math.min(size.width / w, size.height / h));

/** Keep the map on screen; edges may move in a little so buttons never cover them. */
export function clampView(view, base, size, maxZoom) {
  const zoom = Math.max(1, Math.min(maxZoom, view.zoom));
  const scale = fitScale(base, size) * zoom;
  const axis = (value, start, length, pixels) => {
    const visible = pixels / scale;
    const reach = Math.max(0, (length - visible) / 2) + Math.min(length, visible) * 0.2;
    const middle = start + length / 2;
    return Math.max(middle - reach, Math.min(middle + reach, value));
  };
  return {
    x: axis(view.x, base[0], base[2], size.width),
    y: axis(view.y, base[1], base[3], size.height),
    zoom,
  };
}

/** Whole map, except on upright phones: there it fills the height around `focus`. */
export function homeView(base, size, focus) {
  const middle = { x: base[0] + base[2] / 2, y: base[1] + base[3] / 2 };
  if (size.width >= 768 || size.width >= size.height) return { ...middle, zoom: 1 };
  const cover = Math.max(size.width / base[2], size.height / base[3]) / fitScale(base, size);
  const zoom = Math.min(2.2, cover);
  const half = size.width / (fitScale(base, size) * zoom) / 2;
  const x = Math.max(base[0] + half, Math.min(base[0] + base[2] - half, focus?.x ?? middle.x));
  return { x, y: middle.y, zoom };
}

/** Move and zoom so that the map point under `from` ends up under `to` (pixels from the centre). */
export function moveView(view, from, to, factor, base, size, maxZoom) {
  const scale = fitScale(base, size) * view.zoom;
  const zoom = Math.max(1, Math.min(maxZoom, view.zoom * factor));
  const next = fitScale(base, size) * zoom;
  return clampView({
    x: view.x + from.x / scale - to.x / next,
    y: view.y + from.y / scale - to.y / next,
    zoom,
  }, base, size, maxZoom);
}

/**
 * Station meant by a tap. `radius` is in map units, `direct` the symbol that was hit.
 * With `finger`, stations too close together on screen return the zoom factor that separates them.
 */
export function pickStop(stops, positions, point, { radius, scale, direct, finger }) {
  let first = null, second = null;
  for (const { id } of stops) {
    const p = positions[id];
    // Interchanges drawn as several symbols can be hit at each of them.
    const d = id === direct ? 0 : Math.min(...[p, ...(p.also ?? [])].map((q) => Math.hypot(point.x - q.x, point.y - q.y)));
    if (!first || d < first.d) [first, second] = [{ id, d }, first];
    else if (!second || d < second.d) second = { id, d };
  }
  if (!first || first.d > radius) return null;
  if (finger && second && second.d * scale < 24 && (second.d - first.d) * scale < 7) {
    const a = positions[first.id], b = positions[second.id];
    const gap = Math.hypot(a.x - b.x, a.y - b.y) * scale;
    return { id: first.id, zoom: Math.max(1.8, Math.min(4, 26 / Math.max(gap, 1))) };
  }
  return { id: first.id };
}
