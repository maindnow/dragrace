/** Start tree and finish gantry (own models), LED boards. */
import * as THREE from 'three';
import type { RaceEvent } from '../core/types';
import { L_BAKE, L_REFLECT, L_SHADOW, VS, FS, mat } from './gl/shared';
import { canvas2d } from './gl/textures';
import { attrDefines, stdMaterial } from './gl/worldMaterials';

export function mergeGeos(gs: THREE.BufferGeometry[], cols?: THREE.Vector3[]): THREE.BufferGeometry {
  const list = gs.map((g) => (g.index ? g.toNonIndexed() : g)); let n = 0; for (const g of list) n += g.attributes.position.count;
  const p = new Float32Array(n * 3), q = new Float32Array(n * 3), u = new Float32Array(n * 2), c = new Float32Array(n * 4); let o = 0;
  list.forEach((g, i) => { const k = g.attributes.position.count; p.set(g.attributes.position.array as Float32Array, o * 3); q.set(g.attributes.normal.array as Float32Array, o * 3); if (g.attributes.uv) u.set(g.attributes.uv.array as Float32Array, o * 2); const cc = cols?.[i]; for (let j = 0; j < k; j++) c.set(cc ? [cc.x, cc.y, cc.z, 1] : [1, 1, 1, 1], (o + j) * 4); o += k; });
  const r = new THREE.BufferGeometry(); r.setAttribute('position', new THREE.BufferAttribute(p, 3)); r.setAttribute('normal', new THREE.BufferAttribute(q, 3)); r.setAttribute('uv', new THREE.BufferAttribute(u, 2)); r.setAttribute('color', new THREE.BufferAttribute(c, 4)); for (const g of gs) g.dispose(); return r;
}
export const box = (x: number, y: number, z: number, a: number, b: number, c: number) => new THREE.BoxGeometry(a, b, c).translate(x, y, z);
export const cyl = (x: number, y: number, z: number, r: number, h: number, seg = 12, r2 = r) => new THREE.CylinderGeometry(r2, r, h, seg).translate(x, y, z);

