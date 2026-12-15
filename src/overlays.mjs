import fs from 'node:fs';

const clamp = n => Math.max(0, Math.min(1, n));

export function makeOverlays(config, board) {
  const captions = config.burnCaptions !== false && config.captions ? JSON.parse(fs.readFileSync(config.captions, 'utf8')).segments : [];
  const events = (board?.beats || []).map(b => config.timing === 'fit' ? b.start * config.duration / board.duration : b.start);
  const intensity = config.vfx === 'enhanced' ? 1 : config.vfx === 'subtle' ? .4 : 0;
  return (ctx, time) => {
    const w = config.width, h = config.height;
    ctx.save(); ctx.resetTransform(); ctx.globalAlpha = 1;
    if (intensity) {
      if (config.vignette !== false) {
        const gradient = ctx.createRadialGradient(w / 2, h / 2, h * .25, w / 2, h / 2, w * .7);
        gradient.addColorStop(0, '#0F172A00'); gradient.addColorStop(1, `rgba(15,23,42,${.12 * intensity})`);
        ctx.fillStyle = gradient; ctx.fillRect(0, 0, w, h);
      }
      if (config.glow !== false) {
        const x = w * (.5 + .3 * Math.sin(time * .09));
        const g = ctx.createRadialGradient(x, h * .1, 0, x, h * .1, w * .6);
        g.addColorStop(0, `rgba(90,170,255,${.06 * intensity})`); g.addColorStop(1, '#FFFFFF00');
        ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
      }
      if (config.beatFlash !== false && events.length) {
        const start = events.findLast(t => t <= time);
        const power = start !== undefined ? Math.max(0, 1 - (time - start) / .4) ** 2 : 0;
        if (power > .001) {
          ctx.fillStyle = `rgba(255,255,255,${power * .13 * intensity})`; ctx.fillRect(0, 0, w, h);
        }
      }
      if (config.grain !== false) {
        // Deterministic fine specks; no random state carried between frames.
        const phase = Math.floor(time * config.fps) % 8;
        ctx.fillStyle = `rgba(15,23,42,${.035 * intensity})`;
        for (let i = 0; i < 700; i++) {
          const x = ((i * 997 + phase * 37) % 1009) / 1009 * w;
          const y = ((i * 379 + phase * 53) % 1013) / 1013 * h;
          ctx.fillRect(x, y, 1.2, 1.2);
        }
      }
    }
    const cue = captions.findLast(c => time >= c.start && time < c.end);
    if (cue) {
      let size = Math.round(Math.min(w / 25, h / 16));
      size = Math.max(15, size);
      const maxWidth = w * .82;
      const words = cue.words;
      const layout = () => {
        ctx.font = `800 ${size}px Inter`;
        const space = ctx.measureText(' ').width;
        const lines = [[]]; let width = 0;
        for (const word of words) {
          const wordWidth = ctx.measureText(word.text).width;
          if (lines.at(-1).length && width + space + wordWidth > maxWidth) { lines.push([]); width = 0; }
          lines.at(-1).push({ ...word, width: wordWidth });
          width += wordWidth + space;
        }
        return { lines, space };
      };
      let box = layout();
      while (box.lines.length > 2 && size > 14) { size--; box = layout(); }
      const lineHeight = size * 1.35, pad = size * .45;
      const bottom = h * .93;
      const top = bottom - box.lines.length * lineHeight - pad * 2;
      const widths = box.lines.map(line => line.reduce((a, word) => a + word.width, 0) + Math.max(0, line.length - 1) * box.space);
      const rectWidth = Math.min(w * .92, Math.max(...widths) + pad * 2);
      ctx.beginPath(); ctx.roundRect((w - rectWidth) / 2, top, rectWidth, bottom - top, size * .22);
      ctx.fillStyle = 'rgba(10,17,29,.88)'; ctx.fill();
      ctx.textBaseline = 'alphabetic';
      box.lines.forEach((line, row) => {
        let x = (w - widths[row]) / 2;
        const y = top + pad + size + row * lineHeight;
        for (const word of line) {
          ctx.fillStyle = config.captionHighlight !== false && time >= word.start && time < word.end ? '#7DD3FC' : '#FFFFFF';
          ctx.fillText(word.text, x, y); x += word.width + box.space;
        }
      });
    }
    ctx.restore();
  };
}
