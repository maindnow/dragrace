/** Neutral street canyon with the same conventions as the city files; used while a city GLB is missing. */
import type { TrackId } from '../core/types';
import * as THREE from 'three';
import type { CityJson } from './assets';
import { rng } from './gl/textures';
import { box, mergeGeos } from './trackside';

const KINDS: Partial<Record<TrackId, string[]>> = {
  zurich: ['Facade_concrete_wall', 'Facade_curtain_wall', 'Facade_plaster', 'Facade_brick'], basel: ['Facade_corrugated', 'Facade_concrete_wall', 'Facade_brick'],
  bern: ['Facade_sandstone', 'Facade_plaster'], geneva: ['Facade_plaster', 'Facade_sandstone', 'Facade_curtain_wall'], lausanne: ['Facade_plaster', 'Facade_concrete_wall', 'Facade_curtain_wall'],
};
interface Buf { P: number[]; N: number[]; U: number[]; U1: number[]; K: number[] }
export function standInCity(id: TrackId): { name: string; geo: THREE.BufferGeometry }[] {
  const R = rng(id.length * 7 + id.charCodeAt(0)), kinds = KINDS[id] ?? ['Facade_concrete_wall'], out: { name: string; geo: THREE.BufferGeometry }[] = [], roofs: THREE.BufferGeometry[] = [], buf = new Map<string, Buf>();
  const wall = (k: string, ax: number, az: number, tx: number, tz: number, L: number, H: number, sd: number) => {
    let b = buf.get(k); if (!b) buf.set(k, (b = { P: [], N: [], U: [], U1: [], K: [] }));
    for (const [u, v] of [[0, 0], [L, 0], [L, H], [0, 0], [L, H], [0, H]]) { b.P.push(ax + tx * u, v, az + tz * u); b.N.push(-tz, 0, tx); b.U.push(u, v); b.U1.push(L, H); b.K.push(0.8, 0.78, 0.74, sd); }
  };
  for (const s of [-1, 1]) {
    if (id === 'geneva' && s < 0) continue;
    for (let z = 70; z > -780;) {
      const L = 14 + R() * 20, H = (id === 'basel' ? 8 : 13) + R() * (id === 'bern' ? 5 : 16), x = s * (12.5 + R() * 1.5), D = 14, k = kinds[(R() * kinds.length) | 0], sd = R();
      if (s < 0) { wall(k, x, z, 0, -1, L, H, sd); wall(k, x - D, z, 1, 0, D, H, sd); wall(k, x, z - L, -1, 0, D, H, sd); }
      else { wall(k, x, z - L, 0, 1, L, H, sd); wall(k, x, z, 1, 0, D, H, sd); wall(k, x + D, z - L, -1, 0, D, H, sd); }
      roofs.push(box(x + s * D / 2, H + 0.2, z - L / 2, D + 0.5, 0.4, L + 0.3));
      z -= L + (R() < 0.2 ? 8 : 0.4);
    }
  }
  const f = (a: number[], n: number) => new THREE.Float32BufferAttribute(a, n);
  for (const [name, b] of buf) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', f(b.P, 3)); g.setAttribute('normal', f(b.N, 3)); g.setAttribute('uv', f(b.U, 2)); g.setAttribute('uv1', f(b.U1, 2)); g.setAttribute('color', f(b.K, 4));
    out.push({ name, geo: g });
  }
  out.push({ name: 'Roof', geo: mergeGeos(roofs, roofs.map(() => new THREE.Vector3(0.12, 0.12, 0.12))) });
  return out;
}
export function standInJson(id: TrackId): CityJson {
  const J = { lamps: [], props: [], crowd: [], signs: [], wires: [], trees: [], water: [] } as Required<Pick<CityJson, 'lamps' | 'props' | 'crowd' | 'signs' | 'wires' | 'trees' | 'water'>>;
  const R = rng(3), c = id === 'basel' ? '#ffd9a0' : id === 'geneva' ? '#ffe2b8' : '#ffb36b';
  for (let z = 50, i = 0; z > -740; z -= 16, i++) { const s = i & 1 ? 1 : -1; J.lamps.push({ pos: [s * 7.3, 8.5, z], color: c, intensity: 1 }); J.props.push({ prop: 'street_lamp', pos: [s * 8.6, 0.15, z], rotY: -s * Math.PI / 2 }); }
  for (let z = 20; z > -640; z -= 4) for (const s of [-1, 1]) J.props.push({ prop: 'concrete_barrier', pos: [s * 7.15, 0.14, z], rotY: -s * Math.PI / 2 });
  for (let i = 0; i < 90; i++) { const s = R() < 0.5 ? -1 : 1; J.crowd.push({ pos: [s * (8 + R() * 2.4), 0.14, 10 - R() * 60], rotY: -s * Math.PI / 2 + (R() - 0.5) }); }
  if (id === 'geneva') J.water.push({ x0: -900, x1: -11, z0: 100, z1: -1500, y: -1.2 });
  return J;
}
