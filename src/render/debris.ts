/**
 * Loose trackside objects (cones, tyre stacks, cups, paper, leaves) moved by the air the cars push aside.
 * Jolt Physics (wasm, single thread) is loaded lazily; until it is ready, or when it fails, the objects simply stand still.
 * Only a picture: reads the car states, never writes them. A solid block over both lanes keeps every object at the road side.
 */
import * as THREE from 'three';
import type { default as JoltNS } from 'jolt-physics/wasm';
import { QUARTER_MILE, type TrackId } from '../core/types';
import { fullBarrier, isSite, portalAt } from './sites';
import { rng } from './gl/textures';
import { mat } from './gl/shared';
import { attrDefines, stdMaterial } from './gl/worldMaterials';
import { mergeGeos } from './trackside';

type JoltModule = Awaited<ReturnType<typeof JoltNS>>;
let lib: Promise<JoltModule | null> | null = null;
/** one wasm instance per session; null when the device cannot load it */
export function loadJolt(): Promise<JoltModule | null> {
  return (lib ??= Promise.all([import('jolt-physics/wasm'), import('jolt-physics/jolt-physics.wasm.wasm?url')])
    .then(([m, u]) => (m.default as unknown as (o: object) => Promise<JoltModule>)({ locateFile: () => u.default }))
    .catch((e) => { console.warn('jolt', e); return null; }));
}

export const enum Loose { Cone, Tyre, Cup, Litter }
/** mass kg, drag area m², height of the pressure point above the middle, linear / angular damping, gravity factor, friction, restitution */
const BODY = [
  { m: 1.0, a: 0.085, h: 0.14, ld: 0.08, ad: 0.9, g: 1, f: 0.55, r: 0.3 },
  { m: 4, a: 0.14, h: 0.06, ld: 0.05, ad: 0.5, g: 1, f: 0.5, r: 0.35 },
  { m: 0.03, a: 0.0042, h: 0.02, ld: 0.5, ad: 1.6, g: 0.8, f: 0.35, r: 0.4 },
  { m: 0.02, a: 0.006, h: 0.0, ld: 1.5, ad: 1.2, g: 0.32, f: 0.6, r: 0.05 },
] as const;
export interface Item { k: Loose; x: number; y: number; z: number; rot: number; tilt: number; s: number; c: number }
const CONE_H = 0.5, TYRE_R = 0.32, TYRE_W = 0.2, CUP_H = 0.12, KERB = 0.14, BAR_X = 7.12;
/** top of the barriers */
export const BAR_TOP = 1.0;
/** nothing may come to rest closer to the middle than this */
export const LANE_GUARD = 5.0;

