/** Longitudinal model of one car. Used by RaceSim (player and rival) and by carPerf. */
import { ROLL_LEAD, ROLL_SPEED } from '../core/types';
import type { CarState, LaunchGrade, ShiftGrade } from '../core/types';
import type { EffectiveSpec } from './tuning';
import { clamp } from './rng';

export const STEP = 1 / 240;
const G = 9.81;
const RPM_PER_RAD = 60 / (2 * Math.PI);
/** clutch time per gearbox stage; a perfect shift takes only 55 % of it */
export const SHIFT_TIMES = [0.22, 0.19, 0.16, 0.13, 0.1, 0.075];
/** perfect shifts also carry the flywheel: a short push right after the gear is in */
const PERFECT_PUSH = 0.14, PERFECT_PUSH_SECONDS = 0.6;
/** wheel slip at which the driving assist steps in */
const TC_ON = 0.15;
/** extra seconds without drive for a shift that was not perfect */
const SHIFT_PENALTY: Record<ShiftGrade, number> = { perfect: 0, good: 0.105, early: 0.17, late: 0.17, limiter: 0.21 };
export const shiftSeconds = (stage: number, grade: ShiftGrade): number => SHIFT_TIMES[stage] * 0.55 + SHIFT_PENALTY[grade];

export function torqueAt(curve: [number, number][], rpm: number): number {
  if (!(rpm > curve[0][0])) return curve[0][1];
  for (let i = 1; i < curve.length; i++) {
    const [r1, t1] = curve[i];
    if (rpm <= r1) {
      const [r0, t0] = curve[i - 1];
      return t0 + ((t1 - t0) * (rpm - r0)) / (r1 - r0);
    }
  }
  return curve[curve.length - 1][1];
}

export interface Zone { perfectLo: number; perfectHi: number; goodLo: number; goodHi: number }
export interface CarFlags { limiter: boolean; blowoff: boolean; backfire: boolean; nitroChanged: boolean }

export class CarSim {
  x = 0; v = 0; a = 0; rpm: number; gear = 0;
  throttle = 0; slip = 0; tireTemp = 0.38; boost = 0; pitch = 0; health = 1; heat = 0;
  nitroLeft: number; nitroActive = false;
  launched = false; finished = false; shifting = false; burnout = false;
  launchGrade: LaunchGrade | null = null;
  maxPitch = 0; limiterTime = 0; spinTime = 0; nitroTime = 0;
  /** rolling start: before the gas goes down; `rollBest` is the gear that pulls best from there */
  rolling = false; rollBest = 0;
  flags: CarFlags = { limiter: false, blowoff: false, backfire: false, nitroChanged: false };

  private aSmooth = 0;
  private clutch = false;          // true while the launch clutch is still slipping
  private clutchRpm = 0;
  private launchRpm = 0;
  private launchTime = 0;
  private launchPenalty = 0;       // 0..1, fades out
  private shiftLeft = 0;
  private shiftDur = 0;
  private shiftFrom = 0;
  private sinceLimiterEvent = 1;
  private pushLeft = 0;            // seconds of perfect-shift push remaining
  private tc = false;              // traction control is cutting power (assist only)
  private readonly shiftPoints: number[];
  private readonly peakNm: number;
  private readonly zoneScale: number;

  constructor(readonly spec: EffectiveSpec, readonly wet: boolean, private readonly assist = false) {
    this.rpm = spec.engine.idle;
    this.nitroLeft = spec.nitroDuration > 0 ? 1 : 0;
    this.zoneScale = assist ? 1.7 : 1;
    this.peakNm = spec.engine.curve.reduce((m, p) => Math.max(m, p[1]), 0);
    this.shiftPoints = spec.gears.map((_, i) => this.computeShiftPoint(i));
  }

  private computeShiftPoint(i: number): number {
    const { curve, limiter, idle } = this.spec.engine;
    const next = this.spec.gears[i + 1];
    if (next === undefined) return limiter;
    const max = limiter - Math.max(200, limiter * 0.035);
    for (let r = idle + (limiter - idle) * 0.45; r < max; r += 25) {
      if (torqueAt(curve, (r * next) / this.spec.gears[i]) * next >= torqueAt(curve, r) * this.spec.gears[i]) return r;
    }
    return max;
  }

