/**
 * Longer and differently set up streets from the same city file.
 *  - 1000 m: the houses, lamps and trees of the strip are continued by a second pass over the same geometry, moved by `delta` metres. Both passes
 *    are cut at an alley on each side of the road, so no house is sliced. What closes the street (bridge, towers, hills) only stands at the new end.
 *    The vertex buffers are shared: no download, no texture, only index lists (about 0.5 MB) and only for this distance.
 *  - every distance: the red and white barriers stand at the finish that is raced to, and the kerb goes on behind the start line for the rolling start.
 * Everything here runs behind the loading screen.
 */
import * as THREE from 'three';
import { QUARTER_MILE } from '../core/types';
import { rng } from './gl/textures';

/** first and last station (m from the start line) of the safety barriers in the city files, length of one piece */
const PIECE = 3, TO = 480, BACK = 84;
export interface StretchSpec {
  /** move of the second pass: multiple of the lamp spacing, of a barrier piece and of a paving strip */ delta: number;
  /** station of the cut, left and right; no house crosses it in either pass */ cut: [number, number]; /** cut of the paving (6 m strips) */ ground: number;
  /** start of the barriers; lamp spacing that divides into barrier pieces */ from: number; lamp: number;
  /** landmark that exists once and belongs to the finish: station from, to */ once?: [number, number];
}
export const STRETCH: Record<string, StretchSpec> = {
  zurich: { delta: 588, cut: [624.5, 649], ground: 630, from: -24, lamp: 84, once: [430, 492] },
  basel: { delta: 594, cut: [603, 603], ground: 606, from: -24, lamp: 33 },
  bern: { delta: 600, cut: [734, 650], ground: 690, from: -24, lamp: 24 },
  geneva: { delta: 594, cut: [570, 616.5], ground: 618, from: -24, lamp: 27 },
  lausanne: { delta: 540, cut: [741, 744], ground: 742, from: 194, lamp: 30 },
};
export const isLong = (distance: number) => distance > 700;

export interface Src { name: string; mat: string; geo: THREE.BufferGeometry; matrix: THREE.Matrix4 }
/** shift in m towards the finish; late = after the light bakes (it stands behind the camera of the standing start) */
export interface Piece extends Src { shift: number; late: boolean; /** nearest z in the world */ z: number }

/** connected parts of a mesh: representative per triangle and its extent along the street */
function parts(P: Float32Array, I: ArrayLike<number>): { id: Int32Array; lo: Float32Array; hi: Float32Array } {
  const n = P.length / 3, up = new Int32Array(n), map = new Map<number, number>(), find = (i: number) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let i = 0; i < n; i++) { const k = (Math.round(P[i * 3] * 4) + 8192) * 134217728 + (Math.round(P[i * 3 + 1] * 4) + 64) * 32768 + Math.round(P[i * 3 + 2] * 4) + 12000, o = map.get(k); if (o === undefined) { map.set(k, i); up[i] = i; } else up[i] = o; }
  for (let t = 0; t < I.length; t += 3) { const a = find(I[t]), b = find(I[t + 1]), c = find(I[t + 2]); up[b] = a; up[find(c)] = a; }
  const lo = new Float32Array(n).fill(1e9), hi = new Float32Array(n).fill(-1e9), id = new Int32Array(I.length / 3);
  for (let t = 0; t < id.length; t++) { const r = (id[t] = find(I[t * 3])); for (let k = 0; k < 3; k++) { const s = P[I[t * 3 + k] * 3 + 2]; if (s < lo[r]) lo[r] = s; if (s > hi[r]) hi[r] = s; } }
  return { id, lo, hi };
}
/** same vertices, other triangles; bounds follow the triangles that are left */
function subset(g: THREE.BufferGeometry, P: Float32Array, M: THREE.Matrix4, idx: number[]): THREE.BufferGeometry {
  const o = new THREE.BufferGeometry(); for (const k in g.attributes) o.setAttribute(k, g.attributes[k]); o.setIndex(P.length / 3 > 65535 ? new THREE.Uint32BufferAttribute(idx, 1) : new THREE.Uint16BufferAttribute(idx, 1));
  const b = new THREE.Box3(), v = new THREE.Vector3(); for (const i of idx) b.expandByPoint(v.set(P[i * 3], P[i * 3 + 1], -P[i * 3 + 2])); b.applyMatrix4(M.clone().invert()); o.boundingBox = b; o.boundingSphere = b.getBoundingSphere(new THREE.Sphere()); return o;
}
const isBarrier = (x0: number, x1: number, y0: number, y1: number) => x0 > 6.79 && x1 < 7.46 && y0 > 0.12 && y1 < 1.03;

