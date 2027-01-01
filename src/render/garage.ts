/** Night workshop: hexagon tube ceiling, neon accents, polished concrete, tool wall, light shafts, floating dust. */
import * as THREE from 'three';
import type { Assets } from './assets';
import { LightMap, StreetStrip, type Lamp } from './bakes';
import { BARN } from './gl/carMaterials';
import { G, L_BAKE, L_REFLECT, lin, mat } from './gl/shared';
import { floorMaterial } from './gl/ground';
import { adoptMaterial, attrDefines, coneMaterial, emitterMaterial, signMaterial, stdMaterial } from './gl/worldMaterials';
import { rng } from './gl/textures';
import { on } from './features';
import { LOOK_BASE, type Look } from './post';
import type { Preset } from './quality';
import { neonTexture } from './track';
import { box, cyl, mergeGeos } from './trackside';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const HX = 8, HZ = 8.2, H = 4.9;
/** ceiling strips: distance from the middle, height, half width, half length */
const RIG = { x: 1.5, y: 4.0, hw: 0.07, hl: 7 };
export class Garage {
  /** lights the probe must not see */
  studio: THREE.Object3D | null = null;
  group = new THREE.Group(); private lamps: Lamp[] = []; private light: LightMap; private d: { dispose(): void }[] = [];
  look: Look = { ...LOOK_BASE, exposure: 1.45, contrast: 1.07, saturation: 1.10, bloom: 0.045, vignette: 0.34, shadowTint: V(-0.001, 0.003, 0.012), highTint: V(1, 0.985, 0.955) };
  constructor(private assets: Assets, r: THREE.WebGLRenderer, private q: Preset, private noise: THREE.Texture) { this.light = new LightMap(r, -9, 9, 9, -9, 256, 256); }
  private add(o: THREE.Object3D, refl = true) { if (refl) o.layers.enable(L_REFLECT); o.layers.enable(L_BAKE); this.group.add(o); const m = o as THREE.Mesh; if (m.geometry) this.d.push(m.geometry); if (m.material) this.d.push(m.material as THREE.Material); return o; }

