import {
  STATIONS, DURATION, WIDTH, HEIGHT,
  clamp, lerp, easeOutCubic, easeInOutCubic, easeOutExpo, springSnap, stepProgress, getCameraState
} from './timeline.js';

// Pre-generated seamless film-grain canvases (8 frames cycled for subtle organic texture)
const GRAIN_TILES = [];
function ensureGrainTiles() {
  if (GRAIN_TILES.length) return;
  let seed = 1337;
  const rand = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
  for (let k = 0; k < 8; k++) {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const g = c.getContext('2d');
    const img = g.createImageData(256, 256);
    for (let i = 0; i < img.data.length; i += 4) {
      const v = rand() > 0.5 ? 255 : 0;
      img.data[i] = v; img.data[i + 1] = v; img.data[i + 2] = v;
      img.data[i + 3] = Math.floor(rand() * 5);
    }
    g.putImageData(img, 0, 0);
    GRAIN_TILES.push(c);
  }
}

// Drawing primitives
function rrPath(ctx, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function fillRR(ctx, x, y, w, h, r, fill, stroke = null, lw = 1.5) {
  rrPath(ctx, x, y, w, h, r);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
}

const CARD_CACHE = new Map();
function ceramicCard(ctx, x, y, w, h, r = 24, opts = {}) {
  const { fill = '#FFFFFF', border = 'rgba(15, 23, 42, 0.08)', shadowAlpha = 0.08, accentTop = null, glow = null } = opts;
  const key = JSON.stringify([w,h,r,fill,border,shadowAlpha,accentTop,glow]);
  let tile = CARD_CACHE.get(key);
  const pad = 120;
  if (!tile) {
    tile = document.createElement('canvas');
    tile.width = Math.ceil(w + pad * 2); tile.height = Math.ceil(h + pad * 2);
    const g = tile.getContext('2d');
    g.save();
    g.shadowColor = glow || `rgba(17, 21, 28, ${shadowAlpha})`;
    g.shadowBlur = glow ? 54 : 56;
    g.shadowOffsetY = glow ? 18 : 22;
    fillRR(g, pad, pad, w, h, r, fill);
    g.restore();
    fillRR(g, pad, pad, w, h, r, null, border, 1.5);
    if (accentTop) {
      g.save(); rrPath(g, pad, pad, w, h, r); g.clip();
      g.fillStyle = accentTop; g.fillRect(pad, pad, w, 5); g.restore();
    }
    CARD_CACHE.set(key, tile);
  }
  ctx.drawImage(tile, x - pad, y - pad);
}

function drawGlow(ctx, cx, cy, radius, rgba) {
  const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius);
  g.addColorStop(0, rgba);
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, Math.PI * 2);
  ctx.fill();
}

function drawText(ctx, text, x, y, {
  font = '800 96px Inter, sans-serif',
  color = '#09090B',
  align = 'left',
  baseline = 'alphabetic',
  alpha = 1
} = {}) {
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.font = font;
  ctx.fillStyle = color;
  ctx.textAlign = align;
  ctx.textBaseline = baseline;
  ctx.fillText(text, x, y);
  ctx.restore();
}

function drawSublabel(ctx, text, x, y, color = '#64748B', align = 'left', size = 22) {
  ctx.save();
  ctx.font = `600 ${size}px "IBM Plex Mono", monospace`;
  ctx.fillStyle = color;
  ctx.textAlign = align;
  ctx.textBaseline = 'alphabetic';
  // Manual letter-spacing for crisp uppercase telemetry aesthetic
  const spaced = text.toUpperCase();
  if (ctx.letterSpacing !== undefined) {
    ctx.letterSpacing = '0.16em';
    ctx.fillText(spaced, x, y);
  } else {
    ctx.fillText(spaced, x, y);
  }
  ctx.restore();
}

// Physical device illustrations (clean, tactile studio hardware)
function drawPalmDevice(ctx, x, y, w, h, t, glowAmt = 0) {
  ceramicCard(ctx, x, y, w, h, 34, {
    fill: '#EAE6DD',
    border: 'rgba(28, 25, 23, 0.16)',
    shadowAlpha: 0.12
  });
  // Inner bezel
  fillRR(ctx, x + 22, y + 26, w - 44, h * 0.55, 16, '#262924');
  // Monochrome olive-LCD
  const sx = x + 36, sy = y + 40, sw = w - 72, sh = h * 0.55 - 28;
  fillRR(ctx, sx, sy, sw, sh, 8, '#B8C4A8', 'rgba(28,25,23,0.2)', 1);

  if (glowAmt > 0.01) {
    ctx.save();
    ctx.globalAlpha *= glowAmt;
    drawGlow(ctx, sx + sw / 2, sy + sh / 2, sw * 0.9, 'rgba(217, 78, 40, 0.16)');
    ctx.restore();
  }

  // Minimal LCD lines
  ctx.fillStyle = '#252B20';
  ctx.font = '700 44px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText('12:45', sx + sw / 2, sy + sh * 0.44);
  ctx.font = '600 18px "IBM Plex Mono", monospace';
  ctx.fillStyle = 'rgba(37, 43, 32, 0.65)';
  ctx.fillText('CALC · CAL · CONTACTS', sx + sw / 2, sy + sh * 0.68);
  ctx.textAlign = 'left';

  // Stylus pad + hardware buttons
  fillRR(ctx, x + 36, y + h * 0.66, w - 72, 46, 10, '#DCD6CA', 'rgba(28,25,23,0.12)', 1);
  const bw = (w - 96) / 4;
  for (let i = 0; i < 4; i++) {
    fillRR(ctx, x + 36 + i * (bw + 8), y + h * 0.80, bw, 36, 14, '#D5CFC2', 'rgba(28,25,23,0.14)', 1);
  }
}

function drawFeaturePhone(ctx, x, y, w, h, { screenTitle = 'MIDlet', active = true, accent = '#FF5500' } = {}) {
  ceramicCard(ctx, x, y, w, h, 38, {
    fill: '#E8EBF0',
    border: 'rgba(17, 21, 28, 0.16)',
    shadowAlpha: 0.11
  });
  // Speaker slot
  fillRR(ctx, x + w * 0.36, y + 22, w * 0.28, 8, 4, '#B8C0CC');
  // Small low-res screen
  const sx = x + 30, sy = y + 48, sw = w - 60, sh = h * 0.34;
  fillRR(ctx, sx, sy, sw, sh, 12, '#1E242E', 'rgba(17,21,28,0.2)', 2);
  ctx.fillStyle = active ? '#E2E8F0' : '#64748B';
  ctx.font = '600 22px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.fillText(screenTitle, sx + sw / 2, sy + sh * 0.56);
  ctx.textAlign = 'left';

  // D-pad
  ctx.beginPath();
  ctx.arc(x + w / 2, y + h * 0.53, 28, 0, Math.PI * 2);
  ctx.fillStyle = '#D5DBE3';
  ctx.fill();
  ctx.strokeStyle = accent;
  ctx.lineWidth = 2;
  ctx.stroke();

  // 3x4 tactile keypad
  const kx0 = x + 34, ky0 = y + h * 0.65;
  const kw = (w - 84) / 3, kh = 28;
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 3; c++) {
      fillRR(ctx, kx0 + c * (kw + 8), ky0 + r * (kh + 10), kw, kh, 8, '#FFFFFF', 'rgba(17,21,28,0.12)', 1);
    }
  }
}

