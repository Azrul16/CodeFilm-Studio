import { createCanvas, loadImage, GlobalFonts } from '@napi-rs/canvas';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { makeOverlays } from './overlays.mjs';
import { makePresenter } from './presenter.mjs';
import { drawLecture } from './lecture.mjs';
import { makeInternetWorld } from './internet-world.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let initialized = false;
const clamp = n => Math.max(0, Math.min(1, n));
const ease = n => { n = clamp(n); return n < .5 ? 4 * n ** 3 : 1 - (-2 * n + 2) ** 3 / 2; };

export function initializeCanvas() {
  if (initialized) return;
  for (const file of fs.readdirSync(path.join(root, 'assets/fonts'))) {
    if (!file.endsWith('.ttf')) continue;
    const family = file.startsWith('noto-sans-bengali') ? 'Noto Sans Bengali' : file.startsWith('ibm-plex') ? 'IBM Plex Mono' : file.startsWith('jetbrains') ? 'JetBrains Mono' : file.startsWith('instrument') ? 'Instrument Serif' : 'Inter';
    if (!GlobalFonts.registerFromPath(path.join(root, 'assets/fonts', file), family)) throw new Error(`Could not register font ${file}`);
  }
  globalThis.document = { createElement: () => createCanvas(1, 1) };
  initialized = true;
}

function box(ctx, x, y, w, h, color = '#FFFFFF', radius = 20) {
  ctx.beginPath(); ctx.roundRect(x, y, w, h, radius);
  ctx.fillStyle = color; ctx.fill();
  ctx.strokeStyle = '#DEE4ED'; ctx.lineWidth = 1.5; ctx.stroke();
}

function text(ctx, content, x, y, size = 80, color = '#111827', width = 680, align = 'left', mono = false) {
  ctx.save();
  const family = mono ? 'JetBrains Mono' : 'Inter';
  ctx.font = `700 ${size}px "${family}"`;
  const words = String(content).split(/\s+/); const lines = []; let line = '';
  for (const word of words) {
    if (line && ctx.measureText(line + ' ' + word).width > width) { lines.push(line); line = word; }
    else line = line ? line + ' ' + word : word;
  }
  if (line) lines.push(line);
  ctx.fillStyle = color; ctx.textAlign = align;
  for (let i = 0; i < lines.length; i++) {
    let fontSize = size;
    while (ctx.measureText(lines[i]).width > width && fontSize > 20) ctx.font = `700 ${--fontSize}px "${family}"`;
    ctx.fillText(lines[i], x, y + i * size * 1.18);
    ctx.font = `700 ${size}px "${family}"`;
  }
  ctx.restore();
}

function drawScene(ctx, beat, local, images) {
  const color = beat.accent || '#0055FF';
  const enter = ease(local / .65);
  const x = -750;
  if (beat.kind === 'title') {
    ctx.save(); ctx.globalAlpha *= .25 + .75 * enter;
    text(ctx, beat.text, 0, -20, 124, color, 1440, 'center'); ctx.restore(); return;
  }
  if (beat.kind === 'metric') {
    const value = beat.value * ease(local / Math.min(2, (beat.end - beat.start) * .4));
    const formatted = Math.round(value).toLocaleString('en-US') + (beat.suffix || '');
    text(ctx, formatted, -700, -35, 144, color, 1400);
    text(ctx, beat.text, -690, 90, 60, '#334155', 1400);
    return;
  }
  text(ctx, beat.text, x, -30, 80, '#111827', 640);
  if (beat.kind === 'device') {
    const desktop = beat.device === 'desktop' || beat.device === 'web';
    const w = desktop ? 600 : 260, h = desktop ? 360 : 510;
    box(ctx, 400 - w / 2, -h / 2, w, h, '#111827', desktop ? 22 : 40);
    box(ctx, 412 - w / 2, 12 - h / 2, w - 24, h - 24, '#FFFFFF', desktop ? 12 : 30);
    box(ctx, 440 - w / 2, 65 - h / 2, w - 80, h * .25, color, 18);
    for (let i = 0; i < 3; i++) box(ctx, 440 - w / 2, 130 - h / 2 + h * .25 + i * 38, w - 100 - i * 20, 14, '#E5EAF0', 7);
    if (desktop) { ctx.fillStyle = '#CBD5E1'; ctx.fillRect(390, h / 2, 20, 60); ctx.fillRect(320, h / 2 + 60, 160, 10); }
  } else if (beat.kind === 'code') {
    const lines = beat.code;
    box(ctx, 0, -260, 780, 520);
    lines.forEach((line, i) => {
      const active = i === (beat.highlight ?? 0);
      if (active) box(ctx, 18, -225 + i * 55, 744, 48, color + '12', 8);
      text(ctx, line, 38, -190 + i * 55, 30, active ? '#111827' : '#8994A6', 704, 'left', true);
    });
  } else if (beat.kind === 'network') {
    const labels = beat.labels;
    const cx = 370;
    labels.forEach((label, i) => {
      const a = i / labels.length * Math.PI * 2 - Math.PI / 2;
      const px = cx + Math.cos(a) * 275, py = Math.sin(a) * 235;
      ctx.strokeStyle = color + '66'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(cx, 0); ctx.lineTo(px, py); ctx.stroke();
      box(ctx, px - 115, py - 46, 230, 92);
      text(ctx, label, px, py + 14, 36, color, 210, 'center');
    });
    box(ctx, cx - 60, -60, 120, 120, color, 60);
    ctx.strokeStyle = '#FFFFFF'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(cx - 22, 0); ctx.lineTo(cx - 4, 18); ctx.lineTo(cx + 27, -19); ctx.stroke();
  } else if (beat.kind === 'image') {
    const img = images.get(beat.asset);
    box(ctx, -10, -280, 800, 560);
    const scale = Math.min(748 / img.width, 508 / img.height);
    const w = img.width * scale, h = img.height * scale;
    ctx.drawImage(img, 390 - w / 2, -h / 2, w, h);
  }
}

