import { describe, expect, it } from 'vitest';
import { CAR_IDS, UPGRADE_IDS } from '../../src/core/types';
import type { CarId, Profile } from '../../src/core/types';
import {
  CAR_SPECS, DEALER_CARS, CAREER, START_CASH, STARTER_CARS, applyResult, autoTune, buyCar, buyUpgrade, careerSetup, carPerf, defaultTune,
  fullUpgrades, makeOwnedCar, newProfile, noUpgrades, quickRaces, sellValue, setTune, tradeCar, upgradePrice,
} from '../../src/sim';
import { race } from './helpers';

const stockEt = (id: CarId) => carPerf({ carId: id, upgrades: noUpgrades(), tune: defaultTune(id) }).et;
const fullEt = (id: CarId) => carPerf({ carId: id, upgrades: fullUpgrades(), tune: autoTune({ carId: id, upgrades: fullUpgrades() }) }).et;

describe('performance targets (ideal driver)', () => {
  it.each([['hibana', 15.0, 15.8], ['stormjaw', 14.8, 15.6], ['vexhammer', 10.6, 11.2], ['amagumo', 10.2, 10.8]] as const)(
    'stock %s runs %f to %f s', (id, lo, hi) => {
      expect(stockEt(id)).toBeGreaterThanOrEqual(lo);
      expect(stockEt(id)).toBeLessThanOrEqual(hi);
    });

  it('fully upgraded top cars run 7.7 to 8.6 s', () => {
    for (const id of ['kumotori', 'vexhammer', 'amagumo'] as const) {
      expect(fullEt(id), id).toBeGreaterThanOrEqual(7.7);
      expect(fullEt(id), id).toBeLessThanOrEqual(8.6);
    }
  });

  it('trap speeds match power to weight', () => {
    for (const id of CAR_IDS) {
      for (const upgrades of [noUpgrades(), fullUpgrades()]) {
        const p = carPerf({ carId: id, upgrades, tune: defaultTune(id) });
        // classic estimate: trap [mph] = 234 * (hp / lb)^(1/3)
        const estimate = 234 * Math.cbrt((p.hp * 0.986) / (p.massKg * 2.205)) * 1.609;
        expect(p.trapKmh / estimate, id).toBeGreaterThan(0.82);
        expect(p.trapKmh / estimate, id).toBeLessThan(1.15);
      }
    }
  });

  it('every upgrade stage lowers the ideal ET (auto tune)', () => {
    const et = (id: CarId, upgrades: ReturnType<typeof noUpgrades>) =>
      carPerf({ carId: id, upgrades, tune: autoTune({ carId: id, upgrades }) }).et;
    const problems: string[] = [];
    for (const id of CAR_IDS) {
      // whole stage: all ten parts one level up
      let previous = et(id, noUpgrades());
      for (let stage = 1; stage <= 5; stage++) {
        const u = noUpgrades();
        for (const k of UPGRADE_IDS) u[k] = stage;
        const now = et(id, u);
        if (!(now < previous)) problems.push(`${id} stage ${stage}: ${previous} -> ${now}`);
        previous = now;
      }
      // single parts on the stock car
      const base = et(id, noUpgrades());
      for (const k of UPGRADE_IDS) {
        const now = et(id, { ...noUpgrades(), [k]: 1 });
        if (!(now < base + 1e-9)) problems.push(`${id} ${k} 1: ${base} -> ${now}`);
      }
    }
    expect(problems).toEqual([]);
  }, 180000);

  it('auto tune never loses to the default tune', () => {
    for (const id of CAR_IDS) {
      const upgrades = fullUpgrades();
      expect(carPerf({ carId: id, upgrades, tune: autoTune({ carId: id, upgrades }) }).et)
        .toBeLessThanOrEqual(carPerf({ carId: id, upgrades, tune: defaultTune(id) }).et);
    }
  });
});

