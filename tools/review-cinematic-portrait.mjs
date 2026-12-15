import fs from 'node:fs';
import {createCanvas} from '@napi-rs/canvas';
import {loadConfig,loadStoryboard} from '../src/config.mjs';
import {makeRenderer} from '../src/scenes.mjs';
const root='outputs/cinematic-revision-analysis',folder=root+'/portrait-review';fs.mkdirSync(folder,{recursive:true});
const c=loadConfig(root+'/review-project.json');c.width=1080;c.height=1920;
const board=loadStoryboard(c),r=await makeRenderer(c,board);let sheet,g;
for(let i=0;i<board.beats.length;i++){
 if(i%18===0){sheet=createCanvas(810,2988);g=sheet.getContext('2d');g.fillStyle='#FFFFFF';g.fillRect(0,0,810,2988);}
 const b=board.beats[i],t=Math.min(b.end-.03,Math.max(b.start+(b.end-b.start)*.8,(b.actionCue??b.cue)+.6));const frame=r.draw(t);
 fs.writeFileSync(`${folder}/${String(i+1).padStart(2,'0')}-${b.id}.png`,frame.toBuffer('image/png'));
 const x=i%3*270,y=Math.floor(i%18/3)*498;g.drawImage(frame,x,y,270,480);g.fillStyle='#13243A';g.font='12px sans-serif';g.fillText(`${i+1}. ${b.id}`,x+4,y+494);
 if(i%18===17||i===board.beats.length-1)fs.writeFileSync(`${folder}/contact-${Math.floor(i/18)+1}.png`,sheet.toBuffer('image/png'));
}
console.log('Reviewed portrait samples prepared for all 52 beats.');
