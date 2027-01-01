/**
 * DRAFT tracks, not offered in the game yet: a fictional alpine road tunnel and a fictional mountain airfield.
 * Everything is generated here from simple shapes and the surfaces of the city tracks, for any race distance; no own files.
 * Stations are written as s = metres from the start line (z = -s).
 */
import * as THREE from 'three';
import type { TrackId } from '../core/types';
import type { CityJson } from './assets';
import { canvas2d, rng } from './gl/textures';
import { signMaterial, type StdOpts } from './gl/worldMaterials';

export type DraftId = 'tunnel' | 'airfield';
/** every scene the renderer can build; the game only knows TrackId */
export type SceneId = TrackId | DraftId;
export const isDraft = (id: SceneId): id is DraftId => id === 'tunnel' || id === 'airfield';

type C3 = [number, number, number];
type Light = (p: THREE.Vector3, n: THREE.Vector3) => number;
export interface DraftMat extends Omit<StdOpts, 'col' | 'nor' | 'orm' | 'emi' | 'tile'> { tex?: string; /** emitter colour instead of a surface */ glow?: THREE.Vector3 }
export interface Draft { src: { name: string; mat: string; geo: THREE.BufferGeometry }[]; json: CityJson; mats: Record<string, DraftMat>; extra: THREE.Mesh[]; /** mountains borrowed from this city */ land: TrackId }
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), W = (r: number, g: number, b: number) => V(r, g, b);
const SIDES = [-1, 1];

class Buf {
  P: number[] = []; N: number[] = []; U: number[] = []; K: number[] = []; A: number[] = []; L: number[] = []; I: number[] = [];
  vert(p: THREE.Vector3, n: THREE.Vector3, u: number, v: number, c: C3, ao: number, l: number) { this.P.push(p.x, p.y, p.z); this.N.push(n.x, n.y, n.z); this.U.push(u, v); this.K.push(c[0], c[1], c[2], 1); this.A.push(ao); this.L.push(l); return this.A.length - 1; }
  geometry() { const g = new THREE.BufferGeometry(), f = (a: number[], n: number) => new THREE.Float32BufferAttribute(a, n); g.setAttribute('position', f(this.P, 3)); g.setAttribute('normal', f(this.N, 3)); g.setAttribute('uv', f(this.U, 2)); g.setAttribute('color', f(this.K, 4)); g.setAttribute('_ao', f(this.A, 1)); g.setAttribute('_lamp', f(this.L, 1)); g.setIndex(this.A.length > 65535 ? new THREE.Uint32BufferAttribute(this.I, 1) : new THREE.Uint16BufferAttribute(this.I, 1)); g.computeBoundingBox(); g.computeBoundingSphere(); return g; }
}
/** collects shapes per material and 200 m section, so that whole sections can be skipped */
class Site {
  private bufs = new Map<string, Buf>(); light: Light = () => 0;
  buf(mat: string, s: number) { const k = `near_${Math.floor(s / 200)}|${mat}`; let b = this.bufs.get(k); if (!b) this.bufs.set(k, (b = new Buf())); return b; }
  /** sheet of points [along][across]; smooth normals; flip = other side visible */
  sheet(mat: string, pts: THREE.Vector3[][], col: (i: number, j: number, p: THREE.Vector3) => C3, flip = false, ao: (i: number, j: number) => number = () => 1) {
    const a = V(0, 0, 0), b = V(0, 0, 0), n = pts.length, m = pts[0].length, arc = [0]; for (let j = 1; j < m; j++) arc.push(arc[j - 1] + pts[0][j].distanceTo(pts[0][j - 1]));
    for (let i0 = 0; i0 < n - 1;) { // one piece per section
      const sec = mat === 'Ridge' ? 0 : Math.floor((-pts[i0][0].z + 0.01) / 200); let i1 = i0 + 1; if (mat === 'Ridge') i1 = n - 1; else while (i1 < n - 1 && Math.floor((-pts[i1][0].z + 0.01) / 200) === sec) i1++;
      const B = this.buf(mat, sec * 200 + 1), o = B.A.length;
      for (let i = i0; i <= i1; i++) for (let j = 0; j < m; j++) { const p = pts[i][j]; a.subVectors(pts[Math.min(n - 1, i + 1)][j], pts[Math.max(0, i - 1)][j]); b.subVectors(pts[i][Math.min(m - 1, j + 1)], pts[i][Math.max(0, j - 1)]); const q = a.clone().cross(b).normalize(); if (flip) q.negate(); B.vert(p, q, arc[j], -p.z, col(i, j, p), ao(i, j), this.light(p, q)); }
      for (let i = 0; i < i1 - i0; i++) for (let j = 0; j < m - 1; j++) { const k = o + i * m + j, r = k + m; if (flip) B.I.push(k, k + 1, r, r, k + 1, r + 1); else B.I.push(k, r, k + 1, r, r + 1, k + 1); }
      i0 = i1;
    }
  }
  /** any three.js shape */
  shape(mat: string, g: THREE.BufferGeometry, M: THREE.Matrix4, c: C3, lit?: number) {
    const q = g.index ? g : g.clone(), P = q.attributes.position, N = q.attributes.normal, p = V(0, 0, 0), n = V(0, 0, 0), R = new THREE.Matrix3().getNormalMatrix(M), s0 = -p.set(0, 0, 0).applyMatrix4(M).z, B = this.buf(mat, s0), o = B.A.length;
    for (let i = 0; i < P.count; i++) { p.fromBufferAttribute(P, i).applyMatrix4(M); n.fromBufferAttribute(N, i).applyMatrix3(R).normalize(); const ax = Math.abs(n.x), ay = Math.abs(n.y); B.vert(p, n, ax > 0.7 ? p.z : p.x, ay > 0.7 ? p.z : p.y, c, n.y < -0.5 ? 0.6 : 1, lit ?? this.light(p, n)); }
    if (q.index) for (let i = 0; i < q.index.count; i++) B.I.push(o + q.index.getX(i)); else for (let i = 0; i < P.count; i++) B.I.push(o + i);
  }
  box(mat: string, x: number, y: number, s: number, a: number, b: number, c: number, col: C3, lit?: number) { this.shape(mat, new THREE.BoxGeometry(a, b, c), new THREE.Matrix4().makeTranslation(x, y, -s), col, lit); }
  done() { return [...this.bufs].map(([k, b]) => { const [name, mat] = k.split('|'); return { name, mat, geo: b.geometry() }; }); }
}
const value = (x: number, y: number) => { const h = (a: number, b: number) => { const q = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return q - Math.floor(q); }, i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v); return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b; };
const fbm = (x: number, y: number) => value(x, y) * 0.55 + value(x * 2.1 + 5, y * 2.1) * 0.28 + value(x * 4.3, y * 4.3 + 9) * 0.17;

