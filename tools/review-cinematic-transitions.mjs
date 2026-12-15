import fs from 'node:fs';
import {createCanvas} from '@napi-rs/canvas';
import {loadConfig,loadStoryboard} from '../src/config.mjs';
import {makeRenderer} from '../src/scenes.mjs';
const folder='outputs/cinematic-revision-analysis',c=loadConfig(folder+'/correction-project.json');c.width=1280;c.height=720;
const board=loadStoryboard(c),renderer=await makeRenderer(c,board);let sheet,g;
for(let i=1;i<board.beats.length;i++){
 const row=(i-1)%17;if(!row){sheet=createCanvas(1920,3332);g=sheet.getContext('2d');g.fillStyle='#FFF';g.fillRect(0,0,1920,3332);}
 const b=board.beats[i];
 for(const [col,offset] of [-.2,0,.4,.8,1.6,2.5].entries()){
  const t=Math.max(0,Math.min(board.duration-.01,b.start+offset));g.drawImage(renderer.draw(t),col*320,row*196,320,180);
 }
 g.fillStyle='#122238';g.font='12px sans-serif';g.fillText(`${i}. ${b.id} at ${b.start.toFixed(2)}s`,8,row*196+192);
 if(row===16||i===board.beats.length-1)fs.writeFileSync(`${folder}/transitions-${Math.floor((i-1)/17)+1}.png`,sheet.toBuffer('image/png'));
}
console.log('Prepared six-frame transition strips across all 51 internal boundaries.');
