import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const network = JSON.parse(readFileSync(new URL('../src/data/networks/vienna.json', import.meta.url)));
// Sample the source's cubic Bézier contours, independently of the SVG renderer.
function contours(path) {
  const tokens = path.match(/[MLCZ]|-?\d+(?:\.\d+)?/g);
  const result = []; let line, point;
  for (let i = 0; i < tokens.length;) {
    const command = tokens[i++];
    const pair = () => [+tokens[i++], +tokens[i++]];
    if (command === 'M') { point = pair(); line = [point]; result.push(line); }
    else if (command === 'L') { point = pair(); line.push(point); }
    else if (command === 'C') {
      const from = point, a = pair(), b = pair(), end = pair();
      for (let step = 1; step <= 100; step++) {
        const t = step / 100, u = 1 - t;
        line.push([0, 1].map(k => u**3 * from[k] + 3*u*u*t*a[k] + 3*u*t*t*b[k] + t**3*end[k]));
      }
      point = end;
    } else assert.equal(command, 'Z');
  }
  return result;
}
function inside(point, polygon) {
  const [x, y] = point; let hit = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [ax, ay] = polygon[i], [bx, by] = polygon[j];
    if ((ay > y) !== (by > y) && x < (bx-ax)*(y-ay)/(by-ay)+ax) hit = !hit;
  }
  return hit;
}
function waterAt(point) {
  return network.map.backgroundAreas.some(area => {
    const hits = contours(area.path).filter(polygon => inside(point, polygon)).length;
    return area.fillRule === 'evenodd' ? hits % 2 === 1 : hits > 0;
  });
}
test('Leopoldstadt and Brigittenau stay on land while both Danube channels remain water', () => {
  for (const name of ['Praterstern', 'Taborstraße', 'Jägerstraße', 'Dresdner Straße']) {
    const stop = network.stops.find(s => s.name === name);
    const p = network.map.positions[stop.id];
    assert.equal(waterAt([p.x, p.y]), false, name);
  }
  assert.equal(waterAt([1540, 880]), true, 'Donau');
  assert.equal(waterAt([1540, 790]), true, 'Neue Donau');
});
