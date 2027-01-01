import { describe, expect, it, vi } from 'vitest';
import { CAR_IDS, type CarId, type Profile } from '../../src/core/types';
import {
  BARN_GAP, CAREER, CAR_SPECS, CLASSICS, DEALER_CARS, STARTER_CARS, applyVisual, autoTune, barnPrice, buildUpgrades, buyBarn, buyCar, careerRaces, carPerf, challengeSetup, defaultVisual, formatEt, isOneOff,
  makeChallenge, makeOwnedCar, maxRimSize, migrateProfile, newProfile, nextFind, partCount, quickRaces, restoreCar, sellCar, sellValue, skipBarn, tradeCar, updateBarn, workshopCar,
} from '../../src/sim';
import save from './save-1.4.0.json';

vi.setConfig({ testTimeout: 300000 });

const base = (cars: CarId[] = ['hibana']): Profile => {
  const p = { ...newProfile(), cash: 1e7, cars: cars.map(id => makeOwnedCar(id)) };
  return { ...p, stats: { ...p.stats, races: 8 } };
};
const race = (p: Profile): Profile => updateBarn({ ...p, stats: { ...p.stats, races: p.stats.races + 1 } });
/** takes and restores everything that turns up, a race in between each time */
function collect(p: Profile, races: number, each: (p: Profile, find: CarId) => Profile = q => q): { p: Profile; finds: CarId[]; at: number[] } {
  const finds: CarId[] = [], at: number[] = [];
  for (let i = 0; i < races; i++) {
    p = race(p);
    if (p.barn) { const id = p.barn.carId; finds.push(id); at.push(p.stats.races); p = each(buyBarn(p).profile, id); }
    const n = p.cars.findIndex(workshopCar);
    if (n >= 0) p = restoreCar(p, n).profile;
  }
  return { p, finds, at };
}

describe('classics', () => {
  it('are six cars with era specs, a story and no shop', () => {
    expect(CLASSICS).toHaveLength(6);
    expect([...DEALER_CARS, ...CLASSICS].sort()).toEqual([...CAR_IDS].sort());
    for (const id of CLASSICS) {
      const s = CAR_SPECS[id];
      expect(s, id).toMatchObject({ barnOnly: true, scene: 'classic', drivetrain: 'RWD' });
      expect(s.year, id).toBeLessThan(1970);
      expect(s.gears.length, id).toBeLessThanOrEqual(5);
      for (const lang of ['de', 'en'] as const) {
        expect(s.story![lang].match(/[.!?](\s|$)/g), `${id} ${lang}`).toHaveLength(2);
        expect(s.story![lang] + s.tagline[lang]).not.toMatch(/ß/);
      }
      expect(STARTER_CARS).not.toContain(id);
    }
  });
  it('cannot be bought, traded in for or won', () => {
    const p = { ...base(), level: 60 };
    for (const id of CLASSICS) { expect(buyCar(p, id).error).toBe('invalid'); expect(tradeCar(p, id).error).toBe('invalid'); }
    // car for car happens against bosses and in challenges, in every season
    for (let n = 1; n <= 12; n++) for (const r of careerRaces({ ...p, season: { n, et: 9, wet: 10, purse: 9000 } })) if (r.boss) expect(CLASSICS, `${n} ${r.id}`).not.toContain(r.rival.car.carId);
    for (let seed = 0; seed < 150; seed++) for (const r of quickRaces(p, seed)) expect(r.setup.pinkSlip).toBe(false);
    for (let seed = 0; seed < 60; seed++) expect(CLASSICS).not.toContain(challengeSetup({ id: 'x', kind: 'pink', track: 'bern', seed, round: 1, et: 12, purse: 1000, limit: 90000, owned: [...DEALER_CARS] }).rival!.car.carId);
    // nobody else drives one except the two who are meant to
    const drivers = CAREER.filter(r => CLASSICS.includes(r.rival.car.carId)).map(r => r.rival.name);
    expect(drivers).toEqual(['Sandro «Schraube» Frei']);
    expect(CAREER[1].rival.car.visual).toMatchObject({ rim: { id: 0 }, parts: { bumperF: 0, hood: 0, spoiler: 0 } });
  });
  it('keep up with the dealer cars of their price', () => {
    for (const id of CLASSICS) {
      const at = (x: CarId, n: number) => { const c = makeOwnedCar(x, buildUpgrades(n)); c.tune = autoTune(c); return carPerf(c).et; };
      const price = CAR_SPECS[id].price, peers = [...DEALER_CARS].sort((a, b) => Math.abs(CAR_SPECS[a].price - price) - Math.abs(CAR_SPECS[b].price - price)).slice(0, 4);
      for (const n of [0, 20, 50]) {
        const times = peers.map(x => at(x, n)).sort((a, b) => a - b), mid = (times[1] + times[2]) / 2;
        expect(Math.abs(at(id, n) - mid), `${id} ${n}`).toBeLessThan(0.75);
      }
      // and every stage of parts is worth something
      expect(at(id, 50)).toBeLessThan(at(id, 20) - 1);
    }
  });
  it('come as they were built: no body kits, modest wheels, original paint after the restoration', () => {
    for (const id of CLASSICS) {
      for (const slot of ['bumperF', 'bumperR', 'skirt', 'hood', 'spoiler', 'wide'] as const) expect(partCount(id, slot)).toBe(1);
      expect(maxRimSize(id)).toBe(1);
      let p = buyBarn({ ...base(), barn: { carId: id, price: barnPrice(id), seed: 3 } }).profile;
      for (let i = 0; i < 5; i++) p = race(restoreCar(p, 1).profile);
      const v = p.cars[1].visual, d = defaultVisual(id);
      expect(v.rust).toBe(0);
      expect(v).toMatchObject({ paint: d.paint, vinyl: d.vinyl, rim: d.rim, parts: d.parts });
      expect(isOneOff(p.cars[1])).toBe(true);
      // what does not exist for the car is not kept either
      const odd = migrateProfile(JSON.parse(JSON.stringify({ ...p, cars: [{ ...p.cars[1], visual: { ...v, parts: { ...v.parts, spoiler: 3 }, rim: { ...v.rim, size: 3 } } }], active: 0 })))!;
      expect(odd.cars[0].visual.parts.spoiler).toBe(0);
      expect(odd.cars[0].visual.rim.size).toBe(1);
      expect(applyVisual(p, 1, { ...v, paint: { ...v.paint, color: '#c4101c' } }).ok).toBe(true);
    }
  });
});

