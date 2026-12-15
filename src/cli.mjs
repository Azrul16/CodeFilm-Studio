import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadConfig, loadStoryboard, describeProject, runSync } from './config.mjs';
import { makeRenderer, initializeCanvas } from './scenes.mjs';
import { renderProject } from './render.mjs';

const args = process.argv.slice(2);
const command = args.shift() || 'help';
const flag = name => { const index = args.indexOf(name); return index < 0 ? undefined : args[index + 1]; };
const emit = value => console.log(JSON.stringify(value));

try {
  if (command === 'doctor') {
    initializeCanvas();
    emit({ event: 'doctor', ok: true, node: process.version, ffmpeg: runSync(flag('--ffmpeg') || 'ffmpeg', ['-version']).split('\n')[0], ffprobe: runSync(flag('--ffprobe') || 'ffprobe', ['-version']).split('\n')[0], canvas: 'ready', fonts: 'ready', networkRequiredForRendering: false });
  } else if (command === 'init') {
    const destination = path.resolve(args[0] || 'project.json');
    const root = new URL('../', import.meta.url);
    const defaults = JSON.parse(fs.readFileSync(new URL('project.json', root), 'utf8'));
    defaults.name = 'My film'; defaults.audio = ''; defaults.kit = ''; defaults.template = 'storyboard'; defaults.previewTime = 0;
    defaults.storyboard = fileURLToPath(new URL('../examples/storyboard.json', import.meta.url));
    fs.writeFileSync(destination, JSON.stringify(defaults, null, 2), { flag: 'wx' });
    emit({ event: 'initialized', config: destination });
  } else if (['validate', 'preview', 'render', 'sample'].includes(command)) {
    const c = loadConfig(args[0] || 'project.json');
    const board = c.template === 'storyboard' ? loadStoryboard(c) : null;
    const description = describeProject(c, board);
    if (command === 'validate') emit({ event: 'validated', ...description });
    else if (command === 'preview') {
      const t = Number(flag('--time') ?? c.previewTime ?? 0);
      if (!Number.isFinite(t) || t < 0 || t >= c.duration) throw new Error(`Preview time must be between 0 and ${c.duration.toFixed(3)} seconds.`);
      const output = path.resolve(flag('--output') || path.join(path.dirname(c.configFile), 'outputs/preview.png'));
      if (path.extname(output).toLowerCase() !== '.png') throw new Error('Preview output must end in .png.');
      if (fs.existsSync(output) && !args.includes('--overwrite')) throw new Error('Preview already exists. Use --overwrite or choose another filename.');
      const painter = await makeRenderer({ ...c, width: Math.round(c.width / 4) * 2, height: Math.round(c.height / 4) * 2 }, board);
      const buffer = painter.draw(t).toBuffer('image/png');
      fs.mkdirSync(path.dirname(output), { recursive: true });
      fs.writeFileSync(output, buffer, { flag: args.includes('--overwrite') ? 'w' : 'wx' });
      emit({ event: 'preview', output, time: t, warnings: description.warnings });
    } else {
      if (flag('--output')) c.output = path.resolve(flag('--output'));
      if (args.includes('--overwrite')) c.overwrite = true;
      if (command === 'sample') {
        c.clipStart = Number(flag('--start') || 0);
        c.clipDuration = Math.min(Number(flag('--seconds') || 5), c.duration - c.clipStart);
        if (!Number.isFinite(c.clipStart) || c.clipStart < 0 || c.clipStart >= c.duration || !Number.isFinite(c.clipDuration) || c.clipDuration <= 0 || c.clipDuration > 60) throw new Error('Sample must start inside the recording and last 0–60 seconds.');
        if (!flag('--output')) c.output = c.output.replace(/\.mp4$/i, '-sample.mp4');
      }
      if (path.extname(c.output).toLowerCase() !== '.mp4' || [c.audio, c.configFile, c.storyboard].filter(Boolean).some(p => p.toLowerCase() === c.output.toLowerCase())) throw new Error('Choose an MP4 output distinct from input files.');
      emit({ event: 'project', ...description });
      await renderProject(c, board, emit);
    }
  } else {
    console.log(`CodeFilm Studio — local narrated motion films\n\nnode src/cli.mjs doctor\nnode src/cli.mjs init new-project.json\nnode src/cli.mjs validate project.json\nnode src/cli.mjs preview project.json --time 10 --overwrite\nnode src/cli.mjs sample project.json --start 10 --seconds 5\nnode src/cli.mjs render project.json\n\nOptional render flags: --output path.mp4 --overwrite\nDesktop interface: python studio.py\n\nNo API keys. No automatic transcription or AI scene generation.`);
  }
} catch (error) { emit({ event: 'error', message: error.message }); process.exitCode = 1; }
