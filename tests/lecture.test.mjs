import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { makeOverlays } from '../src/overlays.mjs';
import { makeRenderer } from '../src/scenes.mjs';

test('subtitle opt-out does not read or paint captions', () => {
  const ctx = {save(){},restore(){},resetTransform(){}};
  assert.doesNotThrow(()=>makeOverlays({burnCaptions:false,captions:'missing-transcript.json',vfx:'off',width:1920,height:1080},null)(ctx,1));
});

test('downloaded logo and reference diagram affect rendered output',async()=>{
  const folder=fs.mkdtempSync(path.join(os.tmpdir(),'codefilm-assets-'));
  try {
    const logo=path.join(folder,'logo.svg');fs.writeFileSync(logo,'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><rect width="100" height="100" fill="red"/></svg>');
    const config={width:960,height:540,fps:30,template:'storyboard',lectureMotion:true,burnCaptions:false,vfx:'off'};
    const beat={start:0,end:6,text:'Technology',visual:'focus',labels:['Example']};
    const plain=await makeRenderer(config,{duration:6,beats:[beat]});
    const branded=await makeRenderer(config,{duration:6,beats:[{...beat,technologies:[{name:'Example',logo}]}]});
    assert.notDeepEqual(plain.draw(3).toBuffer('image/png'),branded.draw(3).toBuffer('image/png'));
    const diagram=await makeRenderer(config,{duration:6,beats:[{...beat,referenceImage:logo,referenceLabel:'Source reference'}]});
    assert.notDeepEqual(plain.draw(3).toBuffer('image/png'),diagram.draw(3).toBuffer('image/png'));
  }finally{fs.rmSync(folder,{recursive:true,force:true});}
});

test('lecture is seekable, animates, and changes teaching poses in both formats', async()=>{
  for(const [width,height] of [[960,540],[540,960]]) {
    const board={duration:12,beats:[{start:0,end:6,text:'Shared interfaces',visual:'interface',labels:['Flutter','Dart'],gesture:2},{start:6,end:12,text:'Different platforms',visual:'comparison',labels:['Android','iOS'],gesture:5}]};
    const renderer=await makeRenderer({width,height,fps:30,template:'storyboard',lectureMotion:true,presenterEnabled:true,burnCaptions:false,vfx:'off'},board);
    const a=renderer.draw(2).toBuffer('image/png');
    const b=renderer.draw(7).toBuffer('image/png');
    assert.notDeepEqual(a,b);
    assert.deepEqual(a,renderer.draw(2).toBuffer('image/png'));
    assert.notDeepEqual(a,renderer.draw(.3).toBuffer('image/png'));
  }
});