function drawPortraitScene(ctx, beat, local, images) {
  const color = beat.accent || '#0055FF';
  if (beat.kind === 'title') {
    text(ctx, beat.text, 0, -230, 104, color, 870, 'center');
    return;
  }
  text(ctx, beat.text, 0, -500, 78, '#111827', 880, 'center');
  if (beat.kind === 'metric') {
    text(ctx, Math.round(beat.value * ease(local / 1.5)).toLocaleString('en-US') + (beat.suffix || ''), 0, -80, 144, color, 880, 'center');
  } else if (beat.kind === 'image') {
    const image = images.get(beat.asset);
    box(ctx, -400, -230, 800, 530);
    const scale = Math.min(750 / image.width, 480 / image.height);
    ctx.drawImage(image, -image.width * scale / 2, 35 - image.height * scale / 2, image.width * scale, image.height * scale);
  } else if (beat.kind === 'device') {
    const desktop = beat.device === 'desktop' || beat.device === 'web';
    const w = desktop ? 760 : 300, h = desktop ? 430 : 530;
    box(ctx, -w / 2, -h / 2, w, h, '#111827', 30);
    box(ctx, -w / 2 + 14, -h / 2 + 14, w - 28, h - 28, '#FFFFFF', 20);
    box(ctx, -w / 2 + 42, -h / 2 + 65, w - 84, 140, color, 15);
    for (let i = 0; i < 3; i++) box(ctx, -w / 2 + 42, -h / 2 + 240 + i * 40, w - 95 - i * 10, 14, '#E5EAF0', 7);
  } else if (beat.kind === 'code') {
    box(ctx, -460, -240, 920, 500);
    beat.code.forEach((line, i) => text(ctx, line, -425, -175 + i * 55, 30, i === (beat.highlight || 0) ? color : '#8994A6', 850, 'left', true));
  } else if (beat.kind === 'network') {
    beat.labels.forEach((label, i) => {
      const angle = i / beat.labels.length * Math.PI * 2 - Math.PI / 2;
      const x = Math.cos(angle) * 310, y = Math.sin(angle) * 220;
      ctx.strokeStyle = color + '66'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(x, y); ctx.stroke();
      box(ctx, x - 110, y - 42, 220, 84); text(ctx, label, x, y + 12, 32, color, 200, 'center');
    });
    box(ctx, -50, -50, 100, 100, color, 50);
  }
}

