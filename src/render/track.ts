/** City drag strip: loads <TrackId>.glb/.json (or a stand-in), assigns materials, places lamps, props, people, tree and gantry, bakes the light. */
import * as THREE from 'three';
import { QUARTER_MILE, type TrackId } from '../core/types';
import type { Assets, CityJson } from './assets';
import { LightMap, StreetStrip, type Lamp } from './bakes';
import { G, L_BAKE, L_MAIN, L_REFLECT, lin, mat } from './gl/shared';
import { canvas2d, rng } from './gl/textures';
import { roadMaterial, waterMaterial } from './gl/ground';
import { adoptMaterial, attrDefines, coneMaterial, crowdMaterial, emitterMaterial, facadeMaterial, signMaterial, skyMaterial, stdMaterial, windowAtlasMaterial, type FacadeKind } from './gl/worldMaterials';
import { on } from './features';
import { MOOD, type Mood } from './moods';
import { LOOK_BASE, type Look } from './post';
import type { Preset } from './quality';
import { fallbackProp, leafTexture, personGeometry, treeGeometry } from './props';
import { standInCity, standInJson } from './standin';
import { Atmosphere } from './sky';
import { buildTerrain, loadTerrain } from './terrain';
import { box, Gantry, mergeGeos, StartTree } from './trackside';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
export const LANE_X = 2.2, ROAD_HALF = 6.5;
/** row of the module map, same order as STYLE in tools/cities/wfc.py */
const facadeStyle = (id: TrackId, k: FacadeKind) => ({ plaster: id === 'geneva' ? 1 : 0, sandstone: 2, brick: 3, concrete: 4, industrial: 4, glass: 5 })[k];
interface SignSpec { x: number; y: number; z: number; rot: number; w: number; h: number; tex: string | null; text: string; color: string }

export class Track {
  group = new THREE.Group(); lamps: Lamp[] = []; tree = new StartTree(); gantry: Gantry; look: Look; mood: Mood; json: CityJson = {}; far = 1500; cheer = 0.5;
  private light: LightMap; private strip: StreetStrip; private disposables: { dispose(): void }[] = []; private crowdU: THREE.IUniform<number> | null = null;
  private key = V(0, 1, 0); private mats = new Map<string, Promise<THREE.Material>>(); private lampArr = new Float32Array(0); private modules: THREE.Texture | null = null;

  constructor(private assets: Assets, r: THREE.WebGLRenderer, public id: TrackId, public wet: boolean, private q: Preset, private noise: THREE.Texture) {
    this.mood = MOOD[id]; this.look = { ...LOOK_BASE, ...this.mood.look };
    this.gantry = new Gantry(-QUARTER_MILE, ROAD_HALF, 'NEON 402', this.mood.accent);
    this.light = new LightMap(r, -32, 32, 80, -760, 256, 2048); this.strip = new StreetStrip(r, 80, -760, 11);
  }

