/** Connects sim, view, audio, UI and the Android shell. Holds no game rules of its own. */
import { RACE_DISTANCE } from './core/types';
import type { CarVisual, GarageFocus, Lang, Profile, Quality, RaceEvent, RaceResult, RaceSetup, RaceSnapshot, Sfx } from './core/types';
import { native } from './core/native';
import {
  CAR_SPECS, RaceSim, applyResult, applyVisual, buyCar, buyUpgrade, claimDaily, declineChallenge, loadProfile, newProfile,
  buyBarn, joinCup, markSeen, raceCar, restoreCar, skipBarn,
  hashString, newestSave, packSave, saveProfile, selectCar, sellCar, setTune, settleStake, tradeCar, type Outcome, SAVE_KEY,
} from './sim';
import { View } from './render';
import { GameAudio } from './audio';
import { UI, type ActionResult, type Screen, type UiHost } from './ui';

const MAX_DT = 0.05;
const SLOWMO = 0.35;
/** seconds from the finish line to the result */
const OUTRO = 3;
/** false start: seconds until the picture is dark and the cars stand on the line again */
const FOUL_CUT = 1.7, FOUL_FADE = 0.3, FOUL_GAS = 0.75, FOUL_SLOWMO = 0.7;
/** rolling start: the picture stands still while the announcement is read */
const ROLL_HOLD = 1.6;
const EVENT_SFX: Partial<Record<string, Sfx>> = { amber1: 'treeAmber', amber2: 'treeAmber', amber3: 'treeAmber', green: 'treeGreen', red: 'treeRed' };

type ViewWithInsets = View & { setInsets?(left: number, bottom: number): void };

export class Game {
  readonly view: View;
  readonly audio = new GameAudio();
  readonly ui: UI;
  profile: Profile;
  sim: RaceSim | null = null;
  setup: RaceSetup | null = null;
  /** set by tests: the built-in driver takes over */
  autopilot: number | null = null;
  private paused = false;
  private hidden = false;
  private loadingRace = 0;
  private last = 0;
  private finishAt = -1;
  /** seconds since the player's false start, -1 = none; `fouls` counts them within one race */
  private foulFor = -1;
  private fouls = 0;
  private rivalSeed = 0;
  /** seconds until the cars start to roll */
  private hold = 0;
  /** longest gap between two frames of this race in ms, for the optional frame rate display */
  private slowest = 0;
  private rumbleIn = 0;
  private thermalIn = 5;
  private hot = false;
  private garageKey = '';
  /** save counter and the bet that is lost if the app is closed right now */
  private rev = 0;
  private stake = 0;
  private slip = '';
  private stakeLost = false;
  errors: string[] = [];

  constructor(canvas: HTMLCanvasElement, root: HTMLElement) {
    this.profile = this.loadSave();
    this.view = new View(canvas);
    this.ui = new UI(root, this.host());
    addEventListener('error', e => this.errors.push(String(e.message)));
    addEventListener('unhandledrejection', e => this.errors.push(String((e.reason as Error)?.stack ?? e.reason)));
  }

  async start(): Promise<void> {
    this.ui.loading(0, '');
    const s = this.profile.settings;
    this.view.setQuality(s.quality);
    this.view.setMotionBlur(s.motionBlur);
    await this.view.init(p => this.ui.loading(p * 0.85, '')); // the view's labels are for developers
    this.ui.loading(0.9, '');
    await this.showTitle();
    this.ui.loading(1, '');
    addEventListener('resize', () => this.view.resize());
    native.onBack(() => this.ui.back());
    native.onPause(() => { this.hidden = true; this.ui.pause(); this.audio.suspend(); this.save(); });
    native.onResume(() => { this.hidden = false; this.last = performance.now(); if (!this.paused) this.audio.resume(); });
    this.audio.setVolumes(s.music, s.sfx);
    this.ui.show('title');
    // the Android shell allows sound without a tap, so the title screen has music
    if (native.isApp) void this.audio.unlock();
    if (this.stakeLost) this.ui.toast(this.profile.settings.lang === 'de' ? 'Rennen abgebrochen: Dein Einsatz ist verloren.' : 'Race aborted: your stake is lost.', true);
    this.last = performance.now();
    requestAnimationFrame(this.loop);
  }

