/**
 * CarRig: merges a car GLB into 3 draw calls (paint / opaque palette / glass) + 2–3 instanced wheel draws,
 * applies CarVisual live and animates wheels, suspension, lights.
 */
import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { CarState, CarVisual, PartSlot } from '../core/types';
import type { Assets } from './assets';
import { applyVisual, BARN, createCarMaterials, ID, type CarMaterials, type CarTextures } from './gl/carMaterials';
import { BLACK, G, L_BAKE, L_MAIN, L_REFLECT, L_SHADOW, lin, mat } from './gl/shared';
import { plateTexture, vinylTexture } from './gl/textures';

const MATERIAL_IDS: Record<string, number> = {
  Trim: ID.Trim, Gloss: ID.Gloss, Chrome: ID.Chrome, Carbon: ID.Carbon, Interior: ID.Interior, InteriorAccent: ID.InteriorAccent, Underbody: ID.Underbody, Grille: ID.Grille,
  HeadlightEmit: ID.HeadlightEmit, TailEmit: ID.TailEmit, SignalEmit: ID.SignalEmit, Rim: ID.Rim, RimDark: ID.RimDark, Caliper: ID.Caliper, Tire: ID.Tire, Disc: ID.Disc,
  GlassDark: ID.GlassDark, Plate: ID.Plate, Glass: ID.Glass, HeadlightGlass: ID.HeadlightGlass, TailGlass: ID.TailGlass,
  // development stand-in (Khronos CarConcept)
  Mechanical: ID.Underbody, 'Interior 1': ID.Interior, 'Interior 2': ID.Interior, 'Interior 3 Carmine': ID.InteriorAccent, Floormat: ID.Interior, Hardware: ID.Chrome, Dashboard: ID.Interior,
  License: ID.Plate, Signallight: ID.SignalEmit, Brakelight: ID.TailEmit, Headlight: ID.HeadlightEmit, Mirror: ID.Chrome, 'Panel Sides': ID.Interior,
};
/** rim 0 = the wheel the car came with; 8..12 exist only as stock wheels */
const STOCK_RIM: Partial<Record<CarVisual['carId'], number>> = {
  hibana: 8, kagero: 8, yamori: 0, akatombo: 5, kumotori: 0, amagumo: 11, stormjaw: 10, gravelhorn: 10, duskrider: 11, vexhammer: 12,
  tsumuji: 3, oboro: 7, coldharrow: 9, slagrunner: 10,
  gallowmane: 10, bramblefang: 10, nightrasp: 12, yoarashi: 3, tetsuarashi: 7,
};
/** wheels of an old car: `extras.era` of the node wheel_FL in the car file. Only for its own wheels, a bought rim (rim.id > 0) gets a modern tyre and disc brakes */
interface Era {
  /** rim in wheels.glb, 13 and up */ rim?: number;
  /** rim radius / tyre radius at rim size 0 (modern cars 0.745) */ rimK?: number;
  /** white band on the outer side wall, from … to as share of the tyre radius */ white?: [number, number];
  /** rounded cross-ply tyre with a high side wall */ tall?: boolean;
  /** drum brakes instead of disc and caliper */ drum?: boolean;
  /** rim colour is enamel, not metal */ enamel?: boolean;
  /** wheels stand outside the body (hot rod): they count for the width of the car */ open?: boolean;
  /** neon tubes under the car: half distance, height, z from, z to */ neon?: [number, number, number, number];
}
const rimOf = (v: CarVisual, e?: Era | null): number => (v.rim.id === 0 ? e?.rim ?? STOCK_RIM[v.carId] ?? 0 : v.rim.id);
type Bucket = 'paint' | 'opaque' | 'glass';
interface Piece { geo: THREE.BufferGeometry; m: THREE.Matrix4; id: number }

const _v = new THREE.Vector3(), _n = new THREE.Vector3(), _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _s = new THREE.Vector3(), _nm = new THREE.Matrix3();
const WEAK = new THREE.Vector3(1, 0.72, 0.38), WEAK4 = new THREE.Vector4(1, 0.72, 0.38, 1);
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);

/** place of every vertex inside its own lamp (0..1 in x and y): a lamp is a connected piece of the mesh. The shader draws core, cells and depth with it */
function lampUV(geo: THREE.BufferGeometry, pos: Float32Array, am: Uint8Array, s: number, n: number) {
  const up = new Int32Array(n).map((_, i) => i), root = (i: number) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, at = new Map<string, number>();
  for (let i = 0; i < n; i++) { const k = [0, 1, 2].map((a) => Math.round(pos[(s + i) * 3 + a] * 2000)).join(); const o = at.get(k); if (o === undefined) at.set(k, i); else up[root(i)] = root(o); }
  const I = geo.index; for (let i = 0; i < (I ? I.count : n); i += 3) { const a = root(I ? I.getX(i) : i); up[root(I ? I.getX(i + 1) : i + 1)] = a; up[root(I ? I.getX(i + 2) : i + 2)] = a; }
  const box = new Map<number, number[]>(); for (let i = 0; i < n; i++) { const r = root(i), b = box.get(r) ?? [9, -9, 9, -9], x = pos[(s + i) * 3], y = pos[(s + i) * 3 + 1]; b[0] = Math.min(b[0], x); b[1] = Math.max(b[1], x); b[2] = Math.min(b[2], y); b[3] = Math.max(b[3], y); box.set(r, b); }
  for (let i = 0; i < n; i++) { const b = box.get(root(i))!; am[(s + i) * 4 + 2] = 255 * (pos[(s + i) * 3] - b[0]) / Math.max(b[1] - b[0], 1e-4); am[(s + i) * 4 + 3] = 255 * (pos[(s + i) * 3 + 1] - b[2]) / Math.max(b[3] - b[2], 1e-4); }
}

