import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

export function runSync(exe, args) {
  const r = spawnSync(exe, args, { encoding: 'utf8', windowsHide: true, maxBuffer: 16 * 1024 * 1024 });
  if (r.error) throw new Error(`Cannot run ${exe}: ${r.error.message}. Install it or set its path in the project configuration.`);
  if (r.status !== 0) throw new Error(`${path.basename(exe)} failed: ${(r.stderr || r.stdout).trim().slice(-1800)}`);
  return r.stdout;
}

export function probeAudio(file, ffprobe = 'ffprobe') {
  const info = JSON.parse(runSync(ffprobe, ['-v', 'error', '-show_entries', 'format=duration:stream=codec_type,duration', '-of', 'json', file]));
  if (!info.streams?.some(s => s.codec_type === 'audio')) throw new Error('The selected audio file contains no audio stream.');
  const duration = Number(info.format?.duration ?? info.streams.find(s => s.codec_type === 'audio')?.duration);
  if (!Number.isFinite(duration) || duration <= 0) throw new Error('Cannot determine a positive audio duration.');
  return duration;
}

export function loadConfig(file) {
  const configFile = path.resolve(file);
  const base = path.dirname(configFile);
  const raw = JSON.parse(fs.readFileSync(configFile, 'utf8').replace(/^\uFEFF/, ''));
  const resolve = value => value ? path.resolve(base, value) : '';
  const c = { name: 'Untitled film', template: 'storyboard', timing: 'fit', width: 2560, height: 1440, fps: 30, encoder: 'auto', quality: 18, workers: 1, overwrite: false, previewTime: 0, ...raw };
  c.configFile = configFile;
  c.audio = resolve(c.audio);
  c.kit = resolve(c.kit);
  c.storyboard = resolve(c.storyboard);
  c.captions = resolve(c.captions);
  c.presenterActivity = resolve(c.presenterActivity);
  c.output = resolve(c.output || 'outputs/film.mp4');
  const executable = (value, fallback) => value && /[\\/]/.test(value) ? resolve(value) : value || fallback;
  c.ffmpeg = executable(c.ffmpeg, 'ffmpeg');
  c.ffprobe = executable(c.ffprobe, 'ffprobe');
  if (!c.audio || !fs.statSync(c.audio, { throwIfNoEntry: false })?.isFile()) throw new Error('Audio file not found. Choose an existing audio recording.');
  if (c.kit && !fs.statSync(c.kit, { throwIfNoEntry: false })?.isDirectory()) throw new Error('Kit folder not found.');
  for (const k of ['width', 'height']) if (!Number.isInteger(c[k]) || c[k] < 240 || c[k] > 7680 || c[k] % 2) throw new Error(`${k} must be an even integer between 240 and 7680.`);
  if (!Number.isInteger(c.fps) || c.fps < 1 || c.fps > 120) throw new Error('FPS must be an integer from 1 to 120.');
  if (!Number.isInteger(c.workers) || c.workers < 1 || c.workers > 4) throw new Error('Workers must be between 1 and 4. Use 1 on computers with limited memory.');
  if (!['auto', 'cpu', 'nvidia'].includes(c.encoder)) throw new Error('Encoder must be auto, cpu, or nvidia.');
  if (!['fit', 'exact'].includes(c.timing)) throw new Error('Timing must be fit or exact.');
  if (!['storyboard', 'app-evolution'].includes(c.template)) throw new Error('Unknown template. Choose storyboard or app-evolution.');
  if (!Number.isInteger(c.quality) || c.quality < 14 || c.quality > 30) throw new Error('Quality must be an integer from 14 to 30 (lower is higher quality).');
  if (typeof c.overwrite !== 'boolean') throw new Error('overwrite must be true or false.');
  if (path.extname(c.output).toLowerCase() !== '.mp4') throw new Error('Output filename must end in .mp4.');
  if ([c.audio, c.storyboard, c.configFile].filter(Boolean).some(p => p.toLowerCase() === c.output.toLowerCase())) throw new Error('Output cannot overwrite an input file.');
  c.duration = probeAudio(c.audio, c.ffprobe);
  return c;
}

export function parseCSV(text) {
  const rows = []; let row = [], cell = '', quoted = false;
  text = text.replace(/^\uFEFF/, '').replace(/\r\n/g, '\n');
  for (let i = 0; i <= text.length; i++) {
    const ch = text[i];
    if (ch === '"') { if (quoted && text[i + 1] === '"') { cell += '"'; i++; } else quoted = !quoted; }
    else if ((ch === ',' || ch === '\n' || ch === undefined) && !quoted) {
      row.push(cell); cell = '';
      if (ch !== ',') { if (row.some(Boolean)) rows.push(row); row = []; }
    } else if (ch !== undefined) cell += ch;
  }
  if (quoted) throw new Error('CSV contains an unclosed quoted field.');
  return rows;
}

function timecode(s) {
  const parts = s.trim().split(':').map(Number);
  if (!parts.length || parts.some(n => !Number.isFinite(n) || n < 0)) throw new Error(`Invalid timestamp: ${s}`);
  return parts.reduce((a, n) => a * 60 + n, 0);
}

