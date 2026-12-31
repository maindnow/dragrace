/** Balance for real people, see people.ts for the player models. */
import { describe, expect, it } from 'vitest';
import {
  CAREER, CAR_SPECS, CarSim, Driver, STARTER_CARS, STEP, applyResult, applyUpgrades, autoTune, buildUpgrades, buyCar, careerSetup, dailyRace,
  fullUpgrades, makeOwnedCar, newProfile, newestSave, noUpgrades, packSave, quickRaces, settleStake,
} from '../../src/sim';
import { CAR_IDS, type OwnedCar } from '../../src/core/types';
import { AVERAGE, BEGINNER, drive, garage, maxed, winRate } from './people';

describe('a human can play it', () => {
  it.each(STARTER_CARS)('beginner wins most first races in a stock %s', id => {
    const p = buyCar(newProfile(), id).profile;
    expect(winRate(careerSetup('d1r1'), p, BEGINNER)).toBeGreaterThanOrEqual(0.55);
    expect(winRate(careerSetup('d1r1'), p, AVERAGE)).toBeGreaterThanOrEqual(0.85);
  });

  it('the finale can be won with either scene, but not every time', () => {
    for (const [car, stage] of [['amagumo', 2], ['vexhammer', 3], ['kumotori', 4]] as const) {
      const c = makeOwnedCar(car, buildUpgrades(stage * 10)); c.tune = autoTune(c);
      const average = winRate(careerSetup('d5r5'), garage(c), AVERAGE, 200);
      expect(average, car).toBeGreaterThanOrEqual(0.2);
      expect(average, car).toBeLessThanOrEqual(0.8);
      // whoever saves up for every part has earned the crown
      expect(winRate(careerSetup('d5r5'), maxed(car), AVERAGE, 60), `maxed ${car}`).toBeGreaterThanOrEqual(0.9);
    }
  }, 60000);

  it('the other hard races are no wall for a maxed car', () => {
    for (const race of CAREER.slice(19, 24))
      for (const car of ['amagumo', 'vexhammer', 'kumotori'] as const)
        expect(winRate(careerSetup(race.id), maxed(car), BEGINNER), `${race.id} ${car}`).toBeGreaterThanOrEqual(0.5);
  }, 60000);
  it('the assist costs a little against a perfect right foot but rescues a flat-out one', () => {
    for (const id of ['stormjaw', 'akatombo', 'vexhammer'] as const) {
      for (const wet of [false, true]) {
        const setup = { ...careerSetup('d1r1'), wet }, p = garage(makeOwnedCar(id));
        const helped = drive(setup, p, AVERAGE, 5), alone = drive(setup, p, AVERAGE, 5, { assist: false });
        expect(helped.et, `${id} ${wet}`).toBeLessThan(alone.et - 0.2);
      }
    }
  });
});

/** flat-out run of the ideal driver; `early` shifts that share of the perfect window below the shift point */
function quarter(car: OwnedCar, early: number) {
  const c = new CarSim(applyUpgrades(CAR_SPECS[car.carId], car.upgrades, car.tune), false), d = new Driver(1);
  c.tireTemp = 0.75;
  const rev = d.stageThrottle(c);
  for (let i = 0; i < 360; i++) c.idleStep(STEP, rev);
  c.launch();
  let time = 0;
  const grades: string[] = [];
  while (c.x < 402.336 && time < 60) {
    const i = d.drive(c, STEP), zone = c.zone();
    if (zone && !c.shifting && c.rpm >= c.shiftPoint() - early * (c.shiftPoint() - zone.perfectLo)) grades.push(c.shiftUp()!);
    c.driveStep(STEP, i.throttle, i.nitro);
    time += STEP;
  }
  return { time, grades, gear: c.gear };
}

