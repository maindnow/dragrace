/**
 * A few of the spectators move: some stroll behind the barrier, some step up to it when the countdown starts.
 * Their paths are fixed when the track is built (free gaps between the standing people), so no navigation mesh is needed.
 * Legs do not swing: from every race camera they are hidden by the barrier.
 */
import * as THREE from 'three';

const LINE = 7.74, EDGE = 8.0, SPEED = 0.95;
interface Walk { i: number; x: number; y: number; z: number; yaw: number; s: number; z0: number; z1: number; pos: number; dir: number; wait: number; heading: number; ph: number }
interface Step { i: number; x: number; y: number; z: number; yaw: number; s: number; to: number; k: number; delay: number }
export interface Person { i: number; x: number; z: number }

/** picks strollers with a free lane along the barrier and people from the back rows with a free place at the front */
export function plan(P: Person[], zNear = 8, zFar = -62): { walk: { i: number; side: number; z0: number; z1: number }[]; step: { i: number; side: number }[] } {
  const walk: { i: number; side: number; z0: number; z1: number }[] = [], step: { i: number; side: number }[] = [], used = new Set<number>();
  for (const side of [-1, 1]) {
    const S = P.filter((p) => p.x * side > 0 && p.z < zNear && p.z > zFar), front = S.filter((p) => Math.abs(p.x) < 8.25).map((p) => p.z).sort((a, b) => b - a), cut = [zNear, ...front, zFar], gaps: [number, number][] = [];
    for (let i = 1; i < cut.length; i++) if (cut[i - 1] - cut[i] > 4.5) gaps.push([cut[i - 1] - 0.7, cut[i] + 0.7]);
    gaps.sort((a, b) => (b[0] - b[1]) - (a[0] - a[1])); const lanes = gaps.slice(0, 3);
    for (const [z0, z1] of lanes) { const c = S.filter((p) => !used.has(p.i) && Math.abs(p.x) >= 8.25 && p.z < z0 && p.z > z1).sort((a, b) => Math.abs(b.x) - Math.abs(a.x))[0]; if (c) { used.add(c.i); walk.push({ i: c.i, side, z0, z1 }); } }
    const taken = [...front]; let n = 0;
    for (const p of S) { if (n >= 6 || used.has(p.i) || Math.abs(p.x) < 8.6 || lanes.some(([a, b]) => p.z < a + 0.4 && p.z > b - 0.4) || taken.some((z) => Math.abs(z - p.z) < 0.5)) continue; used.add(p.i); taken.push(p.z); step.push({ i: p.i, side }); n++; }
  }
  return { walk, step };
}

export class Walkers {
  private walk: Walk[] = []; private step: Step[] = []; private M = new THREE.Matrix4(); private P = new THREE.Vector3(); private Q = new THREE.Quaternion(); private S = new THREE.Vector3(); private Y = new THREE.Vector3(0, 1, 0); private t = 0;
  constructor(private im: THREE.InstancedMesh) {
    const L: Person[] = [], e = new THREE.Euler(), at = (i: number) => { im.getMatrixAt(i, this.M); this.M.decompose(this.P, this.Q, this.S); e.setFromQuaternion(this.Q, 'YXZ'); return { i, x: this.P.x, y: this.P.y, z: this.P.z, yaw: e.y, s: this.S.x }; };
    for (let i = 0; i < im.count; i++) { const p = at(i); if (p.y < 0.5) L.push(p); } const { walk, step } = plan(L);
    for (const w of walk) { const p = at(w.i); this.walk.push({ ...p, x: w.side * LINE, yaw: -w.side * Math.PI / 2, z0: w.z0, z1: w.z1, pos: (w.z0 + w.z1) / 2, dir: w.i & 1 ? 1 : -1, wait: 0, heading: 0, ph: w.i }); }
    for (const w of step) { const p = at(w.i); this.step.push({ ...p, to: w.side * (EDGE + (w.i % 5) * 0.02), k: 0, delay: (w.i % 7) * 0.22 }); }
    im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.reset();
  }
  get count() { return this.walk.length + this.step.length; }
  reset() { for (const s of this.step) s.k = -s.delay; this.t = 0; this.update(0, false); }
  /** watch: everybody turns to the lanes, the back rows step forward */
  update(dt: number, watch: boolean) {
    this.t += dt; const turn = Math.min(1, dt * 5);
    for (const w of this.walk) {
      let gait = 0, want = w.yaw;
      if (!watch) { if (w.wait > 0) w.wait -= dt; else { gait = 1; w.pos += w.dir * SPEED * dt; want = w.dir > 0 ? 0 : Math.PI; if (w.pos > w.z0 || w.pos < w.z1) { w.pos = Math.min(w.z0, Math.max(w.z1, w.pos)); w.dir = -w.dir; w.wait = 1.2 + (w.i % 4) * 0.6; } } }
      let d = want - w.heading; d -= Math.round(d / (2 * Math.PI)) * 2 * Math.PI; w.heading += d * (dt ? turn : 1); const f = this.t * 6 + w.ph;
      this.put(w.i, w.x + Math.sin(f) * 0.018 * gait, w.y + Math.abs(Math.cos(f)) * 0.03 * gait, w.pos, w.heading + Math.sin(f) * 0.07 * gait, w.s);
    }
    for (const s of this.step) {
      const len = Math.abs(s.to - s.x); if (watch && s.k < 1) s.k = Math.min(1, s.k + dt * 1.25 / len); const k = Math.max(0, s.k), q = k * k * (3 - 2 * k), move = k > 0 && k < 1 ? 1 : 0, f = this.t * 9 + s.i;
      this.put(s.i, s.x + (s.to - s.x) * q, s.y + Math.abs(Math.cos(f)) * 0.03 * move, s.z, s.yaw + (Math.sign(-s.x) * Math.PI / 2 - s.yaw) * q, s.s);
    }
    this.im.instanceMatrix.needsUpdate = true;
  }
  private put(i: number, x: number, y: number, z: number, yaw: number, s: number) { this.M.compose(this.P.set(x, y, z), this.Q.setFromAxisAngle(this.Y, yaw), this.S.setScalar(s)); this.im.setMatrixAt(i, this.M); }
}
