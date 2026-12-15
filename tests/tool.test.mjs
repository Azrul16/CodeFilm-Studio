import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { createCanvas } from '@napi-rs/canvas';
import { loadConfig, loadStoryboard, describeProject, parseCSV } from '../src/config.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
fs.mkdirSync(path.join(root, 'outputs'), { recursive: true });
const work = fs.mkdtempSync(path.join(root, 'outputs', 'test project Ω-'));
const cli = path.join(root, 'src/cli.mjs');
const audio = path.join(work, "voice with ' quote.wav");
const fixture = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=4', '-af', 'volume=0.02', audio], { windowsHide: true, encoding: 'utf8' });
assert.equal(fixture.status, 0, fixture.stderr);
const kit = path.join(work, 'kit with spaces'); fs.mkdirSync(kit);
const image = createCanvas(300, 200); image.getContext('2d').fillStyle = '#e63428'; image.getContext('2d').fillRect(0, 0, 300, 200);
fs.writeFileSync(path.join(kit, 'reference.png'), image.toBuffer('image/png'));
const board = { duration: 4, beats: [
  { start: 0, end: 1, kind: 'title', text: 'A clear idea' },
  { start: 1, end: 2, kind: 'image', text: 'Your reference', asset: 'reference.png' },
  { start: 2, end: 3, kind: 'network', text: 'Connected', labels: ['Mobile', 'Web'] },
  { start: 3, end: 4, kind: 'metric', text: 'Screens', value: 2 }
] };
fs.writeFileSync(path.join(kit, 'storyboard.json'), JSON.stringify(board));
let serial = 0;
function config(changes = {}) {
  const file = path.join(work, 'project-' + serial++ + '.json');
  fs.writeFileSync(file, JSON.stringify({ audio, kit, template: 'storyboard', width: 320, height: 240, fps: 24, timing: 'exact', encoder: 'cpu', workers: 2, output: path.join(work, 'film.mp4'), ...changes }));
  return file;
}
function command(...args) {
  const result = spawnSync(process.execPath, [cli, ...args], { cwd: os.tmpdir(), windowsHide: true, encoding: 'utf8', timeout: 120000, maxBuffer: 8 * 1024 * 1024 });
  return { ...result, events: result.stdout.trim().split('\n').filter(Boolean).map(line => JSON.parse(line)) };
}

test('paths with spaces, Unicode and quotes; asset discovery; fit versus exact timing', () => {
  const c = loadConfig(config()); const b = loadStoryboard(c);
  assert.equal(c.duration, 4); assert.equal(b.beats[1].asset, path.join(kit, 'reference.png'));
  assert.equal(describeProject(c, b).frames, 96);
  assert.throws(() => describeProject(c, { ...b, duration: 8 }), /Exact timing/);
  assert.match(describeProject({ ...c, timing: 'fit' }, { ...b, duration: 8 }).warnings.join(' '), /does not transcribe/);
});

test('invalid dimensions and input/output collisions are rejected before encoding', () => {
  assert.throws(() => loadConfig(config({ width: 321 })), /even integer/);
  assert.throws(() => loadConfig(config({ fps: 0 })), /FPS/);
  assert.throws(() => loadConfig(config({ output: audio })), /\.mp4/);
  assert.throws(() => loadConfig(config({ audio: path.join(work, 'missing.wav') })), /Audio file not found/);
});

test('malformed storyboards and quoted kit CSVs are handled explicitly', () => {
  assert.deepEqual(parseCSV('a,b\n"one, two","a ""quote"""\n'), [['a', 'b'], ['one, two', 'a "quote"']]);
  assert.throws(() => parseCSV('"unclosed'), /unclosed/);
  const bad = path.join(work, 'bad.json');
  fs.writeFileSync(bad, JSON.stringify({ beats: [{ start: 1, end: 3, kind: 'title' }] }));
  assert.throws(() => loadStoryboard(loadConfig(config({ storyboard: bad }))), /start at 0/);
  fs.writeFileSync(bad, JSON.stringify({ beats: [{ start: 0, end: 4, kind: 'image', asset: 'missing.png' }] }));
  assert.throws(() => loadStoryboard(loadConfig(config({ storyboard: bad }))), /asset not found/);
});

test('the supplied kit CSV format supports a terminal END cue', () => {
  const csv = path.join(work, 'beat_plan.csv');
  fs.writeFileSync(csv, 'Beat,Provisional Time,Narration Summary,Single Primary Visual,On-Screen Text,Supporting Code Asset\n1,00:00-00:02,Hello,Phone,Hello,none\n2,00:02-END,World,Diagram,World,none\n');
  const c = loadConfig(config({ storyboard: csv }));
  const b = loadStoryboard(c);
  assert.equal(b.duration, 4); assert.equal(b.beats.length, 2);
  assert.ok(describeProject(c, b).warnings.some(w => w.includes('provisional')));
});

test('project initialization works from another working directory and preserves existing files', () => {
  const output = path.join(work, 'new project.json');
  assert.equal(command('init', output).status, 0);
  assert.ok(fs.existsSync(JSON.parse(fs.readFileSync(output, 'utf8')).storyboard));
  assert.equal(command('init', output).status, 1);
});

test('preview renders supplied kit images, rather than ignoring the asset folder', () => {
  const output = path.join(work, 'preview.png');
  const r = command('preview', config(), '--time', '1.8', '--output', output);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.ok(fs.statSync(output).size > 500);
  assert.equal(command('preview', config(), '--output', output).status, 1);
});

test('CPU export, parallel segments, full audio, duration and overwrite protection', () => {
  const file = config(); const r = command('render', file);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const report = r.events.find(e => e.event === 'complete');
  assert.equal(report.frames, 96); assert.equal(report.encoder, 'cpu');
  assert.ok(Math.abs(report.duration - 4) < 1 / 24);
  const media = JSON.parse(spawnSync('ffprobe', ['-v', 'error', '-show_streams', '-of', 'json', report.output], { encoding: 'utf8', windowsHide: true }).stdout);
  assert.ok(media.streams.some(s => s.codec_type === 'audio'));
  assert.equal(media.streams.find(s => s.codec_type === 'video').r_frame_rate, '24/1');
  assert.equal(command('render', file).status, 1);
  const decoded = spawnSync('ffmpeg', ['-v', 'error', '-i', report.output, '-f', 'null', '-'], { encoding: 'utf8', windowsHide: true });
  assert.equal(decoded.status, 0, decoded.stderr); assert.equal(decoded.stderr, '');
});

test('auto encoder and nonzero-start sample export use requested size and FPS', () => {
  const out = path.join(work, 'sample 60fps.mp4');
  const file = config({ encoder: 'auto', fps: 60, width: 640, height: 360, workers: 1 });
  const r = command('sample', file, '--start', '2', '--seconds', '1', '--output', out);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const report = r.events.find(e => e.event === 'complete');
  assert.equal(report.width, 640); assert.equal(report.height, 360); assert.equal(report.frames, 60);
  assert.ok(['cpu', 'nvidia'].includes(report.encoder));
  assert.ok(Math.abs(report.duration - 1) < 1 / 60 + .01);
});
