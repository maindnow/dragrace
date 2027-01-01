/** NEON 402 renderer. `View` implements the shared contract in core/types.ts. */
import * as THREE from 'three';
import { QUARTER_MILE, type CarState, type CarVisual, type GarageFocus, type Quality, type RaceCam, type RaceEvent, type RacePhase, type RaceSnapshot, type ViewApi, type ViewStats, type Weather, type TrackId } from '../core/types';
import { Assets } from './assets';
import { KeyShadow, PlanarReflection } from './bakes';
import { GarageCam, RaceCams } from './cameras';
import { CarRig } from './car';
import { on } from './features';
import { CarFx, Glares, Rain, Smoke, Sparks } from './fx';
import { Extras } from './extras';
import { Garage } from './garage';
import { REFL } from './gl/ground';
import { G, L_MAIN } from './gl/shared';
import { flakeTexture, noiseTexture, smokeTexture } from './gl/textures';
import type { CarTextures } from './gl/carMaterials';
import { Post } from './post';
import { Adaptive, PRESETS, type Preset } from './quality';
import { LANE_X, Track } from './track';

type Mode = 'none' | 'garage' | 'race';
const FIN = 5;                                            // composite only samples, no allocation

export class View implements ViewApi {
  readonly renderer: THREE.WebGLRenderer; readonly assets = new Assets(); readonly scene = new THREE.Scene(); readonly camera = new THREE.PerspectiveCamera(40, 2, 0.12, 1500);
  private post: Post; private ad = new Adaptive(); private preset: Preset = PRESETS.high; private shadow!: KeyShadow; private refl: PlanarReflection | null = null;
  private tex!: CarTextures & { smoke: THREE.Texture }; private mode: Mode = 'none'; private garage: Garage | null = null; private track: Track | null = null;
  private cars: [CarRig | null, CarRig | null] = [null, null]; private fx: [CarFx | null, CarFx | null] = [null, null];
  private gcam = new GarageCam(); private rcam = new RaceCams(); private smoke!: Smoke; private sparks!: Sparks; private rain: Rain | null = null; private glares!: Glares; private extras!: Extras;
  private pmrem!: THREE.PMREMGenerator; private envRT: THREE.WebGLRenderTarget | null = null; private baseRT: THREE.WebGLRenderTarget | null = null;
  private mb = true; private busy = 0; private lost = false; private seq = 0; private last: { g?: [CarVisual, GarageFocus]; r?: [TrackId, Weather, CarVisual, CarVisual | null, number] } = {};
  private phase: RacePhase = 'stage'; private prevVP = new THREE.Matrix4(); private vp = new THREE.Matrix4(); private prevCar = [new THREE.Vector3(), new THREE.Vector3()]; private hasPrev = false; private flash = 0; private fade = 1;
  private smokeAcc = [0, 0]; private tmp = new THREE.Vector3(); private center = new THREE.Vector3(); private camVel = new THREE.Vector3(); private camPrev = new THREE.Vector3(); private info = { calls: 0, tris: 0 }; private cssW = 0; private cssH = 0; private dt = 1 / 60; private garageKey = '';