function drawModernPhone(ctx, x, y, w, h, {
  accent = '#0055FF',
  screenBg = '#FFFFFF',
  label = '',
  sub = '',
  ripple = 0,
  cardColor = null,
  counterVal = null,
  showTiles = false,
  tileProg = 1
} = {}) {
  // Brushed aluminum/ceramic outer chassis
  ceramicCard(ctx, x, y, w, h, 44, {
    fill: '#181C24',
    border: 'rgba(255,255,255,0.22)',
    shadowAlpha: 0.16
  });
  // Crisp glass display
  const sx = x + 14, sy = y + 14, sw = w - 28, sh = h - 28;
  fillRR(ctx, sx, sy, sw, sh, 32, screenBg);

  // Subtle dynamic island / notch pill (hardware detail only, minimal)
  fillRR(ctx, x + w / 2 - 36, sy + 12, 72, 16, 8, '#181C24');

  if (showTiles) {
    const cols = 3, rows = 4;
    const gap = 16;
    const tw = (sw - 56 - gap * (cols - 1)) / cols;
    const colors = ['#0055FF', '#0EA5E9', '#10B981', '#6366F1', '#F59E0B', '#EC4899'];
    let idx = 0;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const p = clamp((tileProg * 12 - idx) / 1.4);
        if (p > 0.01) {
          const s = easeOutCubic(p);
          const tx = sx + 28 + c * (tw + gap);
          const ty = sy + 64 + r * (tw + gap);
          ctx.save();
          ctx.globalAlpha *= s;
          fillRR(ctx, tx, ty + (1 - s) * 14, tw, tw, 16, colors[idx % colors.length]);
          ctx.restore();
        }
        idx++;
      }
    }
  }

  if (cardColor) {
    fillRR(ctx, sx + 28, sy + 72, sw - 56, 120, 20, cardColor);
    drawText(ctx, label || 'Hello', sx + sw / 2, sy + 144, {
      font: '700 32px Inter, sans-serif', color: '#FFFFFF', align: 'center'
    });
    // Minimal placeholder lines (Rule 3: visual texture, not filler copy)
    fillRR(ctx, sx + 28, sy + 220, sw - 86, 14, 7, 'rgba(15, 23, 42, 0.12)');
    fillRR(ctx, sx + 28, sy + 250, sw - 126, 14, 7, 'rgba(15, 23, 42, 0.08)');
  } else if (label) {
    drawText(ctx, label, sx + sw / 2, sy + sh * 0.48, {
      font: '700 34px Inter, sans-serif', color: '#0F172A', align: 'center'
    });
    if (sub) {
      drawSublabel(ctx, sub, sx + sw / 2, sy + sh * 0.56, accent, 'center', 16);
    }
  }

  if (counterVal !== null) {
    fillRR(ctx, sx + 28, sy + sh - 130, sw - 56, 76, 18, '#F1F5F9', 'rgba(15,23,42,0.08)', 1);
    drawText(ctx, `STATE  ${counterVal}`, sx + sw / 2, sy + sh - 82, {
      font: '700 26px "JetBrains Mono", monospace', color: '#0F172A', align: 'center'
    });
  }

  // Capacitive touch ripple
  if (ripple > 0 && ripple < 1) {
    const rx = sx + sw * 0.54, ry = sy + sh * 0.58;
    for (let k = 0; k < 2; k++) {
      const rp = clamp((ripple - k * 0.18) / 0.82);
      if (rp > 0) {
        ctx.save();
        ctx.strokeStyle = accent;
        ctx.globalAlpha *= (1 - rp) * 0.7;
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.arc(rx, ry, 18 + rp * 110, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }
    }
    ctx.beginPath();
    ctx.arc(rx, ry, 10, 0, Math.PI * 2);
    ctx.fillStyle = accent;
    ctx.fill();
  }
}

// d09_macos_ide_indigo code card with spotlight dimming
function drawCodeSpotlight(ctx, x, y, w, h, lines, activeLine, accent = '#4F46E5', blend = 1) {
  ceramicCard(ctx, x, y, w, h, 24, {
    fill: '#FFFFFF',
    border: 'rgba(15, 23, 42, 0.09)',
    shadowAlpha: 0.08
  });

  const padX = 44, startY = y + 66, lineH = 52;
  ctx.font = '600 26px "JetBrains Mono", monospace';
  ctx.textBaseline = 'middle';

  // Active line glow band
  const ay = startY + activeLine * lineH;
  ctx.save();
  ctx.globalAlpha *= blend;
  fillRR(ctx, x + 24, ay - 22, w - 48, 44, 10, `${accent}14`);
  fillRR(ctx, x + 24, ay - 16, 5, 32, 2.5, accent);
  ctx.restore();

  lines.forEach((ln, i) => {
    const isAct = i === activeLine;
    ctx.save();
    ctx.globalAlpha *= isAct ? 0.96 : 0.22;
    ctx.fillStyle = isAct ? '#0F172A' : '#334155';
    ctx.fillText(ln, x + padX, startY + i * lineH);
    ctx.restore();
  });
  ctx.textBaseline = 'alphabetic';
}

// Exact geometric Flutter mark
function drawFlutterMark(ctx, cx, cy, size, prog = 1, alpha = 1) {
  const s = size / 100;
  const p = easeOutCubic(clamp(prog));
  ctx.save();
  ctx.translate(cx - 42 * s, cy - 52 * s);
  ctx.scale(s, s);
  ctx.globalAlpha *= alpha;

  // Top diagonal wing
  const shift1 = (1 - p) * -40;
  ctx.beginPath();
  ctx.moveTo(54 + shift1, 0);
  ctx.lineTo(84 + shift1, 0);
  ctx.lineTo(30 + shift1, 54);
  ctx.lineTo(15 + shift1, 39);
  ctx.closePath();
  ctx.fillStyle = '#54C5F8';
  ctx.fill();

  // Middle diagonal wing
  const shift2 = (1 - p) * 40;
  ctx.beginPath();
  ctx.moveTo(54 + shift2, 46);
  ctx.lineTo(84 + shift2, 46);
  ctx.lineTo(44 + shift2, 86);
  ctx.lineTo(29 + shift2, 71);
  ctx.closePath();
  ctx.fillStyle = '#29B6F6';
  ctx.fill();

  // Bottom dark cobalt intersection + tail
  ctx.beginPath();
  ctx.moveTo(44, 86);
  ctx.lineTo(59, 71);
  ctx.lineTo(84, 96);
  ctx.lineTo(54, 96);
  ctx.closePath();
  ctx.fillStyle = '#01579B';
  ctx.fill();

  ctx.beginPath();
  ctx.moveTo(29, 71);
  ctx.lineTo(44, 56);
  ctx.lineTo(59, 71);
  ctx.lineTo(44, 86);
  ctx.closePath();
  ctx.fillStyle = '#027DFD';
  ctx.fill();

  ctx.restore();
}