/** deterministic list, the most visible objects first, so a lower tier is a prefix of a higher one */
export function layout(id: TrackId, n: number, distance = QUARTER_MILE): Item[] {
  const R = rng(402 + id.length * 7 + id.charCodeAt(0)), out: Item[][] = [[], [], [], []], site = isSite(id), kerb = id === 'airfield' ? 0 : KERB, bar = (z: number) => (isSite(id) ? fullBarrier(id, -z, distance) : id !== 'lausanne' || z < -196);
  const cone = (s: number, z: number) => out[Loose.Cone].push({ k: Loose.Cone, x: s * (5.95 + R() * 0.2), y: 0, z, rot: R() * 6.3, tilt: 0, s: 1, c: 0 });
  const stack = (s: number, z: number) => { for (let i = 0; i < 3; i++) out[Loose.Tyre].push({ k: Loose.Tyre, x: s * 6.12 + (R() - 0.5) * 0.05, y: TYRE_W * (i + 0.5), z: z + (R() - 0.5) * 0.05, rot: R() * 6.3, tilt: 0, s: 1, c: i === 1 && s > 0 ? 1 : 0 }); };
  const cup = (s: number, z: number, top: boolean) => { const b = top && bar(z); out[Loose.Cup].push({ k: Loose.Cup, x: s * (b ? BAR_X + (R() - 0.5) * 0.04 : 6.6 + R() * 0.08), y: (b ? BAR_TOP : KERB) + CUP_H / 2, z, rot: R() * 6.3, tilt: 0, s: 1, c: (R() * 3) | 0 }); };
  const litter = (s: number, z: number, leaf: boolean) => out[Loose.Litter].push({ k: Loose.Litter, x: s * (5.35 + R() * 1.05), y: 0.02, z, rot: R() * 6.3, tilt: 0, s: leaf ? 0.42 + R() * 0.2 : 0.8 + R() * 0.3, c: leaf ? 2 + ((R() * 3) | 0) : R() < 0.7 ? 0 : 1 });
  for (const [s, z] of [[-1, -3.5], [1, -3.5], [-1, -12], [1, -12], [-1, -21], [1, -21], [1, -398], [-1, -398], [1, -92], [-1, -150], [1, -210], [-1, -262], [1, -318], [-1, -356]]) cone(s, z);
  stack(1, -7.6); stack(-1, -16.5); stack(1, -404);
  for (const [s, z, t] of [[-1, 2.4, 1], [1, 1.2, 1], [1, -5.2, 0], [-1, -6.4, 1], [1, -10.5, 1], [-1, -9.2, 0], [1, -15, 1], [-1, -24, 1], [1, -60, 1], [-1, -118, 1], [1, -178, 1], [-1, -290, 1], [1, -372, 1]]) cup(s, z, !!t);
  for (const [s, z] of [[1, 0.5], [-1, -1.2], [1, -6], [-1, -8], [1, -14], [-1, -19], [1, -33], [-1, -48], [1, -76], [-1, -104], [1, -134], [-1, -166], [1, -196], [-1, -228], [1, -256], [-1, -284], [1, -306], [-1, -336], [1, -362], [-1, -386], [1, -46], [-1, -84], [1, -150], [-1, -212]]) litter(s, z + (R() - 0.5) * 2, out[Loose.Litter].length % 2 === 1);
  // share of each kind: 14 cones, 9 tyres, 13 cups, 24 litter = 60
  const cut = [Math.round(n * 14 / 60), Math.round(n * 9 / 60 / 3) * 3, Math.round(n * 13 / 60), Math.round(n * 24 / 60)]; const k = distance / QUARTER_MILE; if (k !== 1) for (const l of out) for (const it of l) if (it.z < -30) { it.z = -30 + (it.z + 30) * (distance - 30) / (QUARTER_MILE - 30); }   // spread over the distance that is raced
  if (site) for (const it of out[Loose.Cup]) if (Math.abs(it.x) > 6.5) { const b = Math.abs(it.x) > 6.9 && bar(it.z); it.x = Math.sign(it.x) * (b ? BAR_X : 6.64); it.y = (b ? BAR_TOP : kerb) + CUP_H / 2; }   // they were spread after the place was chosen
  return out.flatMap((l, i) => l.slice(0, cut[i]));
}

const C = (r: number, g: number, b: number) => new THREE.Vector3(r, g, b);
function coneGeo() { // rubber base, orange body with two reflective bands
  const H = CONE_H, orange = C(0.85, 0.11, 0.012), white = C(0.78, 0.78, 0.76), rr = (y: number) => 0.125 - 0.1 * (y / H), band = (a: number, b: number) => new THREE.CylinderGeometry(rr(b), rr(a), b - a, 8, 1, true).translate(0, (a + b) / 2, 0);
  const top = new THREE.CircleGeometry(rr(H), 5).rotateX(-Math.PI / 2).translate(0, H, 0), base = new THREE.CylinderGeometry(0.2, 0.225, 0.035, 4, 1).rotateY(Math.PI / 4).translate(0, 0.0175, 0);
  return mergeGeos([base, band(0.03, 0.17), band(0.17, 0.26), band(0.26, 0.33), band(0.33, 0.4), band(0.4, H), top], [C(0.035, 0.035, 0.038), orange, white, orange, white, orange, C(0.02, 0.01, 0.01)]);
}
function tyreGeo() { // closed profile turned around Y: tread, side walls, bead
  const h = TYRE_W / 2, p = [[0.19, -h * 0.55], [0.25, -h], [0.305, -h * 0.85], [TYRE_R, 0], [0.305, h * 0.85], [0.25, h], [0.19, h * 0.55]].map(([x, y]) => new THREE.Vector2(x, y));
  return mergeGeos([new THREE.LatheGeometry(p, 10)], [C(1, 1, 1)]);
}
function cupGeo() { return mergeGeos([new THREE.CylinderGeometry(0.046, 0.032, CUP_H, 7, 1, true), new THREE.CircleGeometry(0.032, 5).rotateX(Math.PI / 2).translate(0, -CUP_H / 2, 0)], [C(1, 1, 1), C(1, 1, 1)]); }
function litterGeo() { const g = new THREE.PlaneGeometry(0.21, 0.29, 2, 1).rotateX(-Math.PI / 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, 0.012 + Math.abs(p.getX(i)) * 0.32); g.computeVertexNormals(); return mergeGeos([g], [C(1, 1, 1)]); }
const TINT: [number, number, number][][] = [[[1, 1, 1]], [[0.03, 0.03, 0.033], [0.5, 0.49, 0.47]], [[0.72, 0.71, 0.68], [0.6, 0.03, 0.03], [0.05, 0.16, 0.55]], [[0.62, 0.61, 0.57], [0.6, 0.42, 0.1], [0.42, 0.2, 0.03], [0.5, 0.3, 0.04], [0.24, 0.09, 0.02]]];

