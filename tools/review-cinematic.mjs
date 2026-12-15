import fs from 'node:fs';
import path from 'node:path';
import { createCanvas } from '@napi-rs/canvas';
import { loadConfig,loadStoryboard } from '../src/config.mjs';
import { makeRenderer } from '../src/scenes.mjs';
const folder='outputs/cinematic-revision-analysis';
const c=loadConfig(path.join(folder,'review-project.json')),board=loadStoryboard(c),renderer=await makeRenderer(c,board);
const list=[];let sheet,ctx;
for(let i=0;i<board.beats.length;i++){
 if(i%18===0){sheet=createCanvas(1440,1728);ctx=sheet.getContext('2d');ctx.fillStyle='#FFF';ctx.fillRect(0,0,1440,1728);}
 const b=board.beats[i],t=Math.min(b.end-.04,Math.max(b.start+(b.end-b.start)*.78,b.cue+.16));
 const frame=renderer.draw(t),filename=path.join(folder,`beat-${String(i+1).padStart(2,'0')}-${b.id}.png`);fs.writeFileSync(filename,frame.toBuffer('image/png'));
 const x=(i%3)*480,y=Math.floor(i%18/3)*288;ctx.drawImage(frame,x,y,480,270);ctx.fillStyle='#14243A';ctx.font='12px sans-serif';ctx.fillText(`${i+1}. ${b.id}  ${t.toFixed(2)}s`,x+8,y+284);
 list.push({id:b.id,time:t,file:filename});
 if(i%18===17||i===board.beats.length-1)fs.writeFileSync(path.join(folder,`contact-${Math.floor(i/18)+1}.png`),sheet.toBuffer('image/png'));
}
fs.writeFileSync(path.join(folder,'frame-review.json'),JSON.stringify(list,null,2));
console.log(`Captured ${list.length} beats across three contact sheets.`);
