import test from "node:test";
import assert from "node:assert/strict";
import { clampView, fitScale, homeView, moveView, pickStop } from "../src/domain/viewport.js";
const base = [0, 0, 3000, 2000];
const phone = { width: 390, height: 640 }, desktop = { width: 1500, height: 900 };

test("upright phones start enlarged, wide screens with the whole map", () => {
  assert.equal(homeView(base, desktop, { x: 2000 }).zoom, 1);
  const view = homeView(base, phone, { x: 2900 });
  assert.ok(view.zoom > 1.5);
  // The start view never shows empty space beside the map.
  assert.ok(view.x + phone.width / (fitScale(base, phone) * view.zoom) / 2 <= 3000.001);
});

test("pinching keeps the map point between the fingers in place", () => {
  const start = { x: 1500, y: 1000, zoom: 3 }, from = { x: 40, y: -60 }, to = { x: 55, y: -30 };
  const next = moveView(start, from, to, 2, base, phone, 30);
  const under = (view, p) => p / (fitScale(base, phone) * view.zoom);
  assert.equal(next.zoom, 6);
  assert.ok(Math.abs(start.x + under(start, from.x) - next.x - under(next, to.x)) < 1e-6);
  assert.ok(Math.abs(start.y + under(start, from.y) - next.y - under(next, to.y)) < 1e-6);
});

test("the map cannot be lost off screen and zoom stays within its limits", () => {
  const view = clampView({ x: 1e6, y: -1e6, zoom: 500 }, base, phone, 30);
  assert.equal(view.zoom, 30);
  assert.ok(view.x <= 3000 && view.y >= 0);
  assert.equal(clampView({ x: 0, y: 0, zoom: 0.1 }, base, phone, 30).zoom, 1);
});

test("a finger between crowded stations zooms in, a clear tap answers", () => {
  const stops = [{ id: "a" }, { id: "b" }], positions = { a: { x: 100, y: 100 }, b: { x: 112, y: 100 } };
  const tap = (x, scale, options) =>
    pickStop(stops, positions, { x, y: 100 }, { radius: 24 / scale, scale, ...options });
  assert.ok(tap(101, 0.25, { finger: true }).zoom > 1);
  assert.deepEqual(tap(101, 2, { finger: true }), { id: "a" });
  // The mouse is precise enough, and hitting a symbol directly decides.
  assert.deepEqual(tap(101, 0.25, { finger: false }), { id: "a" });
  assert.deepEqual(tap(104, 2, { finger: false, direct: "b" }), { id: "b" });
  assert.equal(tap(400, 2, { finger: true }), null);
});
