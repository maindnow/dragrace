/** RaceSim: fixed 240 Hz race with burnout, staging, christmas tree, run and coast-down. */
import { EIGHTH_MILE, QUARTER_MILE } from '../core/types';
import type { Bonus, DriverInput, Lang, OwnedCar, Profile, RaceEvent, RacePhase, RaceResult, RaceSetup, RaceSnapshot, CarState } from '../core/types';
import { CAR_SPECS } from './cars';
import { CarSim, STEP } from './dynamics';
import { Driver } from './ai';
import { applyUpgrades, carPerf } from './tuning';
import { canPinkSlip, levelForXp, sellValue } from './profile';
import { stillOpen } from './league';
import { clamp, makeRng } from './rng';

export interface RaceOptions { seed: number; assist: boolean; autoStage: boolean }
/** every start goes through the warm-up: the line only opens once the tyres have this temperature */
export const TIRES_WARM = 0.65;

const STAGE_TIMEOUT = 8, AUTO_LAUNCH = 6, RUN_LIMIT = 45, COAST = 3, SIXTY_FT = 18.288;

interface Lane {
  car: CarSim;
  prev: { x: number; v: number; rpm: number };
  reaction: number | null; // seconds after green, negative = foul
  elapsed: number; sixty: number; eighth: number; et: number; trap: number;
  shifts: number; perfect: number; streak: number; bestStreak: number;
  pedalSeen: boolean;
}

const idle = (): DriverInput => ({ throttle: 0, shiftUp: false, shiftDown: false, nitro: false, launch: false });

export class RaceSim {
  phase: RacePhase = 'burnout';
  private time = 0;
  private raceTime = 0;
  private phaseTime = 0;
  private acc = 0;
  private coast = 0;
  private stagedAt = -1;
  private greenAt = 0;
  private preDelay: number;
  private lights = 0;
  private pendingUp = false;
  private pendingDown = false;
  private pendingLaunch = false;
  private lanes: Lane[];
  private rival: Driver | null = null;
  private bot: Driver | null = null;
  private botTime = 0;
  private readonly seed: number;
  private events: RaceEvent[] = [{ t: 'phase', phase: 'burnout' }];

  constructor(readonly setup: RaceSetup, private readonly player: OwnedCar, private readonly opts: RaceOptions) {
    this.seed = Number.isFinite(opts.seed) ? opts.seed >>> 0 : 1;
    this.preDelay = 0.4 + makeRng(this.seed)() * 1.2;
    const make = (c: OwnedCar, assist: boolean): Lane => {
      const car = new CarSim(applyUpgrades(CAR_SPECS[c.carId], c.upgrades, c.tune, c.works), setup.wet, assist);
      return { car, prev: { x: 0, v: 0, rpm: car.rpm }, reaction: null, elapsed: 0, sixty: 0, eighth: 0, et: 0, trap: 0,
        shifts: 0, perfect: 0, streak: 0, bestStreak: 0, pedalSeen: false };
    };
    this.lanes = [make(player, opts.assist)];
    if (setup.rival) {
      this.lanes.push(make(setup.rival.car, false));
      this.rival = new Driver(setup.rival.skill, this.seed + 7919, true);
    }
  }

  /** both cars are over the line, the result stands */
  get decided(): boolean { return this.phase === 'finish'; }

  /** true once both cars have finished and coasted out */
  get done(): boolean { return this.phase === 'finish' && this.coast >= COAST; }

  step(dt: number, input: DriverInput): RaceEvent[] {
    if (input.shiftUp) this.pendingUp = true;
    if (input.shiftDown) this.pendingDown = true;
    if (input.launch) this.pendingLaunch = true;
    this.acc += clamp(dt, 0, 0.25);
    while (this.acc >= STEP - 1e-9) {
      this.acc = Math.max(0, this.acc - STEP);
      this.tick(input);
      this.pendingUp = this.pendingDown = this.pendingLaunch = false;
    }
    const out = this.events;
    this.events = [];
    return out;
  }

  private setPhase(p: RacePhase): void {
    this.phase = p; this.phaseTime = 0;
    this.events.push({ t: 'phase', phase: p });
  }