  /** optimal shift rpm for the current gear */
  shiftPoint(): number { return this.shiftPoints[Math.max(0, this.gear - 1)] ?? this.spec.engine.limiter; }

  private grip(): number {
    const s = this.spec, d = this.tireTemp - 0.75;
    const temp = d < 0 ? 1 - 0.7 * d * d : 1 - 2 * d * d;
    const dp = s.tirePressure - s.pressureOpt;
    const pressure = 1 - 0.14 * dp * dp;
    return s.gripMu * Math.max(0.6, temp) * pressure * (this.wet ? 0.74 : 1);
  }

  private drivenLoad(accel: number): number {
    const s = this.spec, m = s.massKg;
    if (s.drivetrain === 'AWD') return m * G * (0.95 + 0.008 * s.stages.suspension);
    const transfer = (m * accel * s.cgHeight) / s.wheelbase;
    if (s.drivetrain === 'RWD') return Math.min(m * G, (m * G * (1 - s.frontWeight) + transfer) * (1 + 0.025 * s.stages.suspension));
    return Math.max(m * G * 0.3, m * G * s.frontWeight - transfer * (1 - 0.09 * s.stages.suspension));
  }

  /** rpm that gives the best launch for this build */
  launchOptimum(): number {
    const s = this.spec, { idle, limiter } = s.engine;
    const force1 = (this.peakNm * s.gears[0] * s.finalDrive * s.efficiency) / s.wheelRadius;
    const ratio = (this.grip() * this.drivenLoad(5)) / force1;
    return idle + (limiter - idle) * clamp(0.3 + 0.22 * ratio, 0.38, 0.72);
  }

  launchZone(): Zone {
    const opt = this.launchOptimum(), p = this.spec.engine.limiter * 0.036 * this.zoneScale;
    return { perfectLo: opt - p, perfectHi: opt + p, goodLo: opt - p * 2.6, goodHi: opt + p * 2.6 };
  }

  zone(): Zone | null {
    // rolling start: the needle stands in the green when the right gear is in
    if (this.rolling) { const c = this.wheelRpm(this.rollBest), p = this.spec.engine.limiter * 0.035; return { perfectLo: c - p, perfectHi: c + p, goodLo: c - p * 1.6, goodHi: c + p * 1.6 }; }
    if (!this.launched) return this.burnout ? null : this.launchZone();
    if (this.finished || this.gear >= this.spec.gears.length) return null;
    const lim = this.spec.engine.limiter, c = this.shiftPoint();
    const p = Math.max(150, lim * 0.033) * this.zoneScale;
    return { perfectLo: c - p, perfectHi: Math.min(c + p, lim - 40), goodLo: c - p * 2.6, goodHi: Math.min(c + p * 2.2, lim - 20) };
  }

  private spool(dt: number, target: number): void {
    if (!this.spec.engine.turbo) { this.boost = 0; return; }
    const tau = target > this.boost ? this.spec.turboLag : 0.25;
    this.boost = clamp(this.boost + (target - this.boost) * Math.min(1, dt / tau), 0, 1);
  }

  private boostTarget(): number {
    return Math.sqrt(this.throttle) * clamp((this.rpm / this.spec.engine.limiter - 0.15) / 0.3, 0, 1);
  }

  private revTo(dt: number, target: number): void {
    const lim = this.spec.engine.limiter;
    this.rpm += clamp((target - this.rpm) * Math.min(1, dt * 12), -lim * 0.85 * dt, lim * 1.1 * dt);
  }

  /** engine free-revving before the launch */
  idleStep(dt: number, throttle: number): void {
    const { idle, limiter } = this.spec.engine;
    this.throttle = clamp(throttle, 0, 1);
    this.burnout = false;
    this.slip = 0; this.gear = 0;
    this.revTo(dt, idle + (limiter - idle) * this.throttle * 1.02);
    this.limit(dt);
    // two-step: the turbo builds while the revs are held
    this.spool(dt, this.throttle > 0.05 ? clamp((this.rpm / limiter - 0.15) / 0.3, 0, 1) * 0.8 : 0);
    this.tireTemp = clamp(this.tireTemp - dt * 0.004, 0, 1.2);
  }

