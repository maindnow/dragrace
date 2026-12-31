import { describe, expect, it } from 'vitest';
import type { DriverInput, Profile, RaceEvent, RaceSetup } from '../../src/core/types';
import {
  CarSim, Driver, RaceSim, STEP, CAR_SPECS, applyResult, applyUpgrades, buyCar, careerSetup, defaultTune, fullUpgrades,
  makeOwnedCar, makeRng, newProfile, noUpgrades, timeTrialSetup, sellValue,
} from '../../src/sim';
import { CARS, OPTS, input, race } from './helpers';

const owner = (): Profile => buyCar(newProfile(), 'hibana').profile;

/** steps until the predicate holds, returning all events */
function until(sim: RaceSim, inp: () => DriverInput, stop: (e: RaceEvent[]) => boolean, max = 6000): RaceEvent[] {
  const all: RaceEvent[] = [];
  for (let i = 0; i < max && !stop(all); i++) all.push(...sim.step(1 / 60, inp()));
  return all;
}

describe('race flow', () => {
  it('runs burnout, stage, tree, race and finish in order', () => {
    const { events, result, sim } = race(careerSetup('d1r1'), owner(), 1);
    const phases = events.flatMap(e => (e.t === 'phase' ? [e.phase] : []));
    expect(phases).toEqual(['burnout', 'stage', 'countdown', 'race', 'finish']);
    const tree = events.flatMap(e => (e.t === 'tree' ? [e.light] : []));
    expect(tree).toEqual(['prestage', 'stage', 'amber1', 'amber2', 'amber3', 'green']);
    expect(events.filter(e => e.t === 'split' && e.lane === 0).map(e => (e.t === 'split' ? e.mark : ''))).toEqual(['60ft', '1/8', '1/4']);
    expect(sim.done).toBe(true);
    expect(result.win).toBe(true);
    expect(result.sixtyFt).toBeGreaterThan(1);
    expect(result.eighth).toBeGreaterThan(result.sixtyFt);
    expect(result.et).toBeGreaterThan(result.eighth);
    expect(result.cash).toBeGreaterThan(careerSetup('d1r1').purse);
    expect(result.margin).toBeGreaterThan(0);
  });

  it('is deterministic for the same seed and independent of the frame rate', () => {
    const a = race(careerSetup('d2r2'), owner(), 0.6, 42);
    const b = race(careerSetup('d2r2'), owner(), 0.6, 42);
    expect(a.result).toEqual(b.result);
    const run = (dt: number) => {
      const sim = new RaceSim(careerSetup('d1r1'), makeOwnedCar('hibana'), OPTS);
      // fixed script: full throttle, launch 1 s after green, never shift
      let green = -1, t = 0;
      while (!sim.done && t < 80) {
        const s = sim.snapshot();
        if (s.phase === 'race' && green < 0) green = t;
        sim.step(dt, input({ throttle: s.phase === 'burnout' ? 1 : 0.6, launch: green >= 0 && t > green + 1 }));
        t += dt;
      }
      return sim.result(owner()).et;
    };
    expect(run(1 / 120)).toBeCloseTo(run(1 / 60), 1);
  });

  it('a launch before green is a foul and loses', () => {
    const p = owner();
    const sim = new RaceSim(careerSetup('d1r1'), p.cars[0], OPTS);
    until(sim, () => input({ throttle: 0.5, launch: sim.snapshot().phase === 'burnout' }), () => sim.phase === 'countdown');
    const events = sim.step(1 / 60, input({ throttle: 0.5, launch: true }));
    expect(events).toContainEqual({ t: 'tree', lane: 0, light: 'red' });
    until(sim, () => sim.aiInput(1), () => sim.done);
    const result = sim.result(p);
    expect(result.foul).toBe(true);
    expect(result.win).toBe(false);
    expect(result.reaction).toBeLessThan(0);
    expect(result.cash).toBe(0);
  });

  it('the burnout heats the tyres, then the button ends it', () => {
    const sim = new RaceSim(careerSetup('d1r1'), makeOwnedCar('hibana'), OPTS);
    until(sim, () => input({ throttle: 1 }), () => sim.snapshot().cars[0].tireTemp > 0.75);
    expect(sim.phase).toBe('burnout');
    sim.step(1 / 60, input({ launch: true }));
    expect(sim.phase).toBe('stage');
    expect(sim.snapshot().cars[0].launched).toBe(false);
  });

  it('time trial has no rival and pays only for a personal best', () => {
    const p = owner();
    const setup = timeTrialSetup(p, 'bern');
    const first = race(setup, p, 1);
    expect(first.sim.snapshot().cars[1]).toBeNull();
    expect(first.result.rivalEt).toBeNull();
    expect(first.result.cash).toBeGreaterThan(0);
    const after = applyResult(p, setup, first.result);
    expect(race(setup, after, 0.3).result.cash).toBe(0);
    expect(after.stats.races).toBe(0);
  });

  it('pink slip: the winner takes the car, the loser gives it away', () => {
    let p = buyCar({ ...newProfile(), cash: 100000 }, 'hibana').profile;
    p = buyCar({ ...p, level: 20 }, 'kumotori').profile;
    const setup = careerSetup('d1r5', { pinkSlip: true });
    const won = race(setup, p, 1).result;
    expect(won.carWon).toBe('stormjaw');
    expect(applyResult(p, setup, won).cars.map(c => c.carId)).toEqual(['hibana', 'kumotori', 'stormjaw']);
    const lost = { ...won, win: false, carWon: null, cash: 0 };
    expect(applyResult(p, setup, lost).cars.map(c => c.carId)).toEqual(['hibana']);
    // never lose the only car
    expect(applyResult(owner(), setup, lost).cars).toHaveLength(1);
    expect(race(setup, owner(), 1).result.carWon).toBeNull();
    expect(careerSetup('d1r1', { pinkSlip: true }).pinkSlip).toBe(false);
  });

  it('pink slip: a model already in the garage is sold, paid once and listed', () => {
    let p = buyCar({ ...newProfile(), cash: 100000 }, 'stormjaw').profile;
    p = buyCar(p, 'kumotori').profile;
    const setup = careerSetup('d1r5', { pinkSlip: true }), won = race(setup, p, 1).result, after = applyResult(p, setup, won);
    const sold = won.bonuses.filter(b => b.id === 'carSold');
    expect(sold).toHaveLength(1);
    expect(sold[0].cash).toBe(sellValue(setup.rival!.car));
    expect(after.cars.map(c => c.carId)).toEqual(['stormjaw', 'kumotori']);
    expect(after.cash).toBe(p.cash + won.cash);
    // the race pays with the car only once
    expect(race(setup, after, 1).result.bonuses.some(b => b.id === 'carSold')).toBe(false);
  });
});

