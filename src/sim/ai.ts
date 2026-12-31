/** Driver used for rivals, for the ideal-run calculation and for demo / balance runs. */
import type { DriverInput } from '../core/types';
import type { CarSim } from './dynamics';
import { clamp, makeRng } from './rng';

const FLUFF_CHANCE = 0.23;

export class Driver {
  readonly skill: number;
  /** seconds after green; negative = foul start */
  readonly reaction: number;
  readonly burnoutTarget: number;
  private readonly launchError: number;
  private readonly nitroDelay: number;
  private readonly rng: () => number;
  private shiftError = 0;
  private lastGear = 0;
  private sinceLaunch = 0;

  /** `nerves`: race opponents now and then sleep on the green light, so no rival is unbeatable */
  constructor(skill: number, seed = 1, nerves = false) {
    const s = this.skill = clamp(skill, 0, 1);
    const rng = this.rng = makeRng(seed);
    const bad = 1 - s;
    const n = () => rng() + rng() - 1; // -1..1, centred
    this.reaction = s >= 1 ? 0 : 0.08 + bad * 0.55 + n() * 0.1 * bad;
    if (s < 0.35 && rng() < 0.04) this.reaction = -0.05;
    this.burnoutTarget = 0.75 + n() * 0.3 * bad;
    this.launchError = n() * 1700 * bad;
    this.nitroDelay = s >= 1 ? 0 : bad * 2.5;
    if (nerves && s < 1 && this.reaction > 0 && rng() < FLUFF_CHANCE) this.reaction += 0.4 + rng() * 0.2;
  }

  /** throttle while revving at the line: holds the needle at its (slightly wrong) target */
  stageThrottle(car: CarSim): number {
    const { idle, limiter } = car.spec.engine;
    return clamp((car.launchOptimum() + this.launchError - idle) / ((limiter - idle) * 1.02), 0, 1);
  }

  /** input for a launched car */
  drive(car: CarSim, dt: number): DriverInput {
    this.sinceLaunch += dt;
    const bad = 1 - this.skill;
    if (car.gear !== this.lastGear) { this.lastGear = car.gear; this.shiftError = (this.rng() - 0.5) * 2 * bad * 1000; }
    let nitro = this.sinceLaunch > this.nitroDelay && car.slip < 0.15;
    const lim = car.spec.engine.limiter;
    const shiftUp = !car.shifting && car.gear < car.spec.gears.length &&
      car.rpm >= (car.slip < 0.6 ? Math.min(car.shiftPoint() + this.shiftError, lim - 5) : lim - 5);
    let d = car.demand(nitro && car.nitroLeft > 0);
    // no point in opening the bottle while the tyres can barely take the engine
    if (nitro && d.grip < d.full * 0.97) { nitro = false; d = car.demand(false); }
    let throttle = 1;
    if (d.full > d.grip) {
      // weaker drivers carry a bit too much throttle and have to catch the slide
      throttle = clamp(((d.grip * (car.slip > 0.05 ? 0.9 : 0.998)) / d.full) * (1 + bad * 0.1), 0.05, 1);
    }
    return { throttle, shiftUp, shiftDown: false, nitro, launch: false };
  }
}
