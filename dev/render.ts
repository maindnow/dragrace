/**
 * Render bench. URL parameters:
 *  scene=garage|race  track=zurich…  car=<CarId>  rival=<CarId>|none  focus=<GarageFocus>  cam=<RaceCam>
 *  t=<race time in s, negative = staging>  weather=clear|rain|fog|dawn (default rain; wet=0|1 still works)  dist=<m, default 402.336>  roll=1 (starts at z = +60 with 80 km/h)  d=<m: still picture with the car at this distance> quality=low|medium|high|ultra  live=1 (run in real time)
 *  off=noise,normal,rough,ao,hdri,shadow,reflection,sss,particles,volumetric,motionblur,grade
 *  bench=1 (light check: 18 % grey ball, chrome ball and white plane on the start line)
 *  rust=0..1 (barn find; the steps of the restoration are 1, 1, .9, .45, 0, 0)
 *  paint, finish, vinyl, vc1, vc2, rim, rimsize, neon, tint, ride, camber, parts=bumperF:1,spoiler:2   gap=<m rival is ahead>  nos=<s, nitro start>
 */
import type { SceneId } from '../src/render/drafts';
import { QUARTER_MILE, ROLL_LEAD, ROLL_SPEED, type Weather } from '../src/core/types';
import type { CarId, CarState, CarVisual, GarageFocus, Quality, RaceCam, RaceEvent, RaceSnapshot } from '../src/core/types';
import { OFF } from '../src/render/features';
import { View } from '../src/render';
import * as THREE from 'three';
import { attrDefines, stdMaterial } from '../src/render/gl/worldMaterials';

const q = new URLSearchParams(location.search), g = (k: string, d: string) => q.get(k) ?? d, n = (k: string, d: number) => +(q.get(k) ?? d);
for (const f of g('off', '').split(',')) if (f) OFF.add(f);
const parts = { bumperF: 0, bumperR: 0, skirt: 0, hood: 0, spoiler: 0, wide: 0 } as CarVisual['parts'];
for (const p of g('parts', '').split(',')) { const [a, b] = p.split(':'); if (a in parts) parts[a as keyof typeof parts] = +b; }
const hex = (s: string) => (s.startsWith('#') ? s : '#' + s);
export const me: CarVisual = {
  carId: g('car', 'amagumo') as CarId, paint: { color: hex(g('paint', 'b3121d')), finish: g('finish', 'metallic') as CarVisual['paint']['finish'], secondary: hex(g('paint2', '0b0b0d')) },
  vinyl: { id: g('vinyl', 'none') as CarVisual['vinyl']['id'], color: hex(g('vc1', 'f2f2f2')), color2: hex(g('vc2', '19c8ff')) }, rim: { id: n('rim', 2), color: hex(g('rimcolor', 'b9bdc4')), size: n('rimsize', 1) }, parts,
  neon: q.has('neon') ? (g('neon', '') ? hex(g('neon', '')) : null) : null, tint: n('tint', 0.45), rideHeight: n('ride', 0.5), camber: n('camber', 0.2), caliper: hex(g('caliper', 'e02020')), headlight: hex(g('head', 'e8f1ff')), plate: g('plate', 'ZH 402'), rust: n('rust', 0),
};
const rid = g('rival', 'amagumo'), rival: CarVisual | null = rid === 'none' ? null : { ...me, carId: rid as CarId, paint: { color: hex(g('rpaint', '1c5bd8')), finish: 'pearl', secondary: '#0b0b0d' }, vinyl: { id: 'none', color: '#fff', color2: '#fff' }, neon: hex(g('rneon', '8a3bff')), plate: 'BE 1291', rust: n('rrust', 0) };
const scene = g('scene', 'garage'), view = new View(document.getElementById('c') as HTMLCanvasElement), gap = n('gap', 3), out = document.getElementById('s')!;
view.assets.fallbackCar = q.get('fallback');