  async build(): Promise<void> {
    const A = this.assets, S = (k: string) => Promise.all([A.surface(k, 'color', 8), A.surface(k, 'normal', 4), A.surface(k, 'orm')]);
    const [fl, con, bri, shu] = await Promise.all([S('garage_floor'), S('concrete_wall'), S('brick'), S('shutter')]);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(HX * 2, HZ * 2).rotateX(-Math.PI / 2), floorMaterial({ floor: { col: fl[0], nor: fl[1], orm: fl[2] }, noise: this.noise, tile: A.tile('garage_floor')[0], taps: Math.max(this.q.refTaps, 1), planar: this.q.reflection > 0 && on('reflection') }));
    this.add(floor, false);
    // walls: planes with uv in metres and corner darkening in vertex colours
    const wall = (w: number, h: number, pos: THREE.Vector3, ry: number, key: string, t: (THREE.Texture | null)[], tint: THREE.Vector3, y0 = 0, rough = 0.85) => {
      const g = new THREE.PlaneGeometry(w, h, 24, 10), u = g.attributes.uv, p = g.attributes.position, c = new Float32Array(p.count * 4);
      for (let i = 0; i < p.count; i++) { const x = p.getX(i) + w / 2, y = p.getY(i) + h / 2; u.setXY(i, x, y + y0); const e = (1 - 0.6 * Math.exp(-Math.min(x, w - x) * 1.5)) * (1 - 0.55 * Math.exp(-(y + y0) * 2.2)) * (1 - 0.6 * Math.exp(-(H - y - y0) * 1.8)); const a = on('ao') ? e : 1; c.set([tint.x * a, tint.y * a, tint.z * a, 1], i * 4); }
      g.setAttribute('color', new THREE.BufferAttribute(c, 4)); const m = new THREE.Mesh(g, stdMaterial({ col: t[0], nor: t[1], orm: t[2], tile: A.tile(key), rough, bump: 0.45 }, attrDefines(g))); m.position.copy(pos); m.rotation.y = ry; this.add(m);
    };
    wall(HX * 2, H, V(0, H / 2, HZ), Math.PI, 'concrete_wall', con, V(0.42, 0.43, 0.46)); wall(HX * 2, H, V(0, H / 2, -HZ), 0, 'concrete_wall', con, V(0.38, 0.39, 0.42));
    wall(HZ * 2, H, V(-HX, H / 2, 0), Math.PI / 2, 'brick', bri, V(0.40, 0.36, 0.36)); wall(HZ * 2, H, V(HX, H / 2, 0), -Math.PI / 2, 'concrete_wall', con, V(0.40, 0.41, 0.44));
    // roller doors
    wall(3.6, 3.3, V(3.2, 1.65, HZ - 0.06), Math.PI, 'shutter', shu, V(0.20, 0.21, 0.24)); wall(3.6, 3.3, V(-3.2, 1.65, HZ - 0.06), Math.PI, 'shutter', shu, V(0.20, 0.21, 0.24)); wall(3.8, 3.3, V(HX - 0.06, 1.65, 3.4), -Math.PI / 2, 'shutter', shu, V(0.22, 0.05, 0.06));
    // ceiling, beams, door frames, ducts, skirting
    const gs: THREE.BufferGeometry[] = [box(0, H + 0.05, 0, HX * 2, 0.1, HZ * 2)], cs = [V(0.012, 0.012, 0.014)];
    for (let z = -6; z <= 6; z += 3) { gs.push(box(0, H - 0.18, z, HX * 2, 0.34, 0.16)); cs.push(V(0.03, 0.03, 0.034)); }
    for (const s of [-1, 1]) { gs.push(box(s * RIG.x, RIG.y + 0.06, 0, RIG.hw * 2 + 0.05, 0.09, RIG.hl * 2 + 0.06)); cs.push(V(0.05, 0.05, 0.055)); }
    for (const x of [-5.6, 5.6]) { gs.push(cyl(0, 0, 0, 0.21, HZ * 2, 20).rotateX(Math.PI / 2).translate(x, H - 0.62, 0)); cs.push(V(0.20, 0.20, 0.21)); for (let z = -7; z < 8; z += 1.4) { gs.push(cyl(0, 0, 0, 0.225, 0.05, 20).rotateX(Math.PI / 2).translate(x, H - 0.62, z)); cs.push(V(0.10, 0.10, 0.11)); } }
    for (const x of [-5.08, -1.32, 1.32, 5.08]) { gs.push(box(x, 1.7, HZ - 0.1, 0.16, 3.4, 0.2)); cs.push(V(0.04, 0.04, 0.045)); } gs.push(box(3.2, 3.4, HZ - 0.14, 3.95, 0.28, 0.28), box(-3.2, 3.4, HZ - 0.14, 3.95, 0.28, 0.28)); cs.push(V(0.04, 0.04, 0.045), V(0.04, 0.04, 0.045));
    this.furniture(gs, cs);
    const sg = mergeGeos(gs, cs); this.add(new THREE.Mesh(sg, stdMaterial({ rough: 0.42, metal: 0.0, name: 'furniture' }, attrDefines(sg))));
    // LED profiles and neon: seen by the camera and the floor mirror. The lacquer gets the big lights as exact rectangles (rig() in shared.ts), so they stay out of the probe
    const tubes: THREE.BufferGeometry[] = [], tc: THREE.Vector3[] = [], white = V(0.86, 0.93, 1.0);
    const tube = (a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, k: number, r = 0.028) => { const l = a.distanceTo(b); tubes.push(new THREE.CylinderGeometry(r, r, l - 0.05, 8).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), b.clone().sub(a).normalize())).translate((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2)); tc.push(c.clone().multiplyScalar(k)); };
    // neon lines on the walls
    const pink = lin('#ff1f6e', V(0, 0, 0)), cyan = lin('#12d6ff', V(0, 0, 0));
    tube(V(-HX + 0.08, 3.0, -HZ + 0.5), V(-HX + 0.08, 3.0, HZ - 0.5), pink, 9, 0.02); tube(V(HX - 0.08, 3.6, -HZ + 0.5), V(HX - 0.08, 3.6, HZ - 0.5), cyan, 9, 0.02); tube(V(-1.25, 0.1, HZ - 0.12), V(-1.25, 4.3, HZ - 0.12), pink, 9, 0.02); tube(V(1.25, 0.1, HZ - 0.12), V(1.25, 4.3, HZ - 0.12), cyan, 9, 0.02);
    tube(V(-HX + 0.5, 3.0, -HZ + 0.08), V(HX - 0.5, 3.0, -HZ + 0.08), pink, 9, 0.02);
    for (let z = -7; z <= 7; z += 2) { this.lamps.push({ x: -HX + 0.5, y: 3, z, color: pink, power: 6, size: 0.8 }, { x: HX - 0.5, y: 3.4, z, color: cyan, power: 5, size: 0.8 }); }
    this.lamps.push({ x: -1.25, y: 1.6, z: HZ - 0.5, color: pink, power: 10, size: 0.8 }, { x: 1.25, y: 1.6, z: HZ - 0.5, color: cyan, power: 10, size: 0.8 });
    const tg = mergeGeos(tubes, tc); this.add(new THREE.Mesh(tg, emitterMaterial(V(1, 1, 1), attrDefines(tg))));
    // two strips under the ceiling along the car, one light line on each long wall
    const lg: THREE.BufferGeometry[] = [], lc: THREE.Vector3[] = [], L = (g: THREE.BufferGeometry, k: number) => { lg.push(g); lc.push(white.clone().multiplyScalar(k)); };
    for (const s of [-1, 1]) { L(box(s * RIG.x, RIG.y, 0, RIG.hw * 2, 0.03, RIG.hl * 2), 14); L(box(s * (HX - 0.09), 2.62, 0, 0.05, 0.09, HZ * 2 - 1.2), 9);
      for (let z = -6; z <= 6; z += 2) this.lamps.push({ x: s * RIG.x, y: RIG.y, z, color: white, power: 8, size: 0.6 }, { x: s * (HX - 0.4), y: 2.6, z, color: white, power: 3.5, size: 0.8 });
      for (const z of [-6.2, 6.2]) L(cyl(s * (HX - 0.1), 2.2, z, 0.03, 4.3, 8), 11); }
    const sg2 = mergeGeos(lg, lc); this.studio = this.add(new THREE.Mesh(sg2, emitterMaterial(V(1, 1, 1), attrDefines(sg2))));
    // sign
    const t = (await A.sign('neon402')) ?? neonTexture('NEON 402', '#ff2a6d'), s = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 0.9), signMaterial(t, 5)); s.position.set(2.27, 2.7, HZ - 0.12); s.rotation.y = Math.PI; this.add(s);
    await this.props();
    if (on('volumetric') && this.q.volumetrics > 0) this.shafts();
  }
  private furniture(gs: THREE.BufferGeometry[], cs: THREE.Vector3[]) {
    const R = rng(12), red = V(0.23, 0.012, 0.016), blk = V(0.018, 0.018, 0.02), steel = V(0.22, 0.225, 0.235), p = (g: THREE.BufferGeometry, c: THREE.Vector3) => { gs.push(g); cs.push(c); };
    // tool chests along the left wall
    for (const [z, c] of [[-1.2, red], [0.4, red], [2.0, blk]] as const) { p(box(-HX + 0.42, 0.55, z, 0.62, 0.92, 1.5), c); p(box(-HX + 0.42, 1.03, z, 0.68, 0.05, 1.56), blk); for (let i = 0; i < 5; i++) { p(box(-HX + 0.735, 0.22 + i * 0.17, z, 0.012, 0.012, 1.38), blk); p(box(-HX + 0.755, 0.285 + i * 0.17, z, 0.02, 0.018, 1.1), steel); } for (const q of [-0.6, 0.6]) p(cyl(-HX + 0.42, 0.05, z + q, 0.05, 0.1), blk); }
    p(box(-HX + 0.06, 1.95, 0.4, 0.04, 1.3, 4.6), V(0.05, 0.052, 0.058)); for (let i = 0; i < 34; i++) { const l = 0.14 + R() * 0.26; p(box(-HX + 0.1, 1.55 + R() * 0.85, -1.7 + i * 0.13, 0.02, l, 0.022 + R() * 0.03), R() < 0.3 ? red : steel); }
    // shelf with parts on the right
    for (const z of [-3.6, -2.0, -0.4, 1.2]) p(box(HX - 0.4, 1.15, z, 0.62, 2.3, 0.05), blk); for (let i = 0; i < 4; i++) p(box(HX - 0.4, 0.12 + i * 0.7, -1.2, 0.62, 0.05, 4.8), blk);
    for (let lv = 0; lv < 3; lv++) for (let z = -3.4; z < 0.9;) { const s = 0.14 + R() * 0.26, w = 0.2 + R() * 0.32, z0 = z; z += w + 0.05 + (R() < 0.3 ? 0.3 : 0); if (Math.abs(((z0 + w / 2 + 3.6) % 1.6) - 0.8) > 0.8 - w / 2 - 0.05) continue; p(box(HX - 0.42, 0.145 + lv * 0.7 + s / 2, z0 + w / 2, 0.34, s, w), [V(0.16, 0.10, 0.05), blk, steel, red, V(0.02, 0.07, 0.13)][(R() * 5) | 0]); }
    // tyre stacks, oil drums
    for (const [x, z, n] of [[-6.9, 6.9, 5], [-6.15, 7.3, 4], [6.9, -6.9, 4], [6.2, 7.2, 5]] as const) for (let i = 0; i < n; i++) { p(new THREE.TorusGeometry(0.25, 0.105, 10, 28).rotateX(Math.PI / 2).translate(x + (R() - 0.5) * 0.05, 0.11 + i * 0.205, z + (R() - 0.5) * 0.05), blk); p(new THREE.TorusGeometry(0.21, 0.02, 6, 24).rotateX(Math.PI / 2).translate(x, 0.2 + i * 0.205, z), V(0.035, 0.035, 0.036)); }
    for (const [x, z, c] of [[-7.3, -6.6, V(0.02, 0.09, 0.16)], [-6.65, -7.1, red]] as const) { p(cyl(x, 0.44, z, 0.29, 0.88, 28), c); for (const y of [0.02, 0.3, 0.6, 0.87]) p(cyl(x, y, z, 0.302, 0.025, 28), c); }
    // engine on a stand
    p(box(6.6, 0.62, 5.2, 0.5, 0.5, 0.75), steel); p(box(6.6, 0.95, 5.2, 0.34, 0.2, 0.7), red); for (let i = 0; i < 4; i++) p(cyl(6.28, 0.78, 4.93 + i * 0.18, 0.03, 0.4, 10), V(0.3, 0.25, 0.2)); p(box(6.6, 0.1, 5.2, 0.8, 0.06, 0.9), blk); p(cyl(6.85, 0.4, 5.2, 0.05, 0.6), blk);
    // two-post lift behind the car
    for (const x of [-2.9, 2.9]) { p(box(x, 1.75, 7.5, 0.34, 3.5, 0.3), V(0.02, 0.05, 0.10)); p(box(x, 0.03, 7.5, 0.7, 0.06, 0.9), blk); p(box(x * 0.86, 0.24, 7.5, 0.5, 0.12, 0.3), blk); } p(box(0, 3.55, 7.5, 6.1, 0.16, 0.24), V(0.02, 0.05, 0.10));
  }
  private async props() {
    // env props if the manifest offers them: name → placements
    const want: [string, number, number, number][] = [['tool_cart', 5.3, 2.6, 1.9], ['tool_chest', -7.4, 4.6, 1.57], ['drill_press', -7.4, 5.6, 1.57], ['steel_shelves', -7.6, -3.4, 1.57], ['barrel', 7.2, 7.3, 0.4], ['generator', 5.0, 7.2, 3.3], ['wooden_crate', -5.2, 7.3, 0.3]]; const P = this.assets.manifest.props ?? {};
    for (const [k, x, z, r] of want) { if (!P[k]) continue; const g = await this.assets.prop(k); if (!g) continue; g.scene.updateMatrixWorld(true); const M = new THREE.Matrix4().makeRotationY(r).setPosition(x, 0, z); g.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const n = new THREE.Mesh(m.geometry, adoptMaterial(m.material as THREE.Material, m.geometry)); n.matrixAutoUpdate = false; n.matrix.multiplyMatrices(M, m.matrixWorld); this.add(n); }); }
  }
  private shafts() {
    const c = new THREE.CylinderGeometry(1, 1, 1, 28, 1, true).translate(0, 0.5, 0), g = new THREE.InstancedBufferGeometry(); g.index = c.index; g.setAttribute('position', c.attributes.position);
    const L: [number, number, number, number, number, number, number, number][] = [[-3.4, 4.6, 3.4, 4.6, 7, 1.3, 3.0, 1.5], [3.4, 4.6, 3.4, 4.6, 1.0, 5.2, 7.5, 1.5], [0, 4.7, 5.9, 4.7, 5, 5.6, 7, 1.7], [-4.6, 3.7, -5.4, 3.7, 4.5, 3.4, 2.4, 1.3], [4.6, 3.7, -5.4, 3.7, 4.5, 3.4, 2.4, 1.3]];
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(new Float32Array(L.flatMap((l) => l.slice(0, 4))), 4)); g.setAttribute('iB', new THREE.InstancedBufferAttribute(new Float32Array(L.flatMap((l) => l.slice(4))), 4)); g.instanceCount = L.length;
    const m = new THREE.Mesh(g, coneMaterial(0.045)); m.frustumCulled = false; m.renderOrder = 18; this.add(m, false); m.layers.disable(L_BAKE);
    // dust in the light
    const n = 220, more = 420, dg = new THREE.InstancedBufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); dg.setIndex([0, 1, 2, 0, 2, 3]); const s = new Float32Array((n + more) * 4), R = rng(2); for (let i = 0; i < s.length; i++) s[i] = R(); dg.setAttribute('iS', new THREE.InstancedBufferAttribute(s, 4)); dg.instanceCount = n;
    const dm = new THREE.Mesh(dg, mat({ name: 'dust', blend: 'add', vs: `attribute vec4 iS; uniform float uTime; varying vec2 vQ; varying float vA; void main(){ vec3 p=vec3((iS.x-.5)*14.,.2+iS.y*4.,(iS.z-.5)*14.)+vec3(sin(uTime*.11+iS.w*40.),sin(uTime*.07+iS.x*50.)*.5,cos(uTime*.09+iS.y*40.))*.5; vec4 v=viewMatrix*vec4(p,1.); float s=.004+.006*iS.w; v.xy+=position.xy*s; vQ=position.xy; vA=smoothstep(.6,2.,-v.z)*(.4+.6*sin(uTime*.6+iS.w*30.)); gl_Position=projectionMatrix*v; }`, fs: `varying vec2 vQ; varying float vA; void main(){ float a=smoothstep(1.,0.,length(vQ)); gl_FragColor=vec4(vec3(.9,.92,1.)*a*a*vA*.55,1.); }` }));
    dm.onBeforeRender = () => { dg.instanceCount = n + Math.round(more * BARN.dust); };   // a barn find brings its dust along
    dm.frustumCulled = false; dm.renderOrder = 19; this.add(dm, false); dm.layers.disable(L_BAKE);
  }
  bake() {
    this.light.bake(this.lamps, true); StreetStrip.off(); G.uFogC.value.set(0.010, 0.012, 0.018); G.uFog.value.set(on('volumetric') ? 0.014 : 0, 0.10, 0, 0.03); G.uWet.value = 0;
    G.uBoxMin.value.set(-HX, 0, -HZ, 1); G.uBoxMax.value.set(HX, H, HZ); G.uBoxPos.value.set(0, 1.1, -0.6);
    G.uRigA.value.set(RIG.x, RIG.y, RIG.hw, RIG.hl); G.uRigAc.value.set(0.86, 0.93, 1.0).multiplyScalar(14); G.uRigB.value.set(4.6, 0.1, 2.6, 8); G.uRigBc.value.set(0.92, 0.96, 1.0).multiplyScalar(4);
    G.uKeyDir.value.set(-0.28, 0.93, -0.24).normalize(); G.uKeyCol.value.set(1.0, 0.95, 0.9).multiplyScalar(1.3); G.uKeyOcc.value = 0.72;
  }
  dispose() { for (const d of this.d) d.dispose(); this.light.dispose(); this.group.removeFromParent(); this.group.clear(); G.uBoxMin.value.w = 0; }
}
