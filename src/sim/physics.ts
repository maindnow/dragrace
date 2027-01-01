/**
 * RaceSim: fixed 240 Hz race with burnout, staging, christmas tree, run and coast-down.
 * Rolling start: no burnout and no clutch, both cars roll to the line in step and the light turns green on it.
 * Handicap: every lane has its own green light.
 */
import { EIGHTH_MILE, QUARTER_MILE, RACE_DISTANCE, ROLL_LEAD, ROLL_SPEED } from '../core/types';
import type { Bonus, DriverInput, Lang, OwnedCar, Profile, RaceEvent, RacePhase, RaceResult, RaceSetup, RaceSnapshot, CarState } from '../core/types';
import { CAR_SPECS } from './cars';
import { CarSim, STEP } from './dynamics';
import { Driver } from './ai';
import { applyUpgrades, carPerf, forFormat, idealRun, rollGear, type EffectiveSpec } from './tuning';
import { canPinkSlip, levelForXp, raceCar, sellValue } from './profile';
import { stillOpen } from './league';
import { bestOf } from './formats';
import { activeHabit } from './habits';
import { missionDone, MISSIONS } from './missions';
import { clamp, makeRng } from './rng';

/** `rivalSeed` keeps the opponent's form when a false start repeats the race; without it `seed` decides */
export interface RaceOptions { seed: number; rivalSeed?: number; assist: boolean; autoStage: boolean }
/** every start goes through the warm-up: the line only opens once the tyres have this temperature */
export const TIRES_WARM = 0.65;

const STAGE_TIMEOUT = 8, AUTO_LAUNCH = 6, RUN_LIMIT = 45, COAST = 3, SIXTY_FT = 18.288;
/** seconds from the first amber to green, and from the rolling start to the line */
const TREE = 1.5, ROLL_IN = ROLL_LEAD / ROLL_SPEED;
/** rolling start: pedal position that counts as gas / as released */
const GAS_ON = 0.25, GAS_OFF = 0.1;

interface Lane {
  car: CarSim;
  prev: { x: number; v: number; rpm: number };
  reaction: number | null; // seconds after green, negative = foul
  /** own green light after the first one of the race, in s (handicap) */
  delay: number; lit: number; green: boolean;
  /** rolling start: seconds lost per gear; the pedal has been up since the start */
  loss: Record<number, number>; armed: boolean;
  elapsed: number; sixty: number; eighth: number; quarter: number; et: number; trap: number;
  behind: boolean;         // second at half distance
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
  /** metres from the line to the finish */
  readonly distance: number;
  readonly rolling: boolean;
  private pendingUp = false;
  private pendingDown = false;
  private pendingLaunch = false;
  private lanes: Lane[];
  private rival: Driver | null = null;
  private bot: Driver | null = null;
  private botTime = 0;
  private readonly seed: number;
  private events: RaceEvent[] = [];

