import test from 'node:test';
import assert from 'node:assert/strict';
import { ROUND_LENGTHS, answer, createGame, currentStopId, reveal, skip } from '../src/domain/game.js';
import { clearRound, readRound, writeProgress, writeRound } from '../src/domain/storage.js';
const ids = Array.from({length:60},(_,i)=>`s${i}`);
const memory = () => {const kept=new Map(); return {kept,getItem:k=>kept.get(k)??null,setItem:(k,v)=>kept.set(k,v),removeItem:k=>kept.delete(k)};};
const where = {regionId:'tirol',pool:'rapid',difficulty:'standard',stopIds:ids};
test('a round asks for all stations unless a shorter one is chosen',()=>{
  assert.equal(ROUND_LENGTHS[0],0);
  assert.equal(createGame(ids).queue.length,60);
  for (const length of [10,25,50]) assert.equal(new Set(createGame(ids,'standard',Math.random,{length}).queue).size,length);
  assert.equal(createGame(['a','b'],'standard',Math.random,{length:10}).queue.length,2);
});
test('in a short round a wrong click on any other station of the map counts',()=>{
  const game=createGame(ids,'standard',Math.random,{length:10}), other=ids.find(id=>!game.queue.includes(id));
  assert.equal(answer(game,other).attempts,1);
  assert.equal(answer(game,'unknown'),game);
});
test('missed stations are those with a wrong click, a hint or a skip, and can be practised alone',()=>{
  let game=createGame(ids,'standard',Math.random,{length:5}); const [a,b,c,d]=game.queue;
  game=answer(game,a); game=answer(answer(game,ids.find(id=>id!==b&&id!==a)),b); game=answer(reveal(game),c); game=skip(game); game=answer(game,currentStopId(game));
  assert.ok(game.done); assert.deepEqual(game.missed,[b,c,d]);
  const practice=createGame(ids,'standard',Math.random,{ask:game.missed});
  assert.deepEqual([...practice.queue].sort(),[b,c,d].sort());
});
test('a round goes on after a reload with the same question, score, mistakes and time',()=>{
  const storage=memory(); let game=createGame(ids,'standard',Math.random,{length:25});
  writeRound(storage,{id:'1',regionId:'tirol',pool:'rapid',practice:false},game);
  assert.equal(readRound(storage,where),null); // nothing answered yet
  game=answer(game,currentStopId(game)); game=skip(game); game=answer(game,ids.find(id=>id!==currentStopId(game)&&!game.solved.includes(id)&&!game.skipped.includes(id)));
  writeProgress(storage,'1',game,42);
  const back=readRound(storage,where); assert.equal(back.elapsed,42); assert.deepEqual(back.game,game); assert.equal(back.round.id,'1');
});
test('a saved round is dropped when it does not fit',()=>{
  const storage=memory(), game=skip(createGame(ids));
  writeRound(storage,{id:'1',regionId:'tirol',pool:'rapid',practice:false},game); writeProgress(storage,'1',game,5);
  assert.ok(readRound(storage,where));
  for (const other of [{regionId:'salzburg'},{pool:'buses'},{difficulty:'learn'},{stopIds:ids.slice(1)}]) assert.equal(readRound(storage,{...where,...other}),null);
  writeProgress(storage,'2',game,5); assert.equal(readRound(storage,where),null);
  storage.setItem('transit-quiz:progress:v1','{bad'); assert.equal(readRound(storage,where),null);
  clearRound(storage); assert.equal(storage.kept.size,0);
  assert.equal(readRound(undefined,where),null); clearRound(undefined); writeRound(undefined,{id:'1'},game); writeProgress(undefined,'1',game,1);
});