  private tick(input: DriverInput): void {
    if (this.done) return;
    this.time += STEP; this.phaseTime += STEP;
    for (const l of this.lanes) { l.prev.x = l.car.x; l.prev.v = l.car.v; l.prev.rpm = l.car.rpm; }
    const [me, other] = this.lanes;
    const throttle = clamp(input.throttle, 0, 1);

    if (this.phase === 'burnout') {
      me.car.burnoutStep(STEP, throttle);
      if (other) other.car.burnoutStep(STEP, other.car.tireTemp < this.rival!.burnoutTarget ? 1 : 0);
      if (this.pendingLaunch && me.car.tireTemp >= TIRES_WARM) {
        // the rival always completes its own burnout, however quick the player is
        if (other) other.car.tireTemp = this.rival!.burnoutTarget;
        this.setPhase('stage');
      }
      return;
    }

    if (this.phase === 'stage') {
      me.car.idleStep(STEP, throttle);
      if (other) other.car.idleStep(STEP, this.rival!.stageThrottle(other.car));
      if (this.lights === 0 && this.phaseTime >= 0.25) { this.lights = 1; this.events.push({ t: 'tree', lane: 'both', light: 'prestage' }); }
      const stageNow = this.opts.autoStage ? this.phaseTime >= 0.9 : (this.pendingLaunch && this.lights === 1) || this.phaseTime >= STAGE_TIMEOUT;
      if (this.stagedAt < 0 && stageNow) { this.stagedAt = this.phaseTime; this.events.push({ t: 'tree', lane: 'both', light: 'stage' }); }
      if (this.stagedAt >= 0 && this.phaseTime >= this.stagedAt + 0.4) {
        this.setPhase('countdown');
        this.lights = 0;
        this.greenAt = this.time + this.preDelay + 1.5;
      }
      return;
    }

    if (this.phase === 'countdown') {
      const names = ['amber1', 'amber2', 'amber3'] as const;
      while (this.lights < 3 && this.phaseTime >= this.preDelay + 0.5 * this.lights) {
        this.events.push({ t: 'tree', lane: 'both', light: names[this.lights++] });
      }
      if (this.pendingLaunch && !me.car.launched) this.launch(0, this.time - this.greenAt);
      if (other && !other.car.launched && this.rival!.reaction < 0 && this.time - this.greenAt >= this.rival!.reaction) this.launch(1, this.rival!.reaction);
      this.lanes.forEach((l, i) => {
        if (l.car.launched) this.drive(i as 0 | 1, i === 0 ? input : null, throttle);
        else l.car.idleStep(STEP, i === 0 ? throttle : this.rival!.stageThrottle(l.car));
      });
      if (this.time >= this.greenAt - 1e-9) {
        this.setPhase('race');
        this.events.push({ t: 'tree', lane: 'both', light: 'green' });
      }
      return;
    }

    this.raceTime = this.time - this.greenAt;
    if (this.pendingLaunch && !me.car.launched) this.launch(0, this.raceTime);
    else if (!me.car.launched && this.raceTime >= AUTO_LAUNCH) this.launch(0, this.raceTime);
    if (other && !other.car.launched && this.raceTime >= this.rival!.reaction) this.launch(1, this.raceTime);
    this.lanes.forEach((l, i) => {
      if (l.car.launched) this.drive(i as 0 | 1, i === 0 ? input : null, throttle);
      else l.car.idleStep(STEP, i === 0 ? throttle : this.rival!.stageThrottle(l.car));
    });
    if (this.phase === 'race' && this.lanes.every(l => l.car.finished)) this.setPhase('finish');
    else if (this.phase === 'finish') this.coast += STEP;
  }

  private launch(lane: 0 | 1, reaction: number): void {
    const l = this.lanes[lane];
    const foul = reaction < 0;
    l.reaction = reaction;
    const grade = l.car.launch();
    if (foul) this.events.push({ t: 'tree', lane, light: 'red' });
    this.events.push({ t: 'launch', lane, grade: foul ? 'foul' : grade, reaction });
  }