  /* ───────────── frame loop ───────────── */

  private loop = (now: number): void => {
    requestAnimationFrame(this.loop);
    if (this.hidden) return;
    const real = Math.min(MAX_DT, Math.max(0, (now - this.last) / 1000));
    if (this.sim && !this.paused && !this.loadingRace) this.slowest = Math.max(this.slowest, now - this.last);
    this.last = now;
    this.tick(real);
  };

  /** one frame; public so that tests can drive the game faster than real time */
  tick(real: number): void {
    const { sim, setup } = this;
    if (!sim || !setup || this.loadingRace) { this.view.frame(real, null); this.watchHeat(real); return; }
    if (this.paused) { this.view.frame(0, sim.snapshot()); return; }

    if (this.hold > 0) {
      this.hold -= real;
      const snap = sim.snapshot();
      this.ui.hud(snap, real);
      this.view.frame(0, snap);
      return;
    }
    const before = sim.snapshot();
    const slow = this.finishAt >= 0 && before.time - this.finishAt < 0.6;
    const foul = this.foulFor >= 0;
    const dt = slow ? real * SLOWMO : foul ? real * FOUL_SLOWMO : real;
    // the car shoots over the line, then the driver sees the red light and lifts
    const input = foul ? { throttle: this.foulFor < FOUL_GAS ? 1 : 0, shiftUp: false, shiftDown: false, nitro: false, launch: false } : this.autopilot === null ? this.ui.readInput() : sim.aiInput(this.autopilot);
    const events = sim.step(dt, input);
    const snap = sim.snapshot();
    for (const e of events) this.onRaceEvent(e, snap);
    this.driveAudio(snap, real);
    this.ui.hud(snap, dt);
    this.view.frame(dt, snap);
    if (foul) {
      if (this.foulFor < FOUL_CUT - FOUL_FADE && this.foulFor + real >= FOUL_CUT - FOUL_FADE) this.ui.blackout(FOUL_FADE);
      this.foulFor += real;
      if (this.foulFor >= FOUL_CUT) this.restartRace();
    } else {
      // the scene after the finish always lasts as long, however far back the opponent is
      if (this.finishAt >= 0 && snap.time - this.finishAt >= OUTRO) for (const e of sim.settle()) if (e.t === 'finish' || e.t === 'phase') this.onRaceEvent(e, snap);
      if (sim.done) this.finishRace(sim, setup);
    }
  }

  private onRaceEvent(e: RaceEvent, snap: RaceSnapshot): void {
    this.view.raceEvent(e);
    this.ui.raceEvent(e);
    const a = this.audio;
    const mine = !('lane' in e) || e.lane !== 1;
    const gain = mine ? 1 : 0.35;
    const buzz = (k: 'light' | 'medium' | 'heavy') => { if (mine && this.profile.settings.haptics) native.vibrate(k); };
    switch (e.t) {
      case 'phase':
        if (e.phase === 'countdown' && this.setup && this.atStake(this.setup)) {
          this.stake = this.setup.bet;
          this.slip = this.setup.pinkSlip || this.setup.mode === 'cup' ? this.setup.stageId ?? '' : '';
          this.save();
        }
        // both cars are through: write the result down at once, so closing the app now loses neither the win nor a won car
        if (e.phase === 'finish') { this.stake = 0; this.slip = ''; this.save(); }
        break;
      case 'tree': { const s = mine && EVENT_SFX[e.light]; if (s) a.sfx(s); break; }
      case 'launch':
        buzz(e.grade === 'perfect' || e.grade === 'foul' ? 'heavy' : 'medium');
        if (mine && e.grade === 'foul') { this.foulFor = 0; a.sfx('uiDeny'); }
        break;
      case 'shift':
        a.sfx(e.grade === 'perfect' ? 'shiftPerfect' : e.grade === 'good' ? 'shift' : 'shiftBad', gain);
        buzz(e.grade === 'perfect' ? 'medium' : 'light');
        break;
      case 'nitro': if (e.on) { a.sfx('nitroStart', gain); buzz('heavy'); } break;
      case 'backfire': a.sfx('backfire', gain); break;
      case 'blowoff': a.sfx('blowoff', gain); break;
      case 'finish': if (mine) { this.finishAt = snap.time; a.sfx('crowd'); buzz('heavy'); this.view.setRaceCam('side'); } break;
      default:
    }
  }

