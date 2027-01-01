/** Garage orbit camera and race cameras. All state preallocated. */
import * as THREE from 'three';
import { QUARTER_MILE, type CarState, type GarageFocus, type RaceCam, type RacePhase } from '../core/types';
import { LANE_X } from './track';

interface Shot { yaw: number; pitch: number; dist: number; fov: number; t: [number, number, number]; shift: number; drift: number }
const D = Math.PI / 180;
/** yaw 0 = straight in front of the car (camera at -Z), positive = towards the right hand side (+X). t in units of (halfW, height, front/rear) */
const SHOTS: Record<GarageFocus, Shot> = {
  hero: { yaw: -38, pitch: 8, dist: 6.6, fov: 34, t: [0, 0.42, -0.05], shift: 0.115, drift: 3 },
  title: { yaw: -58, pitch: 4.5, dist: 7.2, fov: 33, t: [0, 0.46, 0], shift: 0.12, drift: 9 },
  front: { yaw: -16, pitch: 7, dist: 6.0, fov: 34, t: [0, 0.42, -0.35], shift: 0.115, drift: 2 },
  rear: { yaw: 206, pitch: 9, dist: 6.3, fov: 34, t: [0, 0.5, 0.3], shift: 0.115, drift: 2 },
  wheel: { yaw: -62, pitch: 5, dist: 2.7, fov: 32, t: [-1, 0.27, -0.62], shift: 0.115, drift: 1.5 },
  side: { yaw: -90, pitch: 5, dist: 7.1, fov: 35, t: [0, 0.42, 0], shift: 0.115, drift: 2 },
  hood: { yaw: -27, pitch: 26, dist: 4.1, fov: 34, t: [0, 0.55, -0.5], shift: 0.115, drift: 2 },
  engine: { yaw: -14, pitch: 32, dist: 3.4, fov: 34, t: [0, 0.6, -0.55], shift: 0.115, drift: 1.5 },
};
const wrap = (a: number) => a - Math.round(a / (Math.PI * 2)) * Math.PI * 2;

export class GarageCam {
  private yaw = -0.9; private pitch = 0.1; private dist = 7; private fov = 34; private t = new THREE.Vector3(0, 0.6, 0); private shift = 0.1;
  private oy = 0; private op = 0; private oz = 1; private vy = 0; private vp = 0; private g = new THREE.Vector3(); private focus: GarageFocus = 'hero'; private time = 0; private snap = true;
  set(f: GarageFocus) { if (f !== this.focus) { this.focus = f; this.oy = wrap(this.oy) * 0; this.op = 0; this.oz = 1; this.vy = this.vp = 0; } }
  jump() { this.snap = true; }
  orbit(dx: number, dy: number, zoom: number) { this.oy -= dx * 0.0052; this.op += dy * 0.0035; this.vy = -dx * 0.0052 * 40; this.vp = dy * 0.0035 * 40; this.oz = THREE.MathUtils.clamp(this.oz * Math.exp(-zoom * 0.004), 0.62, 1.25); }
  private inL = -1; private inB = 0;
  /** free area as share of the screen: menu width on the left, bar height at the bottom */
  insets(l: number, b: number) { this.inL = l; this.inB = b; }
  /** moves the picture sideways without changing the perspective, so the car stands right of the menu column */
  private offset(cam: THREE.PerspectiveCamera) { const w = cam.aspect * 1000; const sx = this.inL < 0 ? this.shift : this.inL * 0.5; cam.setViewOffset(w, 1000, -sx * w, this.inB * 420, w, 1000); }
  update(dt: number, cam: THREE.PerspectiveCamera, dim: { halfW: number; height: number; front: number; rear: number }) {
    const s = SHOTS[this.focus]; this.time += dt;
    this.oy += this.vy * dt; this.op += this.vp * dt; const f = Math.exp(-dt * 3.4); this.vy *= f; this.vp *= f;
    this.op = THREE.MathUtils.clamp(this.op, -s.pitch * D + 0.03, 1.0 - s.pitch * D);
    const k = this.snap ? 1 : 1 - Math.exp(-dt * 3.1); this.snap = false;
    const ty = s.yaw * D + this.oy + Math.sin(this.time * 0.13) * s.drift * D, tp = s.pitch * D + this.op;
    this.yaw += wrap(ty - this.yaw) * k; this.pitch += (tp - this.pitch) * k; this.dist += (s.dist * this.oz - this.dist) * k; this.fov += (s.fov - this.fov) * k; this.shift += (s.shift - this.shift) * k;
    this.g.set(s.t[0] * dim.halfW, s.t[1] * dim.height, s.t[2] < 0 ? s.t[2] * dim.front : s.t[2] * dim.rear); this.t.lerp(this.g, k);
    const c = Math.cos(this.pitch) * this.dist; cam.position.set(this.t.x + Math.sin(this.yaw) * c, Math.max(0.22, this.t.y + Math.sin(this.pitch) * this.dist), this.t.z - Math.cos(this.yaw) * c);
    cam.position.x = THREE.MathUtils.clamp(cam.position.x, -7.2, 7.2); cam.position.z = THREE.MathUtils.clamp(cam.position.z, -7.4, 7.4);
    cam.up.set(0, 1, 0); cam.lookAt(this.t); cam.fov = this.fov; this.offset(cam);
  }
}