  burnoutStep(dt: number, throttle: number): void {
    const { idle, limiter } = this.spec.engine;
    this.throttle = clamp(throttle, 0, 1);
    this.burnout = true;
    this.gear = 1;
    this.revTo(dt, idle + (limiter - idle) * this.throttle * 0.92);
    this.slip = this.throttle;
    this.spool(dt, this.boostTarget() * 0.7);
    this.tireTemp = clamp(this.tireTemp + dt * (0.125 * this.throttle - 0.004), 0, 1.15);
  }

  /* ── rolling start ── */
  /** gears that fit to 80 km/h */
  rollGears(): number[] {
    const { idle, limiter } = this.spec.engine, out: number[] = [];
    this.v = this.v || ROLL_SPEED;
    for (let g = 1; g <= this.spec.gears.length; g++) { const r = this.wheelRpm(g); if (r <= limiter * 0.97 && r >= idle * 1.15) out.push(g); }
    return out.length ? out : [this.spec.gears.length];
  }

  startRoll(gear: number, best: number, x = -ROLL_LEAD): void {
    this.rolling = true; this.x = x; this.v = ROLL_SPEED; this.gear = gear; this.rollBest = best;
    this.tireTemp = 0.72; this.throttle = 0.2; this.rpm = this.wheelRpm(gear); this.boost = this.spec.engine.turbo ? 0.25 : 0;
  }

  /** steady 80 km/h, whatever the pedal does */
  rollStep(dt: number): void {
    this.x += this.v * dt; this.a = 0; this.slip = 0; this.throttle = 0.2;
    this.rpm += (clamp(this.wheelRpm(this.gear), this.spec.engine.idle, this.spec.engine.limiter) - this.rpm) * Math.min(1, dt * 14);
  }

  rollShift(d: 1 | -1): boolean {
    if (!this.rolling || !this.rollGears().includes(this.gear + d)) return false;
    this.gear += d;
    return true;
  }

  /** the gas goes down; `loss` = seconds this gear gives away against the best one */
  rollLaunch(loss: number): LaunchGrade {
    this.rolling = false; this.launched = true; this.clutch = false; this.launchTime = 0;
    this.rpm = this.wheelRpm(this.gear);
    return (this.launchGrade = loss < 0.05 ? 'perfect' : loss < 0.13 ? 'good' : this.gear > this.rollBest ? 'bog' : 'spin');
  }

  launch(): LaunchGrade {
    if (this.launched) return this.launchGrade!;
    const z = this.launchZone(), r = this.rpm;
    this.burnout = false;
    this.slip = 0;
    this.launched = true; this.clutch = true; this.gear = 1;
    this.launchRpm = r; this.clutchRpm = r; this.launchTime = 0;
    const opt = this.launchOptimum(), half = (z.goodHi - z.goodLo) / 2;
    const off = Math.abs(r - opt) / half;
    this.launchPenalty = clamp(off * 0.12 + Math.max(0, off - 1) * 0.18, 0, 0.5);
    let grade: LaunchGrade = 'perfect';
    if (r < z.goodLo) grade = 'bog';
    else if (r > z.goodHi) { grade = 'spin'; this.slip = clamp((r - z.goodHi) / 1500 + 0.45, 0, 1); }
    else if (r < z.perfectLo || r > z.perfectHi) grade = 'good';
    this.launchGrade = grade;
    return grade;
  }

  shiftUp(): ShiftGrade | null {
    if (!this.launched || this.finished || this.shifting || this.gear >= this.spec.gears.length) return null;
    const z = this.zone()!;
    let grade: ShiftGrade;
    if (this.rpm >= this.spec.engine.limiter - 20) grade = 'limiter';
    else if (this.rpm >= z.perfectLo && this.rpm <= z.perfectHi) grade = 'perfect';
    else if (this.rpm >= z.goodLo && this.rpm <= z.goodHi) grade = 'good';
    else grade = this.rpm < z.goodLo ? 'early' : 'late';
    this.startShift(this.gear + 1, shiftSeconds(this.spec.stages.gearbox, grade));
    this.pushLeft = grade === 'perfect' ? PERFECT_PUSH_SECONDS : 0;
    if (this.spec.engine.turbo && this.boost > 0.55) this.flags.blowoff = true;
    if (this.spec.stages.exhaust >= 2 || this.spec.engine.layout === 'R') this.flags.backfire = true;
    return grade;
  }