  private echoNow = 0;
  /** the tunnel sounds like one up to its mouth, 48 m before the finish */
  private echo(at: number): void {
    const s = this.setup, k = s?.track === 'tunnel' ? Math.round(10 * Math.min(1, Math.max(0, (RACE_DISTANCE[s.format] - 40 - at) / 25))) / 10 : 0;
    if (k !== this.echoNow) this.audio.setEcho((this.echoNow = k));
  }

  private driveAudio(snap: RaceSnapshot, dt: number): void {
    const me = snap.cars[0];
    this.echo(me.distance);
    for (const lane of [0, 1] as const) {
      const c = snap.cars[lane];
      if (!c) continue;
      this.audio.updateEngine(lane, { rpm: c.rpm, throttle: c.throttle, slip: c.slip, speed: c.speed, nitro: c.nitroActive, boost: c.boost, relDistance: lane ? c.distance - me.distance : 0 });
    }
    this.rumbleIn -= dt;
    if (this.rumbleIn <= 0) {
      this.rumbleIn = 0.1;
      const power = me.nitroActive ? 0.7 : me.slip > 0.3 ? 0.45 : 0;
      if (power && this.profile.settings.haptics && snap.phase !== 'finish') native.rumble(power, 120);
    }
  }

  /** a hot phone steps the quality down before Android throttles it hard */
  private watchHeat(dt: number): void {
    this.thermalIn -= dt;
    if (this.thermalIn > 0) return;
    this.thermalIn = 10;
    const hot = native.thermalStatus() >= 3;
    if (hot === this.hot) return;
    this.hot = hot;
    const q = this.profile.settings.quality;
    this.view.setQuality(hot && q !== 'low' ? 'medium' : q);
  }

  /* ───────────── race ───────────── */

  private async startRace(setup: RaceSetup): Promise<void> {
    const token = ++this.raceToken;
    this.loadingRace = token;
    this.audio.stopEngines();
    this.audio.playMusic('none');
    const car = raceCar(this.profile, setup)!;
    const lang = this.profile.settings.lang;
    this.ui.loading(0.1, lang === 'de' ? 'Strecke wird gesperrt' : 'Closing the road');
    try {
      await this.view.setupRace(setup.track, setup.weather, car.visual, setup.rival?.car.visual ?? null, RACE_DISTANCE[setup.format]);
    } catch (err) {
      this.errors.push(String((err as Error)?.stack ?? err));
      if (token !== this.raceToken) return;
      this.loadingRace = 0;
      this.showGarage(this.activeVisual(), 'hero', true);
      this.ui.show('home');
      this.ui.toast(lang === 'de' ? 'Strecke konnte nicht geladen werden.' : 'Could not load the track.', true);
      return;
    }
    if (token !== this.raceToken) return;
    this.garageKey = '';
    this.setup = setup;
    this.fouls = 0;
    this.sim = this.newSim(setup);
    this.hold = setup.format === 'roll' ? ROLL_HOLD : 0;
    this.echo(0);
    this.paused = false;
    this.finishAt = this.foulFor = -1;
    this.view.setRaceCam(this.profile.settings.raceCam);
    const voice = (id: typeof car.carId, exhaust: number, turboStage: number) => {
      const e = CAR_SPECS[id].engine;
      return { cylinders: e.cylinders, layout: e.layout, turbo: e.turbo || turboStage > 0, idle: e.idle, limiter: e.limiter, exhaust };
    };
    this.audio.startEngine(0, voice(car.carId, car.upgrades.exhaust, car.upgrades.turbo));
    const r = setup.rival?.car;
    if (r) this.audio.startEngine(1, voice(r.carId, r.upgrades.exhaust, r.upgrades.turbo));
    native.keepScreenOn(true);
    this.loadingRace = 0;
    this.slowest = 0;
    this.ui.show('race');
    this.last = performance.now();
    if (this.hidden) this.ui.pause(); // the app went to the background while the track was loading
  }
  private raceToken = 0;

