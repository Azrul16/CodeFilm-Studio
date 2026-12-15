import fs from 'node:fs';
import path from 'node:path';
import { loadConfig, loadStoryboard } from './config.mjs';
import { STATIONS, DURATION } from '../templates/app-evolution/timeline.js';

const c = loadConfig(process.argv[2]);
const board = c.template === 'storyboard' ? loadStoryboard(c) : { duration: DURATION, beats: STATIONS.map(s => ({ start: s.start, end: s.end, kind: /code|langs|dart|reload/.test(s.id) ? 'code' : /scale|store/.test(s.id) ? 'metric' : /platform|world|native/.test(s.id) ? 'network' : 'device' })) };
// fileURLToPath handles spaces/Unicode in the permanently copied theme path.
const { fileURLToPath } = await import('node:url');
const folder = fileURLToPath(new URL('../assets/global-theme/sound_effects/', import.meta.url));
const choices = {
  title: 'c06_subtle_impacts__04_warm_editorial_chord_swell.wav',
  device: 'c03_ui_pops__01_soft_wooden_pop.wav',
  image: 'c01_transitions__02_warm_paper_glide.wav',
  code: 'c02_tactile_clicks__01_ceramic_keycap_thock.wav',
  network: 'c05_payoff_chimes__01_warm_glass_fifth.wav',
  metric: 'c04_data_ticks__01_precision_odometer_roll.wav'
};
const gain = { off: 0, subtle: .065, balanced: .11, bold: .17 }[c.sfx || 'balanced'];
if (gain === undefined) throw new Error('Unknown SFX intensity.');
const cues = [];
if(gain && c.cinematicWorld){
  const actions={letter_l:'code',letter_o:'code',crash:'image',email_transfer:'image',at:'device',tcpip:'code',hyperlink:'device',open1993:'network',mobile:'device',ocean:'title'};
  for(const b of board.beats){if(actions[b.id])cues.push({time:b.actionCue??b.cue,file:path.join(folder,choices[actions[b.id]]),gain:gain*(b.id==='ocean'?.35:.65)});}
}
else if (gain) for (const [index,b] of board.beats.entries()) {
  const factor = c.timing === 'fit' ? c.duration / board.duration : 1;
  const time = b.start * factor + .08;
  const visualKind = {pipeline:'code',interface:'device',network:'network',timeline:'metric',comparison:'image',focus:'title'}[b.visual];
  const file = path.join(folder, choices[visualKind || b.kind] || choices.title);
  if (!fs.existsSync(file)) throw new Error('Bundled theme SFX is missing: ' + file);
  if (time < c.duration && (!cues.length || time - cues.at(-1).time >= .45)) cues.push({ time, file, gain });
  const extraBudget = Math.max(0,70-board.beats.length);
  const extraStride = Math.max(1,Math.ceil(board.beats.length / Math.max(1,extraBudget)));
  if (c.lectureMotion && extraBudget && index % extraStride === 0 && time + 1.3 < b.end * factor && cues.length < 69) cues.push({time:time+1.1,file:path.join(folder,'c03_ui_pops__01_soft_wooden_pop.wav'),gain:gain*.38});
  if (c.sfx === 'bold' && (b.end - b.start) * factor > 4) cues.push({ time: time + 1.2, file: path.join(folder, 'c03_ui_pops__02_water_droplet_blip.wav'), gain: gain * .7 });
  if (cues.length >= 70) break;
}
fs.writeFileSync(process.argv[3], JSON.stringify(cues, null, 2));
console.log(JSON.stringify({ event: 'media', message: `Scheduled ${cues.length} theme-library effects at scene cues.` }));