/** concrete barriers along a stretch, red and white near the lines */
function barriers(S: Site, from: number, to: number, distance: number, low = 1) {
  const pr = [[6.84, 0.0], [6.84, 0.16], [7.01, 0.42], [7.06, 1.0], [7.18, 1.0], [7.23, 0.42], [7.40, 0.16], [7.40, 0.0]], R = rng(5);
  for (let s = from; s < to; s += 3) for (const q of SIDES) {
    const at = (s > -14 && s < 30) || (s > distance - 22 && s < distance + 23), edge = s < 78 || Math.abs(s - distance) < 48, h = edge ? 1 : low, g = 0.85 + 0.25 * R(), c: C3 = at ? (Math.round(s / 3) & 1 ? [0.5, 0.03, 0.025] : [0.62, 0.61, 0.59]) : [0.36 * g, 0.35 * g, 0.33 * g];
    S.sheet('Stone', [0.02, 2.98].map((d) => pr.map(([x, y]) => V(q * x, y * h, -s - d))), () => c, q > 0);
    S.sheet('Stone', [pr.map(([x]) => V(q * x, 0, -s - 0.02)), pr.map(([x, y]) => V(q * x, y * h, -s - 0.02))], () => c, q < 0);
  }
}
function people(R: () => number, s0: number, s1: number, n: number, x0 = 8.1, x1 = 10.2) { return Array.from({ length: n }, () => { const q = R() < 0.5 ? -1 : 1; return { pos: [q * (x0 + R() * (x1 - x0)), 0.14, -(s0 + R() * (s1 - s0))], rotY: -q * Math.PI / 2 + (R() - 0.5) }; }); }

/** wooded ridges around the scene: they close the view between the ground and the mountains */
function ridge(S: Site, mid: number, rad: number, h: number, base: number, seed: number) {
  S.sheet('Ridge', Array.from({ length: 241 }, (_, i) => { const a = i / 240 * Math.PI * 2, t = i % 240, y = h * (0.55 + 0.75 * value(Math.sin(a) * 4 + 9 + seed, Math.cos(a) * 4 + 9) + 0.16 * value(t * 0.9, seed) + 0.10 * value(t * 7.3, seed + 3)); return [0, 0.5, 1].map((k) => V(Math.sin(a) * (rad + k * 90), base + y * k, -mid - Math.cos(a) * (rad + k * 90))); }), (_i, j) => [0.030 + j * 0.006, 0.040 + j * 0.008, 0.028 + j * 0.006], false);
}

/* ───────── pictures on signs, one atlas ───────── */
function signAtlas(): THREE.Texture {
  const { c, x } = canvas2d(512, 512); x.fillStyle = '#020303'; x.fillRect(0, 0, 512, 512); x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineCap = 'round'; x.lineJoin = 'round';
  const arrow = (cx: number, cy: number, r: number, a: number) => { x.save(); x.translate(cx, cy); x.rotate(a); x.beginPath(); x.moveTo(0, -r); x.lineTo(0, r); x.moveTo(-r * 0.7, r * 0.3); x.lineTo(0, r); x.lineTo(r * 0.7, r * 0.3); x.stroke(); x.restore(); };
  x.strokeStyle = '#2bff7a'; x.lineWidth = 26; arrow(128, 128, 70, 0);                                                  // 0: lane open
  x.fillStyle = '#08a04a'; x.fillRect(262, 62, 244, 132); x.strokeStyle = '#eafff2'; x.fillStyle = '#eafff2'; x.lineWidth = 13;  // 1: way out
  x.beginPath(); x.arc(330, 88, 11, 0, 7); x.fill(); x.beginPath(); x.moveTo(326, 108); x.lineTo(318, 138); x.lineTo(338, 152); x.lineTo(330, 180); x.moveTo(318, 138); x.lineTo(300, 156); x.lineTo(284, 154); x.moveTo(326, 110); x.lineTo(304, 118); x.moveTo(326, 110); x.lineTo(348, 126); x.stroke(); x.lineWidth = 15; arrow(440, 128, 36, -Math.PI / 2);
  x.fillStyle = '#ff6a00'; x.fillRect(20, 300, 216, 168); x.fillStyle = '#fff'; x.font = '800 104px "Roboto Condensed","Arial Narrow",Arial,sans-serif'; x.fillText('SOS', 128, 390);   // 2: call box
  x.fillStyle = '#ffb01a'; x.font = '800 92px "Roboto Condensed","Arial Narrow",Arial,sans-serif'; x.fillText('402', 384, 350); x.fillRect(290, 400, 188, 12); x.font = '700 44px "Roboto Condensed","Arial Narrow",Arial,sans-serif'; x.fillText('START', 384, 444);   // 3
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
function signMesh(list: { x: number; y: number; s: number; w: number; h: number; rot: number; cell: number }[], gain: number): THREE.Mesh {
  const P: number[] = [], U: number[] = [], N: number[] = [], M = new THREE.Matrix4(), p = V(0, 0, 0);
  for (const q of list) { M.makeRotationY(q.rot).setPosition(q.x, q.y, -q.s); const cx = (q.cell & 1) * 0.5, cy = q.cell > 1 ? 0 : 0.5, hh = q.h / q.w * 0.25; for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) { p.set(a * q.w / 2, b * q.h / 2, 0).applyMatrix4(M); P.push(p.x, p.y, p.z); N.push(Math.sin(q.rot), 0, Math.cos(q.rot)); U.push(cx + 0.25 + a * 0.245, cy + 0.25 + b * Math.min(0.245, hh)); } }
  const g = new THREE.BufferGeometry(), f = (a: number[], n: number) => new THREE.Float32BufferAttribute(a, n); g.setAttribute('position', f(P, 3)); g.setAttribute('normal', f(N, 3)); g.setAttribute('uv', f(U, 2)); return new THREE.Mesh(g, signMaterial(signAtlas(), gain, 0));
}