  shiftDown(): boolean {
    if (!this.launched || this.finished || this.shifting || this.gear <= 1) return false;
    const target = this.gear - 1;
    const over = this.wheelRpm(target) - this.spec.engine.limiter;
    if (over > 0) this.health = clamp(this.health - over / 6000, 0.4, 1); // money shift
    this.startShift(target, SHIFT_TIMES[this.spec.stages.gearbox]);
    this.pushLeft = 0;
    return true;
  }

  private startShift(gear: number, dur: number): void {
    this.gear = gear; this.clutch = false;
    this.shifting = true; this.shiftDur = dur; this.shiftLeft = dur; this.shiftFrom = this.rpm;
  }

  private wheelRpm(gear: number): number {
    return (this.v / this.spec.wheelRadius) * this.spec.gears[gear - 1] * this.spec.finalDrive * RPM_PER_RAD;
  }

  private limit(dt: number): boolean {
    const lim = this.spec.engine.limiter;
    this.sinceLimiterEvent += dt;
    if (this.rpm < lim - 1) return false;
    this.rpm = lim;
    if (this.throttle < 0.5) return true;
    if (this.sinceLimiterEvent > 0.35) { this.flags.limiter = true; this.sinceLimiterEvent = 0; }
    if (this.launched && !this.finished) {
      this.limiterTime += dt;
      if (!this.assist) this.heat += dt * 0.55;
    }
    return true;
  }

  /** full-throttle torque at the given rpm with current boost and engine health */
  engineTorque(rpm: number): number {
    const turbo = this.spec.engine.turbo ? 0.66 + 0.34 * this.boost : 1;
    return torqueAt(this.spec.engine.curve, rpm) * turbo * (0.55 + 0.45 * this.health);
  }

  /** torque the clutch dumps out of the flywheel right after the launch */
  private dumpTorque(): number {
    if (!this.clutch) return 0;
    const { idle, limiter } = this.spec.engine;
    return this.peakNm * 0.35 * clamp((this.launchRpm - idle) / (limiter - idle), 0, 1) * Math.exp(-this.launchTime / 0.3);
  }

  /** drive force at full throttle and the traction limit; drivers use it to feather */
  demand(withNitro: boolean): { full: number; grip: number } {
    const s = this.spec, g = s.gears[Math.max(1, this.gear) - 1] * s.finalDrive;
    const erpm = this.clutch ? this.clutchRpm : this.rpm;
    const push = this.pushLeft > 0 ? 1 + PERFECT_PUSH : 1;
    const t = this.engineTorque(erpm) * push + this.dumpTorque() + (withNitro ? this.peakNm * s.nitroTorque : 0);
    return { full: (t * g * s.efficiency) / s.wheelRadius, grip: this.grip() * (1 - this.launchPenalty) * this.drivenLoad(this.aSmooth) };
  }

