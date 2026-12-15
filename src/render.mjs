import fs from 'node:fs';
import path from 'node:path';
import { spawn, fork, spawnSync } from 'node:child_process';
import { once } from 'node:events';
import { fileURLToPath } from 'node:url';
import { makeRenderer } from './scenes.mjs';
import { runSync } from './config.mjs';

export function chooseEncoder(c) {
  if (c.encoder === 'cpu') return 'cpu';
  const result = spawnSync(c.ffmpeg, ['-v', 'error', '-f', 'lavfi', '-i', `color=s=${c.width}x${c.height}:r=${c.fps}`, '-frames:v', '1', '-c:v', 'h264_nvenc', '-f', 'null', '-'], { windowsHide: true, encoding: 'utf8', timeout: 30000 });
  if (!result.error && result.status === 0) return 'nvidia';
  if (c.encoder === 'nvidia') throw new Error(`NVIDIA encoding is unavailable for this format. Select auto or cpu. ${(result.stderr || result.error?.message || '').slice(-600)}`);
  return 'cpu';
}

function encoderArgs(c) {
  return c.selectedEncoder === 'nvidia'
    ? ['-c:v', 'h264_nvenc', '-preset', 'p6', '-rc', 'vbr', '-cq', String(c.quality), '-b:v', '0']
    : ['-c:v', 'libx264', '-preset', 'fast', '-crf', String(c.quality), '-threads', String(Math.max(1, Math.floor(8 / c.workers)))];
}

export async function renderWorker(manifestFile, start, end, part, send = () => {}) {
  const { config: c, board } = JSON.parse(fs.readFileSync(manifestFile, 'utf8'));
  const painter = await makeRenderer(c, board);
  const filename = path.join(path.dirname(manifestFile), `part${part}.mp4`);
  const log = filename + '.log'; const logFD = fs.openSync(log, 'w');
  const args = ['-y', '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo', '-pixel_format', 'rgba', '-video_size', `${c.width}x${c.height}`, '-framerate', String(c.fps), '-i', 'pipe:0', '-an', ...encoderArgs(c), '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709', '-pix_fmt', 'yuv420p', '-g', String(c.fps * 2), '-video_track_timescale', String(c.fps * 1000), '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', filename];
  const enc = spawn(c.ffmpeg, args, { windowsHide: true, stdio: ['pipe', 'ignore', logFD] });
  fs.closeSync(logFD);
  let encoderError;
  const finished = new Promise((resolve, reject) => {
    enc.once('error', e => { encoderError = e; reject(e); });
    enc.once('exit', code => {
      if (code === 0) resolve();
      else { encoderError = new Error(`Encoder failed (${code}): ${fs.readFileSync(log, 'utf8').slice(-1600)}`); reject(encoderError); }
    });
  });
  // The same rejection is awaited below; observe early failures while feeding frames.
  finished.catch(() => {});
  enc.stdin.on('error', e => { encoderError ||= e; });
  const abort = () => enc.kill();
  process.once('disconnect', abort);
  try {
    const begin = performance.now();
    for (let frame = start; frame < end; frame++) {
      if (encoderError) throw encoderError;
      const canvas = painter.draw(c.clipStart + frame / c.fps);
      if (!enc.stdin.write(canvas.data())) await Promise.race([once(enc.stdin, 'drain'), finished.then(() => { throw new Error('Encoder ended before all frames were sent.'); })]);
      if ((frame - start) % Math.max(1, Math.round(c.fps / 2)) === 0 || frame === end - 1) send({ part, done: frame - start + 1, total: end - start, elapsed: (performance.now() - begin) / 1000 });
    }
    enc.stdin.end(); await finished;
    return filename;
  } finally {
    process.removeListener('disconnect', abort);
    if (enc.exitCode === null) enc.kill();
  }
}

