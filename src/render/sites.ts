/**
 * Tracks outside the cities: a road tunnel in the Alps and a mountain airfield, both invented. They are built here from code for any race
 * distance, with the surfaces of the cities plus rock and grass (tools/env/ground.py) and mountains of their own (tools/terrain).
 * This file is the kit: geometry collector, rock, trees, barriers, signs. Stations are written as s = metres from the start line (z = -s).
 */
import * as THREE from 'three';
import type { SiteId, TrackId } from '../core/types';
import type { CityJson } from './assets';
import { canvas2d, rng } from './gl/textures';
import { signMaterial, type StdOpts } from './gl/worldMaterials';
import { airfield } from './airfield';
import { tunnel } from './tunnel';

export const isSite = (id: TrackId): id is SiteId => id === 'tunnel' || id === 'airfield';
export type C3 = [number, number, number];
type Light = (p: THREE.Vector3, n: THREE.Vector3) => number;
export interface SiteMat extends Omit<StdOpts, 'col' | 'nor' | 'orm' | 'emi' | 'tile'> {
  tex?: string; /** part of the sign atlas instead of a surface */ signs?: boolean; /** emitter colour instead of a surface */ glow?: THREE.Vector3; /** transparent water marks */ stain?: boolean;
}
export interface Site { src: { name: string; mat: string; geo: THREE.BufferGeometry }[]; json: CityJson; mats: Record<string, SiteMat>; extra: THREE.Mesh[]; atlas: THREE.Texture }
export const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), SIDES = [-1, 1], smooth = THREE.MathUtils.smoothstep;
/** the finish always lies outside: station of the tunnel mouth */
export const portalAt = (distance: number) => distance - 48;
/** stretches with a barrier of full height, by station; loose cups may stand on them (debris.ts) */
export const fullBarrier = (id: SiteId, s: number, distance: number) => (id === 'tunnel' ? s < 41 || s > portalAt(distance) + 6 : s < 76 || Math.abs(s - distance) < 46);

