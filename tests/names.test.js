import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { extendNetwork, extendWithBuses } from '../src/domain/extensions.js';
import { withFullNames } from '../src/domain/names.js';
import { selectRapidNetwork } from '../src/domain/network.js';
const load = name => JSON.parse(readFileSync(new URL('../src/data/'+name,import.meta.url)));
const full = load('full-names.json');
const city = extendNetwork(load('networks/vienna.json'),load('extensions/vienna-trams.json'));
const raw = [city,extendWithBuses(city,load('extensions/vienna-buses.json')),load('networks/ostregion.json')];
test('questions use full names: no abbreviations are left in any network',()=>{
  // "St." and "Dr." belong to the official names (St. Pölten, Dr.-Natterer-Gasse).
  const short=/(str|pl|g|bhf|bf)\.|(?<!\p{L})(Bf|Bhf|Hbf|Hst|Str|Pl|Bgld|NÖ|OÖ|Stfd|U|S|B\d+)(?!\p{L})|&|\d\.\p{L}|P\+R|\/(Donau|Ybbs|Kamp|March|Leitha|Traisen|Enns|Thaya|Erlauf|Melk|Piesting|Triesting|Schneeberg)(?!\p{L})/u;
  for (const network of raw)
    assert.deepEqual(withFullNames(network,full).stops.map(s=>s.name).filter(n=>short.test(n)),[]);
});
test('full names stay unique within every quiz and every replacement is in use',()=>{
  for (const network of raw) for (const regionId of ['at-vienna','']) {
    const names=selectRapidNetwork(withFullNames(network,full),{regionId,includeTrams:true,includeBuses:true}).stops.map(s=>s.name);
    assert.deepEqual(names.filter((n,i)=>names.indexOf(n)!==i),[]);
  }
  const used=new Set(raw.flatMap(n=>n.stops.map(s=>s.name)));
  assert.deepEqual(Object.keys(full).filter(n=>!used.has(n)),[]);
});
