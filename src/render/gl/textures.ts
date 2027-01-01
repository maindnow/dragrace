/** Procedural textures: car-paint flakes, orange peel, asphalt, smoke puffs, vinyl distance fields, plates. */
import * as THREE from 'three';
import { on } from '../features';
import { G } from './shared';
import type { VinylId } from '../../core/types';

export function rng(seed: number) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

function tex(data: Uint8Array, w: number, h: number, repeat = true, aniso = 4) {
  const t = new THREE.DataTexture(data as Uint8Array<ArrayBuffer>, w, h, THREE.RGBAFormat);
  t.wrapS = t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = aniso;
  t.needsUpdate = true; return t;
}
/** tileable value-noise fbm on an n×n grid */
export function fbmField(n: number, cells: number, oct: number, seed: number, gain = 0.5): Float32Array {
  const out = new Float32Array(n * n); let amp = 1, norm = 0;
  for (let o = 0; o < oct; o++) {
    const c = cells << o; if (c > n) break;
    const R = rng(seed + o * 101), g = new Float32Array(c * c); for (let i = 0; i < g.length; i++) g[i] = R();
    const s = c / n;
    for (let y = 0; y < n; y++) {
      const fy = y * s, iy = fy | 0, ty = fy - iy, wy = ty * ty * (3 - 2 * ty), y0 = iy * c, y1 = ((iy + 1) % c) * c;
      for (let x = 0; x < n; x++) {
        const fx = x * s, ix = fx | 0, tx = fx - ix, wx = tx * tx * (3 - 2 * tx), x1 = (ix + 1) % c;
        const a = g[y0 + ix] + (g[y0 + x1] - g[y0 + ix]) * wx, b = g[y1 + ix] + (g[y1 + x1] - g[y1 + ix]) * wx;
        out[y * n + x] += (a + (b - a) * wy) * amp;
      }
    }
    norm += amp; amp *= gain;
  }
  for (let i = 0; i < out.length; i++) out[i] /= norm;
  return out;
}
/** rg = normal.xy, b = height, a = extra */
function heightToNormal(h: Float32Array, n: number, k: number, extra?: Float32Array) {
  const d = new Uint8Array(n * n * 4);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const i = y * n + x, dx = (h[y * n + ((x + 1) % n)] - h[y * n + ((x + n - 1) % n)]) * k, dy = (h[((y + 1) % n) * n + x] - h[((y + n - 1) % n) * n + x]) * k;
    const l = 1 / Math.hypot(dx, dy, 1);
    d[i * 4] = 127.5 - dx * l * 127.5; d[i * 4 + 1] = 127.5 - dy * l * 127.5; d[i * 4 + 2] = h[i] * 255; d[i * 4 + 3] = extra ? extra[i] * 255 : 255;
  }
  return d;
}
/** metallic flakes: jittered cells with random tilt (rg) and random id (b) */
export function flakeTexture(): THREE.Texture {
  if (!on('noise')) return tex(new Uint8Array([128, 128, 0, 0]), 1, 1);
  const n = 256, c = 64, cs = n / c, R = rng(7), d = new Uint8Array(n * n * 4), m = c * c;
  const px = new Float32Array(m), py = new Float32Array(m), tx = new Float32Array(m), ty = new Float32Array(m), id = new Float32Array(m);
  for (let i = 0; i < m; i++) { px[i] = R(); py[i] = R(); const a = R() * 6.283, r = Math.pow(R(), 1.6); tx[i] = Math.cos(a) * r; ty[i] = Math.sin(a) * r; id[i] = R(); }
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const cx = (x / cs) | 0, cy = (y / cs) | 0; let bd = 9, b = 0;
    for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) {
      const k = ((cy + j + c) % c) * c + ((cx + i + c) % c), dx = cx + i + px[k] - (x + 0.5) / cs, dy = cy + j + py[k] - (y + 0.5) / cs, q = dx * dx + dy * dy;
      if (q < bd) { bd = q; b = k; }
    }
    const o = (y * n + x) * 4; d[o] = 127.5 + tx[b] * 127.5; d[o + 1] = 127.5 + ty[b] * 127.5; d[o + 2] = id[b] * 255; d[o + 3] = 255;
  }
  return tex(d, n, n);
}
/** rg = normal of fine asphalt aggregate, b = height, a = low-frequency noise */
export function asphaltTexture(): THREE.Texture {
  const n = 512, big = fbmField(n, 8, 4, 3), fine = fbmField(n, 128, 2, 11, 0.7), R = rng(5), h = new Float32Array(n * n);
  for (let i = 0; i < h.length; i++) h[i] = Math.min(1, big[i] * 0.25 + Math.pow(fine[i], 1.4) * 0.8 + (R() > 0.985 ? 0.15 : 0));
  return tex(heightToNormal(h, n, 3.2, big), n, n, true, 8);
}
/** general tileable noise, also bound to every material as uGrain: rg = smooth normal, b = fbm, a = other fbm */
export function noiseTexture(): THREE.Texture {
  if (!on('noise')) return (G.uGrain.value = tex(new Uint8Array([128, 128, 128, 128]), 1, 1));
  const n = 256, a = fbmField(n, 4, 6, 21), b = fbmField(n, 8, 5, 77);
  return (G.uGrain.value = tex(heightToNormal(a, n, 6, b), n, n));
}
/** 2×2 smoke puffs: rg = normal, b = self occlusion, a = density */
export function smokeTexture(): THREE.Texture {
  const s = 128, n = s * 2, d = new Uint8Array(n * n * 4), c8 = (v: number) => Math.max(0, Math.min(255, v));
  for (let k = 0; k < 4; k++) {
    const flat = () => new Float32Array(s * s).fill(0.5), f = on('noise') ? fbmField(s, 4, 5, 300 + k * 17, 0.55) : flat(), g = on('noise') ? fbmField(s, 3, 4, 900 + k * 7) : flat(), den = new Float32Array(s * s);
    for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) {
      const u = (x + 0.5) / s * 2 - 1, v = (y + 0.5) / s * 2 - 1, q = Math.hypot(u, v), r = q + (g[y * s + x] - 0.5) * 0.7, e = Math.max(0, Math.min(1, (0.92 - r) / 0.75));
      den[y * s + x] = q > 0.97 ? 0 : Math.max(0, Math.min(1, e * e * (3 - 2 * e) * (0.25 + 1.5 * f[y * s + x])));
    }
    const at = (a: number, b: number) => den[Math.max(0, Math.min(s - 1, b)) * s + Math.max(0, Math.min(s - 1, a))];
    for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) {
      const i = y * s + x, u = (x + 0.5) / s * 2 - 1, v = (y + 0.5) / s * 2 - 1;
      const nx = u * 0.6 - (at(x + 2, y) - at(x - 2, y)) * 1.6, ny = v * 0.6 - (at(x, y + 2) - at(x, y - 2)) * 1.6;
      const o = (((k >> 1) * s + y) * n + (k & 1) * s + x) * 4;
      d[o] = c8(127.5 + nx * 127.5); d[o + 1] = c8(127.5 + ny * 127.5); d[o + 2] = (0.45 + 0.55 * f[i]) * 255; d[o + 3] = den[i] * 255;
    }
  }
  return tex(d, n, n, false);
}