/* ───────── tunnel ───────── */
const VAULT = [[7.62, 0.16], [7.78, 0.95], [7.86, 1.9], [7.84, 3.1], [7.55, 4.2], [6.95, 5.2], [6.0, 6.1], [4.8, 6.8], [3.3, 7.28], [1.7, 7.52], [0, 7.6]];
export const portalAt = (distance: number) => distance - 48;
function tunnel(distance: number): Draft {
  const S = new Site(), R = rng(11), end = portalAt(distance), from = -150, ramp = (s: number, a: number, b: number) => THREE.MathUtils.smoothstep(s, a - 7, a) * (1 - THREE.MathUtils.smoothstep(s, b, b + 7));
  // lay-bys: both sides at the start, then one on the right every 150 m
  const bays: [number, number][] = []; for (let s = 130; s < end - 60; s += 150) bays.push([s, s + 34]);
  const wide = (s: number, q: number) => { let w = 2.9 * ramp(s, -9, 40); if (q > 0) for (const [a, b] of bays) w = Math.max(w, 2.9 * ramp(s, a, b)); return w; };
  const STEP = 9, lamps: { x: number; y: number; s: number }[] = []; for (let s = from + 4; s < end - 2; s += STEP) for (const q of SIDES) lamps.push({ x: q * 2.75, y: 7.02, s });
  const near = (s: number) => { const i = Math.max(0, Math.floor((s - from - 4) / STEP) - 2) * 2; return lamps.slice(i, i + 12); }, d = V(0, 0, 0);
  S.light = (p, n) => { let e = 0; const s = -p.z; if (s > end + 1) { const k = Math.exp(-(s - end) / 14); return 0.20 * k + 0.09; } for (const l of near(s)) { d.set(l.x - p.x, l.y - p.y, -l.s - p.z); const r2 = d.lengthSq() + 1.2; e += Math.max(0, d.dot(n)) * Math.max(0.12, d.y / Math.sqrt(r2)) / (r2 * Math.sqrt(r2)) * 19; } const b = Math.max(wide(s, 1), wide(s, -1)); return Math.min(1.6, e + 0.04 + 0.05 * b); };
  const stations: { s: number; joint: boolean }[] = []; for (let s = from; s < end - 0.01; s += 3) { if (Math.round(s) % 12 === 0) stations.push({ s: s + 0.01, joint: false }, { s: s + 0.03, joint: true }, { s: s + 0.13, joint: true }, { s: s + 0.15, joint: false }); else stations.push({ s, joint: false }); } stations.push({ s: end, joint: false });
  for (const q of SIDES) {
    const ring = (k0: number, k1: number, extra = 0) => stations.map(({ s }) => VAULT.slice(k0, k1).map(([x, y]) => { const w = wide(s, q) * (1 - THREE.MathUtils.smoothstep(y, 3.2, 7.6)); return V(q * (x + w + extra), y + (y > 3.2 ? wide(s, q) * 0.14 : 0), -s); }));
    const stain = (s: number, y: number) => 0.55 + 0.75 * fbm(s * 0.21 + q * 9, y * 0.35);
    // dark plinth, painted band, raw concrete above
    S.sheet('TunnelWall', ring(0, 4), (i, j, p) => { const k = (stations[i].joint ? 0.25 : 1) * (0.8 + 0.25 * fbm(-p.z * 0.4, p.y * 3)), low = j === 0 ? 0.30 : j === 1 ? 0.42 : 1; return [0.62 * k * low, 0.60 * k * low, 0.55 * k * low]; }, q > 0, (i, j) => (j === 0 ? 0.45 : 1));
    S.sheet('TunnelVault', ring(3, VAULT.length), (i, j, p) => { const k = (stations[i].joint ? 0.2 : 1) * stain(-p.z, j); return [0.9 * k, 0.9 * k, 0.9 * k]; }, q > 0);
    // kerb, service walkway
    S.sheet('Stone', stations.filter((t) => !t.joint).map(({ s }) => [V(q * 6.5, -0.02, -s), V(q * 6.53, 0.14, -s), V(q * 6.72, 0.16, -s), V(q * (7.7 + wide(s, q)), 0.16, -s)]), (i, j) => { const k = j < 2 ? 0.5 : 0.28; return [k, k * 0.98, k * 0.94]; }, q > 0);
    // pipe of the hydrants and cable tray
    const pipe = (x: number, y: number, r: number, c: C3, mat = 'Metal') => S.sheet(mat, stations.filter((t, i) => !t.joint && (i % 2 === 0 || i === stations.length - 1)).map(({ s }) => Array.from({ length: 7 }, (_, k) => { const a = k / 6 * Math.PI * 2, w = wide(s, q) * (1 - THREE.MathUtils.smoothstep(y, 3.2, 7.6)); return V(q * (x + w) + Math.cos(a) * r, y + Math.sin(a) * r, -s); })), () => c, false);
    if (q < 0) pipe(7.62, 3.35, 0.085, [0.42, 0.03, 0.02]); pipe(7.16, 4.6, 0.11, [0.16, 0.17, 0.18]); pipe(6.96, 4.78, 0.05, [0.03, 0.03, 0.03]);
  }
  for (const l of lamps) { S.box('Metal', l.x, l.y + 0.13, l.s, 0.42, 0.16, 4.3, [0.10, 0.10, 0.11]); S.box('LightAmber', l.x, l.y + 0.02, l.s, 0.26, 0.06, 4.0, [1, 1, 1]); }
  // edge reflectors with light, every 12 m
  for (let s = from; s < end; s += 12) for (const q of SIDES) S.box(q > 0 ? 'LightAmber' : 'LightCool', q * 6.62, 0.2, s, 0.10, 0.05, 0.14, [0.35, 0.35, 0.35]);
  // jet fans in pairs
  const signs: Parameters<typeof signMesh>[0] = [];
  for (let s = 62; s < end - 20; s += 105) for (const x of [-0.8, 0.8]) { const M = new THREE.Matrix4().makeRotationX(Math.PI / 2).setPosition(x, 6.72, -s); S.shape('Metal', new THREE.CylinderGeometry(0.56, 0.56, 3.6, 18, 1, true), M, [0.30, 0.31, 0.32]); S.shape('Metal', new THREE.CylinderGeometry(0.62, 0.56, 0.35, 18, 1, true), new THREE.Matrix4().makeRotationX(Math.PI / 2).setPosition(x, 6.72, -s + 1.9), [0.5, 0.36, 0.05]); S.shape('Metal', new THREE.CircleGeometry(0.55, 18), new THREE.Matrix4().makeTranslation(x, 6.72, -s + 1.3), [0.015, 0.015, 0.017]); S.box('Metal', x, 7.35, s, 0.08, 0.5, 2.4, [0.1, 0.1, 0.1]); }
  for (let s = 96; s < end; s += 105) for (const x of [-2.2, 2.2]) { signs.push({ x, y: 6.3, s: s - 0.1, w: 0.95, h: 0.95, rot: 0, cell: 0 }); S.box('Metal', x, 6.3, s, 1.1, 1.1, 0.16, [0.02, 0.02, 0.02]); S.box('Metal', x, 7.0, s, 0.06, 0.6, 0.06, [0.1, 0.1, 0.1]); }
  for (let s = 20; s < end; s += 50) for (const q of SIDES) { const w = wide(s, q); signs.push({ x: q * (7.74 + w), y: 2.55, s, w: 1.2, h: 0.65, rot: -q * Math.PI / 2, cell: 1 }); }
  // call boxes and white light in the lay-bys
  const all: [number, number][] = [[6, 32], ...bays]; for (const [a, b] of all) for (const q of a === 6 ? SIDES : [1]) { const s = (a + b) / 2, x = 7.72 + 2.9; S.box('Metal', q * (x - 0.25), 1.25, s, 0.5, 2.2, 1.5, [0.55, 0.20, 0.02]); signs.push({ x: q * (x - 0.52), y: 1.85, s, w: 1.1, h: 0.85, rot: -q * Math.PI / 2, cell: 2 }); for (let t = a + 3; t < b; t += 7) S.box('LightCool', q * (x - 1.35), 4.75, t, 0.12, 0.06, 2.6, [1, 1, 1]); }
  // mouth of the tunnel: wall around the arch, light ring, mountain above
  const arch = [...VAULT.map(([x, y]) => [x, y]), ...VAULT.slice(0, -1).reverse().map(([x, y]) => [-x, y])], out = arch.map(([x, y]) => { const a = Math.atan2(y - 2, x), u = Math.cos(a), v = Math.sin(a), k = Math.min(15 / Math.max(1e-3, Math.abs(u)), v > 0 ? 8.5 / v : 1e9); return V(u * k, Math.max(y < 0.3 ? 0 : 0.2, 2 + v * k), -end - 0.2); });
  S.sheet('Rock', [arch.map(([x, y]) => V(x, y, -end - 0.2)), out], (i) => (i ? [0.30, 0.30, 0.30] : [0.42, 0.42, 0.41]), true); for (const k of [0, 0.45]) S.sheet('Stone', [0, 1].map((t) => arch.map(([x, y]) => { const l = Math.hypot(x, y - 2) || 1; return V(x * (1 + (k + t * 0.0) / l), 2 + (y - 2) * (1 + (k + t * 0.0) / l), -end - 0.2 - t * 1.1); })), () => [0.45, 0.45, 0.43], k > 0);
  S.sheet('LightAmber', [0.02, 0.14].map((t) => arch.map(([x, y]) => { const l = Math.hypot(x, y - 2); return V(x * (1 + (0.2 + t) / l), 2 + (y - 2) * (1 + (0.2 + t) / l), -end - 1.32); })), () => [0.55, 0.55, 0.55], false);
  const grid = (x0: number, x1: number, nx: number, s0: number, s1: number, ns: number, h: (x: number, s: number) => number, c: (x: number, s: number, y: number) => C3, mat = 'Rock') => S.sheet(mat, Array.from({ length: ns + 1 }, (_, i) => { const s = s0 + (s1 - s0) * i / ns; return Array.from({ length: nx + 1 }, (_, j) => { const x = x0 + (x1 - x0) * j / nx; return V(x, h(x, s), -s); }); }), (_i, _j, p) => c(p.x, -p.z, p.y), true);
  const rockC = (x: number, s: number, y: number): C3 => { const g = fbm(x * 0.09, s * 0.09 + y * 0.2), sn = THREE.MathUtils.smoothstep(y + g * 22, 46, 70), k = 0.10 + 0.62 * g * g; return [k + sn * 0.55, k * 0.98 + sn * 0.58, k * 0.95 + sn * 0.64]; };
  grid(-95, 95, 46, end - 130, end, 30, (x, s) => 10 + (end - s) * 0.95 * (0.7 + 0.5 * fbm(x * 0.05, s * 0.05)) + 14 * (fbm(x * 0.11 + 3, s * 0.11) - 0.4) * Math.min(1, (end - s) / 12) - Math.max(0, Math.abs(x) - 30) * 0.15, rockC);
  for (const q of SIDES) S.sheet('Rock', [0, 1, 2, 3, 4, 5, 6].map((i) => Array.from({ length: 24 }, (_, j) => { const x = q * (13.6 + j * 3.5), h = 10 - Math.max(0, Math.abs(x) - 30) * 0.15, y = h * i / 6; return V(x + (fbm(i, j) - 0.5) * 2, y, -end - 0.2 - (6 - i) * 0.9 * fbm(j * 0.6, i * 0.5) * (j > 0 ? 1 : 0)); })), (_i, _j, p) => rockC(p.x, -p.z, p.y), q < 0);
  // outside: rock on the right, open valley on the left
  const far = end + 900, side = (x: number, s: number) => { const a = Math.max(0, x - 13.5 - 2 * fbm(s * 0.05, 1)); return 0.1 + Math.min(1, (s - end) / 10 + 0.4) * (a * 1.15 * (0.55 + 0.9 * fbm(x * 0.06, s * 0.035)) + 4 * (fbm(x * 0.2, s * 0.2) - 0.5) * Math.min(1, a)); };
  grid(7.4, 120, 34, end + 0.3, far, 90, side, (x, s, y) => (x < 13 ? [0.10, 0.10, 0.09] : rockC(x, s, y))); grid(-420, -7.4, 44, end + 0.3, far, 60, (x, s) => { const a = Math.max(0, -x - 12.5); return 0.1 - Math.min(34, a * 0.42) * (0.75 + 0.5 * fbm(x * 0.04, s * 0.03)) - 0.0 * s; }, (x, s) => { const g = fbm(x * 0.07, s * 0.07); return [0.035 + 0.05 * g, 0.05 + 0.06 * g, 0.03 + 0.03 * g]; }, 'Meadow');
  S.sheet('Meadow', [far, far + 1300].map((s) => [-1600, -400, -120, 120, 400, 1600].map((x) => V(x, -6, -s))), () => [0.05, 0.065, 0.04], true); S.sheet('Meadow', [end - 40, far].map((s) => [V(-2200, -34, -s), V(-400, -32, -s)]), () => [0.05, 0.065, 0.04], true);
  const tier = (seed: number) => { const g = new THREE.ConeGeometry(1, 1, 14, 1, true), p = g.attributes.position; for (let i = 0; i < p.count; i++) if (p.getY(i) < 0) { const k = (i % 2 ? 0.66 : 1) * (0.85 + 0.3 * value((i % 15 % 14) * 1.7, seed)); p.setXYZ(i, p.getX(i) * k, p.getY(i) + (i % 2 ? 0.16 : 0), p.getZ(i) * k); } return g; }, tiers = [1, 2, 3].map(tier);
  const fir = (x: number, y: number, s: number, h: number) => { const n = h > 9 ? 6 : 5, a = R() * 6; for (let k = 0; k < n; k++) { const t = k / n; S.shape('Foliage', tiers[k % 3], new THREE.Matrix4().compose(V(x, y + h * (0.20 + t * 0.78), -s), new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), a + k), V(h * 0.19 * (1.04 - t), h * 0.30, h * 0.19 * (1.04 - t))), [0.014 + 0.01 * t, 0.024 + 0.012 * t, 0.016], 0.03); } };
  for (let i = 0; i < 230; i++) { const s = end + 6 + R() * 640, r = R() < 0.55, x = r ? 23 + R() * 60 : -(21 + R() * 70); const y = r ? side(x, s) - 0.5 : -Math.min(34, (-x - 12.5) * 0.42) * 1.05; fir(x, y, s, 6 + R() * 8); }
  ridge(S, distance, 1250, 78, -34, 2); barriers(S, -18, 42, distance); barriers(S, Math.ceil((end + 3) / 3) * 3, distance + 620, distance);
  const J: CityJson = { lamps: [], crowd: [...people(R, -7, 38, 74, 8.2, 10.1), ...people(R, end + 16, distance + 26, 60)], props: [], trees: [], signs: [], wires: [], water: [] };
  for (let i = 0; i < lamps.length; i++) { const l = lamps[i]; if ((i >> 1) % 2 === 0) J.lamps!.push({ pos: [l.x, l.y - 0.1, -l.s], color: '#ffbe78', intensity: 1 }); }
  for (let s = end + 26, i = 0; s < distance + 560; s += 32, i++) { const q = i & 1 ? 1 : -1; J.lamps!.push({ pos: [q * 7.3, 8.5, -s], color: '#ffe0b0', intensity: 1.6 }); J.props!.push({ prop: 'street_lamp', pos: [q * 8.6, 0.15, -s], rotY: -q * Math.PI / 2 }); }
  return { src: S.done(), json: J, land: 'bern', extra: [signMesh(signs, 3.2)], mats: {
    TunnelWall: { tex: 'concrete_wall', base: W(0.95, 0.95, 0.92), rough: 0.34, gloss: true, warm: W(1, 0.73, 0.46).multiplyScalar(4.6), name: 'tunnel' }, TunnelVault: { tex: 'concrete_wall', base: W(0.85, 0.83, 0.80), rough: 0.85, warm: W(1, 0.73, 0.46).multiplyScalar(4.6), name: 'vault' },
    Stone: { base: W(1, 1, 1), rough: 0.8, warm: W(1, 0.68, 0.38).multiplyScalar(4.4), name: 'stone' }, Metal: { rough: 0.42, metal: 0.4, warm: W(1, 0.68, 0.38).multiplyScalar(4.4), name: 'metal' }, Rock: { base: W(1, 1, 1), rough: 0.9, tex: 'concrete_wall', warm: W(1, 0.80, 0.58).multiplyScalar(3), name: 'rock' }, Ridge: { base: W(1, 1, 1), rough: 1, two: true, name: 'ridge' }, Meadow: { base: W(1, 1, 1), rough: 1, warm: W(1, 0.75, 0.5).multiplyScalar(2), name: 'meadow' }, Foliage: { base: W(1, 1, 1), rough: 0.95, two: true, warm: W(1, 0.8, 0.6), name: 'fir' },
    LightAmber: { glow: W(1, 0.66, 0.32).multiplyScalar(13) }, LightCool: { glow: W(0.85, 0.95, 1).multiplyScalar(9) } } };
}