describe('driving skill', () => {
  /** quarter mile of one car with a chosen launch rpm, shift offset and throttle style */
  function run(carId: (typeof CARS)[number], o: { full?: boolean; rpmOffset?: number; shiftOffset?: number; feather?: boolean; wet?: boolean } = {}) {
    const u = o.full ? fullUpgrades() : noUpgrades();
    const car = new CarSim(applyUpgrades(CAR_SPECS[carId], u, defaultTune(carId)), !!o.wet);
    car.tireTemp = 0.75;
    const bot = new Driver(1);
    const { idle, limiter } = car.spec.engine;
    const target = car.launchOptimum() + (o.rpmOffset ?? 0);
    for (let i = 0; i < 480; i++) car.idleStep(STEP, (target - idle) / ((limiter - idle) * 1.02));
    const grade = car.launch();
    let t = 0, pitch = 0;
    while (car.x < 402.336 && t < 60) {
      const i = bot.drive(car, STEP);
      if (!car.shifting && car.rpm >= Math.min(car.shiftPoint() + (o.shiftOffset ?? 0), limiter - 5)) car.shiftUp();
      car.driveStep(STEP, o.feather === false ? 1 : i.throttle, i.nitro);
      pitch = Math.max(pitch, car.pitch);
      t += STEP;
    }
    return { t, grade, pitch, car };
  }

  it('the launch window is where the car is quickest', () => {
    for (const id of CARS) {
      const best = run(id), bog = run(id, { rpmOffset: -2500 }), spin = run(id, { rpmOffset: 2800 });
      expect(best.grade, id).toBe('perfect');
      expect(bog.grade, id).toBe('bog');
      expect(spin.grade, id).toBe('spin');
      expect(best.t, id).toBeLessThan(bog.t);
      expect(best.t, id).toBeLessThan(spin.t);
    }
  });

  it('shifting at the right moment is quicker than shifting early', () => {
    for (const id of CARS) expect(run(id).t, id).toBeLessThan(run(id, { shiftOffset: -1500 }).t);
  });

  it('feathering the throttle beats flooring it with a powerful car in the wet', () => {
    for (const id of ['duskrider', 'akatombo', 'vexhammer'] as const) {
      expect(run(id, { wet: true }).t, id).toBeLessThan(run(id, { wet: true, feather: false }).t);
    }
  });

  it('strong rear-wheel-drive builds lift the nose', () => {
    expect(run('vexhammer', { full: true }).pitch).toBeGreaterThan(0.05);
    expect(run('hibana').pitch).toBeLessThan(0.04);
  });

  it('a better driver is quicker over a whole race', () => {
    const p = owner();
    const total = (skill: number) => {
      let sum = 0;
      for (let seed = 1; seed <= 6; seed++) {
        const r = race(careerSetup('d1r1'), p, skill, seed).result;
        sum += r.et + Math.max(0, r.reaction);
      }
      return sum;
    };
    expect(total(1)).toBeLessThan(total(0.55));
    expect(total(0.55)).toBeLessThan(total(0.1));
  });

  it('a whole run takes a sensible time after green', () => {
    for (const id of CARS) {
      const t = run(id).t;
      expect(t, id).toBeGreaterThan(8);
      expect(t, id).toBeLessThan(16);
    }
  });
});