/** merge pieces into one compact geometry: float pos, int16 normal, u8×4 (id, ao, u, v) */
function merge(ps: Piece[]): THREE.BufferGeometry {
  let nv = 0, ni = 0;
  for (const p of ps) { const c = p.geo.attributes.position.count; nv += c; ni += p.geo.index ? p.geo.index.count : c; }
  const pos = new Float32Array(nv * 3), nor = new Int16Array(nv * 4), am = new Uint8Array(nv * 4), idx = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni);
  let v = 0, k = 0;
  for (const p of ps) {
    const P = p.geo.attributes.position, N = p.geo.attributes.normal, A = p.geo.attributes._ao, I = p.geo.index, flip = p.m.determinant() < 0;
    _nm.getNormalMatrix(p.m); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; const s = v;
    for (let i = 0; i < P.count; i++, v++) {
      _v.fromBufferAttribute(P, i).applyMatrix4(p.m); pos[v * 3] = _v.x; pos[v * 3 + 1] = _v.y; pos[v * 3 + 2] = _v.z;
      if (N) _n.fromBufferAttribute(N, i).applyMatrix3(_nm).normalize(); else _n.set(0, 1, 0);
      nor[v * 4] = _n.x * 32767; nor[v * 4 + 1] = _n.y * 32767; nor[v * 4 + 2] = _n.z * 32767;
      am[v * 4] = p.id; am[v * 4 + 1] = A ? Math.max(0, Math.min(255, A.getX(i) * 255)) : 255;
      x0 = Math.min(x0, _v.x); x1 = Math.max(x1, _v.x); y0 = Math.min(y0, _v.y); y1 = Math.max(y1, _v.y);
    }
    if (p.id === ID.Plate) for (let i = s; i < v; i++) { const u = (pos[i * 3] - x0) / Math.max(x1 - x0, 1e-4); am[i * 4 + 2] = 255 * (nor[i * 4 + 2] < 0 ? 1 - u : u); /* front plate reads from the front */ am[i * 4 + 3] = 255 * (pos[i * 3 + 1] - y0) / Math.max(y1 - y0, 1e-4); }
    if ((p.id === ID.HeadlightEmit || p.id === ID.TailEmit || p.id === ID.SignalEmit)) lampUV(p.geo, pos, am, s, P.count);
    const c = I ? I.count : P.count;
    for (let i = 0; i < c; i += 3) { const a = I ? I.getX(i) : i, b = I ? I.getX(i + 1) : i + 1, d = I ? I.getX(i + 2) : i + 2; idx[k++] = s + a; idx[k++] = s + (flip ? d : b); idx[k++] = s + (flip ? b : d); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 4, true)); g.setAttribute('aMat', new THREE.BufferAttribute(am, 4));
  g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); return g;
}

interface Parsed { front: THREE.Matrix4; nodes: Record<string, THREE.Vector3>; wheel: { r: number; w: number; pos: THREE.Vector3 }[]; pieces: { slot: PartSlot | null; n: number; p: Piece }[]; foreign: boolean; era: Era | null }
const parsedCache = new WeakMap<GLTF, Parsed>();

/**
 * Windscreen and rear window are modelled as opaque GlassDark with a sheet of the cabin lining right behind them, although seats, wheel and dash exist.
 * Full model only: the panes become real glass and the lining behind them is cut out. Models with real `Glass` screens are left alone.
 */
function openScreens(pieces: Parsed['pieces']) {
  const panes = pieces.filter((q) => q.p.id === ID.GlassDark), G: number[] = [];
  const at = (p: Piece, i: number) => _v.fromBufferAttribute(p.geo.attributes.position as THREE.BufferAttribute, i).applyMatrix4(p.m);
  for (const { p } of panes) { _nm.getNormalMatrix(p.m); for (let i = 0; i < p.geo.attributes.position.count; i++) { at(p, i); _n.fromBufferAttribute(p.geo.attributes.normal as THREE.BufferAttribute, i).applyMatrix3(_nm).normalize(); G.push(_v.x, _v.y, _v.z, _n.x, _n.y, _n.z); } p.id = ID.Glass; }
  if (!G.length) return; let y0 = 9; for (let i = 1; i < G.length; i += 6) y0 = Math.min(y0, G[i]);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), N = new THREE.Vector3(), near = (v: THREE.Vector3) => { for (let i = 0; i < G.length; i += 6) { const x = v.x - G[i], y = v.y - G[i + 1], z = v.z - G[i + 2]; if (x * x + y * y + z * z < 0.0036 && Math.abs(N.x * G[i + 3] + N.y * G[i + 4] + N.z * G[i + 5]) > 0.8) return true; } return false; };
  for (const { p } of pieces) {
    const I = p.geo.index; if (p.id !== ID.Interior || !I) continue; const keep: number[] = [];
    for (let i = 0; i < I.count; i += 3) {
      const k = [I.getX(i), I.getX(i + 1), I.getX(i + 2)]; a.copy(at(p, k[0])); b.copy(at(p, k[1])); c.copy(at(p, k[2]));
      if (Math.max(a.y, b.y, c.y) > y0) { N.copy(b).sub(a).cross(_v.copy(c).sub(a)).normalize(); if (near(a) || near(b) || near(c) || near(_v.copy(a).add(b).add(c).divideScalar(3))) continue; }
      keep.push(...k);
    }
    if (keep.length < I.count) { const g = new THREE.BufferGeometry(); for (const n in p.geo.attributes) g.setAttribute(n, p.geo.attributes[n]); g.setIndex(keep); p.geo = g; }
  }
}
function parseCar(g: GLTF, full = false): Parsed {
  const hit = parsedCache.get(g); if (hit) return hit;
  const root = g.scene; root.updateMatrixWorld(true);
  const foreign = !root.getObjectByName('wheel_FL') && !root.getObjectByName('body') && !!root.getObjectByName('WheelFrontL');
  const fix = foreign ? new THREE.Matrix4().makeRotationY(Math.PI) : new THREE.Matrix4();
  const out: Parsed = { front: fix, nodes: {}, wheel: [], pieces: [], foreign, era: (root.getObjectByName('wheel_FL')?.userData.era as Era) ?? null };
  const isWheel = (o: THREE.Object3D | null): boolean => !!o && (/^Wheel(Front|Rear)/.test(o.name) || isWheel(o.parent));
  const slotOf = (o: THREE.Object3D | null): [PartSlot, number] | null => { for (; o; o = o.parent) { const m = /^part_(bumperF|bumperR|skirt|hood|spoiler|wide)_(\d)/.exec(o.name); if (m) return [m[1] as PartSlot, +m[2]]; } return null; };
  root.traverse((o) => {
    if (/^(exhaust|headlight|taillight)_[LR]|^plate_R|^driver_head/.test(o.name)) out.nodes[o.name] = o.getWorldPosition(new THREE.Vector3()).applyMatrix4(fix);
    if (/^wheel_(FL|FR|RL|RR)/.test(o.name)) { const i = ['FL', 'FR', 'RL', 'RR'].indexOf(o.name.slice(6, 8)); out.wheel[i] = { r: (o.userData.radius as number) || 0.33, w: (o.userData.width as number) || 0.23, pos: o.getWorldPosition(new THREE.Vector3()) }; }
    const mesh = o as THREE.Mesh; if (!mesh.isMesh) return;
    if (foreign && isWheel(o)) return;
    const name = (mesh.material as THREE.Material).name, m = new THREE.Matrix4().multiplyMatrices(fix, o.matrixWorld);
    let id = MATERIAL_IDS[name]; if (id === undefined) id = /^Paint Secondary|^PaintSecondary|^Paint 2/.test(name) ? -2 : /^Paint/.test(name) ? -1 : foreign ? ID.Trim : ID.Trim;
    const s = slotOf(o); out.pieces.push({ slot: s ? s[0] : null, n: s ? s[1] : 0, p: { geo: mesh.geometry, m, id } });
  });
  if (foreign) {
    const w = ['WheelFrontL', 'WheelFrontR', 'WheelRearL', 'WheelRearR'].map((n) => { const b = new THREE.Box3().setFromObject(root.getObjectByName(n)!); const c = b.getCenter(new THREE.Vector3()).applyMatrix4(fix); return { r: (b.max.y - b.min.y) / 2, w: Math.min(b.max.x - b.min.x, 0.3), pos: c }; });
    w.sort((a, b) => a.pos.z - b.pos.z || a.pos.x - b.pos.x); const f = w.slice(0, 2).sort((a, b) => a.pos.x - b.pos.x), r = w.slice(2).sort((a, b) => a.pos.x - b.pos.x); out.wheel = [f[0], f[1], r[0], r[1]];
    const y = f[0].pos.y - f[0].r, zc = (f[0].pos.z + r[0].pos.z) / 2; const sh = new THREE.Matrix4().makeTranslation(0, -y, -zc); for (const p of out.pieces) p.p.m.premultiply(sh); for (const q of out.wheel) q.pos.applyMatrix4(sh);
  }
  if (full && !foreign) openScreens(out.pieces);
  for (let i = 0; i < 4; i++) out.wheel[i] ??= { r: 0.33, w: 0.24, pos: new THREE.Vector3(i & 1 ? 0.78 : -0.78, 0.33, i < 2 ? -1.32 : 1.32) };
  parsedCache.set(g, out); return out;
}