describe('economy', () => {
  const defaultFullEt = (id: CarId) => carPerf({ carId: id, upgrades: fullUpgrades(), tune: defaultTune(id) }).et;
  const buildCost = (id: CarId) => UPGRADE_IDS.reduce((sum, u) => sum + [1, 2, 3, 4, 5].reduce((s, n) => s + upgradePrice(id, u, n), 0), 0);
  it('start cash buys either starter', () => {
    expect(STARTER_CARS).toHaveLength(2);
    for (const id of STARTER_CARS) {
      expect(CAR_SPECS[id].tier).toBeLessThanOrEqual(2);
      expect(CAR_SPECS[id].price).toBeLessThanOrEqual(START_CASH);
      expect(buyCar(newProfile(), id).ok).toBe(true);
    }
  });

  /** spends money the way a sensible player would: a clearly faster car first, otherwise the best value upgrade */
  function shop(p: Profile): Profile {
    for (;;) {
      // a car that is clearly faster now, or one with far more potential that can also be built up
      const main = p.cars.map((c, i) => ({ i, et: defaultFullEt(c.carId) })).sort((a, b) => a.et - b.et)[0].i;
      const car = p.cars[main];
      const now = carPerf(car).et;
      const better = DEALER_CARS.filter(id => CAR_SPECS[id].price <= p.cash && CAR_SPECS[id].respect <= p.level &&
        !p.cars.some(c => c.carId === id) &&
        (stockEt(id) < now - 0.25 || (defaultFullEt(id) < defaultFullEt(car.carId) - 0.3 && CAR_SPECS[id].price + 0.8 * buildCost(id) <= p.cash)))
        .sort((a, b) => defaultFullEt(a) - defaultFullEt(b))[0];
      if (better) { p = buyCar(p, better).profile; continue; }
      let best: { id: (typeof UPGRADE_IDS)[number]; value: number } | null = null;
      for (const id of UPGRADE_IDS) {
        const next = car.upgrades[id] + 1;
        if (next > 5 || upgradePrice(car.carId, id, next) > p.cash) continue;
        const gain = now - carPerf({ ...car, upgrades: { ...car.upgrades, [id]: next } }).et;
        const value = gain / upgradePrice(car.carId, id, next);
        if (gain > 0.005 && (!best || value > best.value)) best = { id, value };
      }
      // parts that only pay off together: with money to spare, buy the cheapest missing one anyway
      const spare = UPGRADE_IDS.filter(id => car.upgrades[id] < 5 && upgradePrice(car.carId, id, car.upgrades[id] + 1) * 3 <= p.cash)
        .sort((a, b) => upgradePrice(car.carId, a, car.upgrades[a] + 1) - upgradePrice(car.carId, b, car.upgrades[b] + 1))[0];
      const pick = best?.id ?? spare;
      if (pick) { p = buyUpgrade(p, main, pick).profile; continue; }
      // race whichever car is fastest right now
      const active = p.cars.map((c, i) => ({ i, et: carPerf(c).et })).sort((a, b) => a.et - b.et)[0].i;
      return { ...p, active };
    }
  }

  it.each(STARTER_CARS)('an average player starting with %s finishes the career without grinding', starter => {
    let p = buyCar(newProfile(), starter).profile;
    let quick = 0, seed = 1, careerRuns = 0, longest = 0, shortest = 99;
    const log: string[] = [];
    for (const stage of CAREER) {
      let tries = 0, quickHere = 0;
      while (!p.careerDone.includes(stage.id)) {
        p = shop(p);
        // the player presses "auto tune" after shopping
        p = setTune(p, p.active, autoTune(p.cars[p.active])).profile;
        const setup = careerSetup(stage.id);
        const { result } = race(setup, p, 0.55, seed++);
        p = applyResult(p, setup, result);
        careerRuns++;
        if (stage.format === 'quarter') {
          longest = Math.max(longest, result.et + Math.max(0, result.reaction));
          shortest = Math.min(shortest, result.et + Math.max(0, result.reaction));
        }
        if (result.win) break;
        // lost: earn money in a quick race, the best paying one that still looks winnable
        const offers = quickRaces(p, seed);
        const offer = offers[1];
        const q = race(offer.setup, p, 0.55, seed++);
        p = applyResult(p, offer.setup, q.result);
        quick++; quickHere++;
        expect(++tries, `stuck at ${stage.id} with ${p.cars[p.active].carId} ${carPerf(p.cars[p.active]).et.toFixed(2)} CHF ${p.cash} level ${p.level}\n${log.join('\n')}`).toBeLessThan(30);
      }
      log.push(`${stage.id} quick=${quickHere} car=${p.cars[p.active].carId} et=${carPerf(p.cars[p.active]).et.toFixed(2)} rival=${carPerf(stage.rival.car).et.toFixed(2)} lvl=${p.level} chf=${p.cash}`);
    }
    console.log(`${starter}: ${quick} quick races, ${careerRuns} career runs, race time ${shortest.toFixed(1)}-${longest.toFixed(1)} s\n${log.join('\n')}`);
    expect(p.careerDone).toHaveLength(25);
    expect(quick).toBeLessThanOrEqual(50);
    expect(longest).toBeLessThan(17);
    expect(shortest).toBeGreaterThan(8);
  }, 180000);

  it('a dearer car is always quicker from the factory', () => {
    const ladder = [...DEALER_CARS].filter(id => CAR_SPECS[id].price > 10000).sort((a, b) => CAR_SPECS[a].price - CAR_SPECS[b].price);
    for (let i = 1; i < ladder.length; i++) expect(stockEt(ladder[i]), `${ladder[i]} after ${ladder[i - 1]}`).toBeLessThan(stockEt(ladder[i - 1]) - 0.1);
  });

  it('the first part stages are cheap, the last ones cost more than a better car', () => {
    const all = (id: CarId, n: number) => UPGRADE_IDS.reduce((sum, u) => sum + upgradePrice(id, u, n), 0);
    expect(all('hibana', 1)).toBeLessThan(CAR_SPECS.hibana.price);
    expect(all('hibana', 3)).toBeGreaterThan(CAR_SPECS.oboro.price);
  });

  it('changing cars often and buying only cheap parts wins the whole career', () => {
    let p = buyCar(newProfile(), 'hibana').profile, seed = 1, quick = 0, changes = 0, firstChange = 0;
    const parts = (q: Profile): Profile => {
      for (;;) {
        const c = q.cars[q.active], now = carPerf(c).et;
        const best = UPGRADE_IDS.map(id => ({ id, n: c.upgrades[id] + 1 })).filter(x => x.n <= 2 && upgradePrice(c.carId, x.id, x.n) <= q.cash)
          .map(x => ({ ...x, value: (now - carPerf({ ...c, upgrades: { ...c.upgrades, [x.id]: x.n } }).et + 0.004) / upgradePrice(c.carId, x.id, x.n) }))
          .sort((a, b) => b.value - a.value)[0];
        if (!best) return setTune(q, q.active, autoTune(c)).profile;
        q = buyUpgrade(q, q.active, best.id).profile;
      }
    };
    const et = (q: Profile) => carPerf(q.cars[q.active]).et;
    for (const [i, stage] of CAREER.entries()) {
      for (;;) {
        const before = p.cars[p.active].carId;
        p = [p, ...DEALER_CARS.map(id => tradeCar(p, id)).filter(o => o.ok).map(o => o.profile)].map(parts).sort((a, b) => et(a) - et(b))[0];
        if (p.cars[p.active].carId !== before) { changes++; firstChange ||= i + 1; }
        const setup = careerSetup(stage.id), { result } = race(setup, p, 0.55, seed++);
        p = applyResult(p, setup, result);
        if (result.win) break;
        const offer = quickRaces(p, seed)[1];
        p = applyResult(p, offer.setup, race(offer.setup, p, 0.55, seed++).result);
        expect(++quick, `stuck at ${stage.id}`).toBeLessThanOrEqual(35);
      }
    }
    console.log(`cheap parts only: ${quick} quick races, ${changes} car changes, first before race ${firstChange}`);
    expect(changes).toBeGreaterThanOrEqual(4);
    expect(firstChange).toBeLessThanOrEqual(6);
  }, 180000);

  it('handing in the only car pays for the next one, but never makes money', () => {
    const p = { ...buyCar(newProfile(), 'hibana').profile, cash: 10000 };
    const worth = sellValue(p.cars[0]);
    const out = tradeCar(p, 'kagero');
    expect(out).toMatchObject({ ok: true, cost: CAR_SPECS.kagero.price - worth });
    expect(out.profile.cars.map(c => c.carId)).toEqual(['kagero']);
    expect(out.profile.cash).toBe(10000 - CAR_SPECS.kagero.price + worth);
    expect(tradeCar(p, 'amagumo')).toMatchObject({ ok: false, error: 'cash' });
    expect(tradeCar(p, 'hibana')).toMatchObject({ ok: false, error: 'owned' });
    const back = tradeCar(out.profile, 'hibana');
    expect(back.ok).toBe(true);
    expect(back.profile.cash).toBeLessThan(10000);
  });

  it('the three quick races get harder and pay more', () => {
    const p = buyCar(newProfile(), 'hibana').profile;
    for (let seed = 1; seed <= 8; seed++) {
      const [easy, medium, hard] = quickRaces(p, seed);
      expect(easy.rivalEt).toBeGreaterThan(hard.rivalEt - 0.2);
      expect(easy.setup.purse).toBeLessThan(medium.setup.purse);
      expect(medium.setup.purse).toBeLessThan(hard.setup.purse);
      expect(easy.bets.every(b => b <= p.cash)).toBe(true);
    }
    expect(makeOwnedCar('hibana').upgrades.engine).toBe(0);
  });
});