export async function makeRenderer(config, board) {
  if(config.cinematicWorld && board?.world!=='internet-origins')throw new Error('A reviewed cinematic world is required; generic fallback visuals are disabled.');
  initializeCanvas();
  const canvas = createCanvas(config.width, config.height);
  const ctx = canvas.getContext('2d');
  const portrait = config.height > config.width && config.template !== 'app-evolution';
  const design = config.template === 'app-evolution' ? [2560, 1440] : portrait ? [1080, 1920] : [1920, 1080];
  const content = config.presenterEnabled && !portrait && !config.cinematicWorld ? { x: config.width * .01, y: config.height * .07, w: config.width * .79, h: config.height * .72 } : { x: 0, y: 0, w: config.width, h: config.height };
  const scale = Math.min(content.w / design[0], content.h / design[1]);
  let film;
  if (config.template === 'app-evolution') film = await import('../templates/app-evolution/world.js');
  const images = new Map();
  const overlays = makeOverlays(config, board);
  const presenter = await makePresenter(config, board);
  const internet = config.cinematicWorld && board?.world === 'internet-origins' ? makeInternetWorld(board,{portrait,land:JSON.parse(fs.readFileSync(path.join(root,'assets/story-worlds/internet-origins/land.geojson'),'utf8'))}) : null;
  const shutter = internet ? createCanvas(design[0],design[1]) : null;
  for (const beat of board?.beats || []) if (beat.kind === 'image' && !images.has(beat.asset)) images.set(beat.asset, await loadImage(beat.asset));
  for (const beat of board?.beats || []) for(const tech of beat.technologies || []) {
    if(tech.logo && !images.has(tech.logo)) {
      try { images.set(tech.logo, await loadImage(tech.logo)); }
      catch(error) { console.warn(`Logo could not be decoded for ${tech.name}; using text: ${error.message}`); }
    }
  }
  for(const beat of board?.beats || []) if(beat.referenceImage && !images.has(beat.referenceImage)) {
    try { images.set(beat.referenceImage,await loadImage(beat.referenceImage)); }
    catch(error) { console.warn(`Reference diagram unavailable: ${error.message}`); }
  }
  function draw(t) {
    ctx.resetTransform(); ctx.globalAlpha = 1; ctx.fillStyle = config.themeTokens?.canvas_bg || '#FAFAFA'; ctx.fillRect(0, 0, config.width, config.height);
    ctx.save();
    ctx.beginPath(); ctx.rect(content.x, content.y, content.w, content.h); ctx.clip();
    ctx.translate(content.x + (content.w - design[0] * scale) / 2, content.y + (content.h - design[1] * scale) / 2); ctx.scale(scale, scale);
    const sourceDuration = board?.duration ?? 309.220457;
    const time = config.timing === 'fit' ? t * sourceDuration / config.duration : t;
    if (film) film.renderFrame(ctx, Math.min(time, sourceDuration - .00001));
    else if(internet) {
      const a=internet.cameraAt(time),b=internet.cameraAt(Math.max(0,time-1/60));
      const speed=(Math.hypot(a.x-b.x,a.y-b.y)*a.zoom+Math.abs(a.zoom-b.zoom)*design[0])*60;
      if(speed>650 && config.motionBlur!==false){
        for(let i=0;i<3;i++){
          internet.draw(shutter.getContext('2d'),Math.max(0,time-(2-i)/120),design[0],design[1]);
          ctx.globalAlpha=1/(i+1);ctx.drawImage(shutter,0,0);
        }ctx.globalAlpha=1;
      }else internet.draw(ctx,time,design[0],design[1]);
    }
    else if (config.lectureMotion) {
      const index = Math.max(0, board.beats.findLastIndex(b => time >= b.start));
      const beat = board.beats[index], local = time - beat.start;
      // Alternating push, rise, and lateral entrances; no endless sliding card rail.
      const p = ease(local / .65);
      ctx.save(); ctx.globalAlpha = .15 + .85 * p;
      ctx.translate(index % 3 === 0 ? 100 * (1-p) : 0, index % 3 === 1 ? 70 * (1-p) : 0);
      if (index % 3 === 2) { ctx.translate(design[0]/2, design[1]/2); ctx.scale(.9+.1*p,.9+.1*p);ctx.translate(-design[0]/2,-design[1]/2); }
      drawLecture(ctx, beat, local, portrait, index, images); ctx.restore();
    } else {
      const beats = board.beats;
      const index = Math.max(0, beats.findLastIndex(b => time >= b.start));
      const current = beats[index], prev = beats[Math.max(0, index - 1)];
      const p = index === 0 ? 1 : ease((time - current.start) / Math.min(1.25, (current.end - current.start) * .3));
      const spacing = portrait ? 1400 : 2100;
      const camX = (index - 1 + p) * spacing;
      const cameraX = index === 0 ? 0 : camX;
      const zoom = 1 - .12 * Math.sin(p * Math.PI);
      ctx.save(); ctx.translate(portrait ? 540 : 960, portrait ? 820 : 530); ctx.scale(zoom, zoom); ctx.translate(-cameraX - Math.sin(time * .45) * 3, Math.cos(time * .4) * 2);
      ctx.strokeStyle = '#1118270B'; ctx.lineWidth = 1;
      ctx.beginPath();
      for (let x = Math.floor((cameraX - 1300) / 80) * 80; x < cameraX + 1400; x += 80) { ctx.moveTo(x, -800); ctx.lineTo(x, 800); }
      for (let y = -900; y < (portrait ? 1300 : 900); y += 80) { ctx.moveTo(cameraX - 1500, y); ctx.lineTo(cameraX + 1500, y); }
      ctx.stroke();
      const rail = portrait ? 600 : 370;
      ctx.strokeStyle = '#0055FF45'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(-900, rail); ctx.lineTo(beats.length * spacing, rail); ctx.stroke();
      beats.forEach((beat, i) => {
        const distance = Math.abs(i * spacing - cameraX);
        if (distance > spacing) return;
        ctx.save(); ctx.translate(i * spacing, 0);
        ctx.globalAlpha = Math.max(.12, 1 - Math.max(0, distance - 200) / 1700);
        (portrait ? drawPortraitScene : drawScene)(ctx, { ...beat, accent: beat.accent || config.themeTokens?.accent_primary }, Math.max(0, time - beat.start), images);
        ctx.fillStyle = beat.accent || '#0055FF'; ctx.beginPath(); ctx.arc(0, rail, 7, 0, Math.PI * 2); ctx.fill(); ctx.restore();
      });
      ctx.restore();
    }
    ctx.restore();
    presenter(ctx, t);
    overlays(ctx, t);
    return canvas;
  }
  return { draw, canvas };
}
