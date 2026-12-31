// @ts-expect-error the app has no node types
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { MOOD } from '../../src/render/moods';
import { Atmosphere, scatter } from '../../src/render/sky';
import { parse } from '../../src/render/terrain';

const CITIES = ['zurich', 'basel', 'bern', 'geneva', 'lausanne'] as const, env = new URL('../../public/assets/env/', import.meta.url);
const load = (id: string) => { const b = readFileSync(new URL(`terrain/${id}.bin`, env)); return parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); };

describe('terrain files', () => {
  for (const id of CITIES) it(id + ' is consistent, small and stays off the city', () => {
    const t = load(id), n = t.head.vertices; let faces = 0, down = 0;
    expect(t.head.indices).toBe(t.head.parts.reduce((s, p) => s + p.count, 0));
    for (const i of t.index) if (i >= n) throw new Error('index out of range');
    const hi = t.head.parts.filter((p) => p.lod === 'hi').reduce((s, p) => s + p.count / 3, 0), lo = t.head.parts.filter((p) => p.lod === 'lo').reduce((s, p) => s + p.count / 3, 0);
    expect(hi).toBeLessThan(36000); expect(lo).toBeLessThan(16000);
    // seen from above every triangle faces up, otherwise culling opens holes
    const P = (i: number) => [t.pos[i * 3], t.pos[i * 3 + 2]];
    for (let i = 0; i < t.index.length; i += 3) { const [a, b, c] = [P(t.index[i]), P(t.index[i + 1]), P(t.index[i + 2])]; faces++; if ((b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1]) < 0) down++; }
    expect(down / faces).toBe(0);
  });
});

describe('night sky', () => {
  it('air scatters more blue than red overhead and the twilight side is brighter', () => {
    const s: [number, number, number] = [0, Math.sin(-0.12), -Math.cos(-0.12)], up = scatter([0, 1, 0], s, 1.5), to = scatter([0, 0.05, -0.9987], s, 1.5), away = scatter([0, 0.05, 0.9987], s, 1.5);
    expect(up[2]).toBeGreaterThan(up[0]); expect(to[0]).toBeGreaterThan(away[0]);
  });
  for (const id of CITIES) it(id + ' keeps the brightness of its mood, haze grows with distance and is stronger in blue', () => {
    const M = MOOD[id], moon = new THREE.Vector3(...load(id).head.moon), a = new Atmosphere(M.air, moon, M.hor, M.zen), e = a.extinction, lum = (v: THREE.Vector3) => 0.2126 * v.x + 0.7152 * v.y + 0.0722 * v.z;
    expect(a.moon.distanceTo(moon)).toBe(0); expect(e.z).toBeGreaterThan(e.x); expect(e.x).toBeGreaterThan(0);
    let last = -1; for (const d of [100, 500, 1500, 3000]) { const h = 1 - Math.exp(-e.y * d); expect(h).toBeGreaterThan(last); last = h; }
    const mean = lum(a.ambient) / Math.PI; expect(mean).toBeGreaterThan(Math.min(lum(M.hor), lum(M.zen)) * 0.3); expect(mean).toBeLessThan(Math.max(lum(M.hor), lum(M.zen)) * 1.7);
  });
});

it('facade module maps hold six styles of 64 × 64 known modules', () => {
  const b = readFileSync(new URL('cities/facades.bin', env)); expect(b.length).toBe(6 * 4096); expect(Math.max(...b)).toBeLessThan(12);
});