/** far city and ground are flat and hidden by the first rows, they follow simple rules; near parts are cut house by house */
export function stretch(src: Src[], id: string, distance: number): Piece[] {
  const S = STRETCH[id], out: Piece[] = [], far = isLong(distance), moved = Math.abs(distance - QUARTER_MILE) > 1, D = S.delta, bar: { P: number[]; N: number[]; U: number[]; A: number[]; L: number[]; side: number; slot: number }[] = []; let stone: Src | null = null;
  for (const m of src) {
    if (!far && !(m.name.startsWith('near') && (m.mat === 'Stone' || m.mat.startsWith('Ground') || id === 'lausanne'))) { m.geo.computeBoundingBox(); out.push({ ...m, shift: 0, late: false, z: new THREE.Box3().copy(m.geo.boundingBox!).applyMatrix4(m.matrix).max.z }); continue; }
    const near = m.name.startsWith('near'), long = near && /^(Ground|Tunnel|LightWarm)/.test(m.mat), at = m.geo.attributes.position, n = at.count, P = new Float32Array(n * 3), v = new THREE.Vector3(), ix = m.geo.index!.array;
    for (let i = 0; i < n; i++) { v.fromBufferAttribute(at, i).applyMatrix4(m.matrix); P[i * 3] = v.x; P[i * 3 + 1] = v.y; P[i * 3 + 2] = -v.z; }
    const C = far ? parts(P, ix) : null, base: number[] = [], copy: number[] = [], back: number[] = [], tunnel = id === 'lausanne', flat = m.mat.startsWith('Ground') && !near, N = m.geo.attributes.normal, U = m.geo.attributes.uv, AO = m.geo.attributes._ao, LA = m.geo.attributes._lamp;
    for (let t = 0; t < ix.length; t += 3) {
      const a = ix[t], b = ix[t + 1], c = ix[t + 2], xa = Math.abs(P[a * 3]), xb = Math.abs(P[b * 3]), xc = Math.abs(P[c * 3]), x = (P[a * 3] + P[b * 3] + P[c * 3]) / 3, s = (P[a * 3 + 2] + P[b * 3 + 2] + P[c * 3 + 2]) / 3, y0 = Math.min(P[a * 3 + 1], P[b * 3 + 1], P[c * 3 + 1]), y1 = Math.max(P[a * 3 + 1], P[b * 3 + 1], P[c * 3 + 1]), x0 = Math.min(xa, xb, xc), x1 = Math.max(xa, xb, xc);
      if (near && m.mat === 'Stone' && isBarrier(x0, x1, y0, y1)) {
        stone ??= m; const slot = Math.floor((s - S.from) / PIECE), q = { P: [] as number[], N: [] as number[], U: [] as number[], A: [] as number[], L: [] as number[], side: x < 0 ? -1 : 1, slot };
        for (const i of [a, b, c]) { q.P.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2] - S.from - slot * PIECE); v.fromBufferAttribute(N, i); q.N.push(v.x, v.y, v.z); q.U.push(U.getX(i), U.getY(i)); q.A.push(AO ? AO.getX(i) : 1); q.L.push(LA ? LA.getX(i) : 0.5); } bar.push(q);
        if (!moved) base.push(a, b, c); continue;
      }
      // kerb and paving behind the start, in Lausanne the whole tunnel
      if (near && s > -60 && s < BACK - 60 && (tunnel || m.mat.startsWith('Ground') || (m.mat === 'Stone' && y1 < 0.145 && x1 < 6.79))) back.push(a, b, c);
      if (!C) { base.push(a, b, c); continue; }
      const mid = Math.abs(x) < 14 && s > 740 || (id === 'geneva' && x < -12 && s > 830);
      if (flat) { if (!mid) base.push(a, b, c); if (mid || s > 1500 - D) copy.push(a, b, c); continue; }
      const r = C.id[t / 3], sc = C.hi[r] - C.lo[r] < 60 ? (C.hi[r] + C.lo[r]) / 2 : s, kerb = near && (m.mat.startsWith('Ground') || (m.mat === 'Stone' && y1 < 0.145 && x1 < 6.79)), cut = kerb || (long && m.mat.startsWith('Ground')) ? S.ground : S.cut[x < 0 ? 0 : 1];
      const once = !!S.once && sc > S.once[0] && sc < S.once[1] && (m.name.startsWith('landmark') || (m.mat === 'LightWarm' && y0 > 26 && x0 > 20));
      if (sc < cut && !once) base.push(a, b, c); if (sc >= cut - D) copy.push(a, b, c);
    }
    const put = (idx: number[], shift: number, late: boolean) => {
      if (!idx.length) return; if (!shift && idx.length === ix.length) { m.geo.computeBoundingBox(); out.push({ ...m, shift, late, z: new THREE.Box3().copy(m.geo.boundingBox!).applyMatrix4(m.matrix).max.z }); return; }
      const M = m.matrix.clone(), geo = subset(m.geo, P, M, idx); M.premultiply(new THREE.Matrix4().makeTranslation(0, 0, -shift)); out.push({ ...m, geo, matrix: M, shift, late, z: geo.boundingBox!.clone().applyMatrix4(M).max.z });
    };
    put(base, 0, false); put(copy, D, false); put(back, -BACK, true);
  }
  if (stone) for (const [lo, hi, late] of (moved ? [[S.from, distance + 78, false], [-BACK, S.from, true]] : [[-BACK, S.from, true]]) as [number, number, boolean][]) {
    if (id === 'lausanne' && late) continue;
    for (let c = Math.floor(lo / 200); c * 200 < hi; c++) { const g = barriers(bar, S, Math.max(lo, c * 200), Math.min(hi, c * 200 + 200), distance); if (g) out.push({ name: 'near_barrier', mat: 'Stone', geo: g, matrix: new THREE.Matrix4(), shift: 0, late, z: g.boundingBox!.max.z }); }
  }
  return out;
}
/** barrier pieces from station a to b: light and wear of a real piece of the same lamp phase, colour by place */
function barriers(bar: { P: number[]; N: number[]; U: number[]; A: number[]; L: number[]; side: number; slot: number }[], S: StretchSpec, a: number, b: number, distance: number): THREE.BufferGeometry | null {
  const lamp = S.lamp / PIECE, w = Math.floor(270 / S.lamp) * lamp, end = Math.floor((TO - S.from) / PIECE), R = rng(77), by = new Map<number, typeof bar>(); for (const q of bar) { const k = q.slot * 2 + (q.side > 0 ? 1 : 0); let l = by.get(k); if (!l) by.set(k, (l = [])); l.push(q); }
  const P: number[] = [], N: number[] = [], U: number[] = [], K: number[] = [], A: number[] = [], L: number[] = [], red = new Set<number>();
  for (let i = Math.ceil((a - S.from) / PIECE - 1e-6); i * PIECE + S.from < b - 1e-6; i++) {
    const s = S.from + i * PIECE, at = (s > -14 && s < 30 && S.from < 0) || (s > distance - 22 && s < distance + 23); let o = i; while (o >= end) o -= w; while (o < 2) o += w; if (at) red.add(i);
    for (const side of [0, 1]) { const g = (0.85 + 0.25 * R()), c = at ? (i & 1 ? [0.5, 0.03, 0.025] : [0.62, 0.61, 0.59]) : [0.36 * g, 0.35 * g, 0.33 * g];
      for (const q of by.get(o * 2 + side) ?? []) { for (let k = 0; k < 3; k++) { P.push(q.P[k * 3], q.P[k * 3 + 1], -(q.P[k * 3 + 2] + s)); K.push(c[0] * 255, c[1] * 255, c[2] * 255, 255); } N.push(...q.N); U.push(...q.U); A.push(...q.A); L.push(...q.L); } }
  }
  if (!P.length) return null; const g = new THREE.BufferGeometry(), f = (x: number[], n: number) => new THREE.Float32BufferAttribute(x, n);
  g.setAttribute('position', f(P, 3)); g.setAttribute('normal', f(N, 3)); g.setAttribute('uv', f(U, 2)); g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(K), 4, true)); g.setAttribute('_ao', f(A, 1)); g.setAttribute('_lamp', f(L, 1)); g.computeBoundingBox(); g.computeBoundingSphere(); return g;
}