/** closed-form run: ~10.6 s quarter mile, shifts every 1.9 s, nitro between 5 and 7.5 s */
const mk = (): CarState => ({ distance: 0, speed: 0, accel: 0, rpm: 1100, gear: 1, throttle: 0, slip: 0, nitroLeft: 1, nitroActive: false, boost: 0, tireTemp: 0.6, pitch: 0, engineHealth: 1, shifting: false, launched: false, finished: false, zone: null });
const A = mk(), B = mk(), snap: RaceSnapshot = { phase: 'stage', time: 0, raceTime: 0, cars: [A, rival ? B : null] };
const NOS = n('nos', 5), VM = 88, TC = 6.2, DIST = n('dist', QUARTER_MILE), ROLL = g('roll', '0') === '1', weather = g('weather', g('wet', '1') === '1' ? 'rain' : 'clear') as Weather,
  dist = (t: number) => ROLL ? (t <= 0 ? -ROLL_LEAD + Math.max(0, t + 2.7) * ROLL_SPEED : ROLL_SPEED * t + (VM - ROLL_SPEED) * (t - TC * (1 - Math.exp(-t / TC)))) : t <= 0 ? 0 : VM * (t - TC * (1 - Math.exp(-t / TC)));
function fill(s: CarState, t: number, lead: number) {
  const r = Math.max(0, t); s.distance = dist(ROLL ? t : r) + lead * Math.min(1, r / 1.5); s.speed = t > 0 ? (ROLL ? ROLL_SPEED : 0) + (VM - (ROLL ? ROLL_SPEED : 0)) * (1 - Math.exp(-r / TC)) : ROLL && t > -2.7 ? ROLL_SPEED : 0; s.accel = t > 0 ? (VM / TC) * Math.exp(-r / TC) : 0; s.launched = t > 0;
  s.throttle = t > -2 ? 1 : 0.2; s.slip = t > 0 ? Math.max(0, 0.85 - r * 0.42) : n('slip', 0); s.nitroActive = r > NOS && r < NOS + 2.5; s.nitroLeft = 1 - Math.min(1, Math.max(0, r - NOS) / 2.5); s.pitch = t > 0 ? 0.045 * Math.exp(-r * 0.35) : 0; s.gear = 1 + Math.min(5, (r / 1.9) | 0); s.rpm = 4000 + ((r % 1.9) / 1.9) * 3800; s.finished = s.distance > DIST; if (ROLL) { s.launched = true; s.slip *= 0.2; }
}
let last = -99; const ev = (e: RaceEvent) => view.raceEvent(e);
function advance(t: number) {
  const x = (a: number, f: () => void) => { if (last < a && t >= a) f(); };
  x(-3.6, () => ev({ t: 'tree', lane: 'both', light: 'prestage' })); x(-2.8, () => ev({ t: 'tree', lane: 'both', light: 'stage' })); x(-1.2, () => ev({ t: 'tree', lane: 'both', light: 'amber1' })); x(-0.8, () => ev({ t: 'tree', lane: 'both', light: 'amber2' })); x(-0.4, () => ev({ t: 'tree', lane: 'both', light: 'amber3' })); x(0, () => { ev({ t: 'tree', lane: 'both', light: 'green' }); ev({ t: 'launch', lane: 0, grade: 'perfect', reaction: 0.02 }); if (rival) ev({ t: 'launch', lane: 1, grade: 'good', reaction: 0.1 }); });
  for (let i = 1; i < 5; i++) x(i * 1.9, () => { ev({ t: 'shift', lane: 0, grade: 'perfect', gear: i + 1 }); ev({ t: 'backfire', lane: 0 }); }); x(NOS, () => ev({ t: 'nitro', lane: 0, on: true })); x(NOS + 2.5, () => ev({ t: 'nitro', lane: 0, on: false }));
  fill(A, t, 0); fill(B, t, gap); snap.phase = t < -1.2 ? 'stage' : t < 0 ? 'countdown' : A.finished ? 'finish' : 'race'; snap.time = t + 4; snap.raceTime = Math.max(0, t);
  if (A.finished && last <= t && dist(last) <= DIST) { ev({ t: 'finish', lane: 0, et: 10.612, trap: A.speed }); ev({ t: 'finish', lane: 1, et: 10.804, trap: A.speed - 3 }); }
  last = t;
}
function bench() {
  const V = (v: number) => new THREE.Vector3(v, v, v), put = (geo: THREE.BufferGeometry, m: Parameters<typeof stdMaterial>[0], x: number, y: number, z: number, name: string) => { const o = new THREE.Mesh(geo, stdMaterial({ ...m, name }, attrDefines(geo))); o.position.set(x, y, z); o.name = name; view.scene.add(o); return o; };
  put(new THREE.SphereGeometry(0.6, 48, 32), { base: V(0.18), rough: 1 }, -0.75, 0.9, -7, 'bench_grey'); put(new THREE.SphereGeometry(0.6, 48, 32), { base: V(1), rough: 0.04, metal: 1 }, 0.75, 0.9, -7, 'bench_chrome');
  put(new THREE.PlaneGeometry(3, 1.6), { base: V(0.9), rough: 1 }, 0, 2.6, -8.5, 'bench_white');
}
/** d= : time at which the player's car is there */
const timeAt = (d: number) => { let t = ROLL && d < 0 ? -4 : 0; while (dist(t) < d) t += 1 / 60; return t; }, T = q.has('d') ? timeAt(n('d', 0)) : n('t', 2);
/** simulates the last seconds before T and draws one picture */
function still(T: number, pre: number) { const from = Math.max(-4, T - pre); if (from > -4) { last = -99; advance(from - 1 / 60); } for (let t = from; t <= T; t += 1 / 60) { advance(t); view.step(1 / 60, snap); } view.draw(); }
const w = window as unknown as Record<string, unknown>;
(async () => {
  const t0 = performance.now(); await view.init(() => undefined); view.setQuality(g('quality', 'high') as Quality);
  // seeded random → identical particles in every run
  let s = 7; Math.random = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  if (scene === 'garage') { await view.showGarage(me, g('focus', 'hero') as GarageFocus); for (let i = 0; i < 90; i++) view.step(1 / 30, null); view.step(1 / 60, null); view.draw(); }
  else { view.setRaceCam(g('cam', 'chase') as RaceCam); await view.setupRace(g('track', 'zurich') as SceneId, weather, me, rival, DIST); if (g('bench', '0') === '1') bench(); if (g('live', '0') !== '1') still(T, n('pre', 2.5)); }
  const st = view.stats(); out.textContent = g('hud', '0') === '1' ? JSON.stringify(st) : ''; w.__stats = { ...st, load: Math.round(performance.now() - t0), textures: view.renderer.info.memory, programs: view.renderer.info.programs?.length, missing: view.assets.missing }; w.__view = view; w.__ready = true;
  /** further pictures of the same scene without loading it again: distance (or t=…) and camera */
  w.__at = (d: number | null, t: number, cam: RaceCam) => { view.setRaceCam(cam); ev({ t: 'phase', phase: 'stage' }); view.restage(); still(d === null ? t : timeAt(d), 1.2); return view.stats(); };
  if (g('live', '0') === '1') { let p = performance.now(), t = -4; const loop = (now: number) => { const dt = (now - p) / 1000; p = now; if (scene === 'race') { t += dt; if (t > 14) { t = -4; last = -99; ev({ t: 'phase', phase: 'stage' }); } advance(t); view.frame(dt, snap); } else view.frame(dt, null); out.textContent = JSON.stringify(view.stats()); requestAnimationFrame(loop); }; requestAnimationFrame(loop);
    const c = document.getElementById('c')!; c.addEventListener('pointermove', (e) => { if (e.buttons) view.orbit(e.movementX, e.movementY, 0); }); c.addEventListener('wheel', (e) => view.orbit(0, 0, -e.deltaY * 0.001)); }
})().catch((e) => { w.__error = String(e?.stack ?? e); console.error(e); });