export class RaceCams {
  /** race distance: where the finish camera stands */ finish = QUARTER_MILE;
  mode: RaceCam = 'chase'; private p = new THREE.Vector3(); private l = new THREE.Vector3(); private gp = new THREE.Vector3(); private gl = new THREE.Vector3(); private fov = 46; private cut = true;
  private kick = 0; private nitro = 0; private sh = 0; private time = 0; private finT = -1; private acc = 0; private lastMode = ''; private n1 = 0; private n2 = 0;
  /** 0..1 used for chromatic aberration etc. */
  get nitroPush() { return this.nitro; }
  get finishCam() { return this.finT >= 0 && this.finT < 0.95; }
  get heroCam() { return this.finT >= 0.95; }
  private stg = 1;
  private inL = 0;
  insets(l: number) { this.inL = l; }
  set(m: RaceCam) { if (m !== this.mode) { this.mode = m; this.cut = true; } }
  reset() { this.cut = true; this.kick = this.nitro = this.sh = this.acc = 0; this.finT = -1; this.time = 0; }
  launch(k: number) { this.kick = Math.max(this.kick, k); }
  impulse(k: number) { this.sh = Math.min(1.2, this.sh + k); }
  update(dt: number, cam: THREE.PerspectiveCamera, me: CarState, rival: CarState | null, phase: RacePhase, dim: { front: number; rear: number; height: number }) {
    this.time += dt; const v = me.speed, z = -me.distance, vk = Math.min(1, v / 75);
    this.kick *= Math.exp(-dt * 2.4); this.sh *= Math.exp(-dt * 5); this.nitro += ((me.nitroActive ? 1 : 0) - this.nitro) * Math.min(1, dt * 4.5); this.acc += (THREE.MathUtils.clamp(me.accel / 10, -1, 1.4) - this.acc) * Math.min(1, dt * 3);
    if (this.finT < 0 && phase !== 'staged' as unknown && (me.distance > this.finish - v * 0.34 && v > 5)) this.finT = 0; else if (this.finT >= 0) { this.finT += dt; if (this.finish > 700 && me.distance > this.finish + 40) this.finT = Math.max(this.finT, 0.95); }   // after 1000 m the car is out of sight sooner
    let m: string = this.mode, fov = 46; const P = this.gp, L = this.gl; let stiff = 9;
    if (phase === 'burnout' || phase === 'stage') { if (this.mode === 'cinematic' || phase === 'burnout') m = 'orbit'; }
    if (this.finishCam && this.mode !== 'hood') m = 'finish'; else if (this.finT >= 0.95) m = 'after';
    // staging: further back and centred so that both cars are readable; pulls in after the launch
    const still = me.launched ? 0 : me.speed > 1 ? 0.3 : 1;   // rolling start: pulled in far enough to pass the start tree
    this.stg = this.cut ? still : this.stg + (still - this.stg) * Math.min(1, dt * 1.6); const st = rival ? this.stg : this.stg * 0.3, mix = (a: number, b: number) => a + (b - a) * st;
    const gap = rival ? THREE.MathUtils.clamp(rival.distance - me.distance, -6, 30) : 0;
    switch (m) {
      case 'chase': {
        const back = dim.rear + 3.35 + this.acc * 0.35 + this.nitro * 0.55 - vk * 0.45;
        P.set(mix(-LANE_X + (rival ? 0.55 : 0.25), -0.35), mix(1.36 + vk * -0.12, 1.62), z + back + st * 1.9); L.set(mix(-LANE_X + (rival ? 1.15 : 0.2), 0.35), 0.74, z - 9 - Math.max(0, gap) * 0.1); fov = 43 + vk * 19 + this.nitro * 8 - this.kick * 3; break; }
      case 'low': P.set(-LANE_X - 1.15 + vk * 0.2, 0.42, z + dim.rear + 3.0 + this.nitro * 0.4); L.set(-LANE_X + 0.85, 0.82, z - 5); fov = 50 + vk * 18 + this.nitro * 8; break;
      case 'side': P.set(-LANE_X - 3.75, 0.78, z + 1.1 - vk * 0.8); L.set(-LANE_X + 0.6, 0.62, z - 0.15 - gap * 0.05); fov = 58 + vk * 6; stiff = 14; break;
      case 'hood': P.set(-LANE_X, dim.height + 0.02, z - 0.55); L.set(-LANE_X, dim.height - 0.35, z - 14); fov = 58 + vk * 20 + this.nitro * 7; stiff = 40; break;
      // title screen: low in front of the line, both cars right of the logo
      case 'title': { const s = Math.sin(this.time * 0.16); P.set(-4.6 + s * 0.35, 0.75 + Math.sin(this.time * 0.11) * 0.06, z - 7.64); L.set(0.2, 0.75, z + 0.76); fov = 40; stiff = 3; break; }
      case 'orbit': case 'cinematic': {
        if (phase === 'race') { const a = 2.62 + Math.sin(this.time * 0.35) * 0.5; P.set(-LANE_X + Math.sin(a) * 4.6 * 0.8, 0.75 + 0.35 * Math.sin(this.time * 0.5), z - Math.cos(a) * 5.2); L.set(-LANE_X + 0.5, 0.66, z); fov = 46 + vk * 10; break; }
        const a = -0.75 + this.time * 0.16; P.set(-LANE_X + Math.sin(a) * 5.0, 0.62 + 0.1 * Math.sin(this.time * 0.4), z - Math.cos(a) * 5.4); P.x = THREE.MathUtils.clamp(P.x, -5.9, 5.9); L.set(-LANE_X + 0.55, 0.62, z); fov = 41; stiff = 3; break; }
      // low beside the line, looking back: both cars come through under the lit gantry
      case 'finish': { const F = -this.finish, f = THREE.MathUtils.smoothstep(F - z, 7, 16); P.set(-5.9, 0.75, F - 17); L.set(-0.9 - f * 1.1, 2.3 - f * 1.5, F + (z - F) * f); fov = 37 + f * 9; stiff = 60; break; }
      // hero shot for the result screen: front three-quarter, travelling with the car
      case 'after': { const a = -0.62 + Math.sin(this.time * 0.17) * 0.12; P.set(-LANE_X - Math.sin(a) * 5.4, 0.92, z - dim.front * 0.3 - Math.cos(a) * 6.3); L.set(-LANE_X + 0.1, 0.62, z + 0.2); fov = 40; stiff = 5; break; }
    }
    if (m !== this.lastMode) { if (m === 'finish' || m === 'after' || this.lastMode === 'finish' || this.lastMode === 'orbit') this.cut = true; this.lastMode = m; }
    // follow relative to the car, so speed itself never causes lag
    if (this.cut) { this.p.copy(P); this.l.copy(L); this.fov = fov; this.cut = false; this.p.z -= z; this.l.z -= z; }
    else { const k = 1 - Math.exp(-dt * stiff); this.p.x += (P.x - this.p.x) * k; this.p.y += (P.y - this.p.y) * k; this.p.z += (P.z - z - this.p.z) * k; this.l.x += (L.x - this.l.x) * k; this.l.y += (L.y - this.l.y) * k; this.l.z += (L.z - z - this.l.z) * k; this.fov += (fov - this.fov) * (1 - Math.exp(-dt * 6)); }
    if (m === 'finish') { this.p.copy(P); this.p.z -= z; this.l.copy(L); this.l.z -= z; }
    // hand-held vibration: grows with speed, slip and impulses
    const a = (m === 'finish' ? 0.15 : 1) * (0.0016 + vk * vk * 0.0105 + me.slip * 0.007 + this.nitro * 0.008 + this.sh * 0.03), t = this.time;
    this.n1 = Math.sin(t * 31.7) * 0.5 + Math.sin(t * 53.1 + 1.3) * 0.33 + Math.sin(t * 17.3 + 4) * 0.4; this.n2 = Math.sin(t * 37.9 + 2) * 0.5 + Math.sin(t * 61.3) * 0.3 + Math.sin(t * 13.9 + 1) * 0.4;
    cam.position.set(this.p.x + this.n1 * a, Math.max(0.16, this.p.y + this.n2 * a), this.p.z + z); cam.up.set(this.n1 * a * 0.35, 1, 0); this.gl.set(this.l.x + this.n2 * a * 1.6, this.l.y + this.n1 * a * 1.4, this.l.z + z); cam.lookAt(this.gl); cam.fov = this.fov;
    // the HUD covers left, right and bottom: car a little left of the centre and higher
    const w = cam.aspect * 1000, sx = m === 'title' ? Math.min(0.2, cam.aspect * 0.09) : m === 'after' ? -0.05 : m === 'finish' ? 0 : -0.02, sy = m === 'chase' ? 95 + 25 * st : m === 'low' ? 95 : m === 'orbit' || m === 'side' || m === 'cinematic' ? 60 : 0; cam.setViewOffset(w, 1000, -sx * w, sy, w, 1000);
  }
}
