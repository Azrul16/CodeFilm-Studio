// Exact Whisper-aligned timeline & continuous camera choreography
// Audio source: 9 Dec, 11.43_.aac (309.220457s)

export const DURATION = 309.220457;
export const FPS = 30;
export const WIDTH = 2560;
export const HEIGHT = 1440;

export function clamp(v, a = 0, b = 1) {
  return Math.min(b, Math.max(a, v));
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

export function easeOutCubic(t) {
  t = clamp(t);
  return 1 - Math.pow(1 - t, 3);
}

export function easeInOutCubic(t) {
  t = clamp(t);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

export function easeOutExpo(t) {
  t = clamp(t);
  return t === 1 ? 1 : 1 - Math.pow(2, -10 * t);
}

export function springSnap(t) {
  t = clamp(t);
  if (t === 0 || t === 1) return t;
  return 1 - Math.exp(-7.5 * t) * Math.cos(10.5 * t);
}

export function stepProgress(t, start, dur = 0.55) {
  return clamp((t - start) / Math.max(0.01, dur));
}

// Color hex interpolation for seamless world tonal zones
function hexToRgb(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
export function mixHex(h1, h2, t) {
  t = clamp(t);
  const [r1, g1, b1] = hexToRgb(h1);
  const [r2, g2, b2] = hexToRgb(h2);
  const r = Math.round(lerp(r1, r2, t));
  const g = Math.round(lerp(g1, g2, t));
  const b = Math.round(lerp(b1, b2, t));
  return `rgb(${r},${g},${b})`;
}

// 23 continuous stations along the horizontal architectural drafting world
// Each station aligns to exact Whisper timestamps.
export const STATIONS = [
  { id: 'intro',        start: 0.00,   end: 3.18,   x: 0,     y: 0,   zoom: 1.02, bg: '#FAFAFA', accent: '#0055FF', grid: 'dots' },
  { id: 'simple_apps',  start: 3.18,   end: 16.30,  x: 1850,  y: 0,   zoom: 1.00, bg: '#FBF8F3', accent: '#D94E28', grid: 'lines' },
  { id: 'palm_pilot',   start: 16.30,  end: 24.14,  x: 3750,  y: 0,   zoom: 1.03, bg: '#FBF8F3', accent: '#D94E28', grid: 'lines' },
  { id: 'java_symbian', start: 24.14,  end: 33.26,  x: 5650,  y: 0,   zoom: 1.00, bg: '#F3F4F7', accent: '#FF5500', grid: 'eng' },
  { id: 'limits',       start: 33.26,  end: 41.18,  x: 7450,  y: -15, zoom: 1.12, bg: '#F3F4F7', accent: '#FF5500', grid: 'eng' },
  { id: 'fragmented',   start: 41.18,  end: 46.10,  x: 9150,  y: 0,   zoom: 0.94, bg: '#F3F4F7', accent: '#FF5500', grid: 'eng' },
  { id: 'iphone_2007',  start: 46.10,  end: 54.98,  x: 11100, y: 0,   zoom: 1.02, bg: '#FAFAFA', accent: '#0055FF', grid: 'dots' },
  { id: 'app_store',    start: 54.98,  end: 63.10,  x: 12950, y: 0,   zoom: 1.04, bg: '#FAFAFA', accent: '#0055FF', grid: 'dots' },
  { id: 'android_mkt',  start: 63.10,  end: 71.94,  x: 14750, y: 0,   zoom: 0.98, bg: '#F8FAFC', accent: '#059669', grid: 'lines' },
  { id: 'two_worlds',   start: 71.94,  end: 79.54,  x: 16650, y: 0,   zoom: 0.96, bg: '#FAFAFA', accent: '#0055FF', grid: 'dots' },
  { id: 'ios_langs',    start: 79.54,  end: 93.12,  x: 18550, y: -20, zoom: 1.05, bg: '#F4F5FB', accent: '#4F46E5', grid: 'dotmatrix' },
  { id: 'android_langs',start: 93.12,  end: 98.50,  x: 20400, y: -20, zoom: 1.05, bg: '#F4F5FB', accent: '#059669', grid: 'dotmatrix' },
  { id: 'double_work',  start: 98.50,  end: 111.02, x: 22300, y: 0,   zoom: 0.94, bg: '#F3F4F7', accent: '#FF5500', grid: 'eng' },
  { id: 'phonegap',     start: 111.02, end: 123.26, x: 24250, y: 0,   zoom: 1.00, bg: '#F3F8FC', accent: '#0284C7', grid: 'cad' },
  { id: 'react_native', start: 123.26, end: 140.00, x: 26200, y: 0,   zoom: 1.01, bg: '#EFF5FB', accent: '#0284C7', grid: 'cad' },
  { id: 'project_sky',  start: 140.00, end: 159.76, x: 28150, y: 0,   zoom: 1.03, bg: '#F3F8FC', accent: '#0284C7', grid: 'cad' },
  { id: 'flutter_1',    start: 159.76, end: 166.44, x: 30050, y: 0,   zoom: 1.06, bg: '#FAFAFA', accent: '#0055FF', grid: 'dots' },
  { id: 'own_engine',   start: 166.44, end: 182.94, x: 31950, y: 0,   zoom: 1.02, bg: '#F8FBFF', accent: '#0284C7', grid: 'eng' },
  { id: 'dart_widgets', start: 182.94, end: 199.64, x: 33900, y: 0,   zoom: 1.00, bg: '#F4F5FB', accent: '#0055FF', grid: 'dotmatrix' },
  { id: 'hot_reload',   start: 199.64, end: 217.66, x: 35850, y: 0,   zoom: 1.05, bg: '#F3F4F7', accent: '#FF5500', grid: 'eng' },
  { id: 'six_platforms',start: 217.66, end: 238.94, x: 37850, y: 0,   zoom: 0.94, bg: '#FAFAFA', accent: '#0055FF', grid: 'dots' },
  { id: 'scale_2026',   start: 238.94, end: 251.38, x: 39800, y: 0,   zoom: 1.03, bg: '#F8FAFC', accent: '#059669', grid: 'lines' },
  { id: 'ai_tools',     start: 251.38, end: 260.20, x: 41650, y: 0,   zoom: 1.00, bg: '#EFF5FB', accent: '#4F46E5', grid: 'dotmatrix' },
  { id: 'native_bridge',start: 260.20, end: 274.76, x: 43500, y: 0,   zoom: 1.02, bg: '#F2F2EE', accent: '#E62E2D', grid: 'swiss' },
  { id: 'mindset_shift',start: 274.76, end: 298.62, x: 45450, y: 0,   zoom: 0.96, bg: '#FBF8F3', accent: '#0055FF', grid: 'lines' },
  { id: 'finale_pull',  start: 298.62, end: DURATION, x: 22725, y: 0, zoom: 0.056, bg: '#FAFAFA', accent: '#0055FF', grid: 'dots' }
];

// Active station index at time t
export function getStationIndex(t) {
  for (let i = STATIONS.length - 1; i >= 0; i--) {
    if (t >= STATIONS[i].start) return i;
  }
  return 0;
}

// Compute smooth, uninterrupted camera position & zoom at time t
export function getCameraState(t) {
  const idx = getStationIndex(t);
  const curr = STATIONS[idx];

  // Special grand aerial pullback on the final beat (298.62 -> 309.22)
  if (idx === STATIONS.length - 1) {
    const prev = STATIONS[idx - 1];
    const q = clamp((t - curr.start) / (DURATION - curr.start));
    const e = easeInOutCubic(clamp(q / 0.86));
    const camX = lerp(prev.x, curr.x, e);
    const camY = lerp(prev.y, curr.y - 40, e);
    // Exponential interpolation of zoom so optical pullback speed feels natural!
    const logZ0 = Math.log(prev.zoom);
    const logZ1 = Math.log(curr.zoom);
    const zoom = Math.exp(lerp(logZ0, logZ1, e));
    const hx = 2.0 * Math.sin(t * 0.41) * (1 - e * 0.7);
    const hy = 1.4 * Math.cos(t * 0.33) * (1 - e * 0.7);
    const bg = mixHex(prev.bg, curr.bg, e);
    return { camX: camX + hx, camY: camY + hy, zoom, bg, activeIdx: idx, travelBlend: e };
  }

  const prev = STATIONS[Math.max(0, idx - 1)];
  const next = STATIONS[idx + 1];
  const travelDur = Math.min(1.8, (curr.end - curr.start) * 0.28);
  const q = idx === 0 ? 1 : clamp((t - curr.start) / travelDur);
  const b = easeInOutCubic(q);
  const holdFrac = clamp((t - curr.start - travelDur) / Math.max(0.1, curr.end - curr.start - travelDur));
  const driftX = next.id === 'finale_pull' ? 0 : 38 * holdFrac;
  const fromX = prev.x + (idx > 0 ? 38 : 0);
  const baseCamX = lerp(fromX, curr.x, b) + driftX;
  const baseCamY = lerp(prev.y, curr.y, b);
  const zoom = lerp(prev.zoom, curr.zoom, b) - 0.16 * Math.sin(b * Math.PI);
  const hx = 2.4 * Math.sin(t * 0.53) + 1.1 * Math.sin(t * 1.17);
  const hy = 1.6 * Math.cos(t * 0.47) + 0.8 * Math.cos(t * 1.03);
  let microY = 0;
  if (curr.id === 'dart_widgets' && t > 187.5 && t < 196.5) {
    microY = 75 * easeInOutCubic(clamp((t - 187.5) / 3)) * (1 - easeInOutCubic(clamp((t - 193.5) / 3)));
  }
  return {
    camX: baseCamX + hx,
    camY: baseCamY + microY + hy,
    zoom,
    bg: mixHex(prev.bg, curr.bg, b),
    activeIdx: b < 0.5 ? Math.max(0, idx - 1) : idx,
    travelBlend: b
  };
}