/* ───────── wheels ───────── */
const WIRE = 16;
/** simple own wheel set, used until wheels.glb exists */
function fallbackWheel(rim: number, seg = 48): Piece[] {
  const I = new THREE.Matrix4(), out: Piece[] = [];
  const lathe = (pts: number[][], id: number) => { const g = new THREE.LatheGeometry(pts.map((p) => new THREE.Vector2(p[1], p[0])), seg); out.push({ geo: g, m: new THREE.Matrix4().makeRotationZ(-Math.PI / 2), id }); };
  lathe([[-0.35, 0.72], [-0.36, 0.85], [-0.32, 0.95], [-0.26, 1], [0.26, 1], [0.32, 0.95], [0.36, 0.85], [0.35, 0.72]], ID.Tire);
  lathe([[-0.35, 0.72], [-0.3, 0.66], [0.28, 0.63], [0.34, 0.7], [0.355, 0.72]], ID.Rim);
  if (rim >= 13) {   // old wheels: closed steel disc with a bright cap, or a fan of wires
    if (rim === WIRE) { for (let i = 0; i < 24; i++) { const g = new THREE.BoxGeometry(0.012, 0.56, 0.014); g.translate(0, 0.36, 0); out.push({ geo: g, m: new THREE.Matrix4().makeRotationX(i / 24 * Math.PI * 2).multiply(new THREE.Matrix4().makeTranslation(0.14, 0, 0)), id: ID.RimChrome }); } lathe([[0.1, 0.13], [0.26, 0.11], [0.32, 0.0]], ID.RimChrome); }
    else { const fan = rim === 15, h = fan ? 0.17 : rim === 13 ? 0.24 : 0.36; lathe([[0.24, h], [0.2, (h + 0.64) / 2], [0.24, 0.64]], fan ? ID.RimChrome : ID.Rim); lathe([[0.33, 0.0], [0.3, h * 0.55], [0.24, h]], fan ? ID.Rim : ID.RimChrome); }
    return out;
  }
  const n = 5 + (rim % 4), pair = rim & 1;
  for (let i = 0; i < n * (pair ? 2 : 1); i++) { const a = (pair ? Math.floor(i / 2) + (i & 1 ? 0.3 : 0) : i) / n * Math.PI * 2, g = new THREE.BoxGeometry(0.07, 0.56, pair ? 0.06 : 0.12); g.translate(0, 0.36, 0); out.push({ geo: g, m: new THREE.Matrix4().makeRotationX(a).multiply(new THREE.Matrix4().makeTranslation(0.24, 0, 0)), id: ID.Rim }); }
  const hub = new THREE.CylinderGeometry(0.1, 0.12, 0.1, seg >> 1); hub.rotateZ(-Math.PI / 2); out.push({ geo: hub, m: I.clone().makeTranslation(0.25, 0, 0), id: ID.RimDark });
  const disc = new THREE.CylinderGeometry(0.5, 0.5, 0.05, seg); disc.rotateZ(-Math.PI / 2); out.push({ geo: disc, m: I.clone().makeTranslation(0.02, 0, 0), id: ID.Disc });
  return out;
}
/** round tyre with a real shoulder profile: 1.2k instead of 6k triangles, tread and lettering come from the shader */
function tyre(tall = false): Piece {
  const p = tall ? [[-0.25, 0.70], [-0.30, 0.735], [-0.345, 0.79], [-0.365, 0.85], [-0.355, 0.905], [-0.32, 0.95], [-0.265, 0.98], [-0.15, 0.996], [0, 1], [0.15, 0.996], [0.265, 0.98], [0.32, 0.95], [0.355, 0.905], [0.365, 0.85], [0.345, 0.79], [0.30, 0.735], [0.25, 0.70]] : [[-0.33, 0.70], [-0.355, 0.76], [-0.375, 0.85], [-0.365, 0.92], [-0.33, 0.972], [-0.28, 0.995], [0, 1], [0.28, 0.995], [0.33, 0.972], [0.365, 0.92], [0.375, 0.85], [0.355, 0.76], [0.33, 0.70]];
  return { geo: new THREE.LatheGeometry(p.map((q) => new THREE.Vector2(q[1], q[0])), 56), m: new THREE.Matrix4().makeRotationZ(-Math.PI / 2), id: ID.Tire };
}
function wheelPieces(set: GLTF | null, rim: number, era: Era | null = null): { spin: Piece[]; caliper: Piece[] } {
  if (set) {
    set.scene.updateMatrixWorld(true);
    const take = (name: string, map: (n: string) => number): Piece[] => { const o = set.scene.getObjectByName(name), r: Piece[] = []; if (!o) return r; o.traverse((c) => { const m = c as THREE.Mesh; if (m.isMesh) r.push({ geo: m.geometry, m: m.matrixWorld.clone(), id: map((m.material as THREE.Material).name) }); }); return r; };
    const rimP = take('rim_' + rim, (n) => (n === 'RimDark' ? ID.RimDark : n === 'Chrome' ? ID.RimChrome : ID.Rim));
    if (rimP.length && era) return { spin: [...rimP, tyre(era.tall), ...take(era.drum ? 'drum' : 'disc', (n) => (n === 'Trim' ? ID.Trim : era.drum ? ID.RimDark : ID.Disc))], caliper: era.drum ? [] : take('caliper', (n) => MATERIAL_IDS[n] ?? ID.Caliper) };
    if (rimP.length) return { spin: [...rimP, tyre(), ...take('disc', (n) => (n === 'Trim' ? ID.Trim : ID.Disc))], caliper: take('caliper', (n) => MATERIAL_IDS[n] ?? ID.Caliper) };
  }
  const c = new THREE.BoxGeometry(0.16, 0.42, 0.2); return { spin: fallbackWheel(rim), caliper: [{ geo: c, m: new THREE.Matrix4().makeTranslation(0.05, 0, 0.42), id: ID.Caliper }] };
}