  constructor(readonly setup: RaceSetup, private readonly player: OwnedCar, private readonly opts: RaceOptions) {
    this.seed = Number.isFinite(opts.seed) ? opts.seed >>> 0 : 1;
    this.preDelay = 0.4 + makeRng(this.seed)() * 1.2;
    this.distance = RACE_DISTANCE[setup.format];
    this.rolling = setup.format === 'roll';
    const build = (c: OwnedCar) => applyUpgrades(CAR_SPECS[c.carId], c.upgrades, c.tune, c.works);
    const make = (eff: EffectiveSpec, assist: boolean): Lane => {
      const car = new CarSim(forFormat(eff, setup.format), setup.wet, assist);
      return { car, prev: { x: 0, v: 0, rpm: car.rpm }, reaction: null, delay: 0, lit: 0, green: false, loss: {}, armed: false,
        elapsed: 0, sixty: 0, eighth: 0, quarter: 0, et: 0, trap: 0, behind: false, shifts: 0, perfect: 0, streak: 0, bestStreak: 0, pedalSeen: false };
    };
    const mine = build(player), theirs = setup.rival ? build(setup.rival.car) : null;
    this.lanes = [make(mine, opts.assist)];
    if (setup.rival && theirs) {
      this.lanes.push(make(theirs, false));
      this.rival = new Driver(setup.rival.skill, (opts.rivalSeed ?? this.seed) + 7919, true, activeHabit(setup.rival, setup.wet));
      if (setup.format === 'handicap') {
        // the slower car leaves first, by exactly what both could ideally drive
        const lead = idealRun(theirs, setup.wet).et - idealRun(mine, setup.wet).et;
        this.lanes[lead > 0 ? 0 : 1].delay = Math.abs(lead);
      }
    }
    if (this.rolling) {
      this.lanes.forEach((l, i) => {
        const { best, loss } = rollGear(l.car.spec, setup.wet), gears = l.car.rollGears();
        // the player arrives a gear too high (without the assist sometimes two) and has to shift down
        const off = i === 0 ? (opts.assist || this.seed % 2 ? 1 : 2) : 0;
        const gear = i === 0 ? gears.filter(g => g <= best + off).at(-1)! : this.rival!.rollGear(best, gears);
        l.loss = loss;
        l.car.startRoll(gear, best);
        l.prev = { x: l.car.x, v: l.car.v, rpm: l.car.rpm };
      });
      this.greenAt = ROLL_IN;
      this.setPhase('stage');
    } else this.setPhase('burnout');
  }

  /** seconds the lane waits after the first green light (handicap), 0 otherwise */
  headStart(lane: 0 | 1): number { return this.lanes[lane]?.delay ?? 0; }

  /** both cars are over the line, the result stands */
  get decided(): boolean { return this.phase === 'finish'; }

  /** the player is over the line: nothing can change the result any more, even if the opponent still drives (see settle) */
  get home(): boolean { return this.lanes[0].car.finished; }

  /** true once both cars have finished and coasted out */
  get done(): boolean { return this.phase === 'finish' && this.coast >= COAST; }

  /** drives the other car home without showing it: the player is through long ago, nobody waits for a slow opponent */
  settle(): RaceEvent[] {
    const idle: DriverInput = { throttle: 0, shiftUp: false, shiftDown: false, nitro: false, launch: false }, out: RaceEvent[] = [];
    while (this.lanes[0].car.finished && !this.done) out.push(...this.step(0.25, idle));
    return out;
  }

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

    if (this.phase === 'stage' && !this.rolling) {
      me.car.idleStep(STEP, throttle);
      if (other) other.car.idleStep(STEP, this.rival!.stageThrottle(other.car));
      if (this.lights === 0 && this.phaseTime >= 0.25) { this.lights = 1; this.events.push({ t: 'tree', lane: 'both', light: 'prestage' }); }
      const stageNow = this.opts.autoStage ? this.phaseTime >= 0.9 : (this.pendingLaunch && this.lights === 1) || this.phaseTime >= STAGE_TIMEOUT;
      if (this.stagedAt < 0 && stageNow) { this.stagedAt = this.phaseTime; this.events.push({ t: 'tree', lane: 'both', light: 'stage' }); }
      if (this.stagedAt >= 0 && this.phaseTime >= this.stagedAt + 0.4) {
        this.setPhase('countdown');
        this.greenAt = this.time + this.preDelay + TREE;
      }
      return;
    }
    if (this.phase === 'stage') {
      if (this.lights === 0 && this.time >= 0.3) { this.lights = 1; this.events.push({ t: 'tree', lane: 'both', light: 'prestage' }); }
      if (this.lights === 1 && this.time >= 0.7) { this.lights = 2; this.events.push({ t: 'tree', lane: 'both', light: 'stage' }); }
      if (this.time >= this.greenAt - TREE - 0.1) this.setPhase('countdown');
    }