class Buf {
  P: number[] = []; N: number[] = []; U: number[] = []; K: number[] = []; A: number[] = []; L: number[] = []; I: number[] = [];
  vert(p: THREE.Vector3, n: THREE.Vector3, u: number, v: number, c: C3, ao: number, l: number) { this.P.push(p.x, p.y, p.z); this.N.push(n.x, n.y, n.z); this.U.push(u, v); this.K.push(c[0], c[1], c[2], 1); this.A.push(ao); this.L.push(l); return this.A.length - 1; }
  geometry() { const g = new THREE.BufferGeometry(), f = (a: number[], n: number) => new THREE.Float32BufferAttribute(a, n); g.setAttribute('position', f(this.P, 3)); g.setAttribute('normal', f(this.N, 3)); g.setAttribute('uv', f(this.U, 2)); g.setAttribute('color', f(this.K, 4)); g.setAttribute('_ao', f(this.A, 1)); g.setAttribute('_lamp', f(this.L, 1)); g.setIndex(this.A.length > 65535 ? new THREE.Uint32BufferAttribute(this.I, 1) : new THREE.Uint16BufferAttribute(this.I, 1)); g.computeBoundingBox(); g.computeBoundingSphere(); return g; }
}
/** collects shapes per material and section of the street, so that whole sections can be skipped */
export class Yard {
  private bufs = new Map<string, Buf>(); light: Light = () => 0;
  /** sec: length of a section in m; whole: materials that are not worth a split */
  constructor(private sec: number, private whole: RegExp) {}
  private cut(mat: string, s: number) { return this.whole.test(mat) ? 0 : Math.floor((s + 20) / this.sec); }   // the first cut lies behind the camera at the start
  buf(mat: string, s: number) { const k = `near_${this.cut(mat, s)}|${mat}`; let b = this.bufs.get(k); if (!b) this.bufs.set(k, (b = new Buf())); return b; }
  /** sheet of points [along][across]; smooth normals; flip = other side visible; uv in metres */
  sheet(mat: string, pts: THREE.Vector3[][], col: (i: number, j: number, p: THREE.Vector3) => C3, flip = false, ao: (i: number, j: number) => number = () => 1, lit?: number) {
    const a = V(0, 0, 0), b = V(0, 0, 0), n = pts.length, m = pts[0].length, arc = [0]; for (let j = 1; j < m; j++) arc.push(arc[j - 1] + pts[0][j].distanceTo(pts[0][j - 1]));
    for (let i0 = 0; i0 < n - 1;) { // one piece per section
      const at = (i: number) => this.cut(mat, -pts[i][0].z + 0.01), sec = at(i0); let i1 = i0 + 1; while (i1 < n - 1 && at(i1) === sec) i1++;
      const B = this.buf(mat, -pts[i0][0].z + 0.01), o = B.A.length;
      for (let i = i0; i <= i1; i++) for (let j = 0; j < m; j++) { const p = pts[i][j]; a.subVectors(pts[Math.min(n - 1, i + 1)][j], pts[Math.max(0, i - 1)][j]); b.subVectors(pts[i][Math.min(m - 1, j + 1)], pts[i][Math.max(0, j - 1)]); const q = a.clone().cross(b).normalize(); if (flip) q.negate(); const ax = Math.abs(a.x), ay = Math.abs(a.y), az = Math.abs(a.z); B.vert(p, q, az >= ax && az >= ay ? -p.z : ax >= ay ? p.x : p.y, arc[j], col(i, j, p), ao(i, j), lit ?? this.light(p, q)); }
      for (let i = 0; i < i1 - i0; i++) for (let j = 0; j < m - 1; j++) { const k = o + i * m + j, r = k + m; if (flip) B.I.push(k, k + 1, r, r, k + 1, r + 1); else B.I.push(k, r, k + 1, r, r + 1, k + 1); }
      i0 = i1;
    }
  }
  /** any three.js shape; uv in metres */
  shape(mat: string, g: THREE.BufferGeometry, M: THREE.Matrix4, c: C3, lit?: number) {
    const P = g.attributes.position, N = g.attributes.normal, p = V(0, 0, 0), n = V(0, 0, 0), R = new THREE.Matrix3().getNormalMatrix(M), B = this.buf(mat, -p.set(0, 0, 0).applyMatrix4(M).z), o = B.A.length;
    for (let i = 0; i < P.count; i++) { p.fromBufferAttribute(P, i).applyMatrix4(M); n.fromBufferAttribute(N, i).applyMatrix3(R).normalize(); const ax = Math.abs(n.x), ay = Math.abs(n.y); B.vert(p, n, ax > 0.7 ? p.z : p.x, ay > 0.7 ? p.z : p.y, c, n.y < -0.5 ? 0.6 : 1, lit ?? this.light(p, n)); }
    if (g.index) for (let i = 0; i < g.index.count; i++) B.I.push(o + g.index.getX(i)); else for (let i = 0; i < P.count; i++) B.I.push(o + i);
  }
  box(mat: string, x: number, y: number, s: number, a: number, b: number, c: number, col: C3, lit?: number) { this.shape(mat, new THREE.BoxGeometry(a, b, c), new THREE.Matrix4().makeTranslation(x, y, -s), col, lit); }
  /** one face towards the runway (-x) */
  pane(mat: string, x: number, y: number, s: number, h: number, w: number, c: C3) { const B = this.buf(mat, s), n = V(-1, 0, 0), o = B.A.length; for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) B.vert(V(x, y + b * h / 2, -s + a * w / 2), n, a * w / 2, b * h / 2, c, 1, 0.5); B.I.push(o, o + 1, o + 2, o, o + 2, o + 3); }
  /** straight bar between two points */
  bar(mat: string, a: THREE.Vector3, b: THREE.Vector3, r: number, c: C3, seg = 5) { const d = b.clone().sub(a); this.shape(mat, new THREE.CylinderGeometry(r, r, d.length(), seg, 1, true), new THREE.Matrix4().compose(a.clone().lerp(b, 0.5), new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.normalize()), V(1, 1, 1)), c); }
  /** flat picture from the sign atlas; rot: turn around the vertical axis, 0 = faces the start */
  decal(mat: string, x: number, y: number, s: number, w: number, h: number, rot: number, cell: Cell, c: C3 = [1, 1, 1], lit?: number) {
    const n = V(Math.sin(rot), 0, Math.cos(rot)), B = this.buf(mat, s), o = B.A.length, [cx, cy, cw, ch] = CELL[cell];
    for (const [a, b] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { const p = V(x + Math.cos(rot) * (a - 0.5) * w, y + (b - 0.5) * h, -s - Math.sin(rot) * (a - 0.5) * w); B.vert(p, n, (cx + 1 + a * (cw - 2)) / 1024, 1 - (cy + ch - 1 - b * (ch - 2)) / 512, c, 1, lit ?? this.light(p, n)); }
    B.I.push(o, o + 1, o + 2, o, o + 2, o + 3);
  }
  /** a fir: n ragged skirts of 12 triangles around a hidden trunk */
  fir(x: number, y: number, s: number, h: number, R: () => number, lit = 0.03, n = 5) {
    const a = R() * 6, tone = 0.7 + 0.6 * R(); for (let k = 0; k < n; k++) { const t = k / n, r = h * 0.20 * (1.05 - t) * (0.85 + 0.3 * R()); this.shape('Foliage', SKIRT[(k + (R() * 4 | 0)) % 4], new THREE.Matrix4().compose(V(x, y + h * (0.10 + t * 0.78), -s), new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), a + k * 1.3), V(r, h * (n > 5 ? 0.24 : 0.31), r)), [(0.016 + 0.010 * t) * tone, (0.028 + 0.014 * t) * tone, 0.017 * tone], lit); }
  }
  done() { return [...this.bufs].map(([k, b]) => { const [name, mat] = k.split('|'); return { name, mat, geo: b.geometry() }; }); }
}
const value = (x: number, y: number) => { const h = (a: number, b: number) => { const q = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return q - Math.floor(q); }, i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v); return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b; };
export const fbm = (x: number, y: number) => value(x, y) * 0.55 + value(x * 2.1 + 5, y * 2.1) * 0.28 + value(x * 4.3, y * 4.3 + 9) * 0.17;
/** sharp crests, 0..1: rock faces */
export const crag = (x: number, y: number) => { const r = (a: number, b: number) => 1 - Math.abs(2 * value(a, b) - 1); return r(x, y) * 0.5 + r(x * 2.3 + 7, y * 2.3) * 0.32 + r(x * 5.1, y * 5.1 + 3) * 0.18; };
const SKIRT = [1, 2, 3, 4].map((seed) => {
  const n = 12, p: number[] = [], q: number[] = [], rim = Array.from({ length: n }, (_, i) => { const a = i / n * Math.PI * 2, r = (i % 2 ? 0.62 : 1) * (0.8 + 0.4 * value(i * 1.7, seed)); return V(Math.sin(a) * r, i % 2 ? 0.26 : 0, Math.cos(a) * r); });
  for (let i = 0; i < n; i++) { const a = rim[i], b = rim[(i + 1) % n]; for (const v of [V(0, 1, 0), a, b]) { p.push(v.x, v.y, v.z); const m = V(v.x, 0.35, v.z).normalize(); q.push(m.x, m.y, m.z); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(q, 3)); return g;
});
/** body from cross sections [z, centre height, half width, half height above, below]; a0..a1: part of the circumference, 0 = top */
export function loft(rings: number[][], seg = 16, a0 = 0, a1 = Math.PI * 2, grow = 0): THREE.BufferGeometry {
  const P: number[] = [], I: number[] = [], m = seg + 1;
  for (const [z, cy, rx, up, down = up] of rings) for (let j = 0; j < m; j++) { const a = a0 + (a1 - a0) * j / seg, c = Math.cos(a); P.push(Math.sin(a) * (rx + grow), cy + c * ((c > 0 ? up : down) + grow), z); }
  for (let i = 0; i < rings.length - 1; i++) for (let j = 0; j < seg; j++) { const k = i * m + j, r = k + m; I.push(k, r, k + 1, r, r + 1, k + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals();
  if (a1 - a0 > 6.2) { const N = g.attributes.normal; for (let i = 0; i < rings.length; i++) { const a = i * m, b = a + seg, x = N.getX(a) + N.getX(b), y = N.getY(a) + N.getY(b), z = N.getZ(a) + N.getZ(b), l = Math.hypot(x, y, z) || 1; for (const k of [a, b]) N.setXYZ(k, x / l, y / l, z / l); } }
  return g;
}

/** concrete barriers along a stretch, red and white near the lines, like the ones of the cities */
export function barriers(S: Yard, id: SiteId, from: number, to: number, distance: number, low = 1) {
  const pr = [[6.84, 0.0], [6.84, 0.16], [7.01, 0.42], [7.06, 1.0], [7.18, 1.0], [7.23, 0.42], [7.40, 0.16], [7.40, 0.0]], R = rng(5);
  for (let s = from, L = 3; s < to; s += L) { L = Math.min(to - s, [s, s + 3, s + 6].every((v) => !fullBarrier(id, v, distance) && v < distance - 60) || s > distance + 60 ? 6 : 3); for (const q of SIDES) {
    const at = (s > -14 && s < 30) || (s > distance - 22 && s < distance + 23), h = fullBarrier(id, s + 1.5, distance) ? 1 : low, g = 0.8 + 0.35 * R(), red = at && Math.round(s / 3) & 1, c = (j: number): C3 => { const k = g * (j === 0 || j === 7 ? 0.45 : j === 1 || j === 6 ? 0.7 : 1); return at ? (red ? [0.62 * k, 0.035 * k, 0.03 * k] : [0.95 * k, 0.94 * k, 0.90 * k]) : [0.60 * k, 0.585 * k, 0.55 * k]; };
    S.sheet('Stone', [0, L].map((d) => [V(q * 6.5, 0.012, -s - d), V(q * 6.86, 0.012, -s - d)]), (_i, j) => (j ? [0.34, 0.335, 0.32] : [0.56, 0.55, 0.53]), q > 0);
    S.sheet('Stone', [0.02, L - 0.02].map((d) => pr.map(([x, y]) => V(q * x, y * h, -s - d))), (_i, j) => c(j), q > 0);
    S.sheet('Stone', [pr.map(([x]) => V(q * x, 0, -s - 0.02)), pr.map(([x, y]) => V(q * x, y * h, -s - 0.02))], (_i, j) => c(j), q < 0);
  } }
}
/** people along both sides; x0..x1: distance from the middle */
export function people(R: () => number, s0: number, s1: number, n: number, x0 = 8.0, x1 = 10.2, y = 0.14) { return Array.from({ length: n }, () => { const q = R() < 0.5 ? -1 : 1; return { pos: [q * (x0 + R() * R() * (x1 - x0)), y, -(s0 + R() * (s1 - s0))], rotY: -q * Math.PI / 2 + (R() - 0.5) }; }); }
/** the renderer draws only the first ones on lower levels: mix the groups by their share */
export const shuffle = <T,>(...g: T[][]) => g.flatMap((l, k) => l.map((v, i) => ({ v, at: (i + 0.5) / l.length + k * 1e-6 }))).sort((a, b) => a.at - b.at).map((x) => x.v);

/** wooded ridges around the scene: they close the view between the ground and the mountains */
export function ridge(S: Yard, mid: number, rad: number, h: number, base: number, seed: number, mat = 'Ridge') {
  S.sheet(mat, Array.from({ length: 241 }, (_, i) => { const a = i / 240 * Math.PI * 2, t = i % 240, y = h * (0.55 + 0.75 * value(Math.sin(a) * 4 + 9 + seed, Math.cos(a) * 4 + 9) + 0.16 * value(t * 0.9, seed) + 0.10 * value(t * 7.3, seed + 3)); return [0, 0.5, 1].map((k) => V(Math.sin(a) * (rad + k * 90), base + y * k, -mid - Math.cos(a) * (rad + k * 90))); }), (_i, j) => [0.030 + j * 0.006, 0.040 + j * 0.008, 0.028 + j * 0.006], false);
}

/* ───────── pictures on signs, one atlas ───────── */
const CELL = { arrow: [0, 0, 128, 128], exit: [128, 0, 256, 128], sos: [384, 0, 128, 128], start: [512, 0, 256, 128], km: [768, 0, 256, 128], nebelfluh: [0, 128, 1024, 128], hochmoos: [0, 256, 1024, 128], h1: [0, 384, 96, 64], h2: [96, 384, 96, 64], h3: [192, 384, 96, 64], h4: [288, 384, 96, 64], taxi: [0, 448, 128, 64], reg1: [128, 448, 192, 64], reg2: [320, 448, 192, 64], livery: [512, 384, 512, 128], leak: [384, 384, 128, 64] } as const satisfies Record<string, readonly [number, number, number, number]>;
export type Cell = keyof typeof CELL;
function signAtlas(): THREE.Texture {
  const { c, x } = canvas2d(1024, 512), F = '"Roboto Condensed","Arial Narrow",Arial,sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineCap = 'round'; x.lineJoin = 'round';
  const bg = (k: Cell, col: string) => { const [a, b, w, h] = CELL[k]; x.fillStyle = col; x.fillRect(a, b, w, h); }, text = (k: Cell, s: string, col: string, px: number, dx = 0, dy = 0, w = 700) => { const [a, b, q, h] = CELL[k]; x.fillStyle = col; x.font = `${w} ${px}px ${F}`; x.fillText(s, a + q / 2 + dx, b + h / 2 + dy); };
  const arrow = (cx: number, cy: number, r: number, a: number) => { x.save(); x.translate(cx, cy); x.rotate(a); x.beginPath(); x.moveTo(0, -r); x.lineTo(0, r); x.moveTo(-r * 0.7, r * 0.3); x.lineTo(0, r); x.lineTo(r * 0.7, r * 0.3); x.stroke(); x.restore(); };
  bg('arrow', '#020403'); x.strokeStyle = '#2bff7a'; x.lineWidth = 13; arrow(64, 64, 36, 0);
  bg('exit', '#08904a'); x.strokeStyle = '#eafff2'; x.fillStyle = '#eafff2'; x.lineWidth = 11; x.beginPath(); x.arc(198, 30, 10, 0, 7); x.fill(); x.beginPath(); x.moveTo(194, 50); x.lineTo(186, 78); x.lineTo(206, 92); x.lineTo(198, 116); x.moveTo(186, 78); x.lineTo(168, 96); x.lineTo(152, 94); x.moveTo(194, 52); x.lineTo(172, 60); x.moveTo(194, 52); x.lineTo(216, 66); x.stroke(); x.lineWidth = 13; arrow(312, 64, 36, -Math.PI / 2);
  bg('sos', '#e85a00'); text('sos', 'SOS', '#ffffff', 62, 0, 2, 800);
  bg('start', '#050403'); text('start', '402', '#ffb01a', 76, 0, -14, 800); x.fillStyle = '#ffb01a'; x.fillRect(560, 92, 160, 8); text('start', 'START', '#ffb01a', 24, 0, 48, 700);
  bg('km', '#0a6a38'); text('km', '350 m', '#eafff2', 50, 50, 0, 700); x.strokeStyle = '#eafff2'; x.lineWidth = 11; arrow(812, 64, 30, -Math.PI / 2);
  bg('nebelfluh', '#06234f'); x.strokeStyle = '#e8f0ff'; x.lineWidth = 5; x.strokeRect(10, 138, 1004, 108); text('nebelfluh', 'NEBELFLUH', '#f2f6ff', 86, -130, 4, 700); text('nebelfluh', '1240 m', '#f2f6ff', 58, 330, 6, 600);
  bg('hochmoos', '#04070c'); text('hochmoos', 'FLUGPLATZ HOCHMOOS', '#eaf3ff', 84, 0, 4, 700);
  (['h1', 'h2', 'h3', 'h4'] as const).forEach((k, i) => text(k, `H${i + 1}`, '#f4f4f0', 62, 0, 4, 800));
  bg('taxi', '#0b0b0b'); x.fillStyle = '#ffc400'; x.fillRect(64, 448, 64, 64); text('taxi', 'A', '#ffc400', 52, -32, 3, 800); text('taxi', '4', '#0b0b0b', 52, 32, 3, 800);
  text('reg1', 'NB·402', '#101418', 54, 0, 3, 800); text('reg2', 'NB·K8', '#101418', 54, 0, 3, 800);
  bg('livery', '#08090c'); x.fillStyle = '#19c8ff'; x.fillRect(512, 384, 512, 10); x.fillStyle = '#ff2a5f'; x.fillRect(512, 502, 512, 10); text('livery', 'NEON 402', '#ffffff', 92, 0, 4, 800);
  // water runs down a wall: many thin threads, soft at the ends
  const R = rng(4); for (let i = 0; i < 44; i++) { const px = 388 + R() * 120, l = 20 + R() * 42, w = 1 + R() * 5, g = x.createLinearGradient(0, 384, 0, 384 + l), a = 0.25 + 0.4 * R(); g.addColorStop(0, `rgba(0,0,0,${a})`); g.addColorStop(0.5, `rgba(0,0,0,${a * 0.8})`); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(px, 384, w, l); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
export interface Sign { x: number; y: number; s: number; w: number; h: number; rot: number; cell: Cell }
/** signs that shine by themselves, one mesh */
export function signMesh(list: Sign[], gain: number, atlas: THREE.Texture): THREE.Mesh {
  const P: number[] = [], U: number[] = [], N: number[] = [], M = new THREE.Matrix4(), p = V(0, 0, 0);
  for (const q of list) { const [cx, cy, cw, ch] = CELL[q.cell]; M.makeRotationY(q.rot).setPosition(q.x, q.y, -q.s); for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) { p.set(a * q.w / 2, b * q.h / 2, 0).applyMatrix4(M); P.push(p.x, p.y, p.z); N.push(Math.sin(q.rot), 0, Math.cos(q.rot)); U.push((cx + cw / 2 + a * (cw / 2 - 2)) / 1024, 1 - (cy + ch / 2 - b * (ch / 2 - 2)) / 512); } }
  const g = new THREE.BufferGeometry(), f = (a: number[], n: number) => new THREE.Float32BufferAttribute(a, n); g.setAttribute('position', f(P, 3)); g.setAttribute('normal', f(N, 3)); g.setAttribute('uv', f(U, 2)); const m = new THREE.Mesh(g, signMaterial(atlas, gain, 0)); m.name = 'site_signs'; return m;
}
export const buildSite = (id: SiteId, distance: number): Site => (id === 'tunnel' ? tunnel : airfield)(distance, signAtlas());