export class CarRig {
  group = new THREE.Group(); body = new THREE.Group();
  mats: CarMaterials;
  /** front, rear, half width, height in metres */
  dim = { front: 2.2, rear: 2.2, halfW: 0.95, height: 1.35 };
  wheels: { r: number; w: number; pos: THREE.Vector3 }[] = [];
  nodes: Record<string, THREE.Vector3> = {};
  visual: CarVisual | null = null;
  /** rear wing tips: half span, height, z; x = 0 when no spoiler is fitted */
  wing = new THREE.Vector3();
  distance = 0; spin = [0, 0, 0, 0]; triangles = 0;
  private era: Era | null = null;
  private hi: THREE.Mesh[] = []; private lo: THREE.Mesh[] = []; private spinM: THREE.InstancedMesh | null = null; private spinL: THREE.InstancedMesh | null = null; private calM: THREE.InstancedMesh | null = null; private blurM: THREE.InstancedMesh | null = null;
  private blurRT: THREE.WebGLRenderTarget | null = null; private blurKey = '';
  private geoKey = ''; private wheelKey = ''; private plate: THREE.Texture | null = null; private plateText = '';
  private headC = new THREE.Vector3(1, 1, 1); private neonC = new THREE.Vector3(); private brake = 0; private shake = 0; private t = 0;
  private driver: THREE.Mesh | null = null; showDriver = false;
  bounce = new THREE.Vector2(); bodyPitch = 0; headOn = 1; idx: 0 | 1;
  private lodActive = false; private hasLod = false; private blurU = { uBlurTex: { value: BLACK as THREE.Texture }, uBlurA: { value: 0 } }; private blurMat: THREE.ShaderMaterial;

  constructor(private assets: Assets, private renderer: THREE.WebGLRenderer, tex: CarTextures, idx: 0 | 1) {
    this.idx = idx; this.mats = createCarMaterials(tex); this.group.add(this.body);
    this.blurMat = mat({
      name: 'wheelBlur', blend: 'premul', u: this.blurU,
      vs: `varying vec2 vU; varying vec3 vP; varying vec3 vN;
        #ifdef ERA
        varying vec3 vRad;
        #endif
        void main(){ vU=uv; mat4 m=modelMatrix*instanceMatrix; vec4 w=m*vec4(position,1.); vP=w.xyz; vN=normalize(mat3(m)*vec3(1,0,0));
        #ifdef ERA
        vRad=mat3(m)*vec3(0.,uv.y-.5,.5-uv.x);
        #endif
        gl_Position=projectionMatrix*viewMatrix*w; }`,
      fs: `uniform sampler2D uBlurTex; uniform float uBlurA; uniform vec3 uRoadL; uniform vec4 uDay; varying vec2 vU; varying vec3 vP; varying vec3 vN; uniform samplerCube uEnv; uniform vec4 uEnvP; uniform sampler2D uLightTex; uniform vec4 uLightXf;
        #ifdef ERA
        varying vec3 vRad;
        // closed caps of the classics: turned chrome, so the blurred disc mirrors like a domed plate with rings. Only coloured enamel scatters light
        void main(){ vec4 t=texture2D(uBlurTex,vU); float r=length(vU-.5)*2.; vec3 N=normalize(normalize(vN)+normalize(vRad+1e-5)*(.5*r+.5*sin(r*13.))), V=normalize(cameraPosition-vP), A=normalize(vN);
        float mx=max(t.r,max(t.g,t.b)), en=mx>0.?smoothstep(.15,.5,1.-min(t.r,min(t.g,t.b))/mx):0.; vec3 l=texture2D(uLightTex,vec2((vP.x+A.x-uLightXf.x)*uLightXf.z,(uLightXf.y-vP.z)*uLightXf.w)).rgb;
        vec3 e=textureLod(uEnv,reflect(-V,N),uEnvP.x*.4).rgb*uEnvP.y; float a=t.a*uBlurA; gl_FragColor=vec4(t.rgb*uBlurA*(e*mix(1.,.25,en)+(textureLod(uEnv,A,uEnvP.x).rgb*uEnvP.z+l*.16)*mix(.10,1.,en)),a); }
        #else
        void main(){ vec4 t=texture2D(uBlurTex,vU); vec3 N=normalize(vN); vec3 l=texture2D(uLightTex,vec2((vP.x+N.x-uLightXf.x)*uLightXf.z,(uLightXf.y-vP.z)*uLightXf.w)).rgb;
        vec3 V=normalize(cameraPosition-vP); vec3 e=textureLod(uEnv,reflect(-V,N),uEnvP.x*.55).rgb*uEnvP.y; float a=t.a*uBlurA;
          // turned metal seen while it spins: light comes back along two opposite sectors, the lip stays bright
          vec2 q=vU*2.-1.; float r=length(q), s=abs(q.y)/max(r,.05); l=uRoadL*uDay.x*(.015+1.1*pow(s,11.)*(.35+.65*r)*smoothstep(1.02,.55,r)+.35*smoothstep(.86,.93,r)*smoothstep(1.,.96,r)*(.4+.6*s)); t.rgb*=.5/(1.+1.8*max(t.r,max(t.g,t.b))); l*=1.9*(.3+.7*abs(dot(N,V)));
        gl_FragColor=vec4(t.rgb*uBlurA*(e+textureLod(uEnv,N,uEnvP.x).rgb*uEnvP.z+l*.16),a); }
        #endif`,
    });
  }