export async function renderProject(c, board, emit) {
  if (fs.existsSync(c.output) && !c.overwrite) throw new Error('Output already exists. Choose another filename or enable overwrite.');
  c.clipStart ??= 0; c.clipDuration ??= c.duration;
  c.selectedEncoder = chooseEncoder(c);
  const parent = path.dirname(c.output); fs.mkdirSync(parent, { recursive: true });
  const work = fs.mkdtempSync(path.join(parent, '.codefilm-work-'));
  const manifest = path.join(work, 'job.json');
  fs.writeFileSync(manifest, JSON.stringify({ config: c, board }, null, 2));
  const frames = Math.ceil(c.clipDuration * c.fps);
  const count = Math.min(c.workers, frames);
  const children = [], progress = new Map();
  const started = performance.now();
  const stop = () => { for (const child of children) { if (child.connected) child.disconnect(); child.kill(); } };
  process.once('SIGINT', stop); process.once('SIGTERM', stop);
  emit({ event: 'start', encoder: c.selectedEncoder, frames, workers: count, duration: c.clipDuration, work });
  let success = false;
  try {
    await Promise.all(Array.from({ length: count }, (_, part) => new Promise((resolve, reject) => {
      const start = Math.floor(part * frames / count), end = Math.floor((part + 1) * frames / count);
      const child = fork(fileURLToPath(new URL('./worker.mjs', import.meta.url)), [manifest, String(start), String(end), String(part)], { windowsHide: true, stdio: ['ignore', 'ignore', 'pipe', 'ipc'] });
      children.push(child); let errors = '';
      child.stderr.on('data', chunk => { errors = (errors + chunk.toString()).slice(-4000); });
      child.on('message', message => {
        progress.set(part, message.done);
        const done = [...progress.values()].reduce((a, b) => a + b, 0);
        const elapsed = (performance.now() - started) / 1000;
        emit({ event: 'progress', done, frames, percent: Math.round(done / frames * 1000) / 10, elapsed, eta: done > 0 ? elapsed / done * (frames - done) : null });
      });
      child.once('error', reject);
      child.once('exit', code => code === 0 ? resolve() : reject(new Error(`Render worker ${part + 1} failed. ${errors}`)));
    })));
    emit({ event: 'mux', message: 'Adding original audio and preparing MP4 playback.' });
    const list = path.join(work, 'parts.txt');
    fs.writeFileSync(list, Array.from({ length: count }, (_, i) => `file 'part${i}.mp4'`).join('\n'));
    const final = path.join(work, 'final.mp4');
    await runProcess(c.ffmpeg, ['-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-ss', String(c.clipStart), '-i', c.audio, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-af', `apad,atrim=0:${c.clipDuration}`, '-c:a', 'aac', '-b:a', '256k', '-t', String(c.clipDuration), '-movflags', '+faststart', final]);
    const metadata = JSON.parse(runSync(c.ffprobe, ['-v', 'error', '-show_streams', '-show_format', '-of', 'json', final]));
    const v = metadata.streams.find(s => s.codec_type === 'video');
    const a = metadata.streams.find(s => s.codec_type === 'audio');
    if (!v || !a || v.width !== c.width || v.height !== c.height || Number(v.nb_frames) !== frames || Math.abs(Number(metadata.format.duration) - c.clipDuration) > 1 / c.fps + .05) throw new Error('Export verification failed. Intermediate files were retained for inspection.');
    // Publishing happens only after encoding, muxing, and metadata verification pass.
    if (c.overwrite) fs.renameSync(final, c.output);
    else fs.copyFileSync(final, c.output, fs.constants.COPYFILE_EXCL);
    success = true;
    const report = { output: c.output, encoder: c.selectedEncoder, width: c.width, height: c.height, fps: c.fps, frames, requestedDuration: c.clipDuration, duration: Number(metadata.format.duration), bytes: fs.statSync(c.output).size, elapsed: (performance.now() - started) / 1000 };
    fs.writeFileSync(c.output + '.render.json', JSON.stringify(report, null, 2));
    emit({ event: 'complete', ...report });
    return report;
  } catch (error) {
    stop();
    throw new Error(`${error.message}\nWork files retained at: ${work}`);
  } finally {
    process.removeListener('SIGINT', stop); process.removeListener('SIGTERM', stop);
    if (success) {
      const resolved = path.resolve(work);
      if (path.dirname(resolved) === path.resolve(parent) && path.basename(resolved).startsWith('.codefilm-work-')) fs.rmSync(resolved, { recursive: true, force: true });
    }
  }
}

async function runProcess(exe, args) {
  await new Promise((resolve, reject) => {
    const p = spawn(exe, args, { windowsHide: true, stdio: ['ignore', 'ignore', 'pipe'] });
    let errors = ''; p.stderr.on('data', b => { errors = (errors + b.toString()).slice(-3000); });
    p.once('error', reject); p.once('exit', code => code === 0 ? resolve() : reject(new Error(`${path.basename(exe)} failed: ${errors}`)));
  });
}