type Placed = { pos: number[] };
/** lamps, trees, props … : the same two passes, by position */
export function stretchList<T extends Placed>(l: T[] | undefined, id: string, distance: number): T[] {
  if (!l || !isLong(distance)) return l ?? []; const S = STRETCH[id], o: T[] = [];
  for (const p of l) { const s = -p.pos[2], c = S.cut[p.pos[0] < 0 ? 0 : 1]; if (s < c) o.push(p); }
  for (const p of l) { const s = -p.pos[2], c = S.cut[p.pos[0] < 0 ? 0 : 1]; if (s >= c - S.delta) o.push({ ...p, pos: [p.pos[0], p.pos[1], p.pos[2] - S.delta] }); }
  return o;
}
/** the people at the finish stand where the race ends */
export function moveCrowd<T extends Placed>(l: T[] | undefined, id: string, distance: number): T[] {
  if (!l) return []; const S = STRETCH[id], by = isLong(distance) && Math.abs(S.delta - 598) < 14 ? S.delta : distance - QUARTER_MILE; if (Math.abs(by) < 1) return l;
  return l.map((p) => { const s = -p.pos[2]; if (s < 300) return p; let q = s + by; if (id === 'lausanne' && q < 197) q = 197 + (197 - q); return { ...p, pos: [p.pos[0], p.pos[1], -q] }; });
}