/** raised lettering of the tyre side wall, one third of the circumference */
let tyreTx: THREE.Texture | null = null;
export function tyreTexture(): THREE.Texture {
  if (tyreTx) return tyreTx; const { c, x } = canvas2d(1024, 64); x.fillStyle = '#000'; x.fillRect(0, 0, 1024, 64); x.fillStyle = '#fff'; x.textBaseline = 'middle';
  x.font = 'italic 900 58px "Arial Narrow",Roboto,Arial,sans-serif'; x.fillText('NEON 402', 40, 35); x.font = '700 30px Roboto,Arial,sans-serif'; x.fillText('245/40 ZR18  97Y', 470, 22); x.font = '700 20px Roboto,Arial,sans-serif'; x.fillText('SEMI SLICK · MADE IN ZÜRICH', 470, 50);
  const t = new THREE.CanvasTexture(c); t.wrapS = THREE.RepeatWrapping; t.anisotropy = 4; return (tyreTx = t);
}

/* ───────────────────────── vinyls ───────────────────────── */
export const VINYL_L = 4.8, VINYL_H = 1.5, VINYL_W = 2.0;     // metres covered by the side / top fields
export function canvas2d(w: number, h: number, read = false): { c: HTMLCanvasElement; x: CanvasRenderingContext2D } {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  return { c, x: c.getContext('2d', { willReadFrequently: read })! };
}
/** draws in metres. side: x 0 (front) … L (rear), y 0 (ground) … H; top: same x, y 0 … W. pass 0 = colour 1, 1 = colour 2 */
function vinylArt(g: CanvasRenderingContext2D, id: VinylId, top: boolean, pass: 0 | 1) {
  const L = VINYL_L, W = VINYL_W, R = rng(id.length * 91 + (top ? 5 : 0));
  const poly = (...p: number[]) => { g.beginPath(); for (let i = 0; i < p.length; i += 2) i ? g.lineTo(p[i], p[i + 1]) : g.moveTo(p[i], p[i + 1]); g.closePath(); g.fill(); };
  const mir = (f: () => void) => { f(); g.save(); g.translate(0, W); g.scale(1, -1); f(); g.restore(); };
  /** curved blade: thick at (x,y), sweeps to a point */
  const blade = (x: number, y: number, dx: number, dy: number, w: number, bend: number) => {
    const l = Math.hypot(dx, dy), nx = -dy / l, ny = dx / l, mx = x + dx * 0.45 + nx * bend, my = y + dy * 0.45 + ny * bend;
    g.beginPath(); g.moveTo(x + nx * w, y + ny * w); g.quadraticCurveTo(mx + nx * w * 1.25, my + ny * w * 1.25, x + dx, y + dy);
    g.quadraticCurveTo(mx - nx * w * 0.6, my - ny * w * 0.6, x - nx * w * 0.35, y - ny * w * 0.35); g.closePath(); g.fill();
  };
  g.lineJoin = 'round'; g.lineCap = 'round';
  switch (id) {
    case 'stripes':
      if (top) { if (pass === 0) { g.fillRect(-1, W / 2 - 0.36, L + 2, 0.27); g.fillRect(-1, W / 2 + 0.09, L + 2, 0.27); } else for (const y of [-0.42, 0.395]) g.fillRect(-1, W / 2 + y, L + 2, 0.025); }
      else if (pass === 0) g.fillRect(-1, 0.26, L + 2, 0.12); else g.fillRect(-1, 0.41, L + 2, 0.022);
      break;
    case 'sideblade':
      if (!top) {
        if (pass === 0) { poly(0.2, 0.52, 3.1, 0.40, 4.9, 0.78, 4.9, 1.02, 3.3, 0.60, 2.2, 0.56); poly(1.5, 0.30, 3.4, 0.28, 4.6, 0.5, 3.5, 0.36); }
        else { poly(0.9, 0.62, 2.5, 0.60, 4.9, 1.10, 4.9, 1.14, 2.5, 0.64); poly(2.4, 0.2, 3.7, 0.2, 4.2, 0.3, 3.6, 0.24); }
      } else mir(() => { if (pass === 0) poly(0, 0.35, 1.5, 0.62, 1.5, 0.78, 0, 0.72); else poly(0, 0.78, 1.45, 0.82, 1.45, 0.85, 0, 0.84); });
      break;
    case 'tribal': {
      const set = (o: number) => {
        const w = pass ? 0.022 : 0.075, k = pass ? 0.09 : 0;
        blade(0.55 + o, 0.55 + k, 1.7, 0.12, w, 0.14); blade(0.95 + o, 0.62 + k, 1.2, 0.36, w * 0.9, -0.16); blade(1.2 + o, 0.50 - k, 1.9, -0.14, w, -0.13);
        blade(1.75 + o, 0.62 + k, 1.5, 0.2, w, 0.2); blade(2.2 + o, 0.56 - k, 1.7, 0.1, w * 1.1, -0.15); blade(1.5 + o, 0.55, 0.5, -0.3, w * 0.8, 0.12); blade(2.5 + o, 0.62, 0.6, 0.42, w * 0.8, -0.12);
      };
      if (!top) { set(0); set(1.45); }
      else mir(() => { const w = pass ? 0.02 : 0.07, k = pass ? 0.08 : 0; blade(0.1, 0.62 - k, 1.35, 0.05, w, 0.16); blade(0.35, 0.72 - k, 1.1, 0.2, w, -0.12); blade(0.5, 0.5 - k, 0.9, -0.2, w, 0.1); });
      break;
    }
    case 'flames': {
      const lick = (x: number, y: number, len: number, h: number, up: number) => {
        g.beginPath(); g.moveTo(x, y - h); g.bezierCurveTo(x + len * 0.35, y - h * 1.1, x + len * 0.45, y + h * 0.4 + up * 0.3, x + len, y + up);
        g.bezierCurveTo(x + len * 0.62, y + h * 0.9 + up * 0.8, x + len * 0.4, y + h * 1.5, x + len * 0.18, y + h * 1.1); g.bezierCurveTo(x + len * 0.1, y + h, x, y + h, x - 0.3, y + h);
        g.lineTo(x - 0.3, y - h); g.closePath(); if (pass === 0) g.fill(); else { g.lineWidth = 0.028; g.stroke(); }
      };
      if (!top) {
        for (let i = 0; i < 7; i++) lick(0.15 + i * 0.04, 0.24 + i * 0.105, 1.5 + ((i * 37) % 5) * 0.34, 0.075, (i - 3) * 0.02);
        for (let i = 0; i < 4; i++) lick(2.0 + i * 0.1, 0.30 + i * 0.12, 1.0 + ((i * 13) % 3) * 0.3, 0.04, 0.03);
      } else mir(() => { for (let i = 0; i < 5; i++) lick(-0.05, 0.28 + i * 0.155, 0.75 + ((i * 29) % 4) * 0.2, 0.1, 0.02); });
      if (pass === 0) { if (!top) g.fillRect(-1, 0.1, 1.2, 0.95); else g.fillRect(-1, 0.2, 1.05, 1.6); }
      break;
    }
    case 'splash': {
      const n = top ? 130 : 210;
      for (let i = 0; i < n; i++) {
        const t = Math.pow(R(), 1.4), x = top ? 0.1 + t * 1.6 : 4.7 - t * 3.6, y = (top ? W / 2 : 0.55) + (R() - 0.5) * (top ? 1.7 : 0.95) * (1 - t * 0.55);
        const r = (0.012 + Math.pow(R(), 5) * 0.22) * (1 - t * 0.45), c = R() < 0.5 ? 0 : 1, arms = [R(), R(), R(), R(), R(), R(), R(), R(), R(), R()];
        if (c !== pass) continue;
        g.beginPath();
        for (let k = 0; k <= 22; k++) { const a = k / 22 * 6.283, q = r * (1 + 0.28 * Math.sin(a * 3 + i) + 0.18 * Math.sin(a * 7 + i * 2)); k ? g.lineTo(x + Math.cos(a) * q * 1.25, y + Math.sin(a) * q) : g.moveTo(x + Math.cos(a) * q * 1.25, y + Math.sin(a) * q); }
        g.fill();
        if (r > 0.05) for (let k = 0; k < 5; k++) {
          const a = arms[k] * 6.283, l = r * (1.5 + arms[k + 5] * 1.6); g.lineWidth = r * 0.16; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l * 1.3, y + Math.sin(a) * l * 0.8); g.stroke();
          g.beginPath(); g.arc(x + Math.cos(a) * l * 1.3, y + Math.sin(a) * l * 0.8, r * 0.17, 0, 7); g.fill();
        }
      }
      break;
    }
    case 'kanji': {
      // own brush strokes for 火 (fire) and 力 (power): independent of installed fonts
      const st = (x: number, y: number, s: number, p: number[][]) => {
        for (const q of p) for (let i = 0; i <= 26; i++) {
          const t = i / 26, u = 1 - t, X = u * u * q[0] + 2 * u * t * q[2] + t * t * q[4], Y = u * u * q[1] + 2 * u * t * q[3] + t * t * q[5], w = q[6] + (q[7] - q[6]) * t;
          g.beginPath(); g.ellipse(x + X * s, y + Y * s, w * s, w * s * 0.8, -0.6, 0, 7); g.fill();
        }
      };
      const fire = [[.5, .95, .52, .45, .08, .05, .06, .015], [.5, .5, .62, .22, .95, .06, .035, .06], [.18, .68, .24, .6, .27, .5, .02, .055], [.84, .76, .78, .64, .66, .52, .055, .015]];
      const power = [[.12, .68, .5, .72, .82, .72, .045, .05], [.82, .72, .8, .1, .62, .08, .055, .03], [.62, .08, .55, .12, .5, .18, .04, .01], [.46, .96, .46, .4, .08, .05, .055, .015]];
      if (!top) {
        if (pass === 0) { st(1.45, 0.30, 0.62, fire); st(2.12, 0.30, 0.62, power); }
        else { g.fillRect(2.95, 0.42, 1.9, 0.02); g.fillRect(3.1, 0.36, 1.75, 0.035); g.lineWidth = 0.022; g.strokeRect(1.38, 0.27, 1.42, 0.68); }
      } else if (pass === 0) { g.save(); g.translate(0.35, W / 2 + 0.42); g.rotate(-Math.PI / 2); st(0, 0, 0.84, fire); g.restore(); }
      else { g.lineWidth = 0.028; g.beginPath(); g.arc(0.78, W / 2, 0.56, 0.25, 6.1); g.stroke(); }
      break;
    }
    case 'circuit':
      for (let i = 0; i < (top ? 22 : 34); i++) {
        const c = R() < 0.72 ? 0 : 1; let x = top ? 0.05 + R() * 0.7 : 0.5 + R() * 3.4, y = top ? 0.2 + R() * 1.6 : 0.24 + R() * 0.62;
        const seg = [x, y], dir = R() < 0.5 ? 1 : -1;
        for (let k = 0; k < 3; k++) { x += 0.12 + R() * 0.42; seg.push(x, y); const d = (0.04 + R() * 0.10) * dir; x += Math.abs(d); y += d; seg.push(x, y); }
        x += 0.15; seg.push(x, y); if (c !== pass) continue;
        g.lineWidth = c ? 0.034 : 0.018; g.beginPath(); for (let k = 0; k < seg.length; k += 2) k ? g.lineTo(seg[k], seg[k + 1]) : g.moveTo(seg[k], seg[k + 1]); g.stroke();
        for (const k of [0, seg.length - 2]) { g.beginPath(); g.arc(seg[k], seg[k + 1], 0.032, 0, 7); g.fill(); }
      }
      break;
    case 'checker': {
      const s = 0.125, nx = top ? 14 : 22, ny = top ? 14 : 8;
      for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
        if (((i + j) & 1) !== pass) continue; const q = s * Math.min(1, (1 - i / nx) * 1.7);
        if (top) g.fillRect(0.02 + i * s + (s - q) / 2, W / 2 - 7 * s + j * s + (s - q) / 2, q, q); else g.fillRect(4.8 - i * s - s / 2 - q / 2, 0.18 + j * s + (s - q) / 2, q, q);
      }
      break;
    }
  }
}
/** exact Euclidean distance transform (Felzenszwalb), signed distance in px */
function sdf(a: Uint8ClampedArray, ch: number, w: number, h: number): Float32Array {
  const INF = 1e12, m = Math.max(w, h), f = new Float64Array(m), d = new Float64Array(m), v = new Int32Array(m), z = new Float64Array(m + 1);
  const one = (n: number) => {
    let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
    for (let q = 1; q < n; q++) {
      let s = (f[q] + q * q - f[v[k]] - v[k] * v[k]) / (2 * q - 2 * v[k]);
      while (s <= z[k]) { k--; s = (f[q] + q * q - f[v[k]] - v[k] * v[k]) / (2 * q - 2 * v[k]); }
      k++; v[k] = q; z[k] = s; z[k + 1] = INF;
    }
    k = 0; for (let q = 0; q < n; q++) { while (z[k + 1] < q) k++; const o = q - v[k]; d[q] = o * o + f[v[k]]; }
  };
  const run = (inside: boolean) => {
    const g = new Float64Array(w * h); for (let i = 0; i < g.length; i++) g[i] = (a[i * 4 + ch] > 127) === inside ? 0 : 1e9;
    for (let x = 0; x < w; x++) { for (let y = 0; y < h; y++) f[y] = g[y * w + x]; one(h); for (let y = 0; y < h; y++) g[y * w + x] = d[y]; }
    for (let y = 0; y < h; y++) { for (let x = 0; x < w; x++) f[x] = g[y * w + x]; one(w); for (let x = 0; x < w; x++) g[y * w + x] = d[x]; }
    return g;
  };
  const o = run(true), i = run(false), r = new Float32Array(w * h);
  for (let k = 0; k < r.length; k++) r[k] = Math.sqrt(i[k]) - Math.sqrt(o[k]);
  return r;
}
const vinylCache = new Map<VinylId, THREE.Texture>();
/** rows 0..511: side view, 512..1023: top view. r/g = distance fields of colour 1/2 */
export function vinylTexture(id: VinylId): THREE.Texture {
  const hit = vinylCache.get(id); if (hit) return hit;
  const w = 1024, h = 512, out = new Uint8Array(w * h * 2 * 4);
  for (let t = 0; t < 2; t++) for (const p of [0, 1] as const) {
    const { x } = canvas2d(w, h, true); x.fillStyle = '#000'; x.fillRect(0, 0, w, h);
    x.scale(w / VINYL_L, h / (t ? VINYL_W : VINYL_H)); x.fillStyle = x.strokeStyle = '#fff'; vinylArt(x, id, !!t, p);
    const d = sdf(x.getImageData(0, 0, w, h).data, 0, w, h);
    for (let i = 0; i < d.length; i++) out[(t * w * h + i) * 4 + p] = Math.max(0, Math.min(255, 127.5 + d[i] * 10));
  }
  const T = new THREE.DataTexture(out as Uint8Array<ArrayBuffer>, w, h * 2, THREE.RGBAFormat);
  T.magFilter = THREE.LinearFilter; T.minFilter = THREE.LinearMipmapLinearFilter; T.generateMipmaps = true; T.anisotropy = 4; T.needsUpdate = true;
  vinylCache.set(id, T); return T;
}
/** Swiss style long plate: white, black canton + digits */
export function plateTexture(text: string): THREE.CanvasTexture {
  const { c, x } = canvas2d(512, 128);
  x.fillStyle = '#eceff0'; x.fillRect(0, 0, 512, 128); x.strokeStyle = '#15171a'; x.lineWidth = 5; x.beginPath(); x.roundRect(5, 5, 502, 118, 14); x.stroke();
  x.fillStyle = '#0c0d0f'; x.textAlign = 'center'; x.textBaseline = 'middle';
  const m = /^([A-Za-z]{2})\s*(\d.*)$/.exec(text.trim()), s = m ? `${m[1].toUpperCase()} \u00b7 ${m[2]}` : text.toUpperCase();
  let f = 101; do { f -= 3; x.font = `600 ${f}px "Arial Narrow",Roboto,Inter,Arial,sans-serif`; } while (x.measureText(s).width > 455 && f > 30);
  x.fillText(s, 256, 70);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
