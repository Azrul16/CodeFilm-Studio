import fs from 'node:fs';
import { loadImage } from '@napi-rs/canvas';
import { fileURLToPath } from 'node:url';

export async function makePresenter(config, board) {
  if (!config.presenterEnabled) return () => {};
  const kit = new URL('../assets/presenter_talking_character_kit/', import.meta.url);
  const frames = { M: 1, A: 2, E: 4, I: 5, O: 7, U: 9, L: 13, W: 18, REST: 15 };
  const poses = [1,2,3,4,5,7,9];
  const images = Object.fromEntries(await Promise.all(poses.map(async pose => [pose, Object.fromEntries(await Promise.all(Object.keys(frames).filter(s=>s!=='REST').map(async shape => [shape, await loadImage(fileURLToPath(new URL(`../assets/presenter-lecture/${String(pose).padStart(3,'0')}-${shape}.png`, import.meta.url)))])))])));
  const activity = config.presenterActivity ? JSON.parse(fs.readFileSync(config.presenterActivity, 'utf8')) : { fps: 12, levels: [] };
  return (ctx, time) => {
    const frame = Math.floor(time * activity.fps);
    const level = activity.levels[frame] || 0;
    const cycle = ['A', 'E', 'O', 'I', 'U', 'L', 'W', 'E'];
    const shape = level < .13 ? 'M' : level < .28 ? 'I' : level < .46 ? 'E' : cycle[Math.floor(frame / 2) % cycle.length];
    const portrait = config.height > config.width;
    const width = config.width * (portrait ? .29 : .185) * (config.cinematicWorld ? .6 : 1);
    const height = width * 650 / 480;
    const x = config.width - width - config.width * .035;
    const bottom = config.height * (portrait ? .82 : .84);
    const bob = Math.sin(time * 1.7) * config.height * .0015;
    ctx.save(); ctx.resetTransform();
    const beats = board?.beats || [];
    const index = Math.max(0, beats.findLastIndex(b=>time>=b.start));
    const beat = beats[index];
    const pose = beat?.gesture || poses[index % poses.length];
    const previous = index ? (beats[index-1].gesture || poses[(index-1)%poses.length]) : pose;
    const elapsed = Math.max(0,time-(beat?.start || 0));
    const p = Math.min(1,elapsed/.28);
    // Brief pose dissolve at sentence boundaries, followed by a settled hold.
    // Lip sprites are speech-energy driven, not phoneme-accurate.
    const lean = Math.sin(time*.85)*.009;
    ctx.translate(x+width/2,bottom+bob);ctx.rotate(lean);
    if(p<1 && previous!==pose){ctx.globalAlpha=1-p;ctx.drawImage(images[previous][shape],-width/2,-height,width,height);}
    ctx.globalAlpha=p<1 && previous!==pose?p:1;
    ctx.drawImage(images[pose][shape],-width/2,-height,width,height);
    ctx.restore();
  };
}