export function loadStoryboard(c) {
  let source = c.storyboard;
  if (!source && c.kit) {
    source = ['storyboard.json', 'assets/storyboard/storyboard.json', 'assets/storyboard/beat_plan.csv'].map(p => path.join(c.kit, p)).find(p => fs.existsSync(p));
  }
  if (!source) throw new Error('Storyboard mode needs a storyboard JSON/CSV file, or a kit containing storyboard.json or assets/storyboard/beat_plan.csv. See examples/storyboard.json.');
  let board;
  if (path.extname(source).toLowerCase() === '.csv') {
    const [headers, ...rows] = parseCSV(fs.readFileSync(source, 'utf8'));
    if (!headers?.includes('Provisional Time')) throw new Error('Kit CSV must contain a Provisional Time column. For precise scene control, use storyboard JSON.');
    const index = label => headers.indexOf(label);
    board = { provisional: true, beats: rows.map((row, rowIndex) => {
      const times = row[index('Provisional Time')].split(/[–—-]/);
      if (times.length !== 2) throw new Error('CSV time ranges must look like 00:00-00:18.');
      const summary = row[index('Narration Summary')] || '';
      const headline = row[index('On-Screen Text')];
      const support = row[index('Supporting Code Asset')];
      const img = support && !support.includes(' + ') && support !== 'none' ? path.join(c.kit || path.dirname(source), 'assets/code_screens', support) : '';
      const start = timecode(times[0]);
      let end;
      if (times[1].trim().toUpperCase() === 'END') {
        if (rowIndex !== rows.length - 1) throw new Error('Only the final CSV beat may end with END.');
        const previousStart = rowIndex > 0 ? timecode(rows[rowIndex - 1][index('Provisional Time')].split(/[–—-]/)[0]) : 0;
        end = c.duration > start ? c.duration : start + Math.max(5, start - previousStart);
      } else end = timecode(times[1]);
      return { start, end, text: headline && headline !== 'none' ? headline : 'App development', narration: summary,
        kind: img && fs.existsSync(img) ? 'image' : /phone|handheld|Palm/i.test(row[index('Single Primary Visual')] || '') ? 'device' : 'title',
        ...(img && fs.existsSync(img) ? { asset: img } : {}) };
    }) };
    board.duration = board.beats.at(-1)?.end;
  } else board = JSON.parse(fs.readFileSync(source, 'utf8').replace(/^\uFEFF/, ''));
  if (!Array.isArray(board.beats) || !board.beats.length) throw new Error('Storyboard must contain a non-empty beats array.');
  let end = 0;
  for (const [i, b] of board.beats.entries()) {
    if (typeof b.start !== 'number' || typeof b.end !== 'number' || !Number.isFinite(b.start) || !Number.isFinite(b.end) || b.start < end - 0.0001 || b.start < 0 || b.end <= b.start) throw new Error(`Beat ${i + 1}: times must be positive, ordered, and non-overlapping.`);
    if (i === 0 && b.start !== 0) throw new Error('The first beat must start at 0.');
    if (i > 0 && Math.abs(b.start - end) > 0.001) throw new Error(`Beat ${i + 1}: fill the gap before this beat by extending the previous beat.`);
    b.kind ||= 'title';
    if (!['title', 'metric', 'code', 'device', 'network', 'image'].includes(b.kind)) throw new Error(`Beat ${i + 1}: unknown kind ${b.kind}.`);
    b.text = String(b.text || '');
    if (b.text.length > 100) throw new Error(`Beat ${i + 1}: keep the headline under 100 characters.`);
    if (b.accent && !/^#[0-9a-f]{6}$/i.test(b.accent)) throw new Error(`Beat ${i + 1}: accent must be a six-digit hex color.`);
    if (b.kind === 'metric' && (!Number.isFinite(b.value) || typeof b.value !== 'number')) throw new Error(`Beat ${i + 1}: metric value must be a finite number.`);
    if (b.kind === 'code' && (!Array.isArray(b.code) || !b.code.length || b.code.length > 8 || b.code.some(l => typeof l !== 'string' || l.length > 120))) throw new Error(`Beat ${i + 1}: code must contain 1–8 text lines, at most 120 characters each.`);
    if (b.kind === 'network' && (!Array.isArray(b.labels) || b.labels.length < 2 || b.labels.length > 6 || b.labels.some(l => typeof l !== 'string' || l.length > 24))) throw new Error(`Beat ${i + 1}: supply 2–6 short network labels.`);
    if (b.kind === 'image') {
      if (!b.asset) throw new Error(`Beat ${i + 1}: image requires an asset path.`);
      b.asset = path.isAbsolute(b.asset) ? b.asset : path.resolve(c.kit || path.dirname(source), b.asset);
      if (!fs.statSync(b.asset, { throwIfNoEntry: false })?.isFile()) throw new Error(`Beat ${i + 1}: image asset not found: ${b.asset}`);
    }
    end = b.end;
  }
  board.duration ??= end;
  if (!Number.isFinite(board.duration) || Math.abs(board.duration - end) > 0.001) throw new Error('Storyboard duration must match the final beat end.');
  board.source = source;
  return board;
}

export function describeProject(c, board) {
  const sourceDuration = board?.duration ?? 309.220457;
  if (c.timing === 'exact' && Math.abs(c.duration - sourceDuration) > 1 / c.fps) throw new Error(`Exact timing needs audio around ${sourceDuration.toFixed(3)}s, but this recording is ${c.duration.toFixed(3)}s. Choose fit to proportionally stretch the template, or edit the beat times.`);
  const warnings = [];
  if (c.template === 'app-evolution') warnings.push('App Evolution contains the original film’s story and word cues. Different narration requires different scene code or a custom storyboard. The kit is not used by this procedural template.');
  if (board?.provisional) warnings.push('Imported CSV timing is provisional. Review and edit the beat timing for the actual narration.');
  if (c.timing === 'fit' && Math.abs(c.duration - sourceDuration) > 0.1) warnings.push('Fit timing scales every beat proportionally; it does not transcribe or align individual spoken words.');
  return { name: c.name, template: c.template, duration: c.duration, sourceDuration, width: c.width, height: c.height, fps: c.fps, frames: Math.ceil(c.duration * c.fps), output: c.output, storyboard: board?.source || null, beats: board?.beats.length ?? 26, warnings };
}