/** what the blast needs to know about a car */
export interface Blast { on: boolean; x: number; z: number; front: number; rear: number; v: number; slip: number; nitro: number }

/** rigid bodies of one track */
class World {
  private j; private bi; private ids: InstanceType<JoltModule['BodyID']>[] = []; private p; private q; private f; private at; private zero; private refs: { Release(): void }[] = []; private pp = 0; private pq = 0; private pf = 0; private pa = 0;
  constructor(private J: JoltModule, private items: Item[], id: TrackId, distance: number) {
    const s = new J.JoltSettings(); s.mMaxBodies = 128; s.mMaxBodyPairs = 1024; s.mMaxContactConstraints = 512; s.mMaxWorkerThreads = 0;
    // layer 0 static, 1 moving; static never tests static
    const o = new J.ObjectLayerPairFilterTable(2); o.EnableCollision(0, 1); o.EnableCollision(1, 1); const b0 = new J.BroadPhaseLayer(0), b1 = new J.BroadPhaseLayer(1), bp = new J.BroadPhaseLayerInterfaceTable(2, 2); bp.MapObjectToBroadPhaseLayer(0, b0); bp.MapObjectToBroadPhaseLayer(1, b1); J.destroy(b0); J.destroy(b1);
    s.mObjectLayerPairFilter = o; s.mBroadPhaseLayerInterface = bp; s.mObjectVsBroadPhaseLayerFilter = new J.ObjectVsBroadPhaseLayerFilterTable(bp, 2, o, 2);
    this.j = new J.JoltInterface(s); J.destroy(s); this.bi = this.j.GetPhysicsSystem().GetBodyInterface();
    this.p = new J.RVec3(0, 0, 0); this.q = new J.Quat(0, 0, 0, 1); this.f = new J.Vec3(0, 0, 0); this.at = new J.RVec3(0, 0, 0); this.zero = new J.Vec3(0, 0, 0); this.pp = J.getPointer(this.p) >> 2; this.pq = J.getPointer(this.q) >> 2; this.pf = J.getPointer(this.f) >> 2; this.pa = J.getPointer(this.at) >> 2;
    const wall = (x0: number, x1: number, y0: number, y1: number, z0 = Math.min(-760, -distance - 300), z1 = 60) => {
      this.f.Set((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2); const h = new J.BoxShape(this.f, 0.01); this.at.Set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); this.q.Set(0, 0, 0, 1);
      const c = new J.BodyCreationSettings(h, this.at, this.q, J.EMotionType_Static, 0); c.mFriction = 0.6; this.bi.CreateAndAddBody(c, J.EActivation_DontActivate); J.destroy(c);
    };
    wall(-40, 40, -2, 0); wall(-LANE_GUARD, LANE_GUARD, 0, 6); const tun = id === 'lausanne', zb = tun ? -194 : 24, kerb = id === 'airfield' ? 0 : KERB;
    for (const d of [-1, 1]) { const w = (a: number, b: number, y0: number, y1: number, z0?: number, z1?: number) => (d > 0 ? wall(a, b, y0, y1, z0, z1) : wall(-b, -a, y0, y1, z0, z1)); w(6.5, 20, -1, kerb); const ze = Math.min(-480, -distance - 78); if (id === 'tunnel') { const m = -portalAt(distance) - 6; for (const [a, b] of [[-41, 18], [ze, m]]) { w(6.82, 7.42, 0.1, 0.47, a, b); w(7.02, 7.22, 0.4, BAR_TOP, a, b); } w(7.6, 9, 0, 6, m, 60); } else { w(6.82, 7.42, 0.1, 0.47, ze, zb); w(7.02, 7.22, 0.4, BAR_TOP, ze, zb); } if (tun) w(7.7, 9, 0, 6, -190, 60); }
    // rings of n corners (radius, height); few corners, so nothing rolls for ever
    const hull = (n: number, rings: number[][], cr: number) => { const h = new J.ConvexHullShapeSettings(); for (const [r, y] of rings) for (let i = 0; i < n; i++) { const a = (i + 0.5) / n * Math.PI * 2; this.f.Set(Math.cos(a) * r, y, Math.sin(a) * r); h.mPoints.push_back(this.f); } h.mMaxConvexRadius = cr; const res = h.Create(), s = res.Get(); s.AddRef(); res.Clear(); J.destroy(h); return s; };
    const cone = hull(4, [[0.225, 0], [0.215, 0.035], [0.03, CONE_H]], 0.01), cup = hull(6, [[0.033, -CUP_H / 2], [0.046, CUP_H / 2]], 0.004); this.f.Set(0.1, 0.012, 0.14); const paper = new J.BoxShape(this.f, 0.006); this.f.Set(0.05, 0.012, 0.07); const leaf = new J.BoxShape(this.f, 0.006);
    const tyre = new J.CylinderShape(TYRE_W / 2, TYRE_R, 0.02); for (const x of [paper, leaf, tyre]) x.AddRef(); this.refs.push(cone, paper, leaf, tyre, cup);
    for (const it of items) {
      const B = BODY[it.k]; this.place(it); const shape = it.k === Loose.Cone ? cone : it.k === Loose.Tyre ? tyre : it.k === Loose.Cup ? cup : it.s < 0.7 ? leaf : paper;
      const c = new J.BodyCreationSettings(shape, this.at, this.q, J.EMotionType_Dynamic, 1); c.mFriction = B.f; c.mRestitution = B.r; c.mLinearDamping = B.ld; c.mAngularDamping = B.ad; c.mGravityFactor = B.g; c.mMaxLinearVelocity = 30; c.mMaxAngularVelocity = 25;
      c.mOverrideMassProperties = J.EOverrideMassProperties_CalculateInertia; c.mMassPropertiesOverride.mMass = B.m; if (it.k >= Loose.Cup) c.mMotionQuality = J.EMotionQuality_LinearCast;
      const bid = this.bi.CreateAndAddBody(c, J.EActivation_DontActivate), own = new J.BodyID(bid.GetIndexAndSequenceNumber()); this.ids.push(own); J.destroy(c);
    }
  }
  private place(it: Item) { const h = it.rot / 2; this.at.Set(it.x, it.y, it.z); this.q.Set(0, Math.sin(h), 0, Math.cos(h)); }
  reset() { this.items.forEach((it, i) => { this.place(it); this.bi.SetPositionRotationAndVelocity(this.ids[i], this.at, this.q, this.zero, this.zero); this.bi.DeactivateBody(this.ids[i]); }); }
  get active() { return this.j.GetPhysicsSystem().GetNumActiveBodies(this.J.EBodyType_RigidBody); }
  isActive(i: number) { return this.bi.IsActive(this.ids[i]); }
  /** force x y z and pressure point x y z for push(); a buffer, because number arguments would be boxed on every call */
  arg = new Float32Array(6);
  /** applies arg; wakes the body */
  push(i: number) { const h = this.J.HEAPF32, a = this.arg; for (let k = 0; k < 3; k++) { h[this.pf + k] = a[k]; h[this.pa + k] = a[k + 3]; } this.bi.AddForce(this.ids[i], this.f, this.at, this.J.EActivation_Activate); }
  step(dt: number) { this.j.Step(dt, 1); }
  /** runs every code path once while the loading screen is up, then restores the start position */
  warm() { for (let i = 0; i < this.items.length; i++) { const t = this.items[i], a = this.arg; a[0] = a[2] = 0; a[1] = BODY[t.k].m * 60; a[3] = t.x; a[4] = t.y + 0.05; a[5] = t.z; this.push(i); } for (let i = 0; i < 24; i++) this.step(1 / 60); this.reset(); this.step(1 / 60); this.reset(); }
  /** position and rotation into d[o…o+6], speed into v[i*3…] */
  read(i: number, d: Float32Array, v: Float32Array) {
    this.bi.GetPositionAndRotation(this.ids[i], this.p, this.q); const o = i * 7, l = this.bi.GetLinearVelocity(this.ids[i]), h = this.J.HEAPF32, a = this.pp, b = this.pq, c = this.J.getPointer(l) >> 2;
    for (let k = 0; k < 3; k++) { d[o + k] = h[a + k]; v[i * 3 + k] = h[c + k]; } for (let k = 0; k < 4; k++) d[o + 3 + k] = h[b + k];   // straight from the wasm memory: getters would leave a boxed number each
  }
  dispose() { for (const i of this.ids) { this.bi.RemoveBody(i); this.bi.DestroyBody(i); this.J.destroy(i); } for (const r of this.refs) r.Release(); for (const x of [this.p, this.q, this.f, this.at, this.zero]) this.J.destroy(x); this.J.destroy(this.j); }
}