  async load(v: CarVisual): Promise<void> {
    const pk = JSON.stringify(v.parts), gk = v.carId + pk, wk = v.carId + v.rim.id + '_' + v.rim.size;
    const needGeo = gk !== this.geoKey, needWheel = wk !== this.wheelKey;
    await this.warm(v.rust > 0);
    if (needGeo || needWheel) {
      const [hi, lod, wh] = await Promise.all([this.assets.car(v.carId, false), needGeo ? this.assets.car(v.carId, true) : null, this.assets.wheels()]);
      const P = hi ? parseCar(hi, true) : null;
      if (needGeo) {
        this.geoKey = gk; this.clear(this.hi); this.clear(this.lo);
        if (P) { /* copy: the parsed model is cached */ this.wheels = P.wheel.map((w) => ({ ...w, pos: w.pos.clone() })); this.fitWide(hi!.scene, v); this.nodes = P.nodes; this.era = P.era; this.hi = this.build(P, v, false); this.makeDriver(P); if (lod) this.lo = this.build(parseCar(lod), v, true); } else { this.era = null; this.hi = this.placeholder(); }
        this.hasLod = this.lo.length > 0; this.measure(); this.setLayers();
      }
      this.wheelKey = wk; this.buildWheels(wh, v);
    }
    this.apply(v);
    this.bakeBlur(this.mats.wheel.uniforms.uRimR.value, !!this.ownEra(v));
  }
  /** A rusty car runs on its own programs. When a barn find follows a clean car (or the other way round) they are compiled before the swap, while the old car stays on show */
  private spare: THREE.Material[] = [];
  private async warm(rusty: boolean) {
    const M = this.mats; if (!this.visual || rusty === 'RUST' in M.paint.defines || this.spare.length) return;
    const s = new THREE.Scene(), copy = new Map<THREE.Material, THREE.ShaderMaterial>();
    for (const m of [M.paint, M.opaque, M.wheel, M.glass]) { const c = m.clone(); if (rusty) c.defines.RUST = 1; else delete c.defines.RUST; copy.set(m, c); this.spare.push(c); }   // kept: they hold on to the programs
    for (const o of [...this.hi, this.spinM, this.calM]) { const c = o && copy.get(o.material as THREE.Material); if (c) s.add(o instanceof THREE.InstancedMesh ? new THREE.InstancedMesh(o.geometry, c, 1) : new THREE.Mesh(o.geometry, c)); }
    await this.renderer.compileAsync(s, new THREE.PerspectiveCamera()); s.traverse((o) => { if (o instanceof THREE.InstancedMesh) o.dispose(); });
  }
  /** colours, vinyl, tint, stance … no geometry work */
  apply(v: CarVisual) {
    this.visual = v; applyVisual(this.mats, v); if (this.idx === 0) BARN.dust = v.rust ?? 0;
    if (v.rust > 0) { const p = this.mats.palA; for (const i of [ID.Rim, ID.RimDark]) p[i].set(p[i].x * (1 - 0.3 * v.rust) + 0.02 * v.rust, p[i].y * (1 - 0.36 * v.rust) + 0.012 * v.rust, p[i].z * (1 - 0.45 * v.rust) + 0.006 * v.rust, p[i].w); }   // the smeared rim of a fast wheel takes its colour from here
    if (this.wheels.length) { const w = this.wheels; this.mats.arch.set(w[0].pos.z, w[2].pos.z, w[2].r * 1.10, w[2].r); }
    const pu = this.mats.paint.uniforms; pu.uBox2.value.set(this.dim.front, this.dim.rear, this.dim.halfW, this.dim.height);
    pu.uVinyl.value = v.vinyl.id === 'none' ? BLACK : vinylTexture(v.vinyl.id);
    if (v.plate !== this.plateText || !this.plate) { this.plate?.dispose(); this.plate = plateTexture(v.plate || 'ZH 402'); this.plateText = v.plate; this.mats.opaque.uniforms.uPlate.value = this.plate; }
    lin(v.headlight, this.headC); if (v.neon) lin(v.neon, this.neonC); else this.neonC.set(0, 0, 0);
    if (this.ownEra(v)?.enamel) { const c = this.mats.palA[ID.Rim]; c.w = Math.min(0.9, 0.22 + 0.5 * v.rust); this.mats.palB[ID.Rim].w = 0; }
    this.lights(0, false, 0);
  }
  /** data of the old wheels while the car stands on them */
  private ownEra(v: CarVisual): Era | null { return v.rim.id === 0 ? this.era : null; }