  constructor(private canvas: HTMLCanvasElement) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
    const r = this.renderer; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.shadowMap.enabled = false; r.info.autoReset = false; r.setPixelRatio(1); r.setClearColor(0x000000, 0);
    r.debug.checkShaderErrors = !!(import.meta.env?.DEV); this.post = new Post(r); this.scene.matrixWorldAutoUpdate = true; this.camera.layers.set(L_MAIN);
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.lost = true; });
    canvas.addEventListener('webglcontextrestored', () => { this.lost = false; void this.restore(); });
  }

  async init(onProgress: (p: number, label: string) => void): Promise<void> {
    onProgress(0.05, 'manifest'); await this.assets.init();
    onProgress(0.2, 'textures'); this.tex = { flake: flakeTexture(), noise: noiseTexture(), smoke: smokeTexture() };
    const dirt = await this.assets.fx('lens_dirt', false); if (dirt) this.post.u.tDirt.value = dirt;
    this.pmrem = new THREE.PMREMGenerator(this.renderer); this.smoke = new Smoke(this.tex.smoke, 260); this.sparks = new Sparks(); this.glares = new Glares(); this.scene.add(this.smoke.mesh, this.sparks.mesh, this.glares.mesh);
    this.extras = new Extras(this.renderer, this.post); onProgress(0.6, 'targets'); this.applyPreset(); onProgress(1, 'ready');
  }
  resize(): void { this.cssW = 0; this.ensureSize(); }
  private ensureSize() {
    const w = this.canvas.clientWidth || innerWidth, h = this.canvas.clientHeight || innerHeight; if (w === this.cssW && h === this.cssH) return; this.cssW = w; this.cssH = h; this.allocate();
  }
  private allocate() {
    const p = this.preset, asp = Math.max(0.5, this.cssW / Math.max(1, this.cssH)), dpr = Math.min(globalThis.devicePixelRatio || 1, 3), oh = Math.min(p.out, Math.round(this.cssH * dpr)), ih = Math.min(oh, Math.round(p.height * this.ad.scale)) & ~1, iw = Math.round(ih * asp) & ~1;
    this.renderer.setSize(Math.round(oh * asp), oh, false); this.post.setup(p, iw, ih); this.camera.aspect = asp;
    this.refl?.dispose(); this.refl = p.reflection > 0 && on('reflection') ? new PlanarReflection(this.renderer, iw * p.reflection, ih * p.reflection, !!this.renderer.getContext().getExtension('EXT_color_buffer_float')) : null; this.hasPrev = false;
  }
  private applyPreset() {
    this.preset = PRESETS[this.ad.level]; G.uSurf.value.x = this.ad.level === 'low' ? 0 : this.ad.level === 'medium' ? 0.7 : 1; this.shadow?.dispose(); this.shadow = new KeyShadow(this.renderer, this.preset.shadow); this.shadow.render(this.scene, this.center.set(0, -99, 0), 1); G.uShP.value.z = on('shadow') ? 1 : 0; this.cssW = 0; this.ensureSize();
  }
  setQuality(q: Quality): void {
    const old = this.ad.level; this.ad.set(q); if (!this.tex) return; if (this.ad.level !== old) { this.applyPreset(); void this.restore(); } else { this.cssW = 0; this.ensureSize(); }
  }
  setMotionBlur(on: boolean): void { this.mb = on; }

  /* ───────── scenes ───────── */
  private async rebuildEnv(key: string, pos: THREE.Vector3, far: number) {
    // 1st: HDRI as ambient, 2nd: probe of the real scene lit by it
    const h = on('hdri') ? await this.assets.hdri(key) : null; this.baseRT?.dispose(); this.baseRT = null;
    if (h) { this.baseRT = this.pmrem.fromEquirectangular(h) as unknown as THREE.WebGLRenderTarget; h.dispose(); } else { const s = new THREE.Scene(); s.background = new THREE.Color(0.03, 0.035, 0.05); this.baseRT = this.pmrem.fromScene(s) as unknown as THREE.WebGLRenderTarget; }
    const setEnv = (t: THREE.WebGLRenderTarget) => { G.uEnv.value = t.texture; G.uEnvP.value.x = Math.max(1, (t.texture.mipmaps?.length ?? 6) - 1); };
    G.uEnvP.value.set(5, key === 'garage' ? 0.10 : 0.35, key === 'garage' ? 0.08 : 0.30, 0); setEnv(this.baseRT);
    const vis = this.cars.map((c) => { const v = c?.group.visible ?? false; if (c) c.group.visible = false; return v; }), re = REFL.uReflOn.value, up = G.uStripUp.value.w, cp = G.uCarP.value.map((v) => v.w); REFL.uReflOn.value = 0; G.uStripUp.value.w = 0; G.uCarP.value.forEach((v) => (v.w = 0)); this.smoke.mesh.visible = this.sparks.mesh.visible = this.glares.mesh.visible = false;
    this.shadow.render(this.scene, this.center.set(0, 0, 0), 5);
    const neu = this.pmrem.fromScene(this.scene, 0, 0.1, far, { position: pos }) as unknown as THREE.WebGLRenderTarget; this.envRT?.dispose(); this.envRT = neu; setEnv(neu); G.uEnvP.value.set(G.uEnvP.value.x, 1, 1, 0);
    REFL.uReflOn.value = re; G.uStripUp.value.w = up; G.uCarP.value.forEach((v, i) => (v.w = cp[i])); this.cars.forEach((c, i) => { if (c) c.group.visible = vis[i]; });
  }
  private async car(i: 0 | 1, v: CarVisual | null): Promise<void> {
    if (!v) { this.fx[i]?.dispose(); this.fx[i] = null; this.cars[i]?.dispose(); this.cars[i] = null; G.uCarP.value[i].w = 0; return; }
    let c = this.cars[i]; if (!c) { c = this.cars[i] = new CarRig(this.assets, this.renderer, this.tex, i); this.scene.add(c.group); }
    const idOld = c.visual?.carId, exhaust = c.nodes.exhaust_L; await c.load(v); if (idOld !== v.carId || c.nodes.exhaust_L !== exhaust || !this.fx[i]) { this.fx[i]?.dispose(); this.fx[i] = new CarFx(c.group, c.body, c.nodes, c.dim); }
  }
  /** scene changes share the cars and textures, so they run one after another; an outdated request is skipped and its caller waits for the newer one */
  private queue: Promise<void> = Promise.resolve(); private stale = false;
  private async turn(build: () => Promise<void>): Promise<void> {
    const my = ++this.seq, run = this.queue.then(() => (my === this.seq ? build() : undefined)); this.queue = run.catch(() => undefined); await run; if (my !== this.seq) await this.queue;
  }
  /** empties the stage; after a quality change or a lost context nothing of the old scene can be used again */
  private async clearStage(keep: (path: string) => boolean) { this.leave(); await this.assets.releaseTextures(this.stale ? () => false : keep); if (this.stale) { this.stale = false; this.applyPreset(); } }
  showGarage(car: CarVisual, focus: GarageFocus): Promise<void> { this.last = { g: [car, focus] }; this.gcam.set(focus); return this.turn(() => this.buildGarage(car)); }
  private async buildGarage(car: CarVisual): Promise<void> {
    if (this.mode === 'garage' && this.garage && !this.stale) { await this.car(0, car); this.poseGarage(); return; }
    this.busy++;
    try {
      if (this.ad.commit()) this.stale = true; await this.clearStage((p) => /garage_floor|concrete_wall|brick|shutter|fx\/|neon402/.test(p));
      const g = new Garage(this.assets, this.renderer, this.preset, this.tex.noise); this.garage = g; this.scene.add(g.group); this.camera.far = 60; await Promise.all([g.build(), this.car(1, null), this.car(0, car)]);
      this.assets.releaseCars([car.carId]); g.bake(); this.poseGarage(); if (g.studio) g.studio.visible = false; await this.rebuildEnv('garage', new THREE.Vector3(0, 1.1, -0.6), 40); if (g.studio) g.studio.visible = true; G.uEnvP.value.z = 1.5; this.post.applyLook(this.look(g.look)); this.gcam.jump(); this.mode = 'garage'; await this.warm();
    } finally { this.busy--; }
  }
  private look(l: Garage['look']) { return on('grade') ? l : { ...l, contrast: 1, saturation: 1, lift: new THREE.Vector3(), gain: new THREE.Vector3(1, 1, 1), shadowTint: new THREE.Vector3(), highTint: new THREE.Vector3(1, 1, 1), vignette: 0, grain: 0 }; }
  private poseGarage() { const c = this.cars[0]; if (!c) return; c.group.position.set(0, 0, 0); c.headOn = 0.35; c.cool(); c.setDriver(false); c.update(0, null, 0); c.lights(0, false, 0); c.publish(); }
  /** area covered by menus in CSS px */
  setInsets(left: number, bottom: number): void { const w = this.canvas.clientWidth || 1, h = this.canvas.clientHeight || 1; this.gcam.insets(Math.min(0.6, left / w), Math.min(0.5, bottom / h)); this.rcam.insets(Math.min(0.6, left / w)); }
  orbit(dx: number, dy: number, zoom: number): void { this.gcam.orbit(dx, dy, zoom); }

  setupRace(track: TrackId, weather: Weather, player: CarVisual, rival: CarVisual | null, distance: number): Promise<void> { this.last = { r: [track, weather, player, rival, distance] }; return this.turn(() => this.buildRace(track, weather, player, rival, distance)); }
  private async buildRace(track: TrackId, weather: Weather, player: CarVisual, rival: CarVisual | null, distance: number): Promise<void> {
    this.busy++;
    try {
      if (this.ad.commit()) this.stale = true; const same = !this.stale && this.mode === 'race' && this.track?.id === track && this.track.weather === weather && this.track.distance === distance;
      if (!same) {
        await this.clearStage((p) => /fx\/|textures\/road|signs\//.test(p)); const t = new Track(this.assets, this.renderer, track, weather, this.preset, this.tex.noise, distance); this.track = t; this.scene.add(t.group);
        await Promise.all([t.build(() => undefined), this.car(0, player), this.car(1, rival)]); this.camera.far = t.far; this.scene.updateMatrixWorld(true); t.bake(this.scene); await this.rebuildEnv(track, new THREE.Vector3(0, 1.4, t.probeZ), t.far); G.uEnvP.value.y = t.mood.spec ?? 1; G.uEnvP.value.z = t.mood.fill ?? 1; t.reveal();
        if (t.wet && on('particles')) { this.rain = new Rain(this.preset.rain, t.roof); this.scene.add(this.rain.mesh); } await this.extras.enter(this.scene, t, this.preset, this.camera);
      } else { await Promise.all([this.car(0, player), this.car(1, rival)]); this.track!.gantry.reset(); this.track!.tree.reset(); }
      this.assets.releaseCars([player.carId, ...(rival ? [rival.carId] : [])]); this.post.applyLook(this.look(this.track!.look)); this.rcam.finish = distance; this.rcam.reset(); G.uFill.value = 1; this.extras.reset(); this.smoke.clear(); this.sparks.clear(); this.phase = 'stage'; this.hasPrev = false; this.track!.cheer = 0.45;
      for (const c of this.cars) if (c) { c.headOn = 1; c.setDriver(true); } this.mode = 'race'; if (!same) await this.warm();
    } finally { this.busy--; }
  }
  async showTitle(player: CarVisual, rival: CarVisual): Promise<void> { this.rcam.set('title'); await this.setupRace('zurich', 'rain', player, rival, QUARTER_MILE); }
  private leave() { this.extras?.leave(); this.garage?.dispose(); this.garage = null; this.track?.dispose(); this.track = null; this.rain?.dispose(); this.rain = null; this.mode = 'none'; this.smoke?.clear(); this.sparks?.clear(); this.garageKey = ''; }
  /** compile every program and draw once behind the loading screen, so the first real frame does not hitch */
  private async warm() {
    this.scene.updateMatrixWorld(true); const hidden: THREE.Object3D[] = []; this.scene.traverse((o) => { if (!o.visible) { hidden.push(o); o.visible = true; } });
    await Promise.all([this.renderer.compileAsync(this.scene, this.camera), this.post.compile()]); for (const o of hidden) o.visible = false; if (this.mode === 'race') { this.step(1e-3, this.cars[1] ? IDLE : IDLE_SOLO); } else this.step(1e-3, null); this.draw(); this.ad.pause(2.5); this.hasPrev = false;
  }
  private async restore() {
    const l = this.last; if (!l.g && !l.r) return; this.stale = true; if (l.r) await this.setupRace(...l.r); else if (l.g) await this.showGarage(...l.g);
  }

  /** the cars jump back to the start line: no motion blur across the jump, no old smoke */
  restage(): void { this.hasPrev = false; this.smoke.clear(); this.sparks.clear(); this.extras.reset(); this.flash = 0; G.uWind.value.set(0, 0); for (const c of this.cars) c?.cool(); }

  /* ───────── race input ───────── */
  setRaceCam(cam: RaceCam): void { this.rcam.set(cam); }
  raceEvent(e: RaceEvent): void {
    const t = this.track; if (!t) return;
    switch (e.t) {
      case 'tree': t.tree.event(e); break;
      case 'launch': { const c = this.cars[e.lane]; if (e.lane === 0) { this.rcam.launch(e.grade === 'perfect' ? 1 : 0.7); this.rcam.impulse(0.6); } this.fx[e.lane]?.backfire(0.7); if (c && on('particles')) for (let i = 0; i < 14; i++) this.puff(c, i & 1, 1, 0.9); t.cheer = 1; break; }
      case 'shift': this.fx[e.lane]?.backfire(e.grade === 'perfect' ? 0.9 : 0.5); if (e.lane === 0) this.rcam.impulse(e.grade === 'perfect' ? 0.35 : 0.2); break;
      case 'backfire': { this.fx[e.lane]?.backfire(1); const c = this.cars[e.lane]; if (c && on('particles')) { const n = c.nodes.exhaust_R; this.sparks.burst(c.group.position.x + n.x, n.y, c.group.position.z + n.z, 14, 3); } break; }
      case 'nitro': if (e.lane === 0 && e.on) { this.rcam.impulse(0.7); this.flash = 0.5; } break;
      case 'finish': t.gantry.time(e.lane, e.et, e.trap * 3.6); t.cheer = 1; break;
      case 'phase': this.phase = e.phase; if (e.phase === 'burnout' || e.phase === 'stage') { t.tree.reset(); t.gantry.reset(); this.rcam.reset(); t.cheer = 0.45; } break;
    }
  }
  private puff(c: CarRig, right: number, slip: number, k: number, speed = 0) {
    const w = c.wheels[2 + right], g = c.group.position, a = Math.random, wet = this.track?.wet;
    if (wet) this.smoke.spawn(g.x + w.pos.x + (a() - 0.5) * 0.3, 0.2, g.z + w.pos.z + 0.35, (a() - 0.5) * 1.2, 1.2 + a() * 1.4, 2 + a() * 3 - speed * (0.5 + 0.25 * a()), 0.2, 1.9, 0.55 + a() * 0.6, 0.34 * k, 0.9);
    else this.smoke.spawn(g.x + w.pos.x + (a() - 0.5) * 0.25, 0.18, g.z + w.pos.z + 0.3, (right ? 1 : -1) * a() * 1.1, 0.45 + a() * 0.9, 1.0 + a() * 2.6 * slip - speed * (0.35 + 0.45 * a()), 0.24, 1.0 + a() * 0.9, 0.9 + a() * 1.3, 0.55 * k, 1);
  }

  /* ───────── frame ───────── */
  frame(dt: number, snap: RaceSnapshot | null): void {
    if (this.lost || this.mode === 'none' || this.busy) return; this.ensureSize(); const d = Math.min(dt, 0.1); this.step(d, snap ?? (this.mode === 'race' && this.rcam.mode === 'title' ? IDLE : null)); this.draw(); if (this.ad.tick(dt)) this.allocate();
  }
  /** advance animation without drawing (also used by the screenshot tests) */
  step(dt: number, snap: RaceSnapshot | null): void {
    this.dt = Math.max(dt, 1e-4); G.uTime.value = (G.uTime.value + dt) % 3600; this.post.u.uTime.value = G.uTime.value % 64; const cam = this.camera, U = this.post.u; this.glares.begin();
    if (this.mode === 'garage') {
      G.uFill.value = 1; G.uSurf.value.y = 0;
      const c = this.cars[0]; if (c) { c.update(dt, null, 0); c.lights(0, false, 0); c.publish(); this.fx[0]?.update(dt, false, G.uHead.value[0], 0); this.gcam.update(dt, cam, c.dim); }
      U.uAOI.value = 0.8; U.uMB.value = 0; U.uCA.value = 0; U.uFlash.value.set(0, 0, 0); U.uHeat.value.w = 0;
    } else if (this.mode === 'race' && snap && this.track) {
      const T = this.track, S = snap.cars; this.phase = snap.phase; const me = S[0], w = snap.wait, race = snap.phase === 'race'; const green = this.green; green[0] = race && !(w && w[0] > 0); green[1] = race && !(w && w[1] > 0);
      for (const i of [0, 1] as const) {
        const c = this.cars[i], s = S[i]; if (!c) continue; c.group.visible = !!s; if (!s) { c.publish(); continue; }
        c.group.position.set(i ? LANE_X : -LANE_X, 0, -s.distance - 0.55 - c.wheels[0].pos.z - c.wheels[0].r * 0.2);
        const braking = s.finished || (s.launched ? s.throttle < 0.02 && s.speed > 1 : s.speed < 1 && !green[i]); c.update(dt, s, braking ? 1 : 0); const f = this.fx[i]!.update(dt, s.nitroActive, G.uHead.value[i], on('volumetric') ? (T.wet ? 1.25 : 0.8 * (T.mood.beam ?? 1)) : 0, s.nitroLeft); c.lights(braking ? 1 : 0, s.nitroActive, f); c.publish();
        if (i) c.setLod(!this.rcam.finishCam && Math.abs(c.group.position.z - cam.position.z) > this.preset.lodDist);   // distance only: start, chase and finish show the full model
        c.setWheelLod(Math.abs(c.group.position.z - cam.position.z) > 13);
        this.emit(c, s, i, snap.phase, dt); this.glare(c, braking);
      }
      G.uSurf.value.y = me.speed; G.uWind.value.x += dt * Math.min(me.speed * 0.1, 3); G.uWind.value.y = (G.uWind.value.y + dt * 0.02 * Math.min(me.speed * 0.6, 24)) % 1; this.rcam.update(dt, cam, this.shift(me), S[1] && this.cars[1] ? this.shift2(S[1]) : null, snap.phase, this.cars[0]!.dim); const z = this.cars[0]!.group.position.z; T.updateKey(-LANE_X, z); T.updateLamps(cam.position.z); T.cullReflection(cam.position.z); T.cullOutside(cam); T.update(dt, green); this.extras.update(dt, this.cars, S, snap.phase, cam.position.z);
      const hero = this.rcam.heroCam; G.uFill.value += ((hero ? 4.5 : 1) - G.uFill.value) * Math.min(1, dt * 6); for (const c of this.cars) if (c) c.headOn += ((hero ? 0.3 : 1) - c.headOn) * Math.min(1, dt * 6);
      const nit = this.rcam.nitroPush; this.flash *= Math.exp(-dt * 6); U.uCA.value = nit * 0.016 + Math.min(1, me.speed / 90) * 0.004; U.uFlash.value.set(0.03, 0.07, 0.20).multiplyScalar(nit * 0.12 + this.flash * 0.3); U.uHeat.value.w = 0;
      const c0 = this.cars[0]!; if (me.throttle > 0.3 || me.nitroActive) { const n = c0.nodes.exhaust_R; this.tmp.set(c0.group.position.x + (n.x + c0.nodes.exhaust_L.x) / 2, 0.55, c0.group.position.z + n.z + 0.4).project(cam); if (this.tmp.z < 1) U.uHeat.value.set(this.tmp.x * 0.5 + 0.5, this.tmp.y * 0.5 + 0.5, 0.16, 0.7 + nit); }
      this.smoke.update(dt); this.sparks.update(dt); U.uAOI.value = 0.8 * (1 - Math.min(0.9, this.smoke.count / 45)); // screen space AO knows no smoke, fade it out behind dense clouds
    }
    this.glares.end(); cam.updateMatrixWorld(); cam.updateProjectionMatrix(); this.camVel.copy(cam.position).sub(this.camPrev).divideScalar(this.dt); this.camPrev.copy(cam.position); if (this.rain && this.hasPrev && this.camVel.lengthSq() < 2e4) this.rain.vel.lerp(this.camVel, 0.3);
    this.matrices();
  }
  /** lanes that have had their green light */ private green: [boolean, boolean] = [false, false];
  private meCam: CarState = { ...IDLE_CAR }; private riCam: CarState = { ...IDLE_CAR };
  /** cameras follow the drawn car, not the front bumper on the line */
  private shift(s: CarState): CarState { const m = Object.assign(this.meCam, s); m.distance = -this.cars[0]!.group.position.z; return m; }
  private shift2(s: CarState): CarState { const m = Object.assign(this.riCam, s); m.distance = -this.cars[1]!.group.position.z; return m; }
  private emit(c: CarRig, s: CarState, i: 0 | 1, phase: RacePhase, dt: number) {
    if (!on('particles')) return; const wet = this.track!.wet, q = this.preset.particles; let rate = 0, k = 1;
    if (s.slip > 0.12) { rate = 150 * s.slip * q; k = 0.55 + 0.6 * s.slip; } else if (wet && s.speed > 12) { rate = Math.min(70, s.speed * 1.1) * q; k = Math.min(0.8, s.speed / 60); } if (phase === 'burnout' && s.slip > 0.3) { rate *= 1.4; k *= 1.2; }
    this.smokeAcc[i] += rate * dt; let n = Math.min(8, this.smokeAcc[i] | 0); this.smokeAcc[i] -= this.smokeAcc[i] | 0; for (; n > 0; n--) this.puff(c, n & 1, s.slip, k, s.speed);
    if (s.speed < 4 && Math.random() < dt * 9 * q) { const e = c.nodes.exhaust_R, g = c.group.position; this.smoke.spawn(g.x + e.x, e.y, g.z + e.z + 0.05, 0, 0.15, 0.7 + s.throttle * 1.5, 0.06, 0.42, 1.1, 0.10 + 0.08 * s.throttle, 0.9); }
  }
  private glare(c: CarRig, braking: boolean) {
    const fl = G.uFlash.value[c.idx]; if (fl.x + fl.z > 0.05) for (const n of c.nodes.exhaust_L.distanceTo(c.nodes.exhaust_R) < 0.05 ? [c.nodes.exhaust_L] : [c.nodes.exhaust_L, c.nodes.exhaust_R]) this.glares.add(c.group.position.x + n.x, n.y, c.group.position.z + Math.max(n.z, c.dim.rear - 0.2) + 0.12, 0.5, fl, 0.8);
    const g = c.group.position, h = G.uHead.value[c.idx], t = G.uTail.value[c.idx], dz = this.camera.position.z - g.z; const N = c.nodes;
    if (dz < -c.dim.front) { const k = Math.min(1, (-dz - c.dim.front) / 3); for (const n of [N.headlight_L, N.headlight_R]) this.glares.add(g.x + n.x, n.y, g.z + n.z, 0.24, h, 0.34 * k); }
    else if (dz > c.dim.rear) for (const n of [N.taillight_L, N.taillight_R]) this.glares.add(g.x + n.x, n.y, g.z + n.z, 0.5, t, braking ? 0.26 : 0.3);
  }
  /** screen space capsules of all burning exhausts */
  private flames() {
    const U = this.post.u, cam = this.camera, A = U.uFA.value as THREE.Vector4[], B = U.uFB.value as THREE.Vector4[], f = cam.projectionMatrix.elements[5] * 0.5; let n = 0;
    if (on('particles')) for (const i of [0, 1] as const) {
      const c = this.cars[i], x = this.fx[i]; if (!c || !x || !c.group.visible || x.heat + x.blue < 0.03) continue; const p = c.group.position;
      if (cam.position.z < p.z - 0.5) continue;                              // seen from the front the car hides them
      for (const t of x.tips) {
        if (n >= 4) break; const len = x.length; this.tmp.set(p.x + t.x, t.y, p.z + t.z); const z = -this.tmp.applyMatrix4(cam.matrixWorldInverse).z; if (z < 0.4) continue;
        this.tmp.applyMatrix4(cam.projectionMatrix); const ax = this.tmp.x * 0.5 + 0.5, ay = this.tmp.y * 0.5 + 0.5; this.tmp.set(p.x + t.x, t.y + len * 0.03, p.z + t.z + len); const z2 = Math.max(0.4, -this.tmp.applyMatrix4(cam.matrixWorldInverse).z); this.tmp.applyMatrix4(cam.projectionMatrix);
        U.uFP.value[n] = x.press; A[n].set(ax, ay, this.tmp.x * 0.5 + 0.5, this.tmp.y * 0.5 + 0.5); B[n++].set(0.062 * f / z, z2, x.heat, x.blue);
      }
    }
    U.uFN.value = n;
  }
  private matrices() {
    this.flames();
    const cam = this.camera, U = this.post.u, e = cam.projectionMatrix.elements, w = cam.matrixWorld.elements; this.vp.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); U.uCam.value.copy(cam.position); U.uNF.value.set(cam.near, cam.far);
    const ray = (o: THREE.Vector3, x: number, y: number, z: number) => o.set(w[0] * x + w[4] * y + w[8] * z, w[1] * x + w[5] * y + w[9] * z, w[2] * x + w[6] * y + w[10] * z); ray(U.uR0.value, (-1 + e[8]) / e[0], (-1 + e[9]) / e[5], -1); ray(U.uRx.value, 2 / e[0], 0, 0); ray(U.uRy.value, 0, 2 / e[5], 0);
    if (this.mode === 'race') {
      for (const i of [0, 1] as const) { const c = this.cars[i]; if (!c || !c.group.visible) { U.uBMin.value[i].setScalar(1e6); U.uBMax.value[i].setScalar(1e6); continue; } const p = c.group.position, D = c.dim; U.uBMin.value[i].set(p.x - D.halfW - 0.12, 0.05, p.z - D.front - 0.1); U.uBMax.value[i].set(p.x + D.halfW + 0.12, D.height + 0.35, p.z + D.rear + 0.1); if (this.hasPrev) U.uBD.value[i].copy(p).sub(this.prevCar[i]); else U.uBD.value[i].set(0, 0, 0); this.prevCar[i].copy(p); }
      U.uMB.value = this.mb && on('motionblur') && this.hasPrev ? Math.min(2.2, 0.85 / 60 / this.dt) * (this.rcam.finishCam ? 0.55 : 1) : 0;
    }
    if (!this.hasPrev) this.prevVP.copy(this.vp); U.uPrevVP.value.copy(this.prevVP); this.prevVP.copy(this.vp); this.hasPrev = true;
  }
  draw(): void {
    const r = this.renderer; r.info.reset(); r.autoClear = false; U0(this.post, this.fade); this.scene.updateMatrixWorld();
    const c = this.cars[0]; if (c && on('shadow')) { this.center.copy(c.group.position); this.center.y = 0.5; if (this.mode === 'race') { this.center.x = 0; this.center.z -= 0.6; } this.shadow.render(this.scene, this.center, this.mode === 'race' ? 5.2 : 3.4); }
    if (this.refl) this.refl.render(this.scene, this.camera);
    r.setRenderTarget(this.post.scene); r.clear(); r.render(this.scene, this.camera); this.info.calls = r.info.render.calls; this.info.tris = r.info.render.triangles; this.post.run(this.camera); if (this.mode === 'race') this.extras.draw(this.camera); r.setRenderTarget(null);
  }
  snapshot(): string { if (this.lost || this.mode === 'none') return ''; const b = this.post.u.uMB.value; this.draw(); this.post.u.uMB.value = b; return this.canvas.toDataURL('image/png'); }
  stats(): ViewStats { return { fps: Math.round(this.ad.fps), drawCalls: this.info.calls + FIN + (this.mode === 'race' ? this.extras.calls : 0), triangles: this.info.tris, scale: this.ad.scale, quality: this.ad.level }; }
  /** GPU memory estimate in MB (textures and targets) */
  memory(): number { const i = this.renderer.info.memory; return i.textures; }
}
function U0(p: Post, f: number) { p.u.uFade.value = f; }
const IDLE_CAR: CarState = { distance: 0, speed: 0, accel: 0, rpm: 1000, gear: 1, throttle: 0, slip: 0, nitroLeft: 1, nitroActive: false, boost: 0, tireTemp: 0.5, pitch: 0, engineHealth: 1, shifting: false, launched: false, finished: false, zone: null };
const IDLE: RaceSnapshot = { phase: 'stage', time: 0, raceTime: 0, cars: [{ ...IDLE_CAR }, { ...IDLE_CAR }] };
const IDLE_SOLO: RaceSnapshot = { ...IDLE, cars: [IDLE.cars[0], null] };
