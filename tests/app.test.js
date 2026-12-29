import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { extendNetwork, rapidNetwork } from '../src/domain/extensions.js';
import { selectRapidNetwork, validateNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
const file=name=>new URL('../'+name,import.meta.url), text=name=>readFileSync(file(name),'utf8'), data=name=>JSON.parse(text('src/data/'+name));
test('the start map of Vienna is the same with and without the large file of the trams',()=>{
  const [vienna,trams,line]=['networks/vienna.json','extensions/vienna-trams.json','extensions/vienna-badnerbahn.json'].map(data), regionId='at-vienna';
  const seen=network=>{const s=selectRapidNetwork(validateNetwork(network),{regionId}), v=mapView(network,s,regionId);
    return {stops:s.stops.map(({id,name})=>[id,name,v.map.positions[id],v.map.stationShapes[id]]),routes:s.routes.map(({id,name,mode,color,stopIds})=>[id,name,mode,color,stopIds]),segments:v.segments,box:v.viewBox};};
  assert.deepEqual(seen(rapidNetwork(vienna,line)),seen(extendNetwork(vienna,trams,line)));
});
test('the app has all its icons, and links show an existing picture',()=>{
  const manifest=JSON.parse(text('public/manifest.webmanifest')), page=text('index.html');
  const size=name=>{const png=readFileSync(file('public/'+name));return `${png.readUInt32BE(16)}x${png.readUInt32BE(20)}`;};
  for (const {src,sizes} of manifest.icons) assert.equal(size(src),sizes);
  assert.equal(size('apple-touch-icon.png'),'180x180'); assert.equal(size('preview.png'),'1200x630');
  assert.match(page,/og:image" content="https:\/\/r7d9y\.github\.io\/oeffi-quiz\/preview\.png"/);
  for (const name of text('vite.config.js').match(/const icons = \[(.*?)\]/)[1].match(/[\w.-]+\.\w+/g)) assert.ok(existsSync(file('public/'+name)),name);
});