  driveStep(dt: number, throttle: number, nitroHeld: boolean): void {
    const s = this.spec, { idle, limiter } = s.engine;
    this.throttle = this.finished ? 0 : clamp(throttle, 0, 1);
    this.launchTime += dt;
    this.launchPenalty = Math.max(0, this.launchPenalty - dt * 0.22);

    // gearbox / clutch
    if (this.shifting) {
      this.shiftLeft -= dt;
      const k = clamp(1 - this.shiftLeft / this.shiftDur, 0, 1);
      const target = clamp(this.wheelRpm(this.gear), idle, limiter);
      this.rpm = this.shiftFrom + (target - this.shiftFrom) * k;
      if (this.shiftLeft <= 0) this.shifting = false;
    } else if (this.clutch) {
      const sync = this.wheelRpm(this.gear);
      // the clutch keeps slipping, so the revs only sag towards two thirds of the launch rpm
      const hold = Math.max(sync, idle, this.launchRpm * 0.68);
      this.clutchRpm = hold + (this.clutchRpm - hold) * Math.exp(-dt / 0.45);
      if (this.clutchRpm - sync < 150 || this.launchTime > 3) this.clutch = false;
      this.rpm = Math.min(limiter, this.clutchRpm * (1 + 0.12 * this.slip));
    } else {
      this.rpm = clamp(this.wheelRpm(this.gear) * (1 + 0.15 * this.slip), idle, limiter);
    }
    const cut = this.limit(dt);
    if (!this.shifting) this.pushLeft = Math.max(0, this.pushLeft - dt);

    const nitro = nitroHeld && this.nitroLeft > 0 && this.throttle > 0.5 && !this.shifting && !this.finished;
    if (nitro !== this.nitroActive) { this.nitroActive = nitro; this.flags.nitroChanged = true; }
    if (nitro) {
      this.nitroTime += dt;
      this.nitroLeft = Math.max(0, this.nitroLeft - dt / s.nitroDuration);
      this.heat += dt * 0.04 * s.nitroShot;
    }
    this.spool(dt, this.shifting ? this.boost * 0.9 : this.boostTarget());

    // drive force through the tyre
    const d = this.demand(nitro);
    // driving assist: traction control catches the wheels, a little slower than a good right foot
    if (this.slip > TC_ON) this.tc = true;
    else if (this.slip < 0.06) this.tc = false;
    const pedal = this.assist && this.tc ? Math.min(this.throttle, (0.96 * d.grip) / d.full) : this.throttle;
    const want = this.shifting || cut || this.finished ? 0 : d.full * pedal;
    const excess = want / d.grip - 1;
    if (excess > 0.015) this.slip = clamp(this.slip + dt * (excess * 3.5 + 0.2), 0, 1);
    else if (!(this.slip > 0.05 && want > d.grip * 0.95)) this.slip = clamp(this.slip - dt * 5, 0, 1);
    const force = Math.min(want, d.grip * (1 - 0.22 * Math.min(1, this.slip * 1.8)));
    if (this.slip > 0.25 && !this.finished) { this.spinTime += dt; this.tireTemp = clamp(this.tireTemp + dt * 0.03, 0, 1.15); }

    const g = this.shifting ? 0 : (s.gears[this.gear - 1] * s.finalDrive) / s.wheelRadius;
    const mEff = s.massKg * 1.03 + s.inertia * g * g;
    const drag = 0.5 * 1.2 * s.cdA * this.v * this.v;
    const roll = this.v > 0.05 ? s.massKg * G * 0.012 * (0.4 + 1.1 / s.tirePressure) : 0;
    const brake = this.finished && this.v > 15 ? s.massKg * 9 : 0;   // hard on the brakes: the street ends about 350 m behind the finish
    const v0 = this.v;
    this.v = Math.max(0, v0 + ((force - drag - roll - brake) / mEff) * dt);
    this.a = (this.v - v0) / dt;
    this.x += (v0 + this.v) * 0.5 * dt;
    this.aSmooth += (this.a - this.aSmooth) * Math.min(1, dt * 14);

    // heat damage
    if (!this.finished) {
      if (s.engine.turbo && this.throttle > 0.5 && s.boost > s.safeBoost) this.heat += dt * (s.boost - s.safeBoost) * 0.9;
      this.heat = Math.max(0, this.heat - dt * 0.07);
      if (this.heat > 0.2) this.health = clamp(this.health - dt * (this.heat - 0.2) * 0.22, 0.4, 1);
    }

    // body attitude
    let pitch = (this.aSmooth / G) * (0.045 - 0.004 * s.stages.suspension);
    if (s.drivetrain === 'RWD' && this.gear <= 2) pitch += Math.max(0, this.aSmooth - 8) * 0.012;
    this.pitch = clamp(pitch, -0.08, 0.17);
    this.maxPitch = Math.max(this.maxPitch, this.pitch);
  }

  state(): CarState {
    return {
      distance: this.x, speed: this.v, accel: this.a, rpm: this.rpm, gear: this.gear, throttle: this.throttle, slip: this.slip,
      nitroLeft: this.nitroLeft, nitroActive: this.nitroActive, boost: this.boost, tireTemp: clamp(this.tireTemp, 0, 1),
      pitch: this.pitch, engineHealth: this.health, shifting: this.shifting, launched: this.launched, finished: this.finished,
      zone: this.zone(),
    };
  }
}