/** bulbs: per lane prestage, stage, 3 × amber, green, red */
export class StartTree {
  group = new THREE.Group(); private lv = new Float32Array(14); private bulbs: THREE.Mesh; private body: THREE.Mesh; private u: { uL: { value: Float32Array } };
  constructor(z = -7) {
    const gs: THREE.BufferGeometry[] = [box(0, 0.12, 0, 0.7, 0.24, 0.5), cyl(0, 1.2, -0.05, 0.05, 2.2), box(0, 1.55, 0, 0.16, 1.75, 0.13)], cols = [new THREE.Vector3(0.03, 0.03, 0.03), new THREE.Vector3(0.2, 0.2, 0.2), new THREE.Vector3(0.02, 0.02, 0.022)];
    const ys = [2.32, 2.14, 1.86, 1.6, 1.34, 1.06, 0.8], rs = [0.045, 0.045, 0.095, 0.095, 0.095, 0.1, 0.1];
    for (const s of [-1, 1]) ys.forEach((y, i) => { gs.push(new THREE.CylinderGeometry(rs[i] * 1.18, rs[i] * 1.3, 0.14, 18, 1, true).rotateX(Math.PI / 2).translate(s * 0.2, y, 0.03)); cols.push(new THREE.Vector3(0.015, 0.015, 0.015)); });
    const bg = mergeGeos(gs, cols); this.body = new THREE.Mesh(bg, stdMaterial({ rough: 0.4, metal: 0.4, two: true }, attrDefines(bg)));
    const bs: THREE.BufferGeometry[] = [], id: number[] = []; for (const s of [0, 1]) ys.forEach((y, i) => { const g = new THREE.SphereGeometry(rs[i], 14, 8, 0, Math.PI * 2, 0, Math.PI / 2).rotateX(Math.PI / 2).translate((s ? 1 : -1) * 0.2, y, 0.05); const n = g.toNonIndexed(); bs.push(n); for (let k = 0; k < n.attributes.position.count; k++) id.push(s * 7 + i); });
    const g = mergeGeos(bs); g.setAttribute('aId', new THREE.Float32BufferAttribute(id, 1)); this.u = { uL: { value: this.lv } };
    this.bulbs = new THREE.Mesh(g, mat({ name: 'tree', vs: `${VS} attribute float aId; uniform float uL[14]; varying vec3 vE; void main(){ worldVert(); int i=int(aId+.5); int k=i>6?i-7:i; vec3 c=k<2?vec3(1.,.72,.30):k<5?vec3(1.,.42,.03):k==5?vec3(.04,1.,.22):vec3(1.,.03,.02); vE=c*(uL[i]*16.+.035); }`, fs: `${FS} varying vec3 vE; void main(){ vec3 V=viewDir(vP); float f=max(dot(normalize(vN),V),0.); gl_FragColor=vec4(vE*(.35+.65*f)+vec3(.03)*pw5(1.-f),1.); }`, u: this.u }));
    for (const m of [this.body, this.bulbs]) { m.layers.enable(L_REFLECT); this.group.add(m); } this.body.layers.enable(L_SHADOW); this.group.position.z = z;
  }
  event(e: Extract<RaceEvent, { t: 'tree' }>) { const k = { prestage: 0, stage: 1, amber1: 2, amber2: 3, amber3: 4, green: 5, red: 6 }[e.light]; for (const s of [0, 1]) if (e.lane === 'both' || e.lane === s) { if (k >= 5) for (let i = 2; i < 5; i++) this.lv[s * 7 + i] *= 0.999; this.lv[s * 7 + k] = 1; } }
  set(lane: number, bulb: number, v: number) { this.lv[lane * 7 + bulb] = v; }
  level(lane: number, bulb: number) { return this.lv[lane * 7 + bulb]; }
  /** ambers cool down like real filaments; away: the lane has had its green light (with a head start the other one still waits) */
  update(dt: number, away: readonly [boolean, boolean]) { for (let i = 0; i < 14; i++) { const k = i % 7; if (k > 1 && k < 5 && this.lv[i] < 1) this.lv[i] *= Math.exp(-dt * 12); if (away[i > 6 ? 1 : 0] && k < 5) this.lv[i] *= Math.exp(-dt * 6); } }
  reset() { this.lv.fill(0); }
  dispose() { for (const m of [this.body, this.bulbs]) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); } this.group.removeFromParent(); }
}

