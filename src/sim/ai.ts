/** Driver used for rivals, for the ideal-run calculation and for demo / balance runs. */
import type { DriverInput, HabitId } from '../core/types';
import type { CarSim } from './dynamics';
import { FADE, HABITS, JUMP_CHANCE, LOOK } from './habits';
import { clamp, makeRng } from './rng';

const FLUFF_CHANCE = 0.23;
/** what a rival with a habit sees of the race */
export interface Road { /** metres to the finish */ left: number; /** metres since the start line */ done: number; /** metres ahead of the other car, negative = behind */ lead: number }

export class Driver {
  readonly skill: number;
  /** seconds after green; negative = foul start */
  readonly reaction: number;
  readonly burnoutTarget: number;
  private readonly launchError: number;
  private readonly nitroDelay: number;
  private readonly rng: () => number;
  /** skill behind the wheel; only a habit makes it differ from `skill` */
  private readonly hands: number;
  private shiftError = 0;
  private lastGear = 0;
  private sinceLaunch = 0;
  private missed = false;
  private onLimiter = 0;

  /** `nerves`: race opponents now and then sleep on the green light, so no rival is unbeatable */
  constructor(skill: number, seed = 1, nerves = false, private readonly habit?: HabitId) {
    const s = this.skill = clamp(skill, 0, 1);
    const rng = this.rng = makeRng(seed), rule = habit ? HABITS[habit] : undefined;
    const bad = 1 - s, hands = this.hands = habit ? clamp(s + rule!.skill(s), -0.35, 1) : s;
    const n = () => rng() + rng() - 1; // -1..1, centred
    this.reaction = s >= 1 ? 0 : 0.08 + bad * 0.55 + n() * 0.1 * bad;
    if (s < 0.35 && rng() < 0.04) this.reaction = -0.05;
    this.burnoutTarget = 0.75 + n() * 0.3 * bad;
    this.launchError = n() * 1700 * (1 - hands);
    this.nitroDelay = s >= 1 ? 0 : (1 - hands) * 2.5;
    if (nerves && s < 1 && this.reaction > 0 && rng() < FLUFF_CHANCE) this.reaction += 0.4 + rng() * 0.2;
    if (!habit) return;
    if (this.reaction > 0) this.reaction = Math.max(0.05, this.reaction + rule!.react(s));
    if (habit === 'jumpy') this.reaction = rng() < JUMP_CHANCE ? -0.06 : 0.06 + rng() * 0.06;
    if (habit === 'slowpoke') { this.launchError = -700 - rng() * 300; this.nitroDelay = 0.5; }
    if (habit === 'hothead') this.nitroDelay = 0;
  }

  /** throttle while revving at the line: holds the needle at its (slightly wrong) target */
  stageThrottle(car: CarSim): number {
    const { idle, limiter } = car.spec.engine;
    return clamp((car.launchOptimum() + this.launchError - idle) / ((limiter - idle) * 1.02), 0, 1);
  }

  /** gear for a rolling start: weaker drivers leave it one too high now and then */
  rollGear(best: number, gears: number[]): number {
    const lazy = this.habit === 'slowpoke' || this.rng() < (1 - this.hands) * 0.4;
    return lazy && gears.includes(best + 1) ? best + 1 : best;
  }

  /** input for a launched car */
  drive(car: CarSim, dt: number, road?: Road): DriverInput {
    this.sinceLaunch += dt;
    const h = road ? this.habit : undefined, neat = h === 'slowpoke';
    const bad = neat ? 0 : 1 - this.hands;
    if (car.gear !== this.lastGear) {
      this.lastGear = car.gear; this.shiftError = (this.rng() - 0.5) * 2 * bad * 1000; this.onLimiter = 0;
      if (h === 'rainshy' && car.wet) this.shiftError = -car.spec.engine.limiter * 0.085;
    }
    let nitro = this.sinceLaunch > this.nitroDelay && car.slip < 0.15;
    // the bottle lasts exactly to the line
    if (h === 'saver') nitro = car.slip < 0.15 && road!.left < car.v * car.spec.nitroDuration * 1.06;
    const lim = car.spec.engine.limiter;
    let shiftUp = !car.shifting && car.gear < car.spec.gears.length &&
      car.rpm >= (car.slip < 0.6 ? Math.min(car.shiftPoint() + this.shiftError, lim - 5) : lim - 5);
    if (h === 'nervy' && !this.missed && road!.done > Math.min(LOOK, (road!.done + road!.left) / 2) && road!.lead < 0 && car.gear < car.spec.gears.length) {
      // looks across, hangs in the limiter, grabs the gear far too late
      shiftUp = false;
      if (car.rpm >= lim - 5) this.onLimiter += dt;
      if (this.onLimiter > 0.3) { shiftUp = true; this.missed = true; }
    }
    let d = car.demand(nitro && car.nitroLeft > 0);
    // no point in opening the bottle while the tyres can barely take the engine
    if (nitro && d.grip < d.full * 0.97) { nitro = false; d = car.demand(false); }
    let throttle = 1;
    if (d.full > d.grip) {
      // weaker drivers carry a bit too much throttle and have to catch the slide
      throttle = clamp(((d.grip * (car.slip > 0.05 ? 0.9 : 0.998)) / d.full) * (1 + bad * 0.1), 0.05, 1);
    }
    if (h === 'hothead' && road!.left < Math.min(FADE, (road!.done + road!.left) * 0.37)) throttle = Math.min(throttle, 0.72);
    return { throttle, shiftUp, shiftDown: false, nitro, launch: false };
  }
}