// Bezier packet flow trace (m03_frosted_ice_glass style)
function drawPacketTrace(ctx, x1, y1, x2, y2, color, prog = 1, pulseT = 0) {
  const mx = (x1 + x2) / 2;
  ctx.save();
  ctx.strokeStyle = `${color}55`;
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.bezierCurveTo(mx, y1, mx, y2, x2, y2);
  ctx.stroke();

  if (prog > 0.05) {
    // Evaluate point along cubic bezier
    const u = (pulseT % 1);
    const inv = 1 - u;
    const px = inv ** 3 * x1 + 3 * inv ** 2 * u * mx + 3 * inv * u ** 2 * mx + u ** 3 * x2;
    const py = inv ** 3 * y1 + 3 * inv ** 2 * u * y1 + 3 * inv * u ** 2 * y2 + u ** 3 * y2;
    drawGlow(ctx, px, py, 24, `${color}44`);
    ctx.beginPath();
    ctx.arc(px, py, 7, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
  }
  ctx.restore();
}

// Continuous world background grid aligned to world coordinates
function drawWorldGrid(ctx, cam, t) {
  const { camX, camY, zoom, bg } = cam;
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);

  // Subtle fade-out of fine grid at extreme aerial pullback
  const gridAlpha = clamp((zoom - 0.08) / 0.25);
  if (gridAlpha <= 0.01) return;

  const step = 80;
  const halfW = (WIDTH / 2) / zoom;
  const halfH = (HEIGHT / 2) / zoom;
  const x0 = Math.floor((camX - halfW) / step) * step;
  const x1 = camX + halfW + step;
  const y0 = Math.floor((camY - halfH) / step) * step;
  const y1 = camY + halfH + step;

  ctx.save();
  ctx.translate(WIDTH / 2, HEIGHT / 2);
  ctx.scale(zoom, zoom);
  ctx.translate(-camX, -camY);

  // Major hairline architectural grid
  ctx.strokeStyle = `rgba(15, 23, 42, ${0.045 * gridAlpha})`;
  ctx.lineWidth = 1 / zoom;
  ctx.beginPath();
  for (let x = x0; x <= x1; x += step) {
    ctx.moveTo(x, y0); ctx.lineTo(x, y1);
  }
  for (let y = y0; y <= y1; y += step) {
    ctx.moveTo(x0, y); ctx.lineTo(x1, y);
  }
  ctx.stroke();

  // Architectural intersection dots (d02_vercel_blueprint style)
  if (zoom > 0.45) {
    ctx.fillStyle = `rgba(100, 116, 139, ${0.22 * gridAlpha})`;
    for (let x = x0; x <= x1; x += step * 2) {
      for (let y = y0; y <= y1; y += step * 2) {
        ctx.fillRect(x - 1.5, y - 1.5, 3, 3);
      }
    }
  }
  ctx.restore();
}

// Continuous architectural timeline spine threading every station
function drawTimelineSpine(ctx, t, cam) {
  const railY = 480;
  const firstX = STATIONS[0].x;
  const lastX = STATIONS[STATIONS.length - 2].x;

  ctx.save();
  // Base hairline rail
  ctx.strokeStyle = 'rgba(15, 23, 42, 0.10)';
  ctx.lineWidth = Math.max(2, 2.5 / cam.zoom * 0.4);
  ctx.beginPath();
  ctx.moveTo(firstX - 500, railY);
  ctx.lineTo(lastX + 500, railY);
  ctx.stroke();

  // Luminous active progress line up to current camera X
  const progX = clamp(cam.camX, firstX, lastX);
  ctx.strokeStyle = 'rgba(0, 85, 255, 0.35)';
  ctx.lineWidth = Math.max(3, 3.5 / cam.zoom * 0.45);
  ctx.beginPath();
  ctx.moveTo(firstX, railY);
  ctx.lineTo(progX, railY);
  ctx.stroke();

  // Station nodes along spine
  for (let i = 0; i < STATIONS.length - 1; i++) {
    const st = STATIONS[i];
    const visited = t >= st.start;
    const isAct = i === cam.activeIdx;
    const rad = cam.zoom < 0.25 ? 70 : (isAct ? 9 : 5.5);

    if (isAct || cam.zoom < 0.25) {
      drawGlow(ctx, st.x, railY, cam.zoom < 0.25 ? 240 : 42, `${st.accent}33`);
    }
    ctx.beginPath();
    ctx.arc(st.x, railY, rad, 0, Math.PI * 2);
    ctx.fillStyle = visited ? st.accent : '#CBD5E1';
    ctx.fill();
  }
  ctx.restore();
}