/** truss over the road with two LED boards; also used as start arch */
export class Gantry {
  group = new THREE.Group(); private tex: THREE.CanvasTexture; private x: CanvasRenderingContext2D; private lines: [string, string][] = [['', ''], ['', '']]; private meshes: THREE.Mesh[] = [];
  constructor(z: number, half: number, private title: string, accent: string, boards = true) {
    const gs: THREE.BufferGeometry[] = [], H = 6.2, W = half + 1.1;
    const bar = (a: THREE.Vector3, b: THREE.Vector3, r: number) => { const d = b.clone().sub(a), g = new THREE.CylinderGeometry(r, r, d.length(), 7, 1, true); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize())); g.translate((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2); gs.push(g); };
    const V = (x: number, y: number, q: number) => new THREE.Vector3(x, y, q); const s = 0.28;
    for (const sx of [-1, 1]) { for (const [a, b] of [[-s, -s], [s, -s], [s, s], [-s, s]]) bar(V(sx * W + a, 0, b), V(sx * W + a, H + 0.7, b), 0.035); for (let y = 0; y < H + 0.5; y += 0.7) { bar(V(sx * W - s, y, s), V(sx * W + s, y + 0.7, s), 0.018); bar(V(sx * W - s, y, -s), V(sx * W - s, y + 0.7, s), 0.018); } gs.push(box(sx * W, 0.15, 0, 1.1, 0.3, 1.1)); }
    for (const [a, b] of [[0, -s], [0, s], [0.6, -s], [0.6, s]]) bar(V(-W, H + a, b), V(W, H + a, b), 0.035); for (let x = -W; x < W - 0.3; x += 0.7) bar(V(x, H, s), V(x + 0.7, H + 0.6, s), 0.018);
    const g = mergeGeos(gs), m = new THREE.Mesh(g, stdMaterial({ base: new THREE.Vector3(0.34, 0.35, 0.37), rough: 0.4, metal: 0.8 }, attrDefines(g)));
    const { c, x } = canvas2d(1024, 256); this.x = x; this.tex = new THREE.CanvasTexture(c); this.tex.colorSpace = THREE.SRGBColorSpace; this.tex.anisotropy = 4;
    // one board per side of the truss: the finish camera looks at the back
    const face = () => new THREE.PlaneGeometry(2 * half * 0.92, half * 0.46).translate(0, H + 0.35, s + 0.08), bg = mergeGeos([face(), face().rotateY(Math.PI)]), b = new THREE.Mesh(bg, mat({ name: 'led', side: THREE.DoubleSide, u: { uT: { value: this.tex } }, vs: `${VS} varying vec2 vU; void main(){ worldVert(); vU=uv; }`, fs: `${FS} varying vec2 vU; uniform sampler2D uT; void main(){ vec2 u=vU; if(!gl_FrontFacing) u.x=1.-u.x; vec3 t=texture2D(uT,u).rgb; vec2 q=u*vec2(384.,96.); float px=fwidth(q.x); float d=length(fract(q)-.5); float led=mix(smoothstep(.5,.3,d)*1.7,1.,smoothstep(.25,.7,px)); gl_FragColor=vec4(applyFogLit(t*led*3.2+vec3(.004),vP),1.); }` }));
    const lg = mergeGeos([box(0, H - 0.06, s, 2 * W, 0.05, 0.05), box(-W, H / 2, s + 0.05, 0.05, H, 0.05), box(W, H / 2, s + 0.05, 0.05, H, 0.05)]), ac = new THREE.Color(accent), l = new THREE.Mesh(lg, mat({ name: 'ledbar', u: { uE: { value: new THREE.Vector3(ac.r, ac.g, ac.b).multiplyScalar(7) } }, vs: `${VS} void main(){ worldVert(); }`, fs: `${FS} uniform vec3 uE; void main(){ gl_FragColor=vec4(applyFogLit(uE,vP),1.); }` }));
    this.meshes.push(m, b, l); for (const q of this.meshes) { q.layers.enable(L_REFLECT); q.layers.enable(L_BAKE); this.group.add(q); } this.group.position.z = z; void boards; this.draw();
  }
  time(lane: 0 | 1, et: number, kmh: number) { this.lines[lane] = [et.toFixed(3), Math.round(kmh) + ' km/h']; this.draw(); }
  reset() { this.lines = [['', ''], ['', '']]; this.draw(); }
  private draw() {
    const x = this.x; x.fillStyle = '#020204'; x.fillRect(0, 0, 1024, 256); x.textAlign = 'center'; x.textBaseline = 'middle'; const f = '"Roboto Condensed","Arial Narrow",Roboto,Inter,sans-serif';
    if (!this.lines[0][0] && !this.lines[1][0]) { x.font = `italic 800 150px ${f}`; x.fillStyle = '#ffffff'; x.fillText(this.title, 512, 134); x.fillStyle = '#ff2a5f'; x.fillRect(60, 226, 904, 10); x.fillStyle = '#19c8ff'; x.fillRect(60, 20, 904, 10); }
    else for (const i of [0, 1]) { const cx = 256 + i * 512; x.fillStyle = i ? '#ff5a36' : '#2ee6a0'; x.font = `700 138px ${f}`; x.fillText(this.lines[i][0] || '-.---', cx, 100); x.font = `600 62px ${f}`; x.fillStyle = '#dfe8ff'; x.fillText(this.lines[i][1], cx, 206); }
    x.fillStyle = '#020204'; if (this.lines[0][0] || this.lines[1][0]) x.fillRect(508, 0, 8, 256); this.tex.needsUpdate = true;
  }
  dispose() { for (const m of this.meshes) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); } this.tex.dispose(); this.group.removeFromParent(); }
}
