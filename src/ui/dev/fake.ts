/**
 * Dev harness for dev/ui.html: the real UI and the real sim, with a fake shell instead of View/GameAudio.
 * URL: ?state=fresh|rich|veteran  &lang=de|en  &safe=40 (camera-hole inset on the left)
 */
import { UI, type ActionResult, type UiHost } from '../index';
import { CAR_SPECS, workshopCar,
  RaceSim, applyResult, applyVisual, buyCar, buyUpgrade, claimDaily, makeOwnedCar, newProfile, selectCar, sellCar, setTune, tradeCar,
  buyBarn, joinCup, markSeen, raceCar, restoreCar, skipBarn,
  CAREER, careerSetup, declineChallenge, makeChallenge, quickRaces, xpForLevel,
} from '../../sim';
import type { CarId, MissionId, Profile, RaceFormat, RaceSetup, Weather } from '../../core/types';

const q = new URLSearchParams(location.search);
const lang = q.get('lang') === 'en' ? 'en' : 'de';

function richProfile(): Profile {
  const p = newProfile(lang);
  const hibana = makeOwnedCar('hibana', { engine: 2, tires: 2, nitro: 2, turbo: 1 });
  hibana.bestEt = 13.482;
  const stormjaw = makeOwnedCar('stormjaw', { engine: 1 });
  const rich: Profile = {
    ...p, cash: 86500, respectXp: xpForLevel(6) + 250, level: 6, cars: [hibana, stormjaw], active: 0, tutorialDone: true,
    careerDone: ['d1r1', 'd1r2', 'd1r3', 'd1r4', 'd1r5', 'd2r1', 'd2r2'],
    stats: { races: 24, wins: 17, perfectShifts: 61, bestEt: 13.482, earned: 112000 },
    daily: { lastClaim: null, streak: 0, challengeDone: null },
  };
  if (q.get('state') === 'veteran') {
    rich.met = CAREER.map(r => r.id);
    rich.seen = ['info:cup'];
    rich.barn = { carId: 'oboro', price: 5200, seed: 24 };
    rich.barnAt = 24;
    rich.finds = 3; rich.found = ['cindercrow', 'velvetthorn'];
    rich.cars.push(makeOwnedCar('cindercrow', { engine: 1 }));
  } else rich.stats.races = 5;
  for (let i = 0; i < 3; i++) rich.challenges = [...rich.challenges, makeChallenge(rich, 20 + i)];
  return rich;
}

let profile: Profile = q.get('state') === 'fresh' ? newProfile(lang) : richProfile();
const log: string[] = [];
let ui: UI;
let sim: RaceSim | null = null;
let setup: RaceSetup | null = null;
let paused = false;

type Out = { ok: boolean; profile: Profile; cost: number; error?: ActionResult['error'] };
const apply = (o: Out): ActionResult => { profile = o.profile; return { ok: o.ok, cost: o.cost, error: o.error }; };

const host: UiHost = {
  getProfile: () => profile,
  buyCar: id => apply(buyCar(profile, id)),
  sellCar: i => apply(sellCar(profile, i)),
  tradeCar: id => apply(tradeCar(profile, id)),
  selectCar: i => apply(selectCar(profile, i)),
  buyUpgrade: (i, id) => apply(buyUpgrade(profile, i, id)),
  applyVisual: (i, v) => apply(applyVisual(profile, i, v)),
  setTune: (i, tune) => apply(setTune(profile, i, tune)),
  declineChallenge: id => { profile = declineChallenge(profile, id); },
  joinCup: () => apply(joinCup(profile)),
  buyBarn: () => apply(buyBarn(profile)),
  skipBarn: () => { profile = skipBarn(profile); },
  restoreCar: i => apply(restoreCar(profile, i)),
  markSeen: key => { profile = markSeen(profile, key); },
  raceSetup: () => setup,
  claimDaily: date => { const r = claimDaily(profile, date); profile = r.profile; return r; },
  updateSettings: patch => { profile = { ...profile, settings: { ...profile.settings, ...patch } }; },
  setTutorialDone: () => { profile = { ...profile, tutorialDone: true }; },
  resetProfile: () => { profile = newProfile(profile.settings.lang); },
  showCar: (v, focus) => { log.push(`showCar ${v.carId} ${focus}`); },
  orbit: () => {},
  startRace: s => {
    setup = s;
    paused = false;
    sim = new RaceSim(s, raceCar(profile, s)!, { seed: 7, assist: profile.settings.assist, autoStage: profile.settings.autoStage });
    ui.show('race');
  },
  pauseRace: p => { paused = p; },
  leaveRace: () => { sim = null; setup = null; },
  unlockAudio: () => {},
  screenChanged: s => { log.push(`screen ${s}`); },
  sfx: n => { log.push(`sfx ${n}`); },
  haptic: () => {},
  share: text => ui.toast(text),
  exit: () => ui.toast('exit'),
  stats: () => ({ fps: 60, drawCalls: 140, triangles: 320000, scale: 1, quality: 'high' }),
};

