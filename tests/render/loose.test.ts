import { describe, expect, it } from 'vitest';
import init from 'jolt-physics/wasm';
import * as THREE from 'three';
import { Debris, LANE_GUARD, layout, Loose, type Blast } from '../../src/render/debris';
import { plan, Walkers } from '../../src/render/walkers';
import { PRESETS } from '../../src/render/quality';

const load = () => (init as unknown as (o: object) => Promise<never>)({});
const VM = 88, TC = 6.2, dist = (t: number) => (t <= 0 ? 0 : VM * (t - TC * (1 - Math.exp(-t / TC))));
const make = async (id: 'zurich' | 'lausanne', n: number) => { const d = new Debris(id, n, load); for (let i = 0; i < 200 && !d.ready; i++) await new Promise((r) => setTimeout(r, 10)); expect(d.ready).toBe(true); return d; };
function race(d: Debris, T = 14) {
  const cars: Blast[] = [-2.2, 2.2].map((x) => ({ on: true, x, z: 0, front: 2.2, rear: 2.2, v: 0, slip: 0, nitro: 0 })); let sum = 0, max = 0, n = 0;
  for (let t = 0; t < T; t += 1 / 60) { cars.forEach((c, i) => { const r = Math.max(0, t - i * 0.15); c.z = -dist(r) - 2; c.v = VM * (1 - Math.exp(-r / TC)); c.slip = Math.max(0, 0.85 - r * 0.42); c.nitro = r > 5 && r < 7.5 ? 1 : 0; }); d.update(1 / 60, cars); sum += d.ms; max = Math.max(max, d.ms); n++; }
  return { avg: sum / n, max };
}

describe('loose objects', () => {
  it('lower tiers are smaller and never exceed 60 bodies', () => {
    const n = (['low', 'medium', 'high', 'ultra'] as const).map((l) => PRESETS[l].debris); expect(n[0]).toBe(0); for (let i = 1; i < 4; i++) expect(n[i]).toBeGreaterThanOrEqual(n[i - 1]); expect(n[3]).toBeLessThanOrEqual(60);
    for (const q of [36, 60]) for (const id of ['zurich', 'basel', 'bern', 'geneva', 'lausanne'] as const) { const l = layout(id, q); expect(l.length).toBeLessThanOrEqual(q); for (const o of l) expect(Math.abs(o.x)).toBeGreaterThan(LANE_GUARD + 0.2); }
  });
  for (const id of ['zurich', 'lausanne'] as const) it(`${id}: the wake moves them, the lanes stay clear, everything sleeps again`, async () => {
    const d = await make(id, 60); const p0 = d.positions().slice(); const cost = race(d), p1 = d.positions(); const moved = [0, 0, 0, 0], total = [0, 0, 0, 0], tip: number[] = []; let out = 0;
    d.items.forEach((it, i) => { const o = i * 7; total[it.k]++; if (Math.hypot(p1[o] - p0[o], p1[o + 2] - p0[o + 2]) > 0.05 || Math.abs(p1[o + 1] - p0[o + 1]) > 0.05) moved[it.k]++; if (it.k === Loose.Cone && 1 - 2 * (p1[o + 3] ** 2 + p1[o + 5] ** 2) < 0.6) tip.push(it.z); if (Math.abs(p1[o]) < LANE_GUARD - 0.05 || p1[o + 1] < -0.2) out++; expect(Number.isFinite(p1[o])).toBe(true); });
    console.log(id, 'moved', moved, 'of', total, 'cones over at', tip.join(' '), 'ms avg', cost.avg.toFixed(3), 'max', cost.max.toFixed(2), 'awake', d.awake);
    expect(out).toBe(0); expect(moved[Loose.Cup]).toBeGreaterThan(4); expect(moved[Loose.Litter]).toBeGreaterThan(12); expect(tip.length).toBeGreaterThan(3); expect(cost.avg).toBeLessThan(1);
    const idle: Blast[] = []; for (const c of [-2.2, 2.2]) idle.push({ on: true, x: c, z: -700, front: 2, rear: 2, v: 0, slip: 0, nitro: 0 }); for (let i = 0; i < 60 * 12; i++) d.update(1 / 60, idle); expect(d.awake).toBe(0);
    d.reset(); expect([...d.positions()]).toEqual([...p0]); d.dispose();
  });
  it('stands still when the wasm does not load', async () => { const d = new Debris('bern', 36, () => Promise.resolve(null)); await Promise.resolve(); race(d, 1); expect(d.ready).toBe(false); d.dispose(); });
});

describe('spectators', () => {
  it('strollers and front row never walk into each other', () => {
    const im = new THREE.InstancedMesh(new THREE.BufferGeometry(), undefined, 90), M = new THREE.Matrix4(); let s = 5; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 90; i++) im.setMatrixAt(i, M.makeRotationY(1).setPosition((i & 1 ? 1 : -1) * (8 + R() * 2), 0.14, 6 - R() * 66));
    const P = Array.from({ length: 90 }, (_, i) => { im.getMatrixAt(i, M); return { i, x: M.elements[12], z: M.elements[14] }; }), q = plan(P); expect(q.walk.length).toBeGreaterThan(1); expect(q.step.length).toBeGreaterThan(5);
    const w = new Walkers(im); for (let t = 0; t < 40; t += 1 / 30) { w.update(1 / 30, t > 30); if (t % 1 < 0.034) for (const a of q.walk) { im.getMatrixAt(a.i, M); const x = M.elements[12], z = M.elements[14]; expect(Math.abs(x)).toBeGreaterThan(7.6); for (const b of P) { if (b.i === a.i) continue; const N = new THREE.Matrix4(); im.getMatrixAt(b.i, N); expect(Math.hypot(N.elements[12] - x, N.elements[14] - z)).toBeGreaterThan(0.3); } } }
  });
});