describe('shifting is the core skill', () => {
  const builds = CAR_IDS.flatMap(id => [noUpgrades(), fullUpgrades()].map(upgrades => {
    const car = makeOwnedCar(id, upgrades);
    if (upgrades.engine) car.tune = autoTune(car);
    return car;
  }));

  it('a run has four to six shifts, up to one of the two top gears', () => {
    for (const car of builds) {
      const run = quarter(car, 0), gears = CAR_SPECS[car.carId].gears.length;
      expect(run.grades.length, car.carId).toBeGreaterThanOrEqual(4);
      expect(run.grades.length, car.carId).toBeLessThanOrEqual(6);
      expect(run.gear, car.carId).toBeGreaterThanOrEqual(gears - 1);
    }
  });

  it('perfect shifts beat good ones by a clear margin', () => {
    let total = 0, shifts = 0;
    for (const car of builds) {
      const perfect = quarter(car, 0), good = quarter(car, 1.3);
      expect(perfect.grades.every(g => g === 'perfect'), car.carId).toBe(true);
      expect(good.grades.every(g => g === 'good'), `${car.carId} ${good.grades}`).toBe(true);
      expect(good.time - perfect.time, car.carId).toBeGreaterThanOrEqual(0.17);
      expect(good.time - perfect.time, car.carId).toBeLessThanOrEqual(0.55);
      total += good.time - perfect.time;
      shifts += good.grades.length;
    }
    expect(total / builds.length).toBeGreaterThanOrEqual(0.3);
    expect(total / shifts).toBeGreaterThanOrEqual(0.05);
    expect(total / shifts).toBeLessThanOrEqual(0.085);
  });
});

describe('quick race', () => {
  it('offers three different cars, slowest first', () => {
    const garages = [garage(makeOwnedCar('hibana')), garage(makeOwnedCar('stormjaw')), maxed('amagumo')];
    for (const p of garages)
      for (let seed = 1; seed <= 25; seed++) {
        const [easy, medium, hard] = quickRaces(p, seed);
        expect(new Set([easy, medium, hard].map(o => o.setup.rival!.car.carId)).size, `${seed}`).toBe(3);
        expect(easy.rivalEt, `${seed}`).toBeGreaterThan(medium.rivalEt);
        expect(medium.rivalEt, `${seed}`).toBeGreaterThan(hard.rivalEt);
      }
  });
});

describe('exploits', () => {
  it('an easy win cannot be bet up to the pay of a hard one', () => {
    const p = { ...buyCar(newProfile(), 'hibana').profile, cash: 1e6 };
    const [easy, medium, hard] = quickRaces(p, 3).map(o => o.setup.purse + Math.max(...o.bets));
    expect(easy).toBeLessThan(medium);
    expect(medium).toBeLessThan(hard);
  });

  it('killing the app during a race with a bet loses the bet once', () => {
    const p = { ...newProfile(), cash: 1000 };
    const save = JSON.stringify(packSave({ profile: p, rev: 7, stake: 400 }));
    const back = newestSave(save, null)!;
    expect(back.stake).toBe(400);
    expect(settleStake(back.profile, back.stake).cash).toBe(600);
    expect(settleStake(back.profile, 5000).cash).toBe(0);
  });

  it('loads the newest valid copy of the save', () => {
    const at = (rev: number, cash: number) => JSON.stringify(packSave({ profile: { ...newProfile(), cash }, rev, stake: 0 }));
    expect(newestSave(at(4, 40), at(5, 50))!.profile.cash).toBe(50);
    expect(newestSave(at(6, 60), at(5, 50))!.profile.cash).toBe(60);
    expect(newestSave('{broken', at(5, 50))!.profile.cash).toBe(50);
    expect(newestSave('{broken', null)).toBeNull();
    // saves from before the counter existed still load
    expect(newestSave(JSON.stringify({ ...newProfile(), cash: 9 }), null)!.profile.cash).toBe(9);
  });

  it('a pink slip never takes the last car and never counts twice', () => {
    const one = { ...garage(makeOwnedCar('hibana')), cash: 5 }, two = { ...one, cars: [makeOwnedCar('hibana'), makeOwnedCar('stormjaw')] };
    const setup = careerSetup('d1r5', { pinkSlip: true }), lost = { ...drive(setup, two, BEGINNER, 1), win: false, carWon: null };
    expect(applyResult(one, setup, lost).cars).toHaveLength(1);
    expect(applyResult(two, setup, lost).cars).toHaveLength(1);
    expect(applyResult({ ...two, careerDone: ['d1r5'] }, setup, lost).cars).toHaveLength(2);
    expect(applyResult(two, setup, { ...lost, cash: -999 }).cash).toBe(0);
  });

  it('turning the clock back does not reopen a won daily race', () => {
    const p = buyCar(newProfile(), 'hibana').profile, setup = dailyRace(p, '2026-12-31').setup;
    const won = applyResult(p, setup, { ...drive(setup, p, AVERAGE, 1), win: true });
    expect(dailyRace(won, '2026-12-31').done).toBe(true);
    expect(dailyRace(won, '2026-12-30').done).toBe(true);
    expect(dailyRace(won, '2027-01-01').done).toBe(false);
  });
});