describe('finding them', () => {
  it('two of three finds are classics, all six turn up within about 90 races, none twice', () => {
    for (const start of [['hibana'], ['stormjaw'], ['hibana', 'duskrider'], ['amagumo']] as CarId[][]) {
      const { p, finds, at } = collect(base(start), 120);
      const first = finds.slice(0, 8), old = first.filter(id => CLASSICS.includes(id));
      expect(first.map(id => CLASSICS.includes(id)), start.join()).toEqual([true, true, false, true, true, false, true, true]);
      expect(new Set(old).size).toBe(6);
      expect(new Set(finds).size).toBe(finds.length);
      expect(p.found).toHaveLength(6);
      expect(at[7], start.join()).toBeLessThanOrEqual(9 + 7 * BARN_GAP + 10);
    }
  });
  it('the cheap ones come first for somebody with a cheap car', () => {
    const { finds } = collect(base(), 12), price = CAR_SPECS[finds[0]].price;
    expect(price).toBeLessThanOrEqual(CAR_SPECS.hibana.price * 1.8);
  });
  it('one that was turned down stays in some barn', () => {
    let p = base(), seen = 0;
    for (let i = 0; i < 300; i++) { p = race(p); if (p.barn) { seen++; p = skipBarn(p); } }
    expect(seen).toBeGreaterThan(20);
    expect(p.found).toEqual([]);
    expect(CLASSICS).toContain(nextFind({ ...p, finds: 0 }, 0.5));
  });
  it('a sold one comes back only after all six were found, and never with a profit', () => {
    // sells every classic the moment it is finished
    const sell = (p: Profile): Profile => { const n = p.cars.findIndex(c => CAR_SPECS[c.carId].barnOnly && !workshopCar(c)); return n >= 0 ? sellCar(p, n).profile : p; };
    const finds: CarId[] = []; let p = base(), spent = 0;
    for (let i = 0; i < 260; i++) {
      p = sell(race(p));
      const before = p.cash;
      if (p.barn) { finds.push(p.barn.carId); p = buyBarn(p).profile; }
      const n = p.cars.findIndex(workshopCar);
      if (n >= 0) p = restoreCar(p, n).profile;
      spent += before - p.cash;
    }
    const classics = finds.filter(id => CLASSICS.includes(id));
    expect(new Set(classics.slice(0, 6)).size).toBe(6);
    expect(classics.length).toBeGreaterThan(6);
    expect(p.found).toHaveLength(6);
    expect(p.cash).toBeLessThan(1e7);
    expect(spent).toBeGreaterThan(0);
    for (const id of CLASSICS) {
      let q = buyBarn({ ...base(), barn: { carId: id, price: barnPrice(id), seed: 3 } }).profile;
      for (let i = 0; i <= 5; i++) { const out = 1e7 - q.cash; expect(sellValue(q.cars[1]), `${id} ${i}`).toBeLessThan(out * 0.65); if (i < 5) q = race(restoreCar(q, 1).profile); }
    }
  });
  it('nothing breaks when the player owns everything', () => {
    const all = base([...CAR_IDS]);
    expect(nextFind(all, 0.3)).toBeNull();
    expect(race(all).barn).toBeNull();
    // all dealer cars: only classics are left; all classics: only dealer cars
    expect(CLASSICS).toContain(nextFind({ ...base([...DEALER_CARS]), finds: 2 }, 0.5));
    expect(DEALER_CARS).toContain(nextFind({ ...base(['hibana', ...CLASSICS]), found: [...CLASSICS] }, 0.5));
    // pink slip and challenges with a full garage still work
    expect(quickRaces(all, 5)).toHaveLength(3);
  });
  it('somebody who races a classic gets rivals and a weekly challenge like everybody else', () => {
    for (const id of CLASSICS) for (let seed = 1; seed < 20; seed++) {
      const q = quickRaces({ ...base([id]), active: 0 }, seed);
      for (const r of q) expect(Number.isFinite(formatEt(r.setup.rival!.car, 'quarter', false)), `${id} ${seed}`).toBe(true);
      const c = makeChallenge(base([id, 'stormjaw']), seed), s = challengeSetup(c);
      expect(CLASSICS, c.kind).not.toContain(s.rival!.car.carId);
      expect(c.scene).not.toBe('classic');
    }
  });
});