  private drive(lane: 0 | 1, input: DriverInput | null, pedal: number): void {
    const l = this.lanes[lane], car = l.car;
    let inp: DriverInput;
    if (input) {
      // full throttle unless the player lifts: the pedal counts once it has been touched after the launch
      if (pedal > 0.05) l.pedalSeen = true;
      inp = { ...input, throttle: l.pedalSeen ? pedal : 1, shiftUp: this.pendingUp, shiftDown: this.pendingDown };
    } else inp = this.rival!.drive(car, STEP);

    if (inp.shiftUp) {
      const grade = car.shiftUp();
      if (grade) {
        l.shifts++;
        this.events.push({ t: 'shift', lane, grade, gear: car.gear });
        if (grade === 'perfect') {
          l.perfect++; l.streak++; l.bestStreak = Math.max(l.bestStreak, l.streak);
          if (l.streak >= 2) {
            if (car.spec.nitroDuration > 0) car.nitroLeft = Math.min(1, car.nitroLeft + 0.06);
            if (lane === 0) this.events.push({ t: 'streak', count: l.streak });
          }
        } else l.streak = 0;
      }
    } else if (inp.shiftDown) car.shiftDown();

    const x0 = car.x, v0 = car.v;
    car.driveStep(STEP, inp.throttle, inp.nitro);
    const f = car.flags;
    if (f.nitroChanged) this.events.push({ t: 'nitro', lane, on: car.nitroActive });
    if (f.limiter) this.events.push({ t: 'limiter', lane });
    if (f.blowoff) this.events.push({ t: 'blowoff', lane });
    if (f.backfire) this.events.push({ t: 'backfire', lane });
    f.nitroChanged = f.limiter = f.blowoff = f.backfire = false;

    if (car.finished) return;
    l.elapsed += STEP;
    const cross = (mark: number, label: '60ft' | '1/8' | '1/4'): number => {
      if (x0 >= mark || car.x < mark) return 0;
      const over = (car.x - mark) / Math.max(1e-9, car.x - x0);
      const time = l.elapsed - STEP * over, speed = car.v - (car.v - v0) * over;
      this.events.push({ t: 'split', lane, mark: label, time, speed });
      if (label === '1/4') l.trap = speed;
      return time;
    };
    l.sixty = cross(SIXTY_FT, '60ft') || l.sixty;
    l.eighth = cross(EIGHTH_MILE, '1/8') || l.eighth;
    const et = cross(QUARTER_MILE, '1/4');
    if (et || l.elapsed >= RUN_LIMIT) {
      l.et = et || RUN_LIMIT;
      if (!et) l.trap = car.v;
      car.finished = true;
      this.events.push({ t: 'finish', lane, et: l.et, trap: l.trap });
      if (car.nitroActive) { car.nitroActive = false; this.events.push({ t: 'nitro', lane, on: false }); }
    }
  }

  /** interpolated between the last two physics steps */
  snapshot(): RaceSnapshot {
    const a = clamp(this.acc / STEP, 0, 1);
    const state = (l: Lane): CarState => {
      const s = l.car.state(), p = l.prev;
      s.distance = p.x + (s.distance - p.x) * a;
      s.speed = p.v + (s.speed - p.v) * a;
      s.rpm = p.rpm + (s.rpm - p.rpm) * a;
      return s;
    };
    return {
      phase: this.phase, time: this.time, raceTime: this.raceTime,
      cars: [state(this.lanes[0]), this.lanes[1] ? state(this.lanes[1]) : null],
    };
  }

  /** input a driver of the given skill (0..1) would give right now – for demo, tutorial and balancing */
  aiInput(skill = 1): DriverInput {
    if (!this.bot || this.bot.skill !== clamp(skill, 0, 1)) { this.bot = new Driver(skill, this.seed + 104729); this.botTime = this.time; }
    const bot = this.bot, car = this.lanes[0].car, dt = this.time - this.botTime;
    this.botTime = this.time;
    if (car.launched) return bot.drive(car, dt);
    const out = idle();
    if (this.phase === 'burnout') {
      out.launch = car.tireTemp >= Math.max(bot.burnoutTarget, TIRES_WARM);
      out.throttle = out.launch ? 0 : 1;
    } else {
      out.throttle = bot.stageThrottle(car);
      out.launch = this.phase === 'stage' ? !this.opts.autoStage
        : this.phase === 'countdown' ? bot.reaction < 0 && this.time - this.greenAt >= bot.reaction
        : this.phase === 'race' && this.time + STEP - this.greenAt >= bot.reaction;
    }
    return out;
  }

