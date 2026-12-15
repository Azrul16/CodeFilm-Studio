import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {cameraAt} from '../src/internet-world.mjs';
const board=JSON.parse(fs.readFileSync(new URL('../assets/story-worlds/internet-origins/plan.json',import.meta.url),'utf8'));
test('cinematic camera has no jump at any narration boundary in either format',()=>{
 for(const portrait of [false,true])for(const b of board.beats.slice(1)){
  const a=cameraAt(board,b.start-1e-5,portrait),z=cameraAt(board,b.start+1e-5,portrait);
  assert.ok(Math.hypot(a.x-z.x,a.y-z.y)<.1,b.id);assert.ok(Math.abs(a.zoom-z.zoom)<1e-4,b.id);
 }
});
test('critical letter cues follow measured speech order and never transmit G',()=>{
 const byId=Object.fromEntries(board.beats.map(b=>[b.id,b]));
 assert.equal(byId.letter_l.cue,41.04);assert.equal(byId.letter_o.cue,42.32);assert.equal(byId.crash.cue,45.2);
 assert.equal(byId.login.text,'LOGIN');assert.equal(byId.letter_l.text,'L');assert.equal(byId.letter_o.text,'LO');
 assert.equal(board.beats.length,52);assert.equal(board.duration,245.342113);
});