  async build(progress: (p: number) => void): Promise<void> {
    const A = this.assets, M = this.mood, q = this.q, planar = q.reflection > 0 && on('reflection');
    const [glb, json, sky, land] = await Promise.all([A.city(this.id), A.cityJson(this.id), A.hdri(M.sky ?? this.id), loadTerrain(A.env, this.id)]); progress(0.3);
    this.json = json ?? standInJson(this.id); const J = this.json; this.far = Math.max(900, Number(J.far) || 1500, land ? 4200 : 0);
    this.modules = await A.facades(); if (this.modules) this.disposables.push(this.modules);
    const road = A.manifest.textures.road ? 'road' : 'asphalt';
    const [rc, rn, ro, pc, pn, pud, rub, rip] = await Promise.all([A.surface(road, 'color', 8), A.surface(road, 'normal', 4), A.surface(road, 'orm'), A.surface(M.pave, 'color', 8), A.surface(M.pave, 'normal'), A.fx('puddle_mask'), A.fx('rubber_streaks'), A.fx('water_ripple_normal')]); progress(0.5);
    const skyTex = on('hdri') ? sky : null; if (sky) this.disposables.push(sky);
    const air = new Atmosphere(M.air, land ? V(...land.head.moon) : V(-0.6, 0.45, 0.6).normalize(), M.hor, M.zen); this.disposables.push(air);
    const dome = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 20), skyMaterial({ tex: skyTex, gain: M.hdrGain, horizon: M.hor, zenith: M.zen, tint: M.skyTint, yaw: M.yaw, hdrOnlyTop: M.skyFrom, win: M.win, lut: air.lut, noise: this.noise, moon: air.moon, moonCol: air.moonE.clone().normalize().multiplyScalar(5) }));
    dome.frustumCulled = false; dome.renderOrder = -10; this.add(dome, true, false);
    if (land) {
      // eroded mountains: fine rings in the picture, one coarse mesh for the mirror image and for the lower quality levels
      const hi = q.level === 'high' || q.level === 'ultra', T = buildTerrain(land, air, { hi, fine: hi, cityLight: M.hillGlow, noise: this.noise }); this.disposables.push(land.map, land.splat, T.material);
      for (const m of T.hi) this.add(m, false, false); for (const m of T.lo) { this.add(m, true, false); if (hi) m.layers.disable(L_MAIN); } if (T.pts) this.add(T.pts, true, false);
    }
    // carriageway
    const rg = new THREE.PlaneGeometry(ROAD_HALF * 2 + 0.3, 1000, 1, 20).rotateX(-Math.PI / 2).translate(0, 0, -400);
    this.add(new THREE.Mesh(rg, roadMaterial({
      road: { col: rc, nor: rn, orm: ro }, pave: { col: pc, nor: pn, orm: null }, puddle: pud, rubber: rub, ripple: rip, noise: this.noise,
      tile: [A.tile(road)[0], A.tile(M.pave)[0], 12], halfWidth: ROAD_HALF, finish: -QUARTER_MILE, rain: this.wet ? 1 : 0, taps: q.refTaps, planar,
    })), false, false);
    const warm = V(1, 0.62, 0.32).multiplyScalar(4.2);
    if (glb) await this.city(glb.scene, warm); else await this.standIn(warm);
    progress(0.7);
    this.collectLamps(); await this.placeProps(); this.lampHeads(); this.halos(); this.wires(); await this.trees(); this.crowd(); await this.signs(); this.water(rip); this.jet(); this.cones();
    this.group.add(this.tree.group, this.gantry.group);
    this.lamps.push({ x: 0, y: 6.1, z: -QUARTER_MILE + 0.6, color: lin(M.accent), power: 60, size: 6 }, { x: 0, y: 6.4, z: -QUARTER_MILE + 1, color: V(1, 1, 1), power: 50, size: 5 });
    progress(0.85);
  }
  /** all light bakes; the environment probe is captured by the view afterwards */
  bake(scene: THREE.Scene) {
    const M = this.mood; this.light.bake(this.lamps); this.lampArr = new Float32Array(this.lamps.length * 7);
    this.lamps.forEach((l, i) => this.lampArr.set([l.x, l.y, l.z, l.color.x, l.color.y, l.color.z, l.power], i * 7));
    G.uFogC.value.copy(M.fog); G.uFog.value.set(on('volumetric') ? M.density : 0, M.falloff, 0, M.inscatter); G.uWet.value = this.wet ? 1 : M.damp; G.uBoxMin.value.w = 0; G.uLightI.value = 1;
    this.strip.bake(scene, 24, 8, 12);
  }
  /** detailed street blocks far ahead leave the reflection pass: a blurred puddle cannot show them */
  private chunks: { m: THREE.Mesh; z: number }[] = [];
  cullReflection(camZ: number) { for (const c of this.chunks) if (camZ - c.z > 130) c.m.layers.disable(L_REFLECT); else c.m.layers.enable(L_REFLECT); }
  private add(o: THREE.Object3D, reflect: boolean, bake: boolean) {
    if (reflect) o.layers.enable(L_REFLECT); if (bake) o.layers.enable(L_BAKE); this.group.add(o);
    const m = o as THREE.Mesh; if (m.geometry) this.disposables.push(m.geometry); if (m.material) this.disposables.push(m.material as THREE.Material);
  }

  /* ── city geometry ── */
  private material(name: string, g: THREE.BufferGeometry, warm: THREE.Vector3): Promise<THREE.Material> {
    const d = attrDefines(g), key = name + JSON.stringify(d); let p = this.mats.get(key); if (!p) { p = this.makeMaterial(name, d, warm); this.mats.set(key, p); } return p;
  }
  private async makeMaterial(name: string, d: Record<string, number>, warm: THREE.Vector3): Promise<THREE.Material> {
    const A = this.assets, info = this.json.materials?.[name], M = this.mood, tk0 = info?.texture ?? '';
    if (name.startsWith('Facade_')) {
      const kinds: Record<string, FacadeKind> = { corrugated: 'industrial', concrete_wall: 'concrete', curtain_wall: 'glass' }, n = name.slice(7), kind = (info?.kind as FacadeKind) ?? kinds[n] ?? n, tex = tk0 || n, gl = kind === 'glass';
      const [c, nn] = gl ? [null, null] : await Promise.all([A.surface(tex, 'color'), A.surface(tex, 'normal')]);
      return facadeMaterial({ kind, col: c, nor: nn, tile: A.tile(tex), lit: M.lit * (gl ? 1.35 : 1), bright: gl ? 1.1 : 1.6, shop: 1.7, cool: gl ? 0.72 : 0.2, interior: this.q.interior, warm, mod: this.modules, row: facadeStyle(this.id, kind) }, d);
    }
    if (name.startsWith('Windows')) { const w = info?.windows ?? name.slice(8), [c, e] = await Promise.all([A.window(w, 'color'), A.window(w, 'emissive')]); return windowAtlasMaterial(c, e, A.tile(w), 2.2, d); }
    if (name === 'LightWarm') return emitterMaterial(V(1, 1, 1).multiplyScalar(this.id === 'geneva' ? 3 : 5), d);
    if (name === 'LightCold') return emitterMaterial(V(0.75, 0.9, 1).multiplyScalar(6), d);
    if (name === 'Foliage') return stdMaterial({ base: V(0.9, 1, 0.8), rough: 0.9, sss: 0.7, warm, two: true, name: 'foliage' }, d);
    if (name === 'Metal') return stdMaterial({ rough: 0.45, metal: 0.4, warm, name: 'metal' }, d);
    if (name === 'GlassTower') return facadeMaterial({ kind: 'glass', col: null, nor: null, tile: [12, 14.4], lit: 0.45, bright: 1.1, shop: 2, cool: 0.7, interior: this.q.interior, warm, mod: this.modules, row: facadeStyle(this.id, 'glass') }, d);
    const rib = this.id === 'lausanne' && name === 'Stone', tk = rib ? 'concrete_wall' : tk0;
    const gnd = name.startsWith('Ground'), [c, n, o] = tk ? await Promise.all([A.surface(tk, 'color', gnd ? 8 : 4), A.surface(tk, 'normal'), A.surface(tk, 'orm')]) : [null, null, null];
    const tun = name.startsWith('Tunnel');
    return stdMaterial({ col: c, nor: n, orm: gnd ? o : null, tile: tk ? A.tile(tk) : [1, 1], base: tun ? V(0.36, 0.40, 0.43) : rib ? V(0.40, 0.42, 0.45) : undefined, rough: gnd ? 1 : tun ? 0.16 : 0.8, flat: rib, gloss: tun, warm: tun ? V(0.55, 0.72, 0.95).multiplyScalar(2.2) : rib ? V(0.80, 0.78, 0.74).multiplyScalar(2.2) : warm, name: name.toLowerCase() }, d);
  }
  private async city(root: THREE.Object3D, warm: THREE.Vector3) {
    root.updateMatrixWorld(true); const list: THREE.Mesh[] = []; root.traverse((o) => { if ((o as THREE.Mesh).isMesh) list.push(o as THREE.Mesh); });
    for (const m of list) {
      const name = (m.material as THREE.Material).name, mat = await this.material(name, m.geometry, warm), n = new THREE.Mesh(m.geometry, mat);
      n.matrix.copy(m.matrixWorld); n.matrixAutoUpdate = false; n.matrixWorldNeedsUpdate = true; n.name = m.name + ':' + name; if (name === 'Water') { m.geometry.dispose(); continue; }
      const tris = (m.geometry.index?.count ?? 0) / 3, refl = !name.startsWith('Ground') && !(name === 'Metal' && tris > 9000) && !m.name.startsWith('skyline'); if (refl && m.name.startsWith('near')) { m.geometry.computeBoundingBox(); this.chunks.push({ m: n, z: this.key.copy(m.geometry.boundingBox!.max).applyMatrix4(m.matrixWorld).z }); }
      this.add(n, refl, true);
    }
    this.assets.forgetCity(this.id);
  }
  private async standIn(warm: THREE.Vector3) {
    for (const { name, geo } of standInCity(this.id)) this.add(new THREE.Mesh(geo, await this.material(name, geo, warm)), true, true);
    const g = new THREE.PlaneGeometry(1600, 2600).rotateX(-Math.PI / 2).translate(0, this.json.water?.length ? -4 : -0.3, -500); this.add(new THREE.Mesh(g, stdMaterial({ base: V(0.05, 0.05, 0.055), rough: 0.6 }, attrDefines(g))), false, false);
    const pc = await this.assets.surface(this.mood.pave, 'color'), pn = await this.assets.surface(this.mood.pave, 'normal'), t = this.assets.tile(this.mood.pave);
    const p = new THREE.PlaneGeometry(9, 1000).rotateX(-Math.PI / 2), u = p.attributes.uv, w = p.attributes.position; for (let i = 0; i < 4; i++) u.setXY(i, w.getX(i), w.getZ(i));
    const m = stdMaterial({ col: pc, nor: pn, tile: t, rough: 0.75 }, attrDefines(p)); for (const s of [-1, 1]) { const o = new THREE.Mesh(p, m); o.position.set(s * (ROAD_HALF + 4.8), 0.14, -400); this.add(o, false, false); }
    const kg = mergeGeos([-1, 1].map((s) => box(s * (ROAD_HALF + 0.22), 0.05, -400, 0.24, 0.18, 1000)), [V(0.3, 0.3, 0.29), V(0.3, 0.3, 0.29)]); this.add(new THREE.Mesh(kg, stdMaterial({ rough: 0.7 }, attrDefines(kg))), false, false);
  }

  /* ── light sources ── */
  private collectLamps() {
    const T = this.json.tunnel; if (T) for (const l of this.json.lamps ?? []) if (l.pos[2] <= T.z0 && l.pos[2] >= T.z1) l.color = '#cfe4ff'; // neutral white tubes, sodium lamps outside
    for (const l of this.json.lamps ?? []) {
      const c = lin(l.color ?? '#ffb36b', V(0, 0, 0)), lu = Math.max(0.3, 0.3 * c.x + 0.59 * c.y + 0.11 * c.z); c.multiplyScalar(0.62 / lu);
      this.lamps.push({ x: l.pos[0], y: l.pos[1], z: l.pos[2], color: c, power: this.mood.lampPower * (l.intensity ?? 1) * Math.min(1.4, (l.pos[1] / 8.5) ** 1.6 + 0.05), down: 1, size: 0.2 });
    }
  }
  private lampHeads() {
    const L = this.json.lamps ?? []; if (!L.length) return;
    const g = mergeGeos([box(0, 0, 0, 0.2, 0.05, 0.5)]), im = new THREE.InstancedMesh(g, emitterMaterial(V(1, 1, 1), attrDefines(g)), L.length), M = new THREE.Matrix4(), c = new THREE.Color(), k = V(0, 0, 0);
    L.forEach((l, i) => { M.makeRotationY(Math.PI / 2).setPosition(l.pos[0], l.pos[1] - 0.02, l.pos[2]); im.setMatrixAt(i, M); lin(l.color ?? '#ffb36b', k); c.setRGB(k.x * 34, k.y * 34, k.z * 34); im.setColorAt(i, c); });
    im.frustumCulled = false; this.add(im, true, true);
  }
  /** soft glow around every lamp head: round globes, haze in the fog */
  private halos() {
    const L = this.json.lamps ?? []; if (!L.length || !on('volumetric')) return; const g = new THREE.InstancedBufferGeometry(), a = new Float32Array(L.length * 4), c = new Float32Array(L.length * 3), k = V(0, 0, 0), h = this.mood.halo;
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    L.forEach((l, i) => { lin(l.color ?? '#ffb36b', k); a.set([l.pos[0], l.pos[1], l.pos[2], h], i * 4); c.set([k.x, k.y, k.z], i * 3); });
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('iC', new THREE.InstancedBufferAttribute(c, 3)); g.instanceCount = L.length;
    const m = new THREE.Mesh(g, mat({ name: 'halo', blend: 'add', vs: `attribute vec4 iA; attribute vec3 iC; varying vec2 vQ; varying vec3 vC; void main(){ vec4 v=viewMatrix*vec4(iA.xyz,1.); float d=length(v.xyz); v.xyz*=1.-.9/max(d,1.2); v.xy+=position.xy*iA.w; vQ=position.xy; vC=iC*smoothstep(1.5,5.,d)*exp(-d*.006); gl_Position=projectionMatrix*v; }`,
      fs: `varying vec2 vQ; varying vec3 vC; void main(){ float r=length(vQ); float a=exp(-r*r*70.)*1.6+exp(-r*5.)*.16*smoothstep(1.,.5,r); gl_FragColor=vec4(vC*a,1.); }` }));
    m.frustumCulled = false; m.renderOrder = 17; this.add(m, false, false);
  }
  private cones() {
    const L = (this.json.lamps ?? []).filter((l) => l.pos[1] > 3); if (this.q.volumetrics <= 0 || !L.length || !on('volumetric')) return;
    const c = new THREE.CylinderGeometry(1, 1, 1, 24, 1, true).translate(0, 0.5, 0), g = new THREE.InstancedBufferGeometry(); g.index = c.index; g.setAttribute('position', c.attributes.position);
    const a = new Float32Array(L.length * 4), b = new Float32Array(L.length * 4), k = V(0, 0, 0);
    L.forEach((l, i) => { lin(l.color ?? '#ffb36b', k); a.set([l.pos[0], l.pos[1] - 0.05, l.pos[2], l.pos[1] * 0.95], i * 4); b.set([k.x * 14, k.y * 14, k.z * 14, l.pos[1] * 0.36], i * 4); });
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('iB', new THREE.InstancedBufferAttribute(b, 4)); g.instanceCount = L.length;
    const m = new THREE.Mesh(g, coneMaterial(this.mood.cone * this.q.volumetrics * (this.wet ? 1.35 : 1))); m.frustumCulled = false; m.renderOrder = 18; this.add(m, false, false);
  }

  /* ── instances ── */
  private async placeProps() {
    type P = { pos: number[]; rotY?: number; scale?: number }; const by = new Map<string, P[]>();
    for (const p of this.json.props ?? []) { let l = by.get(p.prop); if (!l) by.set(p.prop, (l = [])); l.push(p); }
    const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = V(1, 1, 1), pos = V(0, 0, 0), Y = V(0, 1, 0);
    for (const [name, l] of by) {
      const chunks = new Map<number, P[]>(); for (const p of l) { const k = l.length > 60 ? Math.floor(p.pos[2] / 200) : 0; let c = chunks.get(k); if (!c) chunks.set(k, (c = [])); c.push(p); }
      const put = (g: THREE.BufferGeometry, m: THREE.Material, local?: THREE.Matrix4) => {
        for (const c of chunks.values()) {
          const im = new THREE.InstancedMesh(g, m, c.length);
          c.forEach((p, i) => { Q.setFromAxisAngle(Y, p.rotY ?? 0); M.compose(pos.set(p.pos[0], p.pos[1], p.pos[2]), Q, S.setScalar(p.scale ?? 1)); if (local) M.multiply(local); im.setMatrixAt(i, M); });
          im.computeBoundingSphere(); im.name = name; this.add(im, name.includes('barrier'), true);
        }
      };
      const glb = await this.assets.prop(name);
      if (glb) { glb.scene.updateMatrixWorld(true); glb.scene.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) put(m.geometry, adoptMaterial(m.material as THREE.Material, m.geometry), m.matrixWorld.clone()); }); }
      else { const g = fallbackProp(name); if (g) put(g, stdMaterial({ rough: name.includes('barrier') ? 0.8 : 0.45 }, attrDefines(g))); }
    }
  }
  private wires() {
    const W = this.json.wires; if (!W?.length) return; const pos: number[] = [];
    for (const [a, b] of W) for (let i = 0; i < 6; i++) for (const t of [i / 6, (i + 1) / 6]) { const sag = 4 * t * (1 - t) * Math.min(0.5, Math.hypot(b[0] - a[0], b[2] - a[2]) * 0.012); pos.push(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag, a[2] + (b[2] - a[2]) * t); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); const m = new THREE.LineBasicMaterial({ color: 0x050607 }); m.toneMapped = false; this.add(new THREE.LineSegments(g, m), false, false);
  }
  private async trees() {
    const T = this.json.trees; if (!T?.length) return; const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = V(0, 1, 0), P = V(0, 0, 0), S = V(1, 1, 1), lib = await this.assets.city('trees');
    type Part = { g: THREE.BufferGeometry; m: THREE.Material; l: THREE.Matrix4 | null }; const kinds: Part[][] = [], of = (t: { kind?: string }, i: number) => { const n = lib ? (t.kind === 'maple' ? 2 : i & 1) : 0; return Math.min(n, kinds.length - 1); };
    if (lib) {
      lib.scene.updateMatrixWorld(true);
      for (const n of ['tree_plane_0', 'tree_plane_1', 'tree_maple_0']) {
        const o = lib.scene.getObjectByName(n), l: Part[] = []; o?.traverse((c) => { const m = c as THREE.Mesh; if (!m.isMesh) return; const s = m.material as THREE.MeshStandardMaterial, leaf = /leaves/i.test(s.name); for (const t of [s.map, s.normalMap, s.roughnessMap, s.aoMap]) if (t && !this.disposables.includes(t)) this.disposables.push(t);
          l.push({ g: m.geometry, l: m.matrixWorld.clone(), m: stdMaterial({ name: leaf ? 'leaves' : 'bark', col: s.map, nor: leaf ? null : s.normalMap, rough: leaf ? 0.7 : 0.9, cut: leaf, sss: leaf ? 0.9 : 0 }, attrDefines(m.geometry)) }); }); if (l.length) kinds.push(l);
      }
    }
    if (!kinds.length) { const { wood, leaves } = treeGeometry(5); kinds.push([{ g: wood, m: stdMaterial({ rough: 0.9 }, attrDefines(wood)), l: null }, { g: leaves, m: stdMaterial({ col: leafTexture(), cut: true, rough: 0.7, sss: 0.9, name: 'leaves' }, attrDefines(leaves)), l: null }]); }
    kinds.forEach((parts, k) => { const list = T.filter((t, i) => of(t as { kind?: string }, i) === k); if (!list.length) return;
      for (const p of parts) { const im = new THREE.InstancedMesh(p.g, p.m, list.length); list.forEach((t, i) => { M.compose(P.set(t.pos[0], t.pos[1], t.pos[2]), Q.setFromAxisAngle(Y, t.rotY ?? 0), S.setScalar(t.scale ?? 1)); if (p.l) M.multiply(p.l); im.setMatrixAt(i, M); }); im.computeBoundingSphere(); im.name = 'trees'; this.add(im, false, true); } });
    this.assets.forgetCity('trees');
  }
  private crowd() {
    const c = this.json.crowd; if (!c?.length) return; const g = personGeometry(), n = Math.min(c.length, this.q.level === 'low' ? 60 : this.q.level === 'ultra' ? 160 : 90), R = rng(9), s = new Float32Array(n * 4), m = crowdMaterial(), im = new THREE.InstancedMesh(g, m, n), M = new THREE.Matrix4();
    for (let i = 0; i < n; i++) { const p = c[i]; M.makeRotationY(p.rotY ?? 0).setPosition(p.pos[0], p.pos[1], p.pos[2]); im.setMatrixAt(i, M); s.set([R(), R(), R(), R()], i * 4); }
    g.setAttribute('iSeed', new THREE.InstancedBufferAttribute(s, 4)); im.computeBoundingSphere(); im.name = 'crowd'; this.crowdU = m.uniforms.uCheer as THREE.IUniform<number>; this.add(im, false, true);
  }
  /* ── neon signs ── */
  private async signs() {
    const names = Object.keys(this.assets.manifest.signs), R = rng(33), list: SignSpec[] = [];
    for (const s of this.json.signs ?? []) list.push({ x: s.pos[0], y: s.pos[1], z: s.pos[2], rot: s.rotY, w: s.w, h: s.h, tex: ((s.image ?? s.sign) as string) || null, text: s.text ?? '', color: s.color ?? '#ffffff' });
    // extra vertical neon on the real facades: ray cast from the street
    const near = this.group.children.filter((o) => ((o as THREE.Mesh).material as THREE.Material | undefined)?.name?.startsWith('facade')), rc = new THREE.Raycaster(); rc.layers.set(L_BAKE); this.group.updateMatrixWorld(true);
    const cols = ['#ff2a6d', '#19e0ff', '#ffb01a', '#8a4bff', '#2bff88', '#ff5a1f'], words = this.mood.neon, O = V(0, 0, 0), D = V(0, 0, 0);
    if (near.length && this.mood.signs > 0) for (let z = 24, i = 0; z > -700; z -= 17 / this.mood.signs, i++) {
      const s = i & 1 ? 1 : -1; rc.set(O.set(0, 6, z), D.set(s, 0, 0)); rc.far = 30; const h = rc.intersectObjects(near, false)[0]; if (!h || h.distance < 9) continue;
      list.push({ x: s * (h.distance - 0.75), y: 5.6 + R() * 2.4, z, rot: 0, w: 1.15, h: 4.4, tex: null, text: '|' + words[(R() * words.length) | 0], color: cols[(R() * cols.length) | 0] });
    }
    const cache = new Map<string, THREE.Texture>();
    for (const s of list) {
      let t: THREE.Texture | null = s.tex ? await this.assets.sign(s.tex) : null; if (!t && !s.text && names.length) t = await this.assets.sign(names[(R() * names.length) | 0]);
      if (!t) { const k = s.text + s.color; t = cache.get(k) ?? null; if (!t) { t = neonTexture(s.text || 'NEON', s.color); cache.set(k, t); this.disposables.push(t); } }
      const o = new THREE.Mesh(new THREE.PlaneGeometry(s.w, s.h), signMaterial(t, 5.5, R() < 0.25 ? 0.7 : 0)); o.position.set(s.x, s.y, s.z); o.rotation.y = s.rot; this.add(o, true, true);
      const c = s.text ? lin(s.color, V(0, 0, 0)) : V(1, 0.35, 0.6), off = s.text[0] === '|' ? 0 : 1.2 * Math.sin(s.rot);
      this.lamps.push({ x: s.x + off, y: s.y - s.h * 0.3, z: s.z, color: c, power: 20 + s.w * s.h * 7, size: s.w * 0.5 });
    }
  }
  private water(rip: THREE.Texture | null) {
    for (const w of this.json.water ?? []) {
      const g = new THREE.PlaneGeometry(w.x1 - w.x0, Math.abs(w.z1 - w.z0)).rotateX(-Math.PI / 2).translate((w.x0 + w.x1) / 2, w.y, (w.z0 + w.z1) / 2);
      this.add(new THREE.Mesh(g, waterMaterial({ ripple: rip, deep: this.mood.water ?? V(0.004, 0.012, 0.018), taps: this.q.refTaps, planar: this.q.reflection > 0 && on('reflection') })), false, true);
    }
  }

  /** Jet d'Eau: a narrow column of water that rises fast, breaks into mist and drifts down with the wind; lit from below */
  private jet() {
    const J = this.json.jet as { pos: number[]; height: number; wind: number[] } | undefined; if (!J || !on('particles')) return;
    const n = 420, g = new THREE.InstancedBufferGeometry(), R = rng(21), s = new Float32Array(n * 4); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); for (let i = 0; i < s.length; i++) s[i] = R(); g.setAttribute('iS', new THREE.InstancedBufferAttribute(s, 4)); g.instanceCount = n;
    const m = new THREE.Mesh(g, mat({ name: 'jet', blend: 'add', u: { uJ: { value: new THREE.Vector4(J.pos[0], J.pos[1], J.pos[2], J.height) }, uWi: { value: new THREE.Vector3(J.wind[0], 0, J.wind[2]) }, uN: { value: this.noise } },
      vs: `attribute vec4 iS; uniform vec4 uJ; uniform vec3 uWi; uniform float uTime; varying vec2 vQ; varying vec4 vC; varying vec2 vO;
        void main(){ float t=fract(iS.x+uTime*.085); float up=step(iS.w,.42); float h,sz; vec3 p=uJ.xyz; float k;
          if(up>.5){ k=t; h=1.-(1.-k)*(1.-k); sz=mix(.9,4.2,k*k); p.xz+=uWi.xz*k*k*.16+(iS.yz-.5)*mix(.3,3.,k); }
          else { k=t; h=(1.-k*k)*(.99-.10*iS.y); sz=mix(4.,11.,k); p.xz+=uWi.xz*(.16+k*(.75+.5*iS.z))+(iS.yz-.5)*mix(3.,15.,k); }
          p.y+=h*uJ.w; vec4 v=viewMatrix*vec4(p,1.); v.xy+=position.xy*vec2(sz,sz*(up>.5?2.4:1.5)); vQ=position.xy; vO=iS.yz*7.+uTime*.03;
          float a=up>.5?.30*(1.-.55*k):.055*smoothstep(0.,.12,k)*pow(1.-k,1.3); vC=vec4(mix(vec3(1.,.95,.86),vec3(.62,.78,1.),smoothstep(.1,.9,h)),a*(1.25-.7*h)); gl_Position=projectionMatrix*v; }`,
      fs: `varying vec2 vQ; varying vec4 vC; varying vec2 vO; uniform sampler2D uN; void main(){ float r=1.-smoothstep(0.,1.,length(vQ)); float n=texture2D(uN,vQ*.16+vO).b; gl_FragColor=vec4(vC.rgb*vC.a*r*r*smoothstep(.22,.75,n)*3.6,1.); }` }));
    m.frustumCulled = false; m.renderOrder = 5; this.add(m, true, false);
  }

  /** shadow casting key = mean of the surrounding lamps, weighted by the cube of their light: the nearest one dominates and nothing pops when it changes */
  updateKey(x: number, z: number) {
    const a = this.lampArr, d = this.key.set(0, 0, 0), c = G.uKeyCol.value.set(0, 0, 0); let s1 = 1e-5, s2 = 1e-9, s3 = 1e-12;
    for (let i = 0; i < a.length; i += 7) {
      const dx = a[i] - x, dz = a[i + 2] - z, d2 = dx * dx + dz * dz; if (d2 > 1600) continue;
      const h = Math.max(a[i + 1], 1), r = Math.sqrt(d2 + h * h), w = a[i + 6] * h / (r * r * r), w3 = w * w * w; s1 += w; s2 += w * w; s3 += w3;
      d.x += dx / r * w3; d.y += Math.max(h - 0.5, 2.5) / r * w3; d.z += dz / r * w3; c.x += a[i + 3] * w3; c.y += a[i + 4] * w3; c.z += a[i + 5] * w3;
    }
    if (s1 < 1e-4) { c.set(0, 0, 0); G.uKeyOcc.value = 0; G.uKeyDir.value.set(0.2, 0.95, 0.1).normalize(); return; }
    d.normalize(); if (d.y < 0.42) { d.y = 0.42; d.normalize(); }
    G.uKeyDir.value.copy(d); c.multiplyScalar(0.6 / s2); G.uKeyOcc.value = 0.94 * Math.min(1, 0.55 + 1.1 * s3 / (s2 * s1));
  }
  /** the eight lamps that matter for the road highlights in front of the camera; weights fade in and out with distance */
  updateLamps(z: number) {
    const a = this.lampArr, S = G.uLs.value, C = G.uLc.value; let n = 0;
    for (let i = 0; i < 8; i++) S[i].w = 0;
    for (let i = 0; i < a.length; i += 7) {
      const d = z - a[i + 2]; if (d < -14 || d > 92 || a[i + 1] < 4.5) continue; const w = Math.min(1, (d + 14) / 10, (92 - d) / 25) * a[i + 6]; let k = n;
      if (n < 8) n++; else { k = 0; for (let j = 1; j < 8; j++) if (S[j].w < S[k].w) k = j; if (S[k].w >= w) continue; }
      S[k].set(a[i], a[i + 1], a[i + 2], w); C[k].set(a[i + 3], a[i + 4], a[i + 5]);
    }
  }
  update(dt: number, racing: boolean) { this.tree.update(dt, racing); if (this.crowdU) this.crowdU.value += (this.cheer - this.crowdU.value) * Math.min(1, dt * 2); }
  dispose() { for (const d of this.disposables) d.dispose(); this.light.dispose(); this.strip.dispose(); this.tree.dispose(); this.gantry.dispose(); this.group.removeFromParent(); this.group.clear(); StreetStrip.off(); }
}