    this.raceTime = Math.max(0, this.time - this.greenAt);
    this.tree();
    // the pedal must have been up once, so a thumb that rests on it neither jumps the start nor catches the green light
    if (this.rolling && throttle < GAS_OFF) me.armed = true;
    const goes = this.rolling ? me.armed && throttle > GAS_ON : this.pendingLaunch;
    const own = (l: Lane) => this.time - this.greenAt - l.delay;
    if (!me.car.launched && (goes || own(me) >= AUTO_LAUNCH)) this.launch(0, own(me));
    if (other && !other.car.launched && own(other) >= this.rival!.reaction) this.launch(1, own(other) < 0 ? this.rival!.reaction : own(other));
    this.lanes.forEach((l, i) => {
      if (l.car.launched) this.drive(i as 0 | 1, i === 0 ? input : null, throttle);
      else if (this.rolling) {
        if (i === 0 && (this.pendingUp || this.pendingDown)) l.car.rollShift(this.pendingUp ? 1 : -1);
        l.car.rollStep(STEP);
        // both cars cross the line on green: from here the clock runs, asleep or not
        if (own(l) > 0) l.elapsed += STEP;
      } else l.car.idleStep(STEP, i === 0 ? throttle : this.rival!.stageThrottle(l.car));
    });
    if (this.phase === 'race' && this.lanes.every(l => l.car.finished)) this.setPhase('finish');
    else if (this.phase === 'finish') this.coast += STEP;
  }

  /** ambers and green of both lanes; they only differ in a handicap race */
  private tree(): void {
    const names = ['amber1', 'amber2', 'amber3'] as const, same = this.lanes.every(l => l.delay === 0);
    (same ? [this.lanes[0]] : this.lanes).forEach((l, i) => {
      const lane = same ? 'both' as const : i as 0 | 1, left = this.greenAt + l.delay - this.time;
      if (this.phase === 'stage') return;
      while (l.lit < 3 && left <= TREE - 0.5 * l.lit) this.events.push({ t: 'tree', lane, light: names[l.lit++] });
      if (l.green || left > 1e-9) return;
      l.green = true;
      if (this.phase === 'countdown') this.setPhase('race');
      this.events.push({ t: 'tree', lane, light: 'green' });
    });
  }

  private launch(lane: 0 | 1, reaction: number): void {
    const l = this.lanes[lane];
    const foul = reaction < 0;
    l.reaction = reaction;
    const grade = this.rolling ? l.car.rollLaunch(l.loss[l.car.gear] ?? 1) : l.car.launch();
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
    } else inp = this.rival!.drive(car, STEP, { left: this.distance - car.x, done: car.x, lead: car.x - this.lanes[0].car.x });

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
    const over = (mark: number): number => (car.x - mark) / Math.max(1e-9, car.x - x0);
    const cross = (mark: number, label: '60ft' | '1/8' | '1/4'): number => {
      if (mark > this.distance || x0 >= mark || car.x < mark) return 0;
      const time = l.elapsed - STEP * over(mark), speed = car.v - (car.v - v0) * over(mark);
      this.events.push({ t: 'split', lane, mark: label, time, speed });
      return time;
    };
    if (!this.rolling) l.sixty = cross(SIXTY_FT, '60ft') || l.sixty;
    l.eighth = cross(EIGHTH_MILE, '1/8') || l.eighth;
    l.quarter = cross(QUARTER_MILE, '1/4') || l.quarter;
    const half = this.distance / 2, rest = this.lanes[1 - lane];
    if (x0 < half && car.x >= half) l.behind = !!rest && rest.car.x > car.x;
    const et = car.x >= this.distance ? l.elapsed - STEP * over(this.distance) : 0;
    if (et) l.trap = car.v - (car.v - v0) * over(this.distance);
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
      // before the countdown nobody knows when the lights turn green
      wait: [0, 1].map(i => (!this.rolling && (this.phase === 'burnout' || this.phase === 'stage') ? this.time + 99 : this.greenAt) + (this.lanes[i]?.delay ?? 0) - this.time) as [number, number],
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
    const own = this.time - this.greenAt - this.lanes[0].delay;
    if (this.rolling) {
      if (own >= bot.reaction) out.throttle = 1;
      else if (this.time > 0.4) { const want = bot.skill < 0.3 ? car.gear : car.rollBest; out.shiftDown = car.gear > want; out.shiftUp = car.gear < want; }
    } else if (this.phase === 'burnout') {
      out.launch = car.tireTemp >= Math.max(bot.burnoutTarget, TIRES_WARM);
      out.throttle = out.launch ? 0 : 1;
    } else {
      out.throttle = bot.stageThrottle(car);
      out.launch = this.phase === 'stage' ? !this.opts.autoStage
        : (own >= 0 || bot.reaction < 0) && own + STEP >= bot.reaction;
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
    // a rolling start is timed from the green light, so the reaction is already in
    const total = (l: Lane) => l.delay + (this.rolling ? 0 : l.reaction ?? 0) + l.et;
    const margin = other && rivalEt !== null && me.car.finished ? total(other) - total(me) : null;
    let win = finished && !foul;
    if (other) {
      if (foul) win = otherReaction < 0 && otherReaction < reaction;
      else if (otherReaction < 0) win = true;
      else win = finished && margin !== null && margin > 0;
    }

    const own = raceCar(profile, this.setup) ?? this.player, format = this.setup.format, best = bestOf(own, format);
    const replay = mode === 'career' && !!this.setup.stageId && profile.careerDone.includes(this.setup.stageId);
    const open = stillOpen(profile, this.setup);
    const purse = open ? Math.max(0, Math.round((this.setup.purse || 0) * (replay ? 0.4 : 1))) : 0;
    const trapKmh = me.trap * 3.6;
    const personalBest = finished && !foul && (best === null || me.et < best);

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
      if (personalBest && (best !== null || trial)) add('personalBest', { de: 'Persönliche Bestzeit', en: 'Personal best' }, trial ? purse : purse * 0.08, 15);
      if (me.car.spinTime < 0.3 && me.car.limiterTime < 0.2) add('cleanRun', { de: 'Saubere Fahrt', en: 'Clean run' }, share(0.05), 5);
      if (win && rival && format !== 'handicap' && carPerf(rival.car).rating - carPerf(this.player).rating > 40) add('underdog', { de: 'Aussenseitersieg', en: 'Underdog win' }, share(0.3), 30);
      if (format === 'quarter' && own.topSpeedKmh > 0 && trapKmh > own.topSpeedKmh + 0.5) add('topSpeed', { de: 'Neuer Topspeed', en: 'New top speed' }, share(0.05), 5);
      if (win && !trial && profile.stats.wins === 0) add('firstWin', { de: 'Erster Sieg', en: 'First win' }, 1000, 50);
      if (me.car.maxPitch > 0.06 && purse > 0 && !trial) add('wheelie', { de: 'Wheelie', en: 'Wheelie' }, 200, 10);
    }
    const task = this.setup.mission, facts = { win, margin, perfect: me.perfect, shifts: me.shifts, spin: me.car.spinTime, nitro: me.car.nitroTime,
      grade: me.car.launchGrade, reaction, trap: me.trap, rivalTrap: other?.trap ?? 0, behind: me.behind };
    const ok = !!task && !foul && missionDone(task, facts);
    if (task && ok && purse > 0) add('mission', { de: `Auftrag: ${MISSIONS[task].name.de}`, en: `Mission: ${MISSIONS[task].name.en}` }, purse * MISSIONS[task].pay, 15);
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
      personalBest, quarter: me.quarter, ...(task ? { mission: { id: task, ok } } : {}),
    };
  }
}
