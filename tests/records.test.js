import test from 'node:test';
import assert from 'node:assert/strict';
import { category, compare, counts, prune, records, share } from '../src/domain/records.js';
import { addResult, readSaved, writeSettings } from '../src/domain/storage.js';
let next=0;
const round=(score,seconds=100,extra={})=>({id:`${++next}`,networkName:'Wien',pool:'rapid',difficulty:'standard',score,total:100,solved:100,seconds,...extra});
const memory=()=>{const kept=new Map();return {getItem:k=>kept.get(k)??null,setItem:(k,v)=>kept.set(k,v)};};
test('more points win, then the faster round; without points the found stations count',()=>{
  const [a,b,c]=[round(200,90),round(250,500),round(250,400)];
  assert.deepEqual([a,b,c].sort(compare),[c,b,a]);
  assert.equal(share(round(300)),1); assert.equal(share(round(300,1,{difficulty:'expert'})),.5); assert.equal(share(round(0,1,{difficulty:'learn'})),0);
  const learn=(solved,seconds)=>round(0,seconds,{difficulty:'learn',solved});
  const [d,e,f]=[learn(40,10),learn(100,300),learn(100,200)]; assert.deepEqual([d,e,f].sort(compare),[f,e,d]);
  assert.deepEqual([round(0),round(1),learn(0,1),learn(1,1)].map(counts),[false,true,false,true]);
  assert.equal(compare(round(5,undefined),round(5,undefined)),0);
});
test('records are kept apart by map, difficulty and length, not by the exact number of stations',()=>{
  assert.equal(category(round(1)),category(round(1,1,{total:142})));
  for (const other of [{total:10},{pool:'trams'},{difficulty:'expert'},{networkName:'Tirol'}]) assert.notEqual(category(round(1)),category(round(1,1,other)));
  const list=records([round(100),round(290),round(200),round(20,5,{total:10})]);
  assert.deepEqual(list.map(({best,rounds})=>[best.score,rounds]),[[290,3],[20,1]]);
});
test('all rounds are kept up to 1099, then the 100 worst go but never a record',()=>{
  const weak=round(1,999,{networkName:'Tirol'});
  const many=[weak,...Array.from({length:1098},(_,i)=>round(i%290+5,i))];
  assert.equal(prune(many),many);
  const full=[...many,round(299)], left=prune(full);
  assert.equal(full.length,1100); assert.equal(left.length,1000); assert.ok(left.includes(weak));
  const gone=full.filter(r=>!left.includes(r)), worst=Math.max(...gone.map(share)); assert.equal(gone.length,100);
  assert.ok(left.every(r=>r===weak||share(r)>=worst));
  assert.deepEqual(left,full.filter(r=>left.includes(r))); // still newest first
});
test('finished rounds are saved, survive changed settings and a second tab, and work without storage',()=>{
  const storage=memory(), [a,b,c]=[round(1),round(2),round(3)];
  addResult(storage,{theme:'dark'},a); const {results,stored}=addResult(storage,{theme:'dark'},b,[]);
  assert.ok(stored); assert.deepEqual(results.map(r=>r.id),[b.id,a.id]);
  writeSettings(storage,{theme:'light'}); assert.equal(readSaved(storage).results.length,2); assert.equal(readSaved(storage).settings.theme,'light');
  const without=addResult(undefined,{},c,[b]); assert.equal(without.stored,false); assert.deepEqual(without.results,[c,b]);
  for (let i=0;i<1200;i++) addResult(storage,{},round(i%300)); const {length}=readSaved(storage).results; assert.ok(length>=1000&&length<1100,`${length}`);
});