describe('fuzz', () => {
  it('random input never produces NaN, never crashes and always finishes', () => {
    for (let seed = 1; seed <= 60; seed++) {
      const rng = makeRng(seed);
      const carId = CARS[seed % CARS.length];
      const u = noUpgrades();
      for (const k of Object.keys(u) as (keyof typeof u)[]) u[k] = Math.floor(rng() * 6);
      const tune = { finalDrive: 0.8 + rng() * 0.45, gears: [0.85, 1.15, rng() + 0.5, NaN], tirePressure: rng() * 3, nitroShot: rng(), boost: rng() };
      const car = makeOwnedCar(carId, u, undefined, tune);
      const base = careerSetup(`d${1 + (seed % 5)}r${1 + (seed % 5)}`);
      const setup: RaceSetup = { ...base, wet: seed % 3 === 0, rival: seed % 4 ? base.rival : null };
      const sim = new RaceSim(setup, car, { seed, assist: seed % 2 === 0, autoStage: seed % 5 !== 0 });
      const lazy = seed % 7 === 0; // a player who warms the tyres and then does nothing at all
      const junk = [NaN, Infinity, -1, 2];
      let steps = 0;
      while (!sim.done && steps++ < 20000) {
        const dt = rng() < 0.02 ? junk[Math.floor(rng() * 4)] : rng() * 0.05;
        sim.step(dt, lazy ? (sim.phase === 'burnout' ? sim.aiInput(1) : input()) : {
          throttle: rng() < 0.02 ? junk[Math.floor(rng() * 4)] : rng(), shiftUp: rng() < 0.05, shiftDown: rng() < 0.02,
          nitro: rng() < 0.5, launch: rng() < 0.02,
        });
        if (steps % 50 === 0 || sim.done) {
          for (const c of sim.snapshot().cars) {
            if (!c) continue;
            for (const [key, v] of Object.entries(c)) if (typeof v === 'number') expect(Number.isFinite(v), `${key} seed ${seed}`).toBe(true);
            expect(c.speed).toBeGreaterThanOrEqual(0);
          }
        }
      }
      expect(sim.done, `seed ${seed}`).toBe(true);
      const p = { ...newProfile(), cars: [car] };
      const result = sim.result(p);
      for (const [key, v] of Object.entries(result)) if (typeof v === 'number') expect(Number.isFinite(v), `${key} seed ${seed}`).toBe(true);
      const after = applyResult(p, setup, result);
      expect(after.cash).toBeGreaterThanOrEqual(0);
      expect(Number.isFinite(after.cash + after.respectXp)).toBe(true);
    }
  }, 120000);
});