  /** a bet, a car or the place in the tournament */
  private atStake(s: RaceSetup): boolean { return s.bet > 0 || s.pinkSlip || s.mode === 'cup'; }

  private newSim(setup: RaceSetup): RaceSim {
    const { assist, autoStage } = this.profile.settings;
    const seed = setup.mode === 'daily' && setup.stageId ? hashString(setup.stageId) + this.fouls : (Math.random() * 2 ** 32) >>> 0;
    // jumping the start on purpose must not draw a slower opponent
    if (!this.fouls) this.rivalSeed = seed;
    return new RaceSim(setup, raceCar(this.profile, setup)!, { seed, rivalSeed: this.rivalSeed, assist, autoStage });
  }

  /** after a false start the race begins again with the same warm-up as always; bet and prize money stay as they were */
  private restartRace(): void {
    if (!this.setup) return;
    this.fouls++;
    this.foulFor = -1;
    this.sim = this.newSim(this.setup);
    this.hold = this.setup.format === 'roll' ? ROLL_HOLD : 0;
    this.view.restage();
    this.ui.restage();
  }

  private finishRace(sim: RaceSim, setup: RaceSetup): void {
    const res = sim.result(this.profile);
    this.shot = this.view.snapshot();
    this.endRace();
    this.commit(applyResult(this.profile, setup, res));
    this.audio.sfx(setup.rival ? (res.win ? 'win' : 'lose') : 'cash');
    if (res.levelUp) this.audio.sfx('levelUp');
    this.showGarage(this.activeVisual(), 'hero', true);
    this.ui.result(res, setup);
  }
  private shot = '';

  private endRace(): void {
    this.sim = null;
    this.setup = null;
    this.stake = 0;
    this.slip = '';
    this.paused = false;
    this.audio.stopEngines();
    this.echo(0);
    native.stopVibration();
    native.keepScreenOn(false);
  }

  /** leaving after the start tree counts as a defeat, otherwise bets and pink slips would be free */
  private forfeit(sim: RaceSim, setup: RaceSetup): void {
    // the player is through: leaving during the coast-down keeps the real result
    sim.settle();
    if (sim.decided) { this.commit(applyResult(this.profile, setup, sim.result(this.profile))); return; }
    const phase = sim.phase, started = this.fouls > 0 || phase === 'countdown' || phase === 'race';
    if (!started || !this.atStake(setup)) return;
    const res: RaceResult = {
      win: false, foul: true, et: 0, trapKmh: 0, reaction: 0, rivalEt: null, margin: null, sixtyFt: 0, eighth: 0, quarter: 0, perfectShifts: 0, shifts: 0,
      bonuses: [], cash: -setup.bet, respect: 0, carWon: null, levelUp: false, personalBest: false,
    };
    this.commit(applyResult(this.profile, setup, res));
  }

  /* ───────────── garage ───────────── */