/* ───────── airfield ───────── */
function airfield(distance: number): Draft {
  const S = new Site(), R = rng(23), J: CityJson = { lamps: [], crowd: [...people(R, -8, 48, 74), ...people(R, distance - 24, distance + 26, 70)], props: [], trees: [], signs: [], wires: [], water: [] }, far = distance + 560;
  type L = { x: number; y: number; s: number; k: number }; const src: L[] = [], d = V(0, 0, 0);
  S.light = (p, n) => { let e = 0.03; for (const l of src) { const ds = l.s + p.z; if (ds > 45 || ds < -45) continue; d.set(l.x - p.x, l.y - p.y, -l.s - p.z); const r2 = d.lengthSq() + 2; e += l.k * Math.max(0, d.dot(n) + 0.15 * Math.sqrt(r2)) / (r2 * Math.sqrt(r2)) * 16; } return Math.min(1.4, e); };
  // mobile light towers beside the strip, apron lamps on the hangars
  for (let s = -62, i = 0; s < far - 60; s += s < distance + 40 ? 34 : 60, i++) { const q = i & 1 ? 1 : -1; src.push({ x: q * 9.0, y: 7.4, s, k: 1.5 }); J.lamps!.push({ pos: [q * 8.7, 7.4, -s], color: '#dfe8ff', intensity: 1.5 });
    S.shape('Metal', new THREE.CylinderGeometry(0.05, 0.08, 6.6, 8), new THREE.Matrix4().makeTranslation(q * 9.5, 4.1, -s), [0.32, 0.33, 0.34]); S.box('Metal', q * 9.5, 0.65, s, 1.1, 0.8, 1.9, [0.50, 0.30, 0.03]); S.box('Metal', q * 9.3, 7.5, s, 0.18, 0.5, 1.9, [0.08, 0.08, 0.09]); for (const k of [-0.66, -0.22, 0.22, 0.66]) S.box('LightCool', q * 9.18, 7.48, s + k, 0.07, 0.3, 0.34, [1, 1, 1]); }
  const hangars: { s: number; open: boolean }[] = []; for (let s = 34, i = 0; s < far - 120; s += 42, i++) { if (i % 6 === 3) continue; hangars.push({ s, open: i % 3 !== 1 }); } for (const h of hangars) src.push({ x: 27, y: 7.2, s: h.s, k: 3.2 });
  // ground: runway beside the strip, apron, grass
  const sts = Array.from({ length: Math.ceil((far + 160) / 8) + 1 }, (_, i) => -160 + i * 8), strip = (mat: string, xs: number[], y: number, c: (x: number, s: number) => C3) => S.sheet(mat, sts.map((s) => xs.map((x) => V(x, y, -s))), (_i, _j, p) => c(p.x, -p.z), true);
  const tar = (x: number, s: number): C3 => { const k = 0.55 + 0.5 * fbm(x * 0.12, s * 0.05); return [k, k, k]; }, grass = (x: number, s: number): C3 => { const k = fbm(x * 0.1, s * 0.08); return [0.040 + 0.05 * k, 0.055 + 0.06 * k, 0.028 + 0.025 * k]; };
  strip('GroundRunway', [6.6, 8, 10, 13, 16], 0.0, tar); strip('GroundRunway', [-16, -13, -10, -8, -6.6], 0.0, tar); strip('Meadow', [-500, -240, -120, -70, -40, -25, -16], -0.02, grass); strip('GroundApron', [16, 19, 23, 28, 34, 48, 92], 0.0, (x, s) => { const k = 0.9 + 0.3 * fbm(x * 0.15, s * 0.1); return [k, k, k]; }); strip('Meadow', [92, 140, 260, 500], -0.02, grass);
  S.sheet('Meadow', [far, far + 1500].map((s) => [-2200, -500, 0, 500, 2200].map((x) => V(x, -0.1, -s))), () => [0.06, 0.08, 0.04], true); for (const q of SIDES) S.sheet('Meadow', [-160, far].map((s) => (q > 0 ? [500, 2200] : [-2200, -500]).map((x) => V(x, -0.02, -s))), () => [0.06, 0.08, 0.04], true);
  // markings beside the strip
  const paint = (x0: number, x1: number, s0: number, s1: number, c: C3 = [0.55, 0.55, 0.53]) => S.sheet('Paint', [s0, s1].map((s) => [V(x0, 0.012, -s), V(x1, 0.012, -s)]), () => c, true);
  for (let s = -160; s < far; s += 100) for (const q of SIDES) paint(q * 14.9 - 0.3, q * 14.9 + 0.3, s, Math.min(far, s + 100)); for (let k = 0; k < 3; k++) for (const q of SIDES) for (const s0 of [64, far - 40]) { const x = q * (8.9 + k * 2.1); paint(x - 0.75, x + 0.75, s0, s0 + 28); } for (const q of SIDES) paint(q * 11 - 2, q * 11 + 2, 190, 235);
  for (let s = -160; s < far; s += 100) { paint(21.9, 22.1, s, s + 100, [0.5, 0.36, 0.03]); }
  // lights: runway edge white, taxiway blue, end red, angle indicator
  const lamp = (x: number, s: number, c: string, mat: string, k = 1) => { J.lamps!.push({ pos: [x, 0.62, -s], color: c, intensity: 0.3 * k }); S.shape(mat, new THREE.SphereGeometry(0.13, 8, 6), new THREE.Matrix4().makeTranslation(x, 0.58, -s), [1, 1, 1]); S.shape('Metal', new THREE.CylinderGeometry(0.05, 0.09, 0.5, 6), new THREE.Matrix4().makeTranslation(x, 0.25, -s), [0.5, 0.35, 0.03]); };
  for (let s = -40; s < far; s += 20) { lamp(-15.6, s, '#fff0d0', 'LightWhite'); lamp(15.6, s, '#fff0d0', 'LightWhite'); } for (let s = -30; s < far; s += 15) lamp(18, s, '#2a5cff', 'LightBlue'); for (let x = -15; x <= 15.1; x += 2.5) lamp(x, far + 2, '#ff2a1a', 'LightRed', 1.5); for (let k = 0; k < 4; k++) { S.box('Metal', -22 - k * 3, 0.45, 236, 1.5, 0.5, 0.8, [0.5, 0.3, 0.03]); S.box(k < 2 ? 'LightRed' : 'LightWhite', -22 - k * 3, 0.5, 235.55, 1.1, 0.24, 0.05, [1, 1, 1]); J.lamps!.push({ pos: [-22 - k * 3, 0.6, -235], color: k < 2 ? '#ff2a1a' : '#ffffff', intensity: 0.3 }); }
  for (let k = 1; k < 9; k++) for (let x = -6; x <= 6; x += 3) S.shape('LightWhite', new THREE.SphereGeometry(0.2, 6, 4), new THREE.Matrix4().makeTranslation(x, 1 + k * 0.3, -far - 30 * k), [1, 1, 1]);
  // hangars: barrel roof, front with gate, lit inside
  for (const h of hangars) {
    const x0 = 34, x1 = 66, w = 17, H = 9.5, n = 14, arc = (k: number) => { const a = Math.PI * k / n; return [Math.cos(a) * w, 1.6 + Math.sin(a) * (H - 1.6)] as const; }, tint = 0.5 + 0.5 * R(), roof: C3 = [0.20 * tint, 0.23 * tint, 0.25 * tint], gate = 11, gh = 6.2;
    S.sheet('Corrugated', [x0 - 1, (x0 + x1) / 2, x1].map((x) => [[w, 0], ...Array.from({ length: n + 1 }, (_, k) => arc(k)), [-w, 0]].map(([q, y]) => V(x, y as number, -h.s - (q as number)))), () => roof, false);
    const face = (q0: number, q1: number, y0: number, y1: (q: number) => number, c: C3, x = x0, mat = 'Corrugated', lit?: number) => { const m = Math.max(1, Math.round((q1 - q0) / 2.5)); S.sheet(mat, [0, 1].map((t) => Array.from({ length: m + 1 }, (_, k) => { const q = q0 + (q1 - q0) * k / m; return V(x, t ? y1(q) : y0, -h.s - q); })), () => c, true); void lit; };
    const top = (q: number) => 1.6 + Math.sqrt(Math.max(0, 1 - (q / w) ** 2)) * (H - 1.6); face(-w, -gate, 0, top, roof); face(gate, w, 0, top, roof); face(-gate, gate, gh, top, [0.34 * tint, 0.36 * tint, 0.38 * tint]); S.box('LightWarmX', x0 - 1.1, gh + 0.55, h.s, 0.12, 0.12, 7, [0.7, 0.7, 0.7]); J.lamps!.push({ pos: [x0 - 1.4, gh + 0.5, -h.s], color: '#ffc98a', intensity: 1 });
    if (h.open) { const c: C3 = [0.60, 0.50, 0.36]; for (const [q, wd] of [[-gate - 1.5, 5], [gate + 1.5, 5]]) S.box('Corrugated', x0 - 0.35, gh / 2, h.s + q, 0.16, gh, wd, [0.28, 0.30, 0.32]);
      S.sheet('Inside', [0, 1].map((t) => [-1, 1].map((q) => V(x0 + 13, t * gh, -h.s - q * gate))), () => c, true); for (const q of SIDES) S.sheet('Inside', [0, 1].map((t) => [x0, x0 + 13].map((x) => V(x, t * gh, -h.s - q * gate))), () => [c[0] * 0.7, c[1] * 0.7, c[2] * 0.7], q > 0); S.sheet('Inside', [-1, 1].map((q) => [x0, x0 + 13].map((x) => V(x, 0.03, -h.s - q * gate))), () => [0.34, 0.29, 0.22], false); S.sheet('Inside', [-1, 1].map((q) => [x0, x0 + 13].map((x) => V(x, gh, -h.s - q * gate))), () => [0.10, 0.09, 0.07], true); for (const k of [-6, 0, 6]) S.box('LightWarmX', x0 + 6, gh - 0.2, h.s + k, 7, 0.1, 0.25, [1, 1, 1]); S.box('Metal', x0 + 11, 1, h.s + 7, 1, 2, 3, [0.35, 0.05, 0.03]); S.box('Metal', x0 + 11.5, 0.9, h.s - 6, 0.8, 1.8, 5, [0.05, 0.10, 0.20]); }
    else { for (let k = -2; k < 2; k++) S.box('Corrugated', x0 - 0.1, gh / 2, h.s + (k + 0.5) * gate / 2, 0.14, gh - 0.1, gate / 2 - 0.12, [0.26, 0.28, 0.30]); }
  }
  // aircraft
  const T = (x: number, y: number, z: number, rx = 0, ry = 0, rz = 0) => new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz)).setPosition(x, y, z);
  const lathe = (p: number[][], sy = 1) => new THREE.LatheGeometry(p.map(([r, y]) => new THREE.Vector2(r, y)), 14).rotateX(Math.PI / 2).scale(1, sy, 1);
  const blade = (a: number, b: number, c: number, t: number, sweep = 0) => { const g = new THREE.BoxGeometry(a, t, b, 2, 1, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const k = Math.abs(p.getX(i)) / (a / 2); p.setZ(i, p.getZ(i) * (1 - k * (1 - c)) + k * sweep); } g.computeVertexNormals(); return g; };
  /** light aircraft, nose towards +z of its own frame */
  const plane = (x: number, s: number, rot: number, k: number, c: C3, c2: C3, high: boolean) => {
    const M = new THREE.Matrix4().compose(V(x, 0, -s), new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), rot), V(k, k, k)), a = (g: THREE.BufferGeometry, m: THREE.Matrix4, col: C3, mat = 'Skin') => S.shape(mat, g, M.clone().multiply(m), col);
    a(lathe([[0.02, -4.9], [0.16, -4.6], [0.34, -2.8], [0.58, -0.9], [0.62, 0.4], [0.56, 1.5], [0.46, 2.3], [0.30, 2.62], [0.02, 2.7]], 1.18), T(0, 1.35, 0), c); a(lathe([[0.62, -0.5], [0.60, 0.35], [0.52, 1.1]].map(([r, y]) => [r + 0.006, y]), 1.18), T(0, 1.36, 0), c2);
    a(lathe([[0.05, -1.5], [0.42, -0.9], [0.52, 0], [0.44, 0.65], [0.06, 1.15]], 1.05), T(0, 1.82, 0), [0.03, 0.04, 0.05], 'Canopy'); a(blade(10.6, 1.45, 0.72, 0.16), T(0, high ? 2.34 : 1.02, 0.25, 0.03), c); a(blade(3.4, 0.85, 0.65, 0.08, -0.15), T(0, 1.5, -4.35), c);
    const fin = new THREE.BoxGeometry(0.08, 1.5, 1.1), p = fin.attributes.position; for (let i = 0; i < p.count; i++) if (p.getY(i) > 0) p.setZ(i, p.getZ(i) * 0.55 - 0.45); fin.computeVertexNormals(); a(fin, T(0, 2.25, -4.2), c2);
    a(new THREE.ConeGeometry(0.2, 0.45, 12), T(0, 1.35, 2.9, Math.PI / 2), [0.6, 0.6, 0.6]); for (const q of [0.35, 0.35 + Math.PI]) a(new THREE.BoxGeometry(0.13, 1.0, 0.04).translate(0, 0.5, 0), T(0, 1.35, 2.82, 0, 0, q), [0.03, 0.03, 0.03]);
    for (const q of SIDES) { a(new THREE.CylinderGeometry(0.04, 0.05, 0.95, 6), T(q * 0.85, 0.66, -0.1, 0, 0, q * 0.45), [0.5, 0.5, 0.5]); a(new THREE.CylinderGeometry(0.24, 0.24, 0.16, 12), T(q * 1.08, 0.24, -0.1, 0, 0, Math.PI / 2), [0.02, 0.02, 0.02]); if (high) a(new THREE.CylinderGeometry(0.03, 0.03, 2.1, 5), T(q * 1.25, 1.65, 0.3, 0, 0, -q * 0.95), [0.5, 0.5, 0.5]); }
    a(new THREE.CylinderGeometry(0.19, 0.19, 0.13, 12), T(0, 0.19, 1.9, 0, 0, Math.PI / 2), [0.02, 0.02, 0.02]); a(new THREE.CylinderGeometry(0.035, 0.035, 0.7, 6), T(0, 0.55, 1.95), [0.5, 0.5, 0.5]);
  };
  const heli = (x: number, s: number, rot: number) => {
    const M = new THREE.Matrix4().compose(V(x, 0, -s), new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), rot), V(1.15, 1.15, 1.15)), a = (g: THREE.BufferGeometry, m: THREE.Matrix4, col: C3, mat = 'Skin') => S.shape(mat, g, M.clone().multiply(m), col), red: C3 = [0.50, 0.025, 0.02];
    a(lathe([[0.02, -2.3], [0.5, -1.9], [0.95, -0.9], [1.08, 0.3], [0.92, 1.5], [0.5, 2.2], [0.02, 2.45]], 1.12), T(0, 1.75, 0), red); a(lathe([[0.95, 0.75], [0.95, 1.45], [0.53, 2.2], [0.03, 2.48]], 1.1), T(0, 1.86, 0.02), [0.02, 0.03, 0.04], 'Canopy'); a(new THREE.CylinderGeometry(0.14, 0.34, 5.4, 10), T(0, 2.2, -4.4, -Math.PI / 2 + 0.05), red); a(new THREE.BoxGeometry(0.9, 0.7, 2.2), T(0, 2.95, -0.4), [0.45, 0.45, 0.45]); a(new THREE.CylinderGeometry(0.09, 0.12, 0.8, 8), T(0, 3.6, -0.1), [0.2, 0.2, 0.2]);
    for (let k = 0; k < 4; k++) a(new THREE.BoxGeometry(5.3, 0.05, 0.30).translate(2.75, 0, 0), T(0, 3.95, -0.1, 0, k * Math.PI / 2 + 0.5, -0.035), [0.03, 0.03, 0.03]); a(new THREE.BoxGeometry(0.08, 1.7, 0.7), T(0, 2.75, -7.0, 0.35), [0.6, 0.6, 0.6]); a(new THREE.BoxGeometry(2.0, 0.06, 0.5), T(0, 2.3, -6.2), red); for (let k = 0; k < 2; k++) a(new THREE.BoxGeometry(0.03, 1.8, 0.14), T(0.18, 2.55, -7.1, k * Math.PI / 2 + 0.4), [0.5, 0.5, 0.5]);
    for (const q of SIDES) { a(new THREE.CylinderGeometry(0.05, 0.05, 3.6, 8), T(q * 1.15, 0.1, 0.2, Math.PI / 2), [0.1, 0.1, 0.1]); for (const z of [-0.7, 1.0]) a(new THREE.CylinderGeometry(0.04, 0.04, 1.0, 6), T(q * 0.95, 0.52, z, 0, 0, q * 0.42), [0.1, 0.1, 0.1]); }
  };
  heli(18.5, 27, -2.3); const cols: [C3, C3][] = [[[0.62, 0.62, 0.60], [0.50, 0.03, 0.03]], [[0.60, 0.42, 0.04], [0.05, 0.05, 0.06]], [[0.60, 0.60, 0.60], [0.03, 0.10, 0.36]], [[0.10, 0.22, 0.14], [0.55, 0.54, 0.50]]];
  for (let s = 56, i = 0; s < far - 120; s += 17 + R() * 9, i++) { const [a, b] = cols[(R() * 4) | 0]; plane(25 + R() * 1.5, s, -Math.PI / 2 - 0.5 + R() * 0.3, 1 + R() * 0.25, a, b, R() < 0.6); } for (let s = 88, i = 0; s < far - 200; s += 120, i++) { const [a, b] = cols[i % 4]; plane(-21, s, Math.PI / 2 + 0.5, 1.15, a, b, i % 2 === 0); plane(-20.5, s + 13, Math.PI / 2 + 0.6, 1.05, b, a, i % 2 === 1); }
  // control tower
  { const x = 44, s = 160; S.shape('Stone', new THREE.CylinderGeometry(2.3, 3.0, 15, 12), T(x, 7.5, -s), [0.50, 0.50, 0.49]); S.shape('Stone', new THREE.CylinderGeometry(4.3, 2.9, 1.6, 12), T(x, 15.8, -s), [0.34, 0.34, 0.34]); S.shape('Cab', new THREE.CylinderGeometry(4.5, 3.7, 2.6, 12, 1, true), T(x, 17.9, -s), [1, 1, 1]); for (let k = 0; k < 12; k++) S.shape('Metal', new THREE.BoxGeometry(0.16, 2.7, 0.16), T(x + Math.cos(k / 12 * 6.283 + 0.26) * 4.15, 17.9, -s + Math.sin(k / 12 * 6.283 + 0.26) * 4.15), [0.04, 0.04, 0.04]); S.shape('Stone', new THREE.CylinderGeometry(4.9, 4.9, 0.4, 12), T(x, 19.4, -s), [0.2, 0.2, 0.2]); S.shape('Metal', new THREE.CylinderGeometry(0.05, 0.08, 5, 6), T(x, 22, -s), [0.4, 0.4, 0.4]); S.shape('LightRed', new THREE.SphereGeometry(0.22, 8, 6), T(x, 24.6, -s), [1, 1, 1]); J.lamps!.push({ pos: [x, 24.6, -s], color: '#ff2a1a', intensity: 0.2 }); S.box('Stone', x + 2, 2, s + 11, 12, 4, 18, [0.42, 0.42, 0.40]); S.box('Cab', x - 4.05, 2.2, s + 11, 0.05, 1.3, 15, [0.8, 0.7, 0.5]); }
  // wind sock
  S.shape('Metal', new THREE.CylinderGeometry(0.06, 0.1, 7, 8), T(-19, 3.5, -46), [0.5, 0.5, 0.5]); for (let k = 0; k < 5; k++) S.shape('Skin', new THREE.CylinderGeometry(0.42 - k * 0.055, 0.475 - k * 0.055, 0.75, 10, 1, true), T(-18.5 + k * 0.72, 6.7 - k * k * 0.05, -46, 0, 0, -Math.PI / 2 - k * 0.06), k & 1 ? [0.6, 0.6, 0.58] : [0.62, 0.10, 0.01], 0.5);
  ridge(S, distance / 2, 1500, 62, -1, 5); barriers(S, -90, distance + 480, distance, 0.5);
  return { src: S.done(), json: J, land: 'geneva', extra: [], mats: {
    GroundRunway: { tex: 'asphalt_city', base: W(0.8, 0.82, 0.86), rough: 1, warm: W(0.86, 0.93, 1.05).multiplyScalar(3), name: 'ground' }, GroundApron: { tex: 'concrete_wall', base: W(0.42, 0.42, 0.42), rough: 0.9, warm: W(1, 0.80, 0.55).multiplyScalar(2.6), name: 'ground' }, Meadow: { base: W(1, 1, 1), rough: 1, warm: W(0.9, 0.95, 1).multiplyScalar(2.4), name: 'meadow' }, Paint: { base: W(1, 1, 1), rough: 0.7, warm: W(0.9, 0.95, 1).multiplyScalar(2.6), name: 'paint' },
    Corrugated: { tex: 'corrugated', base: W(1.3, 1.3, 1.3), rough: 0.55, two: true, warm: W(1, 0.84, 0.64).multiplyScalar(4.2), name: 'hangar' }, Inside: { base: W(1, 1, 1), rough: 0.8, em: W(0, 0, 0), two: true, warm: W(1, 0.76, 0.46).multiplyScalar(5), name: 'inside' }, Skin: { base: W(1, 1, 1), rough: 0.3, two: true, warm: W(1, 0.86, 0.68).multiplyScalar(3.6), name: 'aircraft' }, Canopy: { base: W(1, 1, 1), rough: 0.08, warm: W(1, 0.9, 0.8), name: 'canopy' },
    Stone: { base: W(1, 1, 1), rough: 0.8, warm: W(0.90, 0.95, 1.02).multiplyScalar(3.4), name: 'stone' }, Metal: { rough: 0.42, metal: 0.4, warm: W(0.95, 0.95, 1).multiplyScalar(3.4), name: 'metal' }, Ridge: { base: W(1, 1, 1), rough: 1, two: true, name: 'ridge' },
    LightCool: { glow: W(0.86, 0.94, 1.05).multiplyScalar(22) }, LightWhite: { glow: W(1, 0.92, 0.76).multiplyScalar(14) }, LightBlue: { glow: W(0.06, 0.18, 1).multiplyScalar(14) }, LightRed: { glow: W(1, 0.05, 0.03).multiplyScalar(14) }, LightWarmX: { glow: W(1, 0.72, 0.42).multiplyScalar(9) }, Cab: { glow: W(0.55, 0.85, 0.75).multiplyScalar(0.9) } } };
}
export const buildDraft = (id: DraftId, distance: number): Draft => (id === 'tunnel' ? tunnel(distance) : airfield(distance));
