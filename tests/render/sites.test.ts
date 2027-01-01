import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { RACE_DISTANCE, SITE_IDS, type SiteId } from '../../src/core/types';
import { airfield } from '../../src/render/airfield';
import { BAR_TOP, layout, LANE_GUARD, Loose } from '../../src/render/debris';
import { fullBarrier, portalAt, type Site } from '../../src/render/sites';
import { tunnel } from '../../src/render/tunnel';

const cache = new Map<string, Site>(), lengths = [...new Set(Object.values(RACE_DISTANCE))];
const site = (id: SiteId, d: number) => { const k = id + d; if (!cache.has(k)) cache.set(k, (id === 'tunnel' ? tunnel : airfield)(d, new THREE.Texture())); return cache.get(k)!; };
const each = (f: (id: SiteId, d: number, s: Site) => void) => { for (const id of SITE_IDS) for (const d of lengths) f(id, d, site(id, d)); };

describe('tunnel and airfield', () => {
  it('every part has a material and sound numbers', () => each((id, d, s) => {
    for (const p of s.src) { expect(s.mats[p.mat], `${id} ${d} ${p.mat}`).toBeDefined(); for (const n of ['position', 'normal', 'uv', '_lamp']) expect((p.geo.attributes[n].array as Float32Array).every(Number.isFinite), `${id} ${d} ${p.name} ${p.mat} ${n}`).toBe(true); }
  }));
  it('nothing stands on the lanes', () => each((id, d, s) => {
    const v = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3();
    for (const p of s.src) { if (/Mirror|Ridge|Skirt|Valley/.test(p.mat)) continue; const P = p.geo.attributes.position, I = p.geo.index!; for (let i = 0; i < I.count; i += 3) { a.set(1e9, 1e9, 1e9); b.set(-1e9, -1e9, -1e9); for (let k = 0; k < 3; k++) { v.fromBufferAttribute(P, I.getX(i + k)); a.min(v); b.max(v); } if (b.x > -6.35 && a.x < 6.35 && b.y > 0.1 && a.y < 4.5 && -a.z > -120 && -b.z < d + 400) throw new Error(`${id} ${d} ${p.mat} x ${a.x}..${b.x} y ${a.y}..${b.y} s ${-b.z}..${-a.z}`); } }
    for (const q of s.json.props ?? []) expect(Math.abs(q.pos[0]), `${id} ${q.prop}`).toBeGreaterThan(8);
  }));
  it('people stand at start and finish, on the lower levels too', () => each((id, d, s) => {
    const c = s.json.crowd!.slice(0, 60), near = (at: number) => c.filter((p) => Math.abs(-p.pos[2] - at) < 50).length; expect(near(10), `${id} ${d}`).toBeGreaterThan(15); expect(near(d), `${id} ${d}`).toBeGreaterThan(15);
  }));
  it('lamps go on through the braking zone', () => each((id, d, s) => {
    const l = s.json.lamps!.filter((q) => q.pos[1] > 3).map((q) => -q.pos[2]).filter((z) => z > -60 && z < d + 300).sort((a, b) => a - b); let gap = 0; for (let i = 1; i < l.length; i++) gap = Math.max(gap, l[i] - l[i - 1]); expect(gap, `${id} ${d}`).toBeLessThan(62); expect(l.at(-1)!).toBeGreaterThan(d + 230);
  }));
  it('start inside the mountain, finish outside', () => { for (const d of lengths) { expect(portalAt(d)).toBeGreaterThan(100); expect(portalAt(d)).toBeLessThan(d - 30); } });
  it('loose cups stand on a barrier or on the ground, never in the air', () => { for (const id of SITE_IDS) for (const d of lengths) for (const it of layout(id, 120, d)) { expect(Math.abs(it.x)).toBeGreaterThan(LANE_GUARD); if (it.k === Loose.Cup && it.y > 0.6) { expect(fullBarrier(id, -it.z, d), `${id} ${d} ${-it.z}`).toBe(true); expect(it.y).toBeGreaterThan(BAR_TOP); } } });
  it('stays within its share of the triangle budget', () => each((id, d, s) => { // the longest stretch that can be in view at once
    const near = (p: Site['src'][number], z: number) => -p.geo.boundingBox!.min.z > z && -p.geo.boundingBox!.max.z < z + 400; let worst = 0; for (let z = 0; z < d; z += 50) worst = Math.max(worst, s.src.filter((p) => near(p, z)).reduce((n, p) => n + p.geo.index!.count / 3, 0)); expect(worst, `${id} ${d}`).toBeLessThan(120_000);
  }));
});