const root = document.getElementById('root')!;
ui = new UI(root, host);
const safe = Number(q.get('safe') || 0);
if (safe) (root.firstElementChild as HTMLElement).style.setProperty('--sal', `${safe}px`);

let manual = false;
let last = performance.now();
function frame(dt: number, ai: boolean): void {
  if (!sim || !setup || paused) return;
  const input = ui.readInput();
  const events = sim.step(dt, ai ? sim.aiInput(0.95) : input);
  for (const e of events) ui.raceEvent(e);
  ui.hud(sim.snapshot(), dt);
  if (sim.done) {
    const res = sim.result(profile);
    profile = applyResult(profile, setup, res);
    const s = setup;
    sim = null;
    ui.result(res, s);
  }
}
function loop(now: number): void {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  if (!manual) frame(dt, false);
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
ui.show('title');

/** hooks for tests/ui */
const api = {
  ui, host, log,
  profile: () => profile,
  setProfile: (p: Profile) => { profile = p; },
  sim: () => sim,
  /** stop real-time stepping so screenshots are deterministic */
  manual: (on: boolean) => { manual = on; },
  /** one step without the bot: the player's hands are off everything */
  step: (dt: number) => frame(dt, false),
  /** drive with the built-in bot until the predicate is true (or max seconds passed) */
  advance(until: 'rolling' | 'waiting' | 'countdown' | 'launched' | 'shift' | 'gear3' | 'result', max = 60): void {
    for (let t = 0; t < max && sim; t += 1 / 60) {
      const s = sim.snapshot(), c = s.cars[0];
      if (until === 'rolling' && s.time > 0.6) break;
      if (until === 'waiting' && s.wait![1] <= 0 && s.wait![0] > 0) break;
      if (until === 'countdown' && s.phase === 'countdown' && c.rpm > 2500) break;
      if (until === 'launched' && c.launched && s.raceTime > 0.35) break;
      if (until === 'shift' && c.launched && c.zone && c.gear >= 2 && c.rpm >= c.zone.perfectLo) break;
      if (until === 'gear3' && c.gear >= 3 && c.distance > 180) break;
      frame(1 / 60, true);
    }
  },
  formatRace: (format: RaceFormat, weather: Weather = 'clear', mission?: MissionId, offer = 1) => host.startRace({ ...quickRaces(profile, 4, { format, weather })[offer].setup, ...(mission ? { mission } : {}) }),
  /** the versus screen with somebody who drives a classic */
  guest: () => {
    for (let i = 0; i < 200; i++) for (const r of quickRaces(profile, i)) if (CAR_SPECS[r.setup.rival!.car.carId].barnOnly) return (ui as unknown as { ctx: { toVersus(s: RaceSetup, from: string): void } }).ctx.toVersus(r.setup, 'quick');
  },
  /** a classic from the barn with four of five steps done */
  almostDone: (carId: CarId) => {
    profile = buyBarn({ ...profile, cash: 1e6, cars: profile.cars.filter(c => !c.restore || !workshopCar(c)), barn: { carId, price: 1000, seed: 1 } }).profile;
    for (let i = 0; i < 4; i++) { profile = restoreCar(profile, profile.cars.length - 1).profile; profile = { ...profile, stats: { ...profile.stats, races: profile.stats.races + 1 } }; }
  },
  careerRace: (id: string, pinkSlip = false) => host.startRace(careerSetup(id, { pinkSlip })),
};
export type DevApi = typeof api;
(window as unknown as { __dev: DevApi }).__dev = api;