  private activeVisual(): CarVisual {
    const p = this.profile;
    return (p.cars[p.active] ?? newProfile().cars[0])?.visual ?? SHOWROOM;
  }

  /** the city behind the logo; falls back to the garage if it cannot be loaded */
  private async showTitle(): Promise<void> {
    const p = this.profile, me = p.cars[p.active]?.visual ?? SHOWROOM, key = 'title' + JSON.stringify(me);
    if (key === this.garageKey) return;
    this.garageKey = key;
    try { await this.view.showTitle(me, me.carId === 'vexhammer' ? SHOWROOM : TITLE_RIVAL); } catch (err) {
      this.errors.push(String((err as Error)?.stack ?? err));
      await this.view.showGarage(me, 'title');
    }
  }

  private showGarage(v: CarVisual, focus: GarageFocus, force = false): void {
    // city and garage are separate scenes: cover the change
    const cover = this.garageKey.startsWith('title');
    if (focus === 'title') { if (!cover) this.ui.loading(0.5, ''); void this.showTitle().then(() => this.ui.loaded()); return; }
    const key = JSON.stringify(v) + focus;
    if (!force && key === this.garageKey) return;
    this.garageKey = key;
    if (cover) this.ui.loading(0.5, '');
    this.view.showGarage(v, focus).catch(err => this.errors.push(String((err as Error)?.stack ?? err))).finally(() => { if (cover) this.ui.loaded(); });
  }

  /* ───────────── save game ───────────── */

  private loadSave(): Profile {
    const lang: Lang = native.deviceInfo().lang === 'en' ? 'en' : 'de';
    let raw: string | null = null;
    try { raw = localStorage.getItem(SAVE_KEY); } catch { /* storage blocked */ }
    const best = newestSave(raw, native.loadBackup());
    if (!best) return raw ? loadProfile() : newProfile(lang);
    this.rev = best.rev;
    this.stakeLost = best.stake > 0 || !!best.slip;
    return settleStake(best.profile, best.stake, best.slip);
  }

  private commit(p: Profile): void { this.profile = p; this.save(); }
  /** once both cars are through, every save holds the result, also the one Android asks for when the app goes to the background */
  private save(): void {
    const { sim, setup } = this;
    // closing the app right behind the line must not cost the win: the result is worked out now and the stake is settled with it
    if (sim?.home && !sim.decided) { sim.settle(); this.stake = 0; this.slip = ''; }
    const profile = sim?.decided && setup ? applyResult(this.profile, setup, sim.result(this.profile)) : this.profile;
    const data = packSave({ profile, rev: ++this.rev, stake: this.stake, slip: this.slip });
    saveProfile(data);
    native.saveBackup(JSON.stringify(data));
  }

  private apply(o: Outcome): ActionResult {
    if (o.ok) this.commit(o.profile);
    return { ok: o.ok, cost: o.cost, error: o.error };
  }

  /* ───────────── what the UI may do ───────────── */