  private build(P: Parsed, v: CarVisual, lod: boolean): THREE.Mesh[] {
    const b: Record<Bucket, Piece[]> = { paint: [], opaque: [], glass: [] };
    for (const { slot, n, p } of P.pieces) {
      if (slot && (v.parts[slot] ?? 0) !== n) continue;
      if (p.id < 0) b.paint.push({ ...p, id: p.id === -2 ? 1 : 0 }); else if (p.id >= ID.Glass) b.glass.push(p); else b.opaque.push(p);
    }
    if (!lod) { b.opaque.push(...this.extras(P)); this.findWing(P, v.parts.spoiler ?? 0); }
    const mk = (k: Bucket): THREE.Mesh | null => { if (!b[k].length) return null; const m: THREE.Mesh = new THREE.Mesh(merge(b[k]), this.mats[k] as THREE.Material); m.name = 'car_' + k; m.renderOrder = k === 'glass' ? 5 : 0; this.body.add(m); return m; };
    const out: THREE.Mesh[] = []; for (const k of ['paint', 'opaque', 'glass'] as const) { const m = mk(k); if (m) out.push(m); } return out;
  }
  private findWing(P: Parsed, n: number) {
    const w = this.wing.set(0, 0, 0), L = P.pieces.filter((q) => q.slot === 'spoiler' && q.n === n); let y1 = -9, y0 = 9, z1 = -9;
    for (const pass of [0, 1]) for (const { p } of L) { const a = p.geo.attributes.position; for (let i = 0; i < a.count; i++) { _v.fromBufferAttribute(a as THREE.BufferAttribute, i).applyMatrix4(p.m); if (!pass) w.x = Math.max(w.x, _v.x); else if (_v.x > w.x - 0.05) { y1 = Math.max(y1, _v.y); y0 = Math.min(y0, _v.y); z1 = Math.max(z1, _v.z); } } }
    if (w.x > 0) { w.y = y1 - Math.min(0.06, (y1 - y0) * 0.3); w.z = z1 - 0.03; }
  }
  /** neon tubes and driver */
  private extras(P: Parsed): Piece[] {
    const o: Piece[] = [], w = P.wheel, hw = (w[1].pos.x - w[0].pos.x) / 2 - 0.02, z0 = w[0].pos.z + 0.45, z1 = w[2].pos.z - 0.45;
    const box = (x: number, y: number, z: number, a: number, b: number, c: number, id: number) => o.push({ geo: new THREE.BoxGeometry(a, b, c), m: new THREE.Matrix4().makeTranslation(x, y, z), id });
    const n = P.era?.neon; if (n) { for (const s of [-1, 1]) box(s * n[0], n[1], (n[2] + n[3]) / 2, 0.022, 0.022, n[3] - n[2], ID.NeonTube); return o; }
    for (const s of [-1, 1]) box(s * hw, 0.135, (z0 + z1) / 2, 0.022, 0.022, z1 - z0, ID.NeonTube);
    return o;
  }
  /** helmet and shoulders, only shown in races */
  private makeDriver(P: Parsed) {
    this.driver?.geometry.dispose(); this.driver?.removeFromParent(); this.driver = null; const o: Piece[] = [];
    const h = P.nodes.driver_head;
    if (h) { o.push({ geo: new THREE.SphereGeometry(0.135, 20, 14), m: new THREE.Matrix4().makeTranslation(h.x, h.y, h.z).scale(_s.set(0.95, 1.05, 1.15)), id: ID.Helmet }, { geo: new THREE.SphereGeometry(0.128, 16, 8, 0.75, 1.65, 1.2, 0.62), m: new THREE.Matrix4().makeTranslation(h.x, h.y, h.z - 0.022).multiply(_m.makeRotationY(Math.PI / 2 * 0)), id: ID.GlassDark }, { geo: new THREE.CapsuleGeometry(0.19, 0.22, 4, 12), m: new THREE.Matrix4().makeTranslation(h.x, h.y - 0.38, h.z + 0.05), id: ID.Interior }); }
    if (o.length) { this.driver = new THREE.Mesh(merge(o), this.mats.opaque); this.driver.visible = this.showDriver; this.body.add(this.driver); }
  }
  private placeholder(): THREE.Mesh[] {
    const g = new THREE.BoxGeometry(1.8, 0.6, 4.4); const p: Piece[] = [{ geo: g, m: new THREE.Matrix4().makeTranslation(0, 0.55, 0), id: 0 }];
    const r = new THREE.BoxGeometry(1.5, 0.5, 2.1); const q: Piece[] = [{ geo: r, m: new THREE.Matrix4().makeTranslation(0, 1.08, 0.2), id: ID.GlassDark }];
    this.wheels = [0, 1, 2, 3].map((i) => ({ r: 0.33, w: 0.24, pos: new THREE.Vector3(i & 1 ? 0.8 : -0.8, 0.33, i < 2 ? -1.35 : 1.35) }));
    const a = new THREE.Mesh(merge(p), this.mats.paint), b = new THREE.Mesh(merge(q), this.mats.opaque); this.body.add(a, b); return [a, b];
  }
  private measure() {
    const b = new THREE.Box3(); this.triangles = 0; for (const m of this.hi) { b.union(m.geometry.boundingBox!); this.triangles += m.geometry.index!.count / 3; }
    this.dim.front = -b.min.z; this.dim.rear = b.max.z; this.dim.height = b.max.y; this.dim.halfW = Math.min(Math.max(b.max.x, -b.min.x), Math.abs(this.wheels[1].pos.x) + this.wheels[1].w * 0.5 + 0.06);
    if (this.era?.open) this.dim.halfW = Math.max(...this.wheels.map((w) => Math.abs(w.pos.x) + w.w * 0.5));
    const n = this.nodes; const D = this.dim;
    n.exhaust_L ??= new THREE.Vector3(-0.5, 0.3, D.rear); n.exhaust_R ??= new THREE.Vector3(0.5, 0.3, D.rear);
    for (const k of ['headlight_L', 'headlight_R']) if (n[k] && n[k].z > 0) n[k].z = -n[k].z; // head lights are at the front, whatever the file says
    n.headlight_L ??= new THREE.Vector3(-D.halfW * 0.72, 0.66, -D.front + 0.15); n.headlight_R ??= new THREE.Vector3(D.halfW * 0.72, 0.66, -D.front + 0.15);
    n.taillight_L ??= new THREE.Vector3(-D.halfW * 0.7, 0.8, D.rear); n.taillight_R ??= new THREE.Vector3(D.halfW * 0.7, 0.8, D.rear);
  }
  private buildWheels(set: GLTF | null, v: CarVisual) {
    for (const m of [this.spinM, this.spinL, this.calM, this.blurM]) if (m) { this.group.remove(m); m.geometry.dispose(); m.dispose(); }
    const era = this.ownEra(v), { spin, caliper } = wheelPieces(set, rimOf(v, era), era), k = (era?.rimK ?? 0.745) + 0.035 * v.rim.size, r = this.wheels[2].r;
    const w = this.wheels[2].w;
    // unit wheel → car size in metres (shader patterns are to scale); bigger rims eat into the tyre side wall
    const fit = (g: THREE.BufferGeometry) => {
      const p = g.attributes.position as THREE.BufferAttribute, a = g.attributes.aMat as THREE.BufferAttribute;
      for (let i = 0; i < p.count; i++) {
        const id = a.getX(i), y = p.getY(i), z = p.getZ(i), q = Math.hypot(y, z) || 1e-6; let f = 1;
        if (id === ID.Tire) { const t = Math.max(0, (1 - q) / 0.3); f = (1 - t * (1 - k)) / q; } else if (id !== ID.Disc) f = k / 0.7;
        p.setXYZ(i, p.getX(i) / 0.7 * w, y * f * r, z * f * r);
      }
      g.computeBoundingSphere(); return g;
    };
    const g = fit(merge(spin));
    const mk = (geo: THREE.BufferGeometry, m: THREE.Material) => { const im = new THREE.InstancedMesh(geo, m, 4); im.frustumCulled = false; im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.group.add(im); return im; };
    this.spinM = mk(g, this.mats.wheel);
    // light stand-in for shadow, mirror image and the far rival (15k → 1k triangles per wheel)
    this.spinL = mk(fit(merge(fallbackWheel(rimOf(v, era), 40))), this.mats.wheel); this.spinL.name = 'wheel_lod'; this.spinL.instanceMatrix = this.spinM.instanceMatrix;
    const cg = merge(caliper), cp = cg.attributes.position as THREE.BufferAttribute; for (let i = 0; i < cp.count; i++) cp.setXYZ(i, cp.getX(i) / 0.7 * w, cp.getY(i) * r, cp.getZ(i) * r);
    this.calM = mk(cg, this.mats.opaque);
    const d = new THREE.CircleGeometry(k * r * 0.955, 40); d.rotateY(Math.PI / 2); d.translate(w * 0.42, 0, 0); this.blurM = mk(d, this.blurMat); this.blurM.renderOrder = 3; this.blurM.visible = false;
    const wu = this.mats.wheel.uniforms; wu.uRimR.value = k * r; wu.uTireR.value = r; wu.uTireW.value = w; wu.uWhite.value.set(era?.white?.[0] ?? (era?.tall ? -1 : 0), era?.white?.[1] ?? 0);
    if (!!era !== ('ERA' in this.blurMat.defines)) { if (era) this.blurMat.defines.ERA = 1; else delete this.blurMat.defines.ERA; this.blurMat.needsUpdate = true; }
    if (!era) this.bakeBlur(k * r);   // the closed wheels of the classics wait for their own colours (load)
    this.setLayers(); this.poseWheels(0, 0);
  }
  /** renders the rim once and smears it 360°/n around the axle → cheap, correct looking motion blur of the spokes */
  private bakeBlur(rad: number, era = false) {
    const key = this.wheelKey + this.visual?.rim.color + (this.visual && this.visual.rust > 0 ? 'rust' : ''); if (key === this.blurKey || !this.spinM) return; this.blurKey = key;
    const R = this.renderer, src = new THREE.WebGLRenderTarget(256, 256, { type: THREE.HalfFloatType });
    this.blurRT ??= new THREE.WebGLRenderTarget(256, 256, { type: THREE.UnsignedByteType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const cam = new THREE.OrthographicCamera(-rad, rad, rad, -rad, 0.01, 2); cam.position.set(1, 0, 0); cam.lookAt(0, 0, 0); cam.updateMatrixWorld();
    const m = mat({ name: 'rimBake', side: THREE.DoubleSide, u: { uPalA: { value: this.mats.palA } }, vs: `attribute vec4 aMat; uniform vec4 uPalA[24]; varying vec4 vC; varying vec3 vK; void main(){ int i=int(aMat.x+.5); vC=vec4(uPalA[i].rgb,(i==${ID.Rim}||i==${ID.RimDark}||i==${ID.RimChrome})&&position.x>${era ? '-.2' : '-.02'}?1.:0.); vK=normal; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }`, fs: `varying vec4 vC; varying vec3 vK; void main(){ if(vC.a<.5) discard; gl_FragColor=vec4(vC.rgb*(.25+.75*abs(normalize(vK).x)),1.); }` });
    const s = new THREE.Scene(), mesh = new THREE.Mesh(this.spinM.geometry, m); mesh.frustumCulled = false; s.add(mesh);
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat({ name: 'rimSmear', u: { uT: { value: src.texture } }, vs: `varying vec2 vU; void main(){ vU=position.xy; gl_Position=vec4(position.xy,0.,1.); }`, fs: `uniform sampler2D uT; varying vec2 vU; void main(){ vec4 s=vec4(0.); for(int i=0;i<200;i++){ float a=float(i)*.0314159; float c=cos(a),d=sin(a); s+=texture2D(uT,(mat2(c,d,-d,c)*vU)*.5+.5); } gl_FragColor=s/200.; }`, depthTest: false }));
    const s2 = new THREE.Scene(); quad.frustumCulled = false; s2.add(quad);
    const old = R.getRenderTarget(), ca = R.getClearAlpha(); R.setClearAlpha(0); R.setRenderTarget(src); R.clear(); R.render(s, cam); R.setRenderTarget(this.blurRT); R.render(s2, cam); R.setRenderTarget(old); R.setClearAlpha(ca);
    this.blurU.uBlurTex.value = this.blurRT.texture; src.dispose(); m.dispose(); (quad.material as THREE.Material).dispose(); quad.geometry.dispose();
  }
  private far = false; private fast = false;
  private setLayers() {
    for (const m of this.hi) { m.layers.set(L_MAIN); m.layers.enable(L_BAKE + 1); if (!this.hasLod) { if (m.name !== 'car_glass') m.layers.enable(L_SHADOW); m.layers.enable(L_REFLECT); } m.visible = !this.lodActive || !this.hasLod; }
    for (const m of this.lo) { m.layers.disableAll(); m.layers.enable(L_REFLECT); if (m.name !== 'car_glass') m.layers.enable(L_SHADOW); if (this.lodActive) m.layers.enable(L_MAIN); }
    if (this.spinM && this.spinL) { const l = (this.lodActive && this.hasLod) || this.fast || this.far; this.spinM.visible = !l; this.spinL.layers.disableAll(); this.spinL.layers.enable(L_SHADOW); this.spinL.layers.enable(L_REFLECT); if (l) this.spinL.layers.enable(L_MAIN); }
  }
  /** use the 12k model in the main view as well (far rival) */
  setLod(on: boolean) { if (on !== this.lodActive) { this.lodActive = on; this.setLayers(); } }
  /** wheels alone switch earlier: far away, or when the spokes are a blur anyway */
  setWheelLod(far: boolean) { const fast = this.mats.rimFade.value > 0.985; if (far !== this.far || fast !== this.fast) { this.far = far; this.fast = fast; this.setLayers(); } }
  private clear(a: THREE.Mesh[]) { for (const m of a) { this.body.remove(m); m.geometry.dispose(); } a.length = 0; }

  setDriver(on: boolean) { this.showDriver = on; if (this.driver) this.driver.visible = on; }
  /** pose from simulation. t: seconds, st: state */
  update(dt: number, st: CarState | null, brake: number, camber = this.visual?.camber ?? 0) {
    this.t += dt; const v = this.visual; if (!v) return;
    const low = v.rideHeight * 0.075, sp = st ? st.speed : 0;
    let lift = 0, front = 0;
    if (st) {
      const slip = st.slip, R = this.wheels[2].r;
      for (let i = 0; i < 4; i++) { const driven = i > 1 ? 1 : 0; this.spin[i] = (this.spin[i] + (sp + driven * slip * 22) * dt / (this.era ? this.wheels[i].r : R)) % (Math.PI * 200); }
      // rough road + engine shake
      this.shake += ((sp > 1 ? 0.0011 + sp * 0.00004 : 0) + slip * 0.004 + (sp < 1 ? st.throttle * 0.0012 : 0) - this.shake) * Math.min(1, dt * 8);
      this.bounce.set(Math.sin(this.t * 47) * Math.sin(this.t * 13.7) * this.shake, Math.sin(this.t * 38.3 + 1) * this.shake);
      const target = st.pitch; this.bodyPitch += (target - this.bodyPitch) * Math.min(1, dt * 14); lift = this.bodyPitch;
      front = Math.max(0, Math.sin(Math.max(0, lift)) * (this.wheels[2].pos.z - this.wheels[0].pos.z) - 0.09);
    } else { this.bodyPitch = 0; this.bounce.set(0, 0); }
    const pz = this.wheels[2].pos.z, c = Math.cos(lift), s = Math.sin(lift);
    // rotate about the rear axle
    this.body.rotation.set(lift + this.bounce.y * 0.4, 0, this.bounce.x * 1.2);
    this.body.position.set(0, -low + this.bounce.x + pz * s * (lift > 0 ? 1 : 0.45), pz - pz * c);
    this.poseWheels(front, camber);
    const om = Math.max(sp, st ? st.slip * 22 : 0) / this.wheels[2].r, f = THREE.MathUtils.smoothstep(om, 28, 70);
    { this.heat = Math.min(1, Math.max(0, this.heat + (brake > 0.5 && sp > 8 ? sp * 0.014 : -0.10 - sp * 0.002) * dt)); const k = this.heat * this.heat; this.mats.palB[ID.Disc].set(k * 1.1, k * 0.13, k * 0.012, 0.95); }   // discs glow after hard braking
    this.mats.rimFade.value = f; this.blurU.uBlurA.value = f; if (this.blurM) this.blurM.visible = f > 0.01; this.brake += (brake - this.brake) * Math.min(1, dt * 18);
  }
  /** wide body: wheels move out under the flares and get wider tyres, values come from the part's extras */
  private heat = 0; private tireK = 1;
  /** cold brakes: a new race or the garage */
  cool() { this.heat = 0; }
  private fitWide(root: THREE.Object3D, v: CarVisual) {
    this.tireK = 1; const n = v.parts.wide ?? 0; if (!n) return; const e = root.getObjectByName('part_wide_' + n)?.userData ?? {}, off = (e.trackOffset as number) || 0, offR = (e.trackOffsetRear as number) ?? off; this.tireK = (e.tireScale as number) || 1;
    this.wheels.forEach((w, i) => { w.pos.x += Math.sign(w.pos.x) * (i < 2 ? off : offR); });
  }
  private poseWheels(front: number, camber: number) {
    if (!this.spinM || !this.calM || !this.blurM) return;
    for (let i = 0; i < 4; i++) {
      const w = this.wheels[i], right = i & 1, sc = w.r / this.wheels[2].r;
      _v.copy(w.pos); _v.y = w.r + (i < 2 ? front : 0); _s.set(w.w / this.wheels[2].w * this.tireK, sc, sc);
      _q.setFromAxisAngle(Z, (right ? 1 : -1) * (camber * 0.09 + 0.005)); if (!right) _q.multiply(_q2.setFromAxisAngle(Y, Math.PI));
      _m.compose(_v, _q, _s); this.calM.setMatrixAt(i, _m); this.blurM.setMatrixAt(i, _m);
      _q.multiply(_q2.setFromAxisAngle(X, (right ? -1 : 1) * this.spin[i])); _m.compose(_v, _q, _s); this.spinM.setMatrixAt(i, _m);
    }
    this.spinM.instanceMatrix.needsUpdate = this.calM.instanceMatrix.needsUpdate = this.blurM.instanceMatrix.needsUpdate = true;
  }
  /** emissive lamps + analytic light on the surroundings. flash: 0..1 exhaust, nitro: blue flame */
  lights(brake: number, nitro: boolean, flash: number, night = 1) {
    const B = this.mats.palB, h = this.headC, i = this.idx, old = (this.visual?.rust ?? 0) > 0.5;
    // flat battery in the garage; on the road one weak yellow lamp has to do
    const on = this.headOn * night * (old ? (this.showDriver ? 0.3 : 0) : 1), tl = old ? (this.showDriver ? 0.35 : 0) : 1;
    B[ID.HeadlightEmit].set(h.x * 11 * on, h.y * 11 * on, h.z * 11 * on, 0.8); B[ID.HeadlightGlass].set(h.x * 0.05 * on, h.y * 0.05 * on, h.z * 0.05 * on, 0);
    const t = 3.4 + brake * 12; B[ID.TailEmit].set(t, t * 0.018, t * 0.012, 0); B[ID.TailGlass].set(0.05 + brake * 1.1, 0.002, 0.0015, 0); B[ID.SignalEmit].set(0.8, 0.25, 0.015, 0);
    G.uHead.value[i].set(h.x, h.y, h.z).multiplyScalar(on); G.uNeon.value[i].copy(this.neonC).multiplyScalar(2.4); G.uTail.value[i].set(0.5 + brake * 1.6, 0.008, 0.005);
    if (old) { for (const k of [ID.TailEmit, ID.TailGlass, ID.SignalEmit]) B[k].multiplyScalar(tl); G.uTail.value[i].multiplyScalar(tl); G.uHead.value[i].multiply(WEAK); B[ID.HeadlightEmit].multiply(WEAK4); }
    if (nitro) G.uFlash.value[i].set(0.25, 0.55, 1.6).multiplyScalar(0.7 + 0.3 * Math.sin(this.t * 90)); else G.uFlash.value[i].set(2.6, 1.1, 0.3).multiplyScalar(flash);
  }
  /** publish position for the analytic lighting */
  publish() { const p = this.group.position; G.uCarP.value[this.idx].set(p.x, p.y, p.z, this.group.visible ? 1 : 0); G.uCarD.value[this.idx].set(this.dim.halfW, this.dim.front, this.dim.rear, this.dim.height); }
  dispose() { this.driver?.geometry.dispose(); this.clear(this.hi); this.clear(this.lo); for (const m of [this.spinM, this.spinL, this.calM, this.blurM]) if (m) { m.geometry.dispose(); m.dispose(); } this.blurRT?.dispose(); this.plate?.dispose(); for (const m of [this.mats.paint, this.mats.opaque, this.mats.wheel, this.mats.glass, this.blurMat, ...this.spare]) m.dispose(); this.group.removeFromParent(); }
}
