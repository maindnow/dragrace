import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { QUARTER_MILE, RACE_DISTANCE, ROLL_LEAD, CITY_IDS, TRACK_IDS } from '../../src/core/types';
import { layout, LANE_GUARD } from '../../src/render/debris';
import { moodFor } from '../../src/render/moods';
import { moveCrowd, STRETCH, stretch, stretchList, type Src } from '../../src/render/stretch';
import type { CityJson } from '../../src/render/assets';

// @ts-expect-error node types are not part of the app's tsconfig
import { readFileSync } from 'node:fs';

const KM = 1000, city = (id: string) => JSON.parse(readFileSync(`public/assets/env/cities/${id}.json`, 'utf8')) as CityJson;
const wall = (s0: number, s1: number, x: number): Src => { const g = new THREE.BoxGeometry(6, 12, s1 - s0).translate(x, 6, -(s0 + s1) / 2); return { name: 'near_000', mat: 'Facade_plaster', geo: g, matrix: new THREE.Matrix4() }; };
/** stations covered by the triangles of the pieces */
const cover = (ps: ReturnType<typeof stretch>, side: number) => { const c = new Set<number>(), v = new THREE.Vector3(); for (const p of ps) { const P = p.geo.attributes.position, I = p.geo.index!; for (let t = 0; t < I.count; t += 3) { let lo = 1e9, hi = -1e9, x = 0; for (let k = 0; k < 3; k++) { v.fromBufferAttribute(P, I.getX(t + k)).applyMatrix4(p.matrix); lo = Math.min(lo, -v.z); hi = Math.max(hi, -v.z); x += v.x; } if (x * side > 0) for (let s = Math.ceil(lo); s < hi; s++) c.add(s); } } return c; };

describe('street for other distances', () => {
  it('lengths fit the barrier pieces and lamps', () => { for (const id of CITY_IDS) { const S = STRETCH[id]; expect(S.delta % 3).toBe(0); expect(S.lamp % 3).toBe(0); expect(S.ground).toBeLessThan(760); for (const c of S.cut) expect(c - S.delta).toBeLessThan(260); } });
  it('402 m keeps every mesh as it is', () => { for (const id of CITY_IDS) { const src = [wall(0, 30, 15), wall(700, 730, -15)], out = stretch(src, id, QUARTER_MILE); const main = out.filter((p) => !p.late); expect(main.length).toBe(2); main.forEach((p, i) => { expect(p.geo).toBe(src[i].geo); expect(p.shift).toBe(0); }); } });
  it('1000 m continues the rows without a hole and shares the vertex buffers', () => {
    for (const id of CITY_IDS) { const src: Src[] = []; for (let s = 0; s < 820; s += 30) for (const x of [-15, 15]) src.push(wall(s + 0.5, s + 29.5, x)); const out = stretch(src, id, KM).filter((p) => !p.late);
      for (const side of [-1, 1]) { const c = cover(out, side); let gap = 0, worst = 0; for (let s = 2; s < 1300; s++) { gap = c.has(s) ? 0 : gap + 1; worst = Math.max(worst, gap); } expect(worst).toBeLessThan(40); } const bufs = new Set(src.map((s) => s.geo.attributes.position)); for (const p of out) expect(bufs.has(p.geo.attributes.position as THREE.BufferAttribute)).toBe(true); }
  });
  it('lamps go on at the usual spacing up to the end of the braking zone', () => {
    for (const id of CITY_IDS) { const at = (d: number) => stretchList(city(id).lamps, id, d).map((l) => -l.pos[2]).sort((a, b) => a - b), gap = (l: number[], to: number) => { let w = 0; for (let i = 1; i < l.length && l[i] < to; i++) w = Math.max(w, l[i] - l[i - 1]); return w; }; const a = at(QUARTER_MILE), b = at(KM); expect(b.at(-1)!).toBeGreaterThan(1250); expect(gap(b, 1250)).toBeLessThanOrEqual(gap(a, 740) * 1.6 + 0.1); }
  });
  it('people stand at the line that is raced to', () => { for (const id of CITY_IDS) for (const d of Object.values(RACE_DISTANCE)) { const c = moveCrowd(city(id).crowd, id, d), n = c.filter((p) => Math.abs(-p.pos[2] - d) < 45).length; expect(n, `${id} ${d}`).toBeGreaterThan(8); } });
  it('loose objects follow the distance and stay off the lanes', () => { for (const d of Object.values(RACE_DISTANCE)) { const l = layout('zurich', 60, d); expect(Math.max(...l.map((i) => -i.z))).toBeLessThan(d + 12); for (const i of l) expect(Math.abs(i.x)).toBeGreaterThan(LANE_GUARD); } });
  it('there is pavement behind the start for the rolling start', () => { for (const id of CITY_IDS) { const src: Src[] = []; for (let s = -60; s < 60; s += 6) src.push({ name: 'near_000', mat: 'Ground_pavers', geo: new THREE.BoxGeometry(2, 0.2, 6).translate(9, 0.04, -s - 3), matrix: new THREE.Matrix4() }); const c = cover(stretch(src, id, QUARTER_MILE), 1); for (let s = -140; s < 59; s++) expect(c.has(s), `${id} ${s}`).toBe(true); expect(ROLL_LEAD + 12).toBeLessThan(140); } });
});
describe('weather', () => {
  it('clear and rain keep the look of the city', () => { for (const id of TRACK_IDS) expect(moodFor(id, 'rain')).toBe(moodFor(id, 'clear')); });
  it('fog hides what is half a kilometre away, dawn switches lamps off', () => { for (const id of TRACK_IDS) { expect(Math.exp(-moodFor(id, 'fog').density * 300)).toBeLessThan(0.01); expect(moodFor(id, 'dawn').share).toBeLessThan(1); } });
});