  private host(): UiHost {
    const music = (s: Screen) => {
      if (s === 'title') return 'menu' as const;
      return s === 'race' ? 'race' as const : 'garage' as const;
    };
    return {
      getProfile: () => this.profile,
      buyCar: id => this.apply(buyCar(this.profile, id)),
      sellCar: i => this.apply(sellCar(this.profile, i)),
      tradeCar: id => this.apply(tradeCar(this.profile, id)),
      selectCar: i => this.apply(selectCar(this.profile, i)),
      buyUpgrade: (i, id) => this.apply(buyUpgrade(this.profile, i, id)),
      applyVisual: (i, v) => this.apply(applyVisual(this.profile, i, v)),
      setTune: (i, tune) => this.apply(setTune(this.profile, i, tune)),
      declineChallenge: id => this.commit(declineChallenge(this.profile, id)),
      joinCup: () => this.apply(joinCup(this.profile)),
      buyBarn: () => this.apply(buyBarn(this.profile)),
      skipBarn: () => this.commit(skipBarn(this.profile)),
      restoreCar: i => this.apply(restoreCar(this.profile, i)),
      markSeen: key => this.commit(markSeen(this.profile, key)),
      raceSetup: () => this.setup,
      claimDaily: date => { const r = claimDaily(this.profile, date); if (r.claimed) this.commit(r.profile); return r; },
      updateSettings: patch => {
        this.commit({ ...this.profile, settings: { ...this.profile.settings, ...patch } });
        const s = this.profile.settings;
        if (patch.quality) this.view.setQuality(patch.quality as Quality);
        if (patch.raceCam && this.sim && this.finishAt < 0) this.view.setRaceCam(s.raceCam);
        if (patch.motionBlur !== undefined) this.view.setMotionBlur(s.motionBlur);
        if (patch.music !== undefined || patch.sfx !== undefined) this.audio.setVolumes(s.music, s.sfx);
      },
      setTutorialDone: () => this.commit({ ...this.profile, tutorialDone: true }),
      resetProfile: () => this.commit(newProfile(this.profile.settings.lang)),
      showCar: (v, focus) => this.showGarage(v, focus),
      viewInsets: (left, bottom) => (this.view as ViewWithInsets).setInsets?.(left, bottom),
      orbit: (dx, dy, zoom) => this.view.orbit(dx, dy, zoom),
      startRace: setup => { void this.startRace(setup); },
      raceDecided: () => !!this.sim?.home,
      pauseRace: p => {
        this.paused = p;
        if (p) { this.audio.suspend(); native.stopVibration(); } else { this.audio.resume(); this.last = performance.now(); }
      },
      leaveRace: () => {
        if (this.sim && this.setup) { const { sim, setup } = this; this.endRace(); this.forfeit(sim, setup); this.save(); this.audio.resume(); }
        this.raceToken++;
        this.loadingRace = 0;
        this.showGarage(this.activeVisual(), 'hero', true);
      },
      unlockAudio: () => { void this.audio.unlock(); },
      screenChanged: s => this.audio.playMusic(music(s)),
      sfx: n => this.audio.sfx(n),
      haptic: k => { if (this.profile.settings.haptics) native.vibrate(k === 'success' ? 'medium' : k === 'error' ? 'heavy' : k); },
      share: text => { void native.share(this.shot, text); },
      exit: () => native.exit(),
      stats: () => ({ ...this.view.stats(), slowest: this.slowest }),
    };
  }
}

/** opponent on the title screen */
const TITLE_RIVAL: CarVisual = {
  carId: 'vexhammer', paint: { color: '#C81E1E', finish: 'metallic', secondary: '#0A0B0D' }, vinyl: { id: 'none', color: '#FFB02E', color2: '#DCEBFF' },
  rim: { id: 2, color: '#8F969E', size: 1 }, parts: { bumperF: 0, bumperR: 0, skirt: 0, hood: 1, spoiler: 0, wide: 0 }, neon: null, tint: 0.5,
  rideHeight: 0.5, camber: 0.2, caliper: '#E02020', headlight: '#EAF4FF', plate: 'BE 1291', rust: 0,
};

/** car on the title screen before the player owns one */
const SHOWROOM: CarVisual = {
  carId: 'kumotori', paint: { color: '#0B4FD6', finish: 'metallic', secondary: '#0A0B0D' }, vinyl: { id: 'none', color: '#FFB02E', color2: '#DCEBFF' },
  rim: { id: 1, color: '#C9CDD2', size: 1 }, parts: { bumperF: 1, bumperR: 1, skirt: 1, hood: 1, spoiler: 2, wide: 1 }, neon: '#4FB3FF', tint: 0.5,
  rideHeight: 0.5, camber: 0.2, caliper: '#FFB02E', headlight: '#EAF4FF', plate: 'ZH 402402', rust: 0,
};
