import { describe, expect, it, vi } from 'vitest';
import { UPGRADE_IDS } from '../../src/core/types';
import {
  autoTune, buildUpgrades, upgradePrice, BARN_GAP, CAR_SPECS, applyVisual, barnPrice, barnTotal, buyBarn, buyCar, buyUpgrade, canPinkSlip, carPerf, formatEt, isOneOff, migrateProfile, newProfile, nextStep,
  restoreCar, sellCar, sellValue, skipBarn, stepPrice, tradeCar, updateBarn, makeOwnedCar, workshopCar,
} from '../../src/sim';
import type { CarId, Profile } from '../../src/core/types';
import { CARS } from './helpers';

// simulated races: slow on a busy machine
vi.setConfig({ testTimeout: 300000 });

const base = (races = 8): Profile => { const p = buyCar({ ...newProfile(), cash: 1e6 }, 'hibana').profile; return { ...p, stats: { ...p.stats, races } }; };
const withFind = (carId: CarId = 'kagero'): Profile => ({ ...base(), barn: { carId, price: barnPrice(carId), seed: 8 }, barnAt: 8 });
const raced = (p: Profile): Profile => ({ ...p, stats: { ...p.stats, races: p.stats.races + 1 } });
const finish = (p: Profile): Profile => { for (let i = 0; i < 5; i++) { p = restoreCar(p, 1).profile; p = raced(p); } return p; };

describe('barn find', () => {
  it('turns up now and then, not before the eighth race and not while one is being restored', () => {
    for (let n = 0; n < 8; n++) expect(updateBarn(base(n)).barn).toBeNull();
    const p = updateBarn(base(8));
    expect(p.barn).not.toBeNull();
    expect(p.cars.some(c => c.carId === p.barn!.carId)).toBe(false);
    const gone = skipBarn(p);
    for (let n = 9; n < 8 + BARN_GAP; n++) expect(updateBarn({ ...gone, stats: { ...gone.stats, races: n } }).barn).toBeNull();
    expect(updateBarn({ ...gone, stats: { ...gone.stats, races: 8 + BARN_GAP } }).barn).not.toBeNull();
    const bought = buyBarn(p).profile;
    expect(updateBarn({ ...bought, stats: { ...bought.stats, races: 99 } }).barn).toBeNull();
  });
  it('is matte, rusty and weak, and gets better with every step', () => {
    let p = buyBarn(withFind()).profile;
    expect(p.cars[1].visual).toMatchObject({ rust: 1, paint: { finish: 'matte' } });
    expect(p.active).toBe(1);
    let et = formatEt(p.cars[1], 'quarter', false);
    const stock = formatEt(makeOwnedCar('kagero'), 'quarter', false);
    expect(et).toBeGreaterThan(stock + 1);
    for (let i = 0; i < 5; i++) {
      expect(isOneOff(p.cars[1])).toBe(false);
      const rust = p.cars[1].visual.rust;
      p = raced(restoreCar(p, 1).profile);
      const now = formatEt(p.cars[1], 'quarter', false);
      expect(now).toBeLessThan(et + 1e-9);
      expect(p.cars[1].visual.rust).toBeLessThanOrEqual(rust);
      et = now;
    }
    expect(et).toBeCloseTo(stock, 6);
    expect(p.cars[1].visual.rust).toBe(0);
    expect(p.cars[1].works).toBeUndefined();
    expect(isOneOff(p.cars[1])).toBe(true);
    expect(restoreCar(p, 1).error).toBe('invalid');
  });
  it('every step is paid and needs a race in between; parts and paint wait for the end', () => {
    let p = buyBarn(withFind()).profile;
    expect(buyUpgrade(p, 1, 'engine').error).toBe('restore');
    expect(applyVisual(p, 1, p.cars[1].visual).error).toBe('restore');
    expect(canPinkSlip(p)).toBe(false);
    const one = restoreCar(p, 1);
    expect(one.cost).toBe(stepPrice('kagero', 'engine'));
    expect(one.profile.cash).toBe(p.cash - one.cost);
    expect(restoreCar(one.profile, 1).error).toBe('wait');
    expect(restoreCar({ ...raced(one.profile), cash: 10 }, 1).error).toBe('cash');
    p = finish(p);
    expect(buyUpgrade(p, 1, 'engine').ok).toBe(true);
    expect(applyVisual(p, 1, p.cars[1].visual).ok).toBe(true);
    expect(canPinkSlip(p)).toBe(true);
  });
  it('is cheaper than the dealer but slower to get, for every car', () => {
    const shop = CARS.flatMap(id => [0, 3, 6, 9, 12, 16, 20, 25, 30, 40].map(n => {
      const c = makeOwnedCar(id, buildUpgrades(n)); c.tune = autoTune(c);
      const parts = UPGRADE_IDS.reduce((sum, u) => sum + Array.from({ length: c.upgrades[u] }, (_, i) => upgradePrice(id, u, i + 1)).reduce((x, y) => x + y, 0), 0);
      return { id, price: CAR_SPECS[id].price, parts, et: carPerf(c).et };
    }));
    for (const id of CARS) {
      const price = CAR_SPECS[id].price;
      expect(barnTotal(id) / price, id).toBeGreaterThan(0.75);
      expect(barnTotal(id) / price, id).toBeLessThan(0.85);
      // at no point a shortcut: the same money in the dealer's cars and parts is as quick, mostly quicker
      let p = buyBarn(withFind(id === 'hibana' ? 'kagero' : id)).profile;
      const model = p.cars[1].carId;
      for (let i = 0; i <= 5; i++) {
        const spent = p.cars[1].restore!.paid;
        const rest = [...shop.filter(o => o.id === 'hibana' && o.parts <= spent), ...shop.filter(o => o.price + o.parts <= spent)];
        expect(carPerf(p.cars[1]).et, `${model} ${i}`).toBeGreaterThan(Math.min(...rest.map(o => o.et)) - 0.35);
        if (i < 5) p = raced(restoreCar(p, 1).profile);
      }
    }
  });
  it('nobody gets rich by buying and selling, at any step', () => {
    for (const id of CARS.filter(x => x !== 'hibana')) {
      const start = withFind(id).cash;
      let p = buyBarn(withFind(id)).profile;
      for (let i = 0; i <= 5; i++) {
        expect(sellCar(p, 1).profile.cash, `${id} ${i}`).toBeLessThan(start);
        // neither by handing it in for another car
        const other = CARS.find(x => x !== id && x !== 'hibana')!;
        const t = tradeCar({ ...p, active: 1 }, other).profile;
        expect(t.cash + sellValue(t.cars[1]), `${id} ${i}`).toBeLessThan(start);
        if (i < 5) p = raced(restoreCar(p, 1).profile);
      }
    }
  });
  it('survives the save; a tampered one cannot invent a finished car', () => {
    const p = raced(restoreCar(buyBarn(withFind()).profile, 1).profile), back = migrateProfile(JSON.parse(JSON.stringify(p)))!;
    expect(back.cars[1]).toEqual(p.cars[1]);
    expect(migrateProfile(JSON.parse(JSON.stringify(withFind())))!.barn).toEqual(withFind().barn);
    const odd = migrateProfile({ ...p, cars: [p.cars[0], { ...p.cars[1], works: 3, visual: { ...p.cars[1].visual, rust: 0 } }] } as unknown)!;
    expect(odd.cars[1].works).toBe(p.cars[1].works);
    expect(odd.cars[1].visual.rust).toBe(p.cars[1].visual.rust);
    expect(nextStep(odd.cars[1].restore!)).toBe('chassis');
    expect(workshopCar(odd.cars[1])).toBe(true);
  });
});