/** neon tube lettering; "|" prefix = stacked vertical sign */
export function neonTexture(text: string, color: string): THREE.Texture {
  const vert = text[0] === '|', s = vert ? text.slice(1) : text, w = vert ? 128 : 512, h = vert ? 512 : 256, { c, x } = canvas2d(w, h), font = '"Roboto Condensed","Arial Narrow",Roboto,Inter,sans-serif';
  x.fillStyle = '#030305'; x.fillRect(0, 0, w, h); x.lineJoin = 'round'; x.textAlign = 'center'; x.textBaseline = 'middle';
  const tube = (f: () => void) => { x.shadowColor = color; x.shadowBlur = 26; x.strokeStyle = color; x.lineWidth = 9; f(); f(); x.shadowBlur = 6; x.strokeStyle = '#ffffff'; x.lineWidth = 3; f(); };
  tube(() => { x.beginPath(); x.roundRect(12, 12, w - 24, h - 24, 16); x.stroke(); });
  if (vert) { const n = s.length, st = (h - 56) / n; x.font = `700 ${Math.min(st, 72)}px ${font}`; tube(() => { for (let i = 0; i < n; i++) x.strokeText(s[i], w / 2, 28 + st * (i + 0.54)); }); }
  else { let f = 150; do { f -= 6; x.font = `700 ${f}px ${font}`; } while (x.measureText(s).width > w - 70); tube(() => x.strokeText(s, w / 2, h / 2 + 6)); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