  result(profile: Profile): RaceResult {
    const [me, other] = this.lanes;
    const { mode, rival } = this.setup;
    const finished = me.car.finished && me.et < RUN_LIMIT;
    const reaction = me.reaction ?? 0;
    const foul = reaction < 0;
    const otherReaction = other?.reaction ?? 0;
    const rivalEt = other?.car.finished ? other.et : null;
    const margin = other && rivalEt !== null && me.car.finished ? otherReaction + rivalEt - (reaction + me.et) : null;
    let win = finished && !foul;
    if (other) {
      if (foul) win = otherReaction < 0 && otherReaction < reaction;
      else if (otherReaction < 0) win = true;
      else win = finished && margin !== null && margin > 0;
    }

    const own = profile.cars[profile.active] ?? this.player;
    const replay = mode === 'career' && !!this.setup.stageId && profile.careerDone.includes(this.setup.stageId);
    const open = stillOpen(profile, this.setup);
    const purse = open ? Math.max(0, Math.round((this.setup.purse || 0) * (replay ? 0.4 : 1))) : 0;
    const trapKmh = me.trap * 3.6;
    const personalBest = finished && !foul && (own.bestEt === null || me.et < own.bestEt);

    const bonuses: Bonus[] = [];
    const add = (id: Bonus['id'], label: Record<Lang, string>, cash: number, respect: number) =>
      bonuses.push({ id, label, cash: Math.round(cash), respect: Math.round(respect) });
    const trial = mode === 'timetrial';
    const share = (f: number) => (trial ? 0 : purse * f);
    if (win && !trial) add('win', { de: 'Sieg', en: 'Win' }, purse, 60 + Math.sqrt(purse));
    if (!foul && finished) {
      if (me.car.launchGrade === 'perfect') add('perfectLaunch', { de: 'Perfekter Start', en: 'Perfect launch' }, share(0.1), 10);
      if (me.shifts >= 2 && me.perfect === me.shifts) add('perfectShifts', { de: 'Alle Gänge perfekt', en: 'All shifts perfect' }, share(0.15), 20);
      else if (me.bestStreak >= 3) add('streak', { de: 'Schaltserie', en: 'Shift streak' }, share(0.08), 10);
      if (win && other && margin !== null && margin < 0.1 && margin >= 0) add('photoFinish', { de: 'Fotofinish', en: 'Photo finish' }, share(0.15), 20);
      if (personalBest && (own.bestEt !== null || trial)) add('personalBest', { de: 'Persönliche Bestzeit', en: 'Personal best' }, trial ? purse : purse * 0.08, 15);
      if (me.car.spinTime < 0.3 && me.car.limiterTime < 0.2) add('cleanRun', { de: 'Saubere Fahrt', en: 'Clean run' }, share(0.05), 5);
      if (win && rival && carPerf(rival.car).rating - carPerf(this.player).rating > 40) add('underdog', { de: 'Aussenseitersieg', en: 'Underdog win' }, share(0.3), 30);
      if (own.topSpeedKmh > 0 && trapKmh > own.topSpeedKmh + 0.5) add('topSpeed', { de: 'Neuer Topspeed', en: 'New top speed' }, share(0.05), 5);
      if (win && !trial && profile.stats.wins === 0) add('firstWin', { de: 'Erster Sieg', en: 'First win' }, 1000, 50);
      if (me.car.maxPitch > 0.06 && purse > 0 && !trial) add('wheelie', { de: 'Wheelie', en: 'Wheelie' }, 200, 10);
    }
    const bet = other ? Math.round(clamp(this.setup.bet, 0, Math.max(0, profile.cash))) : 0;
    if (bet > 0) add('bet', win ? { de: 'Wette gewonnen', en: 'Bet won' } : { de: 'Wette verloren', en: 'Bet lost' }, win ? bet : -bet, 0);

    // the garage holds every model once: a second one is sold on the spot
    const pink = this.setup.pinkSlip && !!rival && !replay && open && canPinkSlip(profile);
    if (pink && win && profile.cars.some(c => c.carId === rival!.car.carId))
      add('carSold', { de: 'Gewonnenes Auto verkauft', en: 'Won car sold' }, sellValue(rival!.car), 0);

    // losers still get appearance money
    const consolation = !win && !foul && finished && !trial ? Math.round(purse * 0.12) : 0;
    const cash = bonuses.reduce((s, b) => s + b.cash, consolation);
    const respect = bonuses.reduce((s, b) => s + b.respect, !win && !foul && finished && !trial ? 15 : 0);

    return {
      win, foul, et: finished || me.car.finished ? me.et : me.elapsed, trapKmh, reaction, rivalEt, margin,
      sixtyFt: me.sixty, eighth: me.eighth, perfectShifts: me.perfect, shifts: me.shifts, bonuses, cash, respect,
      carWon: pink && win ? rival!.car.carId : null,
      levelUp: levelForXp(profile.respectXp + respect) > profile.level,
      personalBest,
    };
  }
}