// ------------------------------------------------------------------
// Individual station artwork in continuous world coordinates
// ------------------------------------------------------------------
function renderStations(ctx, t, cam) {
  const halfVis = (WIDTH / 2) / cam.zoom + 1600;
  const isMacro = cam.zoom < 0.22;

  for (let i = 0; i < STATIONS.length - 1; i++) {
    const st = STATIONS[i];
    if (!isMacro && Math.abs(st.x - cam.camX) > halfVis) continue;

    // Dim non-active stations gently for Rule 1 focus hierarchy (unless macro aerial view)
    const dist = Math.abs(st.x - cam.camX);
    const focusAlpha = isMacro ? 0.92 : clamp(1.0 - Math.max(0, dist - 700) / 1400, 0.18, 1.0);

    ctx.save();
    ctx.translate(st.x, st.y);
    ctx.globalAlpha *= focusAlpha;

    switch (st.id) {
      case 'intro': {
        const p = easeOutCubic(stepProgress(t, -0.35, 1.4));
        drawGlow(ctx, 0, -20, 480, 'rgba(0, 85, 255, 0.07)');
        ctx.save();
        ctx.translate(0, (1 - p) * 26);
        drawText(ctx, 'One Codebase,', 0, -36, {
          font: 'italic 400 132px "Instrument Serif", Georgia, serif',
          color: '#09090B', align: 'center', alpha: p
        });
        drawText(ctx, 'Every Screen.', 0, 108, {
          font: '800 124px Inter, sans-serif',
          color: '#0055FF', align: 'center', alpha: p
        });
        ctx.restore();
        break;
      }

      case 'simple_apps': {
        // 3.18 -> 16.30: handheld outline + 3 iconic utility cards popping on exact spoken words
        const pIntro = easeOutCubic(stepProgress(t, 3.2, 1.0));
        const pCalc = springSnap(stepProgress(t, 9.75, 0.55));
        const pCal = springSnap(stepProgress(t, 10.55, 0.55));
        const pBook = springSnap(stepProgress(t, 11.35, 0.55));
        const pRev = easeOutCubic(stepProgress(t, 15.3, 0.9));

        // Subdued handheld frame on left
        ctx.save();
        ctx.globalAlpha *= pIntro;
        drawPalmDevice(ctx, -640, -230, 320, 470, t, pRev);
        ctx.restore();

        // Three crisp tactile utility cards right (active card bright, others gently subdued)
        const cards = [
          { p: pCalc, speak: 9.80, end: 10.60, sym: '÷ × +', label: 'CALCULATOR' },
          { p: pCal,  speak: 10.60, end: 11.38, sym: '14',    label: 'CALENDAR' },
          { p: pBook, speak: 11.38, end: 13.00, sym: '@',     label: 'CONTACTS' }
        ];
        cards.forEach((c, idx) => {
          if (c.p <= 0.01) return;
          const cx = -120 + idx * 290;
          const cy = -120 + (1 - c.p) * 32;
          const activeNow = t >= c.speak && (t < c.end || t >= 15.0);
          ctx.save();
          ctx.globalAlpha *= activeNow ? 1.0 : 0.45;
          ceramicCard(ctx, cx, cy, 248, 256, 28, {
            accentTop: activeNow ? '#D94E28' : null,
            glow: t >= 15.3 ? 'rgba(217, 78, 40, 0.14)' : null
          });
          drawText(ctx, c.sym, cx + 124, cy + 132, {
            font: '700 64px "JetBrains Mono", monospace',
            color: activeNow ? '#D94E28' : '#1C1917', align: 'center'
          });
          drawSublabel(ctx, c.label, cx + 124, cy + 206, '#78716C', 'center', 18);
          ctx.restore();
        });
        break;
      }

      case 'palm_pilot': {
        // 16.30 -> 24.14: 1990s Palm Pilot
        const p = easeOutCubic(stepProgress(t, 16.5, 0.9));
        drawGlow(ctx, 260, 0, 420, 'rgba(217, 78, 40, 0.08)');
        drawText(ctx, '1990s', -680, 10, {
          font: '800 176px Inter, sans-serif', color: '#1C1917', alpha: p
        });
        drawSublabel(ctx, 'PALM PILOT', -674, 62, '#D94E28', 'left', 24);
        ctx.save();
        ctx.translate(0, (1 - p) * 28);
        drawPalmDevice(ctx, 110, -250, 340, 500, t, 0.3);
        ctx.restore();
        break;
      }

      case 'java_symbian': {
        // 24.14 -> 33.26: Java ME + Symbian feature phone + MIDlet spotlight
        const p = easeOutCubic(stepProgress(t, 24.5, 0.9));
        drawFeaturePhone(ctx, -640, -250, 290, 500, { screenTitle: 'JAVA ME', accent: '#FF5500' });
        drawCodeSpotlight(ctx, -180, -175, 760, 350, [
          'import javax.microedition.midlet.*;',
          'public class App extends MIDlet {',
          '  public void startApp() { /* run */ }',
          '}'
        ], 1, '#FF5500', p);
        drawSublabel(ctx, 'JAVA ME · SYMBIAN', -180, 224, '#646B78', 'left', 22);
        break;
      }

      case 'limits': {
        // 33.26 -> 41.18: Tiny screens, Limited memory, Slow processors
        const pTiny = easeOutCubic(stepProgress(t, 37.2, 0.45));
        const pMem = easeOutCubic(stepProgress(t, 38.7, 0.5));
        const pCpu = easeOutCubic(stepProgress(t, 40.3, 0.5));

        drawText(ctx, 'Limits', -660, -10, {
          font: '800 164px Inter, sans-serif', color: '#11151C'
        });
        drawSublabel(ctx, 'HARDWARE CEILING', -654, 44, '#FF5500', 'left', 22);

        ceramicCard(ctx, -60, -200, 680, 400, 28, { accentTop: '#FF5500' });
        const bars = [
          { label: 'DISPLAY',  val: 'TINY', pct: 0.24 * pTiny, on: t >= 37.2 },
          { label: 'MEMORY',   val: 'LIMITED', pct: 0.94 * pMem, on: t >= 38.7 },
          { label: 'PROCESSOR',val: 'SLOW', pct: 0.18 * pCpu, on: t >= 40.3 }
        ];
        bars.forEach((b, k) => {
          const by = -110 + k * 116;
          drawSublabel(ctx, b.label, 0, by, b.on ? '#11151C' : '#94A3B8', 'left', 20);
          drawText(ctx, b.val, 560, by, {
            font: '700 24px "JetBrains Mono", monospace',
            color: b.on ? '#FF5500' : '#94A3B8', align: 'right'
          });
          fillRR(ctx, 0, by + 18, 560, 18, 9, '#F1F5F9');
          fillRR(ctx, 0, by + 18, Math.max(12, 560 * b.pct), 18, 9, b.on ? '#FF5500' : '#CBD5E1');
        });
        break;
      }

      case 'fragmented': {
        // 41.18 -> 46.10: Building for different phones was far from easy
        const p = easeOutCubic(stepProgress(t, 42.0, 1.0));
        const shapes = [
          { x: -500, y: -150, w: 170, h: 310, r: 22 },
          { x: -210, y: -190, w: 200, h: 350, r: 14 },
          { x:  110, y: -130, w: 185, h: 270, r: 30 },
          { x:  400, y: -175, w: 215, h: 325, r: 10 }
        ];
        // Mismatched dashed links
        ctx.save();
        ctx.setLineDash([10, 10]);
        ctx.strokeStyle = `rgba(255, 85, 0, ${0.45 * p})`;
        ctx.lineWidth = 3;
        ctx.beginPath();
        for (let k = 0; k < shapes.length - 1; k++) {
          ctx.moveTo(shapes[k].x + shapes[k].w / 2, shapes[k].y + shapes[k].h / 2);
          ctx.lineTo(shapes[k + 1].x + shapes[k + 1].w / 2, shapes[k + 1].y + shapes[k + 1].h / 2);
        }
        ctx.stroke();
        ctx.restore();

        shapes.forEach((s, k) => {
          const drift = (1 - p) * (k - 1.5) * -45;
          ceramicCard(ctx, s.x + drift, s.y, s.w, s.h, s.r, {
            fill: '#FFFFFF', border: 'rgba(255, 85, 0, 0.35)'
          });
          fillRR(ctx, s.x + drift + 22, s.y + 30, s.w - 44, s.h * 0.45, 8, '#F8FAFC');
        });
        break;
      }

      case 'iphone_2007': {
        // 46.10 -> 54.98: 2007 iPhone touchscreen revolution
        const p = easeOutExpo(stepProgress(t, 47.0, 1.1));
        const rip = clamp((t - 52.8) / 1.8);
        drawGlow(ctx, 260, 0, 480, 'rgba(0, 85, 255, 0.11)');
        drawText(ctx, '2007', -670, 10, {
          font: '800 184px Inter, sans-serif', color: '#09090B', alpha: p
        });
        drawSublabel(ctx, 'TOUCHSCREEN ERA', -664, 62, '#0055FF', 'left', 22);
        ctx.save();
        ctx.translate(0, (1 - p) * 55);
        drawModernPhone(ctx, 110, -270, 310, 540, {
          accent: '#0055FF', label: 'iPhone', sub: 'MULTI-TOUCH', ripple: rip
        });
        ctx.restore();
        break;
      }

      case 'app_store': {
        // 54.98 -> 63.10: 2008 App Store 500 applications
        const pCount = easeOutCubic(stepProgress(t, 59.5, 2.3));
        const val = Math.round(500 * pCount);
        drawText(ctx, `${val}`, -660, 10, {
          font: '800 196px Inter, sans-serif', color: '#0055FF'
        });
        drawSublabel(ctx, 'APP STORE · 2008', -654, 62, '#71717A', 'left', 22);
        drawModernPhone(ctx, 120, -260, 300, 520, {
          accent: '#0055FF', showTiles: true, tileProg: pCount
        });
        break;
      }

      case 'android_mkt': {
        // 63.10 -> 71.94: Android Market + Industry curve
        const pRise = easeOutCubic(stepProgress(t, 64.5, 4.5));
        drawText(ctx, '2008', -680, 10, {
          font: '800 176px Inter, sans-serif', color: '#09090B'
        });
        drawSublabel(ctx, 'TWO MARKETPLACES', -674, 62, '#059669', 'left', 22);

        ceramicCard(ctx, -100, -210, 740, 420, 28, { accentTop: '#059669' });
        // Two rising curves: Cobalt (iOS) & Emerald (Android)
        const gx0 = -30, gy0 = 130, gw = 600, gh = 260;
        ctx.strokeStyle = 'rgba(15, 23, 42, 0.08)';
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(gx0, gy0); ctx.lineTo(gx0 + gw, gy0); ctx.stroke();

        const drawCurve = (col, mult) => {
          ctx.save();
          ctx.strokeStyle = col;
          ctx.lineWidth = 6;
          ctx.lineCap = 'round';
          ctx.beginPath();
          const steps = 40;
          for (let k = 0; k <= steps * pRise; k++) {
            const u = k / steps;
            const px = gx0 + u * gw;
            const py = gy0 - Math.pow(u, 1.8) * gh * mult;
            if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
          }
          ctx.stroke();
          ctx.restore();
        };
        drawCurve('#0055FF', 0.88);
        drawCurve('#059669', 1.00);
        drawSublabel(ctx, 'IOS & ANDROID', -30, -135, '#0F172A', 'left', 20);
        break;
      }

      case 'two_worlds': {
        // 71.94 -> 79.54: Android and iOS were two completely different worlds
        const split = easeInOutCubic(stepProgress(t, 75.2, 2.8));
        const sep = 60 + split * 140;

        // Vertical chasm divider
        ctx.strokeStyle = 'rgba(15, 23, 42, 0.22)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(0, -280 * split);
        ctx.lineTo(0, 280 * split);
        ctx.stroke();

        ceramicCard(ctx, -440 - sep, -190, 380, 380, 28, { accentTop: '#0055FF' });
        drawText(ctx, 'iOS', -250 - sep, 15, {
          font: '800 92px Inter, sans-serif', color: '#0055FF', align: 'center'
        });

        ceramicCard(ctx, 60 + sep, -190, 380, 380, 28, { accentTop: '#059669' });
        drawText(ctx, 'Android', 250 + sep, 15, {
          font: '800 76px Inter, sans-serif', color: '#059669', align: 'center'
        });
        break;
      }

      case 'ios_langs': {
        // 79.54 -> 93.12: Objective-C -> Swift
        const isSwift = stepProgress(t, 91.6, 0.9);
        drawText(ctx, isSwift > 0.5 ? 'Swift' : 'Objective-C', -680, 0, {
          font: '800 76px Inter, sans-serif', color: '#1E1B4B'
        });
        drawSublabel(ctx, 'OBJECTIVE-C → SWIFT', -674, 54, '#4F46E5', 'left', 20);

        drawCodeSpotlight(ctx, -60, -180, 740, 360, [
          '@implementation ViewController',
          '  [super viewDidLoad];',
          'struct ContentView: View {',
          '  var body: some View { Text("App") }',
          '}'
        ], isSwift > 0.5 ? 2 : 1, '#4F46E5', 1);
        break;
      }

      case 'android_langs': {
        // 93.12 -> 98.50: Java -> Kotlin
        const isKotlin = stepProgress(t, 95.8, 0.8);
        drawText(ctx, isKotlin > 0.5 ? 'Kotlin' : 'Java', -660, 0, {
          font: '800 124px Inter, sans-serif', color: '#0F172A'
        });
        drawSublabel(ctx, 'JAVA → KOTLIN', -654, 54, '#059669', 'left', 20);

        drawCodeSpotlight(ctx, -60, -180, 740, 360, [
          'public class MainActivity extends Activity {',
          '  setContentView(R.layout.main);',
          'class MainActivity : AppCompatActivity() {',
          '  override fun onCreate(...) { }',
          '}'
        ], isKotlin > 0.5 ? 2 : 0, '#059669', 1);
        break;
      }

      case 'double_work': {
        // 98.50 -> 111.02: Two platforms, two codebases, twice the work
        const pTwice = springSnap(stepProgress(t, 107.4, 0.6));
        drawText(ctx, '2×', -670, 20, {
          font: '800 200px Inter, sans-serif', color: '#FF5500',
          alpha: 0.35 + 0.65 * clamp(pTwice)
        });
        drawSublabel(ctx, 'DUPLICATE EFFORT', -664, 72, '#646B78', 'left', 22);

        ceramicCard(ctx, -200, -210, 390, 420, 24, { accentTop: '#0055FF' });
        drawText(ctx, 'iOS Team', -5, -120, { font: '700 32px Inter, sans-serif', color: '#0F172A', align: 'center' });
        for (let r = 0; r < 5; r++) fillRR(ctx, -155, -55 + r * 42, 300 - (r % 2) * 60, 18, 9, 'rgba(0,85,255,0.16)');

        ceramicCard(ctx, 250, -210, 390, 420, 24, { accentTop: '#059669' });
        drawText(ctx, 'Android Team', 445, -120, { font: '700 32px Inter, sans-serif', color: '#0F172A', align: 'center' });
        for (let r = 0; r < 5; r++) fillRR(ctx, 295, -55 + r * 42, 300 - (r % 2) * 60, 18, 9, 'rgba(5,150,105,0.16)');
        break;
      }

      case 'phonegap': {
        // 111.02 -> 123.26: PhoneGap WebView bridge
        const p = easeOutCubic(stepProgress(t, 114.8, 1.0));
        drawText(ctx, 'PhoneGap', -680, 0, { font: '800 88px Inter, sans-serif', color: '#0C2338' });
        drawSublabel(ctx, 'WEBVIEW WRAPPER', -674, 54, '#0284C7', 'left', 20);

        ceramicCard(ctx, -60, -140, 270, 280, 24, { accentTop: '#0284C7' });
        drawText(ctx, 'HTML\nJS', 75, -10, { font: '700 42px "JetBrains Mono", monospace', color: '#0C2338', align: 'center' });

        drawPacketTrace(ctx, 210, 0, 390, 0, '#0284C7', p, t * 0.9);

        drawModernPhone(ctx, 390, -220, 260, 440, { accent: '#0284C7', label: 'WebView' });
        break;
      }

      case 'react_native': {
        // 123.26 -> 140.00: 2015 React Native JS-to-Native Bridge
        const p = easeOutCubic(stepProgress(t, 126.2, 1.1));
        drawText(ctx, 'React Native', -690, 0, { font: '800 84px Inter, sans-serif', color: '#0C2338' });
        drawSublabel(ctx, 'JS BRIDGE · 2015', -684, 52, '#0284C7', 'left', 20);

        ceramicCard(ctx, -70, -120, 260, 240, 24, { accentTop: '#0284C7' });
        drawText(ctx, 'React JS', 60, 10, { font: '700 32px "JetBrains Mono", monospace', color: '#0284C7', align: 'center' });

        drawPacketTrace(ctx, 190, -25, 400, -140, '#0284C7', p, t * 1.1);
        drawPacketTrace(ctx, 190, 25, 400, 140, '#059669', p, t * 1.1 + 0.35);

        ceramicCard(ctx, 400, -210, 250, 150, 20, { accentTop: '#0055FF' });
        drawText(ctx, 'iOS UIView', 525, -125, { font: '700 26px Inter, sans-serif', color: '#0F172A', align: 'center' });

        ceramicCard(ctx, 400, 60, 250, 150, 20, { accentTop: '#059669' });
        drawText(ctx, 'Android View', 525, 145, { font: '700 26px Inter, sans-serif', color: '#0F172A', align: 'center' });
        break;
      }

      case 'project_sky': {
        // 140.00 -> 159.76: Google's Project Sky (2014) -> 120Hz shared canvas
        const p = easeOutCubic(stepProgress(t, 144.4, 1.2));
        drawGlow(ctx, 250, 0, 480, 'rgba(2, 132, 199, 0.11)');
        drawText(ctx, 'Project Sky', -680, 0, { font: '800 94px Inter, sans-serif', color: '#0C2338' });
        drawSublabel(ctx, 'GOOGLE LABS · 2014', -674, 52, '#0284C7', 'left', 20);

        // Cyanotype unified blueprint canvas
        ceramicCard(ctx, 20, -230, 620, 460, 28, {
          fill: '#F3F8FC', border: 'rgba(2, 132, 199, 0.35)', accentTop: '#0284C7'
        });
        // Concentric 120Hz waves inside blueprint
        for (let r = 0; r < 3; r++) {
          const rad = 50 + r * 58 + 12 * Math.sin(t * 2.2 - r);
          ctx.beginPath();
          ctx.arc(330, 0, rad * p, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(2, 132, 199, ${0.42 - r * 0.11})`;
          ctx.lineWidth = 3;
          ctx.stroke();
        }
        drawText(ctx, 'SKY', 330, 16, {
          font: '800 54px "JetBrains Mono", monospace', color: '#0284C7', align: 'center'
        });
        break;
      }

      case 'flutter_1': {
        // 159.76 -> 166.44: Flutter 1.0 (Dec 2018)
        const pMark = easeOutExpo(stepProgress(t, 161.4, 1.0));
        drawGlow(ctx, 270, 0, 500, 'rgba(2, 132, 199, 0.14)');
        drawText(ctx, 'Flutter 1.0', -680, 0, { font: '800 104px Inter, sans-serif', color: '#09090B' });
        drawSublabel(ctx, 'DECEMBER 2018', -674, 54, '#0055FF', 'left', 22);
        drawFlutterMark(ctx, 280, 0, 420, pMark, 1);
        break;
      }

      case 'own_engine': {
        // 166.44 -> 182.94: Draws its own interface using its rendering engine
        const pBeam = easeOutCubic(stepProgress(t, 179.3, 1.2));
        drawText(ctx, 'Own Engine', -680, 0, { font: '800 96px Inter, sans-serif', color: '#0F172A' });
        drawSublabel(ctx, 'DIRECT PIXEL CANVAS', -674, 54, '#0284C7', 'left', 20);

        // 3 stacked architectural plates (inspired by d10_tactile_3d__02)
        // Bottom bypassed OS widgets (dimmed)
        ctx.save();
        ctx.globalAlpha *= 0.25;
        ceramicCard(ctx, 60, 120, 540, 100, 18, { fill: '#E2E8F0' });
        drawSublabel(ctx, 'OS OEM WIDGETS (BYPASSED)', 330, 178, '#475569', 'center', 18);
        ctx.restore();

        // Middle Flutter Engine plate
        ceramicCard(ctx, 60, -30, 540, 110, 18, { fill: '#FFFFFF', accentTop: '#0284C7' });
        drawText(ctx, 'Skia / Impeller', 330, 36, { font: '700 32px Inter, sans-serif', color: '#0284C7', align: 'center' });

        // Top rendered pixel surface
        ceramicCard(ctx, 60, -210, 540, 130, 22, { fill: '#FFFFFF', border: 'rgba(2,132,199,0.4)' });
        fillRR(ctx, 110, -170, 440 * pBeam, 50, 12, '#0055FF');
        if (pBeam > 0.35) {
          drawText(ctx, 'Rendered UI', 330, -136, { font: '700 24px Inter, sans-serif', color: '#FFFFFF', align: 'center' });
        }
        break;
      }

      case 'dart_widgets': {
        // 182.94 -> 199.64: Dart + Widget Tree -> Android + iOS
        const pTree = easeOutCubic(stepProgress(t, 187.8, 1.5));
        const pDual = easeOutCubic(stepProgress(t, 195.0, 1.0));

        drawText(ctx, 'Dart', -680, -30, { font: '800 132px Inter, sans-serif', color: '#0055FF' });
        drawSublabel(ctx, 'COMPOSABLE WIDGETS', -674, 24, '#475569', 'left', 20);

        // Widget Tree DAG
        const nodes = [
          { x: -160, y: -210, w: 260, label: 'MaterialApp' },
          { x: -160, y: -80,  w: 220, label: 'Scaffold' },
          { x: -160, y:  50,  w: 200, label: 'Column' },
          { x: -290, y:  180, w: 150, label: 'Text' },
          { x:  -90, y:  180, w: 160, label: 'Button' }
        ];
        // Connectors
        ctx.strokeStyle = 'rgba(0, 85, 255, 0.35)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(-30, -145); ctx.lineTo(-30, 110);
        ctx.moveTo(-215, 110); ctx.lineTo(-10, 110);
        ctx.moveTo(-215, 110); ctx.lineTo(-215, 180);
        ctx.moveTo(-10, 110); ctx.lineTo(-10, 180);
        ctx.stroke();

        nodes.forEach((n, idx) => {
          const np = clamp(pTree * 5 - idx * 0.6);
          if (np <= 0.01) return;
          ceramicCard(ctx, n.x, n.y, n.w, 68, 16, { accentTop: idx === 0 ? '#0055FF' : null });
          drawText(ctx, n.label, n.x + n.w / 2, n.y + 42, {
            font: '600 22px "JetBrains Mono", monospace', color: '#0F172A', align: 'center'
          });
        });

        // Dual traces to Android & iOS right (at 195s+)
        if (pDual > 0.02) {
          drawPacketTrace(ctx, 110, -20, 300, -120, '#0055FF', pDual, t * 1.3);
          drawPacketTrace(ctx, 110, 20,  300,  120, '#059669', pDual, t * 1.3 + 0.4);
          ceramicCard(ctx, 300, -180, 240, 120, 20, { accentTop: '#0055FF' });
          drawText(ctx, 'iOS', 420, -110, { font: '800 34px Inter, sans-serif', color: '#0055FF', align: 'center' });
          ceramicCard(ctx, 300, 60, 240, 120, 20, { accentTop: '#059669' });
          drawText(ctx, 'Android', 420, 130, { font: '800 34px Inter, sans-serif', color: '#059669', align: 'center' });
        }
        break;
      }

      case 'hot_reload': {
        // 199.64 -> 217.66: Hot Reload flips color instantly while preserving counter state 42
        const snapped = t >= 207.7;
        const flash = clamp(1 - Math.abs(t - 207.8) * 3.5, 0, 1);
        const uiCol = snapped ? '#FF5500' : '#0055FF';
        const stateCount = 42;

        drawText(ctx, 'Hot Reload', -690, -230, { font: '800 88px Inter, sans-serif', color: '#11151C' });
        drawSublabel(ctx, snapped ? 'STATE PRESERVED' : 'EDIT CODE LIVE', -684, -170, '#FF5500', 'left', 20);

        drawCodeSpotlight(ctx, -200, -170, 480, 340, [
          'Container(',
          snapped ? '  color: Color(0xFFFF5500),' : '  color: Color(0xFF0055FF),',
          '  child: Text("Live"),',
          ')'
        ], 1, snapped ? '#FF5500' : '#0055FF', 1);

        // Lightning arrow / flash
        if (flash > 0.02) {
          drawGlow(ctx, 320, 0, 140, `rgba(255, 85, 0, ${0.45 * flash})`);
        }
        drawPacketTrace(ctx, 280, 0, 370, 0, uiCol, 1, t * 2.4);

        drawModernPhone(ctx, 370, -250, 290, 500, {
          accent: uiCol, cardColor: uiCol, label: 'Updated', counterVal: stateCount
        });
        break;
      }

      case 'six_platforms': {
        // 217.66 -> 238.94: Web (2021), Desktop (2022), all 6 platforms lighting on spoken cues
        const pWeb = easeOutCubic(stepProgress(t, 221.2, 0.8));
        const pDesk = easeOutCubic(stepProgress(t, 226.1, 0.8));
        const targets = [
          { name: 'Android', on: t >= 235.2, col: '#059669' },
          { name: 'iOS',     on: t >= 235.9, col: '#0055FF' },
          { name: 'Windows', on: t >= 236.6, col: '#0284C7' },
          { name: 'macOS',   on: t >= 237.1, col: '#1E293B' },
          { name: 'Linux',   on: t >= 237.6, col: '#D97706' },
          { name: 'Web',     on: t >= 238.6, col: '#4F46E5' }
        ];

        drawText(ctx, '6 Platforms', -690, -20, { font: '800 80px Inter, sans-serif', color: '#09090B' });
        drawSublabel(ctx, '2021 WEB · 2022 DESKTOP', -684, 34, '#0055FF', 'left', 20);

        ctx.save();
        ctx.translate(360, 0);
        // Central Flutter core
        drawFlutterMark(ctx, 50, 0, 140, 1, 1);

        // 6 surrounding platform cards
        targets.forEach((tg, k) => {
          const ang = (k / 6) * Math.PI * 2 - Math.PI / 2;
          const rx = 50 + Math.cos(ang) * 320;
          const ry = Math.sin(ang) * 215;
          const vis = k < 2 ? 1 : (k === 5 ? pWeb : pDesk);
          if (vis <= 0.02) return;
          ctx.save();
          ctx.globalAlpha *= vis * (tg.on ? 1.0 : 0.45);
          drawPacketTrace(ctx, 50, 0, rx, ry, tg.on ? tg.col : '#94A3B8', 1, t * 0.8 + k * 0.16);
          ceramicCard(ctx, rx - 105, ry - 48, 210, 96, 20, { accentTop: tg.on ? tg.col : null });
          drawText(ctx, tg.name, rx, ry + 12, {
            font: '700 28px Inter, sans-serif', color: tg.on ? tg.col : '#334155', align: 'center'
          });
          ctx.restore();
        });
        ctx.restore();
        break;
      }

      case 'scale_2026': {
        // 238.94 -> 251.38: 1,000,000+ Google Play Apps by 2026
        const pNum = easeOutCubic(stepProgress(t, 242.5, 4.6));
        const count = Math.round(1000000 * pNum).toLocaleString('en-US') + '+';
        drawGlow(ctx, 180, -40, 520, 'rgba(5, 150, 105, 0.09)');
        drawText(ctx, count, -680, 10, {
          font: '800 132px Inter, sans-serif', color: '#059669'
        });
        drawSublabel(ctx, 'GOOGLE PLAY APPS · 2026', -674, 62, '#64748B', 'left', 22);

        ceramicCard(ctx, 110, -190, 560, 380, 28, { accentTop: '#059669' });
        ctx.strokeStyle = '#059669';
        ctx.lineWidth = 7;
        ctx.lineCap = 'round';
        ctx.beginPath();
        for (let k = 0; k <= 36 * pNum; k++) {
          const u = k / 36;
          const px = 170 + u * 440;
          const py = 120 - Math.pow(u, 2.1) * 240;
          if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();
        break;
      }

      case 'ai_tools': {
        // 251.38 -> 260.20: Rendering, Developer Tools, AI Integration
        const pillars = [
          { title: 'Rendering', on: t >= 255.5, col: '#0284C7' },
          { title: 'DevTools',  on: t >= 256.4, col: '#059669' },
          { title: 'AI Models', on: t >= 258.9, col: '#4F46E5' }
        ];
        pillars.forEach((pl, k) => {
          const px = -560 + k * 390;
          ctx.save();
          ctx.globalAlpha *= pl.on ? 1.0 : 0.35;
          ceramicCard(ctx, px, -150, 340, 300, 26, {
            accentTop: pl.on ? pl.col : null,
            glow: pl.on ? `${pl.col}22` : null
          });
          drawSublabel(ctx, `0${k + 1}`, px + 44, -84, pl.col, 'left', 20);
          drawText(ctx, pl.title, px + 44, 24, {
            font: '800 46px Inter, sans-serif', color: '#0F172A'
          });
          ctx.restore();
        });
        break;
      }

      case 'native_bridge': {
        // 260.20 -> 274.76: Native integrations still essential (Swiss limestone precision)
        drawText(ctx, 'Native', -670, -10, { font: '800 132px Inter, sans-serif', color: '#111111' });
        drawSublabel(ctx, 'STILL ESSENTIAL', -664, 44, '#E62E2D', 'left', 22);

        ceramicCard(ctx, -40, -190, 660, 120, 20, { accentTop: '#111111' });
        drawText(ctx, 'Shared Flutter UI', 290, -118, { font: '700 32px Inter, sans-serif', color: '#111111', align: 'center' });

        ['Camera', 'Metal / Vulkan', 'Sensors'].forEach((hw, k) => {
          const hx = -40 + k * 230;
          drawPacketTrace(ctx, hx + 100, -70, hx + 100, 70, '#E62E2D', 1, t * 0.9 + k * 0.25);
          ceramicCard(ctx, hx, 70, 200, 120, 18, { accentTop: '#E62E2D' });
          drawText(ctx, hw, hx + 100, 140, { font: '700 22px "JetBrains Mono", monospace', color: '#111111', align: 'center' });
        });
        break;
      }

      case 'mindset_shift': {
        // 274.76 -> 298.62: Changing how developers think -> connected constellation + 1990s callback
        const merge = easeInOutCubic(stepProgress(t, 282.5, 4.5));
        const callback = easeOutCubic(stepProgress(t, 291.5, 3.0));

        drawText(ctx, merge > 0.5 ? 'Connected' : 'Separate', -680, -10, {
          font: '800 104px Inter, sans-serif', color: '#0055FF'
        });
        drawSublabel(ctx, 'ONE SHARED MINDSET', -674, 44, '#64748B', 'left', 22);

        const cx = 290, cy = 0;
        const pts = [
          { x: cx - 220 * (1 - merge * 0.35), y: cy - 130 },
          { x: cx + 220 * (1 - merge * 0.35), y: cy - 130 },
          { x: cx - 220 * (1 - merge * 0.35), y: cy + 130 },
          { x: cx + 220 * (1 - merge * 0.35), y: cy + 130 }
        ];
        if (merge > 0.25) {
          pts.forEach((pt, k) => {
            drawPacketTrace(ctx, cx, cy, pt.x, pt.y, '#0055FF', merge, t * 0.8 + k * 0.2);
          });
          ceramicCard(ctx, cx - 72, cy - 72, 144, 144, 72, { accentTop: null, glow: 'rgba(0,85,255,0.22)' });
          drawFlutterMark(ctx, cx, cy, 68, 1, 1);
        }
        const labels = ['CALC', 'CONTACTS', 'MOBILE', 'AI'];
        pts.forEach((pt, k) => {
          ceramicCard(ctx, pt.x - 90, pt.y - 46, 180, 92, 20, { accentTop: '#0055FF' });
          drawSublabel(ctx, callback > 0.5 && k < 2 ? labels[k] : `SCREEN ${k + 1}`, pt.x, pt.y + 8, '#0F172A', 'center', 18);
        });
        break;
      }
    }

    ctx.restore();
  }
}

// Main deterministic per-frame renderer
export function renderFrame(ctx, t) {
  ensureGrainTiles();
  const cam = getCameraState(t);

  // Compute camera velocity for optical shutter-angle motion blur
  const dt = 0.011;
  const camPrev = getCameraState(Math.max(0, t - dt));
  const camNext = getCameraState(Math.min(DURATION, t + dt));
  const speed = Math.hypot(camNext.camX - camPrev.camX, camNext.camY - camPrev.camY) / (2 * dt);
  const useBlur = speed > 360 && cam.zoom > 0.25;

  const drawPass = (sampleT, alpha) => {
    const c = sampleT === t ? cam : getCameraState(sampleT);
    ctx.save();
    ctx.globalAlpha = alpha;
    if (alpha === 1) {
      drawWorldGrid(ctx, c, sampleT);
    }
    ctx.translate(WIDTH / 2, HEIGHT / 2);
    ctx.scale(c.zoom, c.zoom);
    ctx.translate(-c.camX, -c.camY);

    drawTimelineSpine(ctx, sampleT, c);
    renderStations(ctx, sampleT, c);
    ctx.restore();
  };

  if (useBlur) {
    // 3-sample temporal shutter accumulation during rapid lateral glides
    drawPass(Math.max(0, t - dt), 1.0);
    drawPass(t, 0.5);
    drawPass(Math.min(DURATION, t + dt), 0.33);
  } else {
    drawPass(t, 1.0);
  }

  // Grand Finale foreground closing typography during aerial pullback (304.5s -> 309.22s)
  if (t > 304.2) {
    const pFin = easeOutCubic(stepProgress(t, 304.6, 1.8));
    ctx.save();
    // Soft luminous mist backing over the miniature world spine so foreground title pops cleanly
    drawGlow(ctx, WIDTH / 2, HEIGHT / 2, 760, `rgba(250, 250, 250, ${0.86 * pFin})`);
    drawText(ctx, 'Every Screen.', WIDTH / 2, HEIGHT / 2 + 24, {
      font: '800 148px Inter, sans-serif',
      color: '#09090B',
      align: 'center',
      alpha: pFin
    });
    ctx.restore();
  }

  // Subtle film grain + soft edge vignette
  const grain = GRAIN_TILES[Math.floor(t * 30) % GRAIN_TILES.length];
  ctx.save();
  ctx.fillStyle = ctx.createPattern(grain, 'repeat');
  ctx.fillRect(0, 0, WIDTH, HEIGHT);

  const vig = ctx.createRadialGradient(
    WIDTH / 2, HEIGHT / 2, WIDTH * 0.34,
    WIDTH / 2, HEIGHT / 2, WIDTH * 0.72
  );
  vig.addColorStop(0, 'rgba(15, 23, 42, 0)');
  vig.addColorStop(1, 'rgba(15, 23, 42, 0.085)');
  ctx.fillStyle = vig;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  ctx.restore();
}