const H = 1 / 60;
export class Debris {
  group = new THREE.Group(); items: Item[]; ready = false; /** settles when the physics runs or has failed */ loaded: Promise<void>; /** time of the last update in ms */ ms = 0; triangles = 0;
  private w: World | null = null; private dead = false; private n = new Float64Array([0, 1]);  /* time not yet simulated, random seed */ private d: Float32Array; private v: Float32Array; private mesh: THREE.InstancedMesh[] = []; private slot: Uint8Array; private blob: THREE.InstancedMesh;
  private M = new THREE.Matrix4(); private P = new THREE.Vector3(); private Q = new THREE.Quaternion(); private S = new THREE.Vector3();
  constructor(id: TrackId, n: number, load: () => Promise<JoltModule | null> = loadJolt, distance = QUARTER_MILE) {
    const it = (this.items = layout(id, n, distance)); this.d = new Float32Array(it.length * 7); this.v = new Float32Array(it.length * 3); this.slot = new Uint8Array(it.length); const col = new THREE.Color();
    const geo = [coneGeo, tyreGeo, cupGeo, litterGeo], rough = [0.55, 0.9, 0.35, 0.85];
    for (let k = 0; k < 4; k++) {
      const list = it.filter((x) => x.k === k), g = geo[k](), m = new THREE.InstancedMesh(g, stdMaterial({ rough: rough[k], two: k !== Loose.Cone, sss: k === Loose.Litter ? 0.5 : 0, name: 'loose' }, attrDefines(g)), list.length);
      m.frustumCulled = false; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.name = 'loose'; list.forEach((x, i) => { const t = TINT[k][x.c]; m.setColorAt(i, col.setRGB(t[0], t[1], t[2])); this.slot[it.indexOf(x)] = i; }); this.mesh.push(m); this.group.add(m); this.triangles += g.attributes.position.count / 3 * list.length;
    }
    // soft contact shadows, one quad per object
    const b = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2); this.blob = new THREE.InstancedMesh(b, mat({ name: 'looseShadow', blend: 'premul', offset: -2, vs: `varying vec2 vQ; varying float vA; void main(){ vQ=position.xz; vA=instanceMatrix[1][1]; mat4 m=instanceMatrix; m[1][1]=1.; gl_Position=projectionMatrix*viewMatrix*modelMatrix*m*vec4(position,1.); }`, fs: `varying vec2 vQ; varying float vA; void main(){ float r=dot(vQ,vQ); gl_FragColor=vec4(0.,0.,0.,vA*smoothstep(1.,.12,r)); }` }), it.length);
    this.blob.frustumCulled = false; this.blob.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.blob.renderOrder = 1; this.group.add(this.blob); this.triangles += it.length * 2;
    this.home(); this.loaded = load().then((J) => { if (!J || this.dead) return; try { this.w = new World(J, this.items, id, distance); this.w.warm(); this.ready = true; } catch (e) { console.warn('jolt', e); } });
  }
  private home() { this.items.forEach((it, i) => { const h = it.rot / 2; this.d.set([it.x, it.y, it.z, 0, Math.sin(h), 0, Math.cos(h)], i * 7); this.write(i); }); this.v.fill(0); this.flush(); }
  reset() { this.w?.reset(); this.n[0] = 0; this.home(); }
  private write(i: number) {
    const it = this.items[i], d = this.d, o = i * 7, y = d[o + 1], s = this.slot[i]; this.P.set(d[o], y, d[o + 2]); this.Q.set(d[o + 3], d[o + 4], d[o + 5], d[o + 6]); this.M.compose(this.P, this.Q, this.S.setScalar(it.s)); this.mesh[it.k].setMatrixAt(s, this.M);
    const ax = Math.abs(d[o]), gy = ax > 7.02 && ax < 7.22 && y > BAR_TOP - 0.05 ? BAR_TOP : ax > 6.5 ? KERB : 0, r = it.k === Loose.Cone ? 0.27 : it.k === Loose.Tyre ? 0.46 : it.k === Loose.Cup ? 0.075 : 0.17 * it.s, a = (it.k === Loose.Litter ? 0.5 : 0.8) * Math.max(0, 1 - (y - gy) * (it.k === Loose.Tyre ? 1.6 : 1.1)), e = this.M.elements;
    e.fill(0); e[0] = e[10] = r; e[5] = a; e[12] = d[o]; e[13] = gy + 0.006; e[14] = d[o + 2]; e[15] = 1; this.blob.setMatrixAt(i, this.M);
  }
  private flush() { for (const m of this.mesh) m.instanceMatrix.needsUpdate = true; this.blob.instanceMatrix.needsUpdate = true; }
  private rnd() { this.n[1] = (this.n[1] * 16807) % 2147483647; return this.n[1] / 2147483647; }
  /** air speed at an object from both cars → drag force. About twice as strong as real air, otherwise nothing heavier than paper would react */
  private blow(cars: readonly Blast[]): boolean {
    let any = false; const n = this.items.length, d = this.d, v = this.v;
    for (let i = 0; i < n; i++) {
      const o = i * 7, x = d[o], y = d[o + 1], z = d[o + 2], B = BODY[this.items[i].k]; let ux = 0, uy = 0, uz = 0;
      for (let c = 0; c < 2; c++) {
        const b = cars[c]; if (!b.on) continue; const dz = z - b.z; if (dz < -b.front - 4 || dz > b.rear + 16) continue;
        const l = Math.abs(x - b.x), out = x > b.x ? 1 : -1, near = Math.exp(-Math.max(0, l - 2.6) * 0.24), low = 1 / (1 + Math.max(0, y - 1.2) * 0.8);
        if (b.v > 5) {
          const q = (dz + b.front * 0.6) / 1.9, bow = Math.exp(-q * q), t = dz - b.rear * 0.6, wake = t > 0 ? Math.exp(-t * 0.17) * Math.min(1, t) : 0, k = (b.v + 12 * Math.min(1, b.v / 10) + 12 * Math.min(1, b.slip)) * near * low * (1 + 0.45 * b.nitro);
          ux += out * k * (0.58 * bow - 0.08 * wake); uz -= k * 0.36 * wake; uy += k * (0.10 * bow + 0.12 * wake * (this.rnd() - 0.25));
        }
        // burnout, launch and nitro blow straight back
        const j = dz - b.rear; if (j > 0 && j < 12) { const k = (Math.min(1, b.slip) * 11 + b.nitro * 16) * Math.exp(-l * l * 0.045 - j * 0.12); uz += k; ux += out * k * 0.4; uy += k * 0.12 * this.rnd(); }
      }
      if (ux * ux + uy * uy + uz * uz < 6) continue;
      ux -= v[i * 3]; uy -= v[i * 3 + 1]; uz -= v[i * 3 + 2]; const u = Math.sqrt(ux * ux + uy * uy + uz * uz), f = Math.min(0.6 * B.a * u, 0.45 * B.m / H); // never faster than the air
      if (f * u < B.m * B.f * B.g * 4 && !this.w!.isActive(i)) continue; // held by friction
      const s = this.items[i].k === Loose.Litter ? 0.05 : 0.02; const a = this.w!.arg; a[0] = ux * f; a[1] = uy * f; a[2] = uz * f; a[3] = x + (this.rnd() - 0.5) * s; a[4] = y + (this.items[i].k === Loose.Cone ? 0.22 : 0) + B.h; a[5] = z + (this.rnd() - 0.5) * s; this.w!.push(i); any = true;
    }
    return any;
  }
  update(dt: number, cars: readonly Blast[]) {
    if (!this.w) return; const t0 = performance.now(); this.n[0] = Math.min(this.n[0] + dt, 3 * H); let moved = false;
    while (this.n[0] >= H * 0.999) { this.n[0] -= H; const p = this.blow(cars); if (!p && this.w.active === 0) continue; this.w.step(H); moved = true; for (let i = 0; i < this.items.length; i++) if (this.w.isActive(i)) this.w.read(i, this.d, this.v); }
    if (moved) { for (let i = 0; i < this.items.length; i++) if (this.w.isActive(i)) this.write(i); this.flush(); } this.ms = performance.now() - t0;
  }
  get awake() { return this.w?.active ?? 0; }
  positions() { return this.d; }
  dispose() { this.dead = true; this.w?.dispose(); this.w = null; for (const m of [...this.mesh, this.blob]) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); m.dispose(); } this.group.removeFromParent(); }
}