describe('people who drive one', () => {
  it('a guest in a classic takes over about one of five offer lists, as strong as the rival she replaces', () => {
    let seen = 0;
    const cars = new Set<CarId>();
    for (let seed = 0; seed < 200; seed++) {
      const p = { ...base(), cars: [makeOwnedCar('kagero', buildUpgrades(8 + seed % 30))] };
      const g = quickRaces(p, seed).filter(r => CLASSICS.includes(r.setup.rival!.car.carId));
      expect(g.length).toBeLessThanOrEqual(1);
      if (g[0]) { seen++; cars.add(g[0].setup.rival!.car.carId); expect(g[0].setup.rival!.name).toBe('Elsbeth «Zündung» Notter'); expect(formatEt(g[0].setup.rival!.car, 'quarter', false)).toBeLessThan(formatEt(p.cars[0], 'quarter', false) + 1.5); }
    }
    console.log(`guest in ${seen} of 200 lists: ${[...cars].join(', ')}`);
    expect(seen).toBeGreaterThan(20);
    expect(seen).toBeLessThan(60);
  });
});

describe('a save of 1.4.0', () => {
  const p = migrateProfile(save)!;
  it('keeps everything and starts the collection at zero', () => {
    const { rev, stake, cars, ...rest } = save as unknown as Record<string, unknown> & { cars: unknown[] };
    expect([typeof rev, stake]).toEqual(['number', null]);
    for (const [k, v] of Object.entries(rest)) expect((p as unknown as Record<string, unknown>)[k], k).toEqual(v);
    expect(p.cars).toEqual(cars);
    expect(p.barn).toMatchObject({ carId: 'duskrider' });
    expect(p).toMatchObject({ finds: 0, found: [] });
    const text = JSON.stringify(p);
    expect(JSON.stringify(migrateProfile(JSON.parse(text)))).toBe(text);
  });
  it('the next find after the waiting one is a classic', () => {
    const { finds } = collect({ ...skipBarn(p), cash: 1e6 } as Profile, 20);
    expect(CLASSICS).toContain(finds[0]);
  });
  it('a classic in the garage counts as found, whatever the list says; the list keeps sold ones', () => {
    const q = migrateProfile(JSON.parse(JSON.stringify({ ...p, cars: [...p.cars, makeOwnedCar('gratvogel')], found: ['minazuki', 'nonsense', 'hibana'], finds: 2 })))!;
    expect(q.found).toEqual(['minazuki', 'gratvogel']);
    const r = buyBarn({ ...base(), barn: { carId: 'silberfluh', price: barnPrice('silberfluh'), seed: 1 } }).profile, text = JSON.stringify(r);
    expect(JSON.stringify(migrateProfile(JSON.parse(text)))).toBe(text);
  });
});

describe('a tournament entered before 1.5.0', () => {
  it('goes on against the same cars; a new one may bring the hot rod', async () => {
    const { cupField, enterCup, cupOffer } = await import('../../src/sim/cup');
    let old = 0, now = 0;
    for (let n = 0; n < 60; n++) {
      const p = { ...base(['stormjaw']), cups: { entered: n, won: 0 } }, c = enterCup(p, cupOffer(p)).cup!;
      const cars = (v?: 2) => cupField({ ...c, v }).filter(r => r.name.includes('Sandro')).map(r => r.car.carId);
      old += cars().filter(id => id === 'cindercrow').length; now += cars(2).filter(id => id === 'cindercrow').length;
    }
    expect(old).toBe(0); expect(now).toBeGreaterThan(0);
  });
});
