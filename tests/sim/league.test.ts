import { CAR_IDS } from '../../src/core/types';
import { describe, expect, it, vi } from 'vitest';
import type { CarId, Profile, RaceResult, RaceSetup } from '../../src/core/types';
import {
  CAREER, CAR_SPECS, CHALLENGE_KINDS, MAX_CHALLENGES, RaceSim, advanceSeason, applyResult, autoTune, careerRaces, careerSetup, carPerf,
  challengeBlocked, challengeSetup, buyCar, declineChallenge, fullUpgrades, makeChallenge, makeOwnedCar, DEALER_CARS, migrateProfile, newProfile, newestSave, nextCareerRace, packSave, quickPurse, sellValue, settleStake,
} from '../../src/sim';
import { AVERAGE, maxed, winRate } from './people';
import { input } from './helpers';

// simulated races: slow on a busy machine
vi.setConfig({ testTimeout: 300000 });

const res = (win: boolean, o: Partial<RaceResult> = {}): RaceResult => ({
  win, foul: false, et: 12, trapKmh: 180, reaction: 0.3, rivalEt: 12.1, margin: 0.1, sixtyFt: 2, eighth: 8, quarter: 12, perfectShifts: 0, shifts: 4,
  bonuses: [], cash: 100, respect: 10, carWon: null, levelUp: false, personalBest: false, ...o,
});
const quick: RaceSetup = { mode: 'quick', track: 'zurich', wet: false, weather: 'clear', format: 'quarter', rival: null, purse: 100, bet: 0, pinkSlip: false };
const two = (): Profile => ({ ...newProfile(), cars: [makeOwnedCar('hibana', { engine: 2 }), makeOwnedCar('stormjaw')] });
const champion = (id: CarId): Profile => ({ ...maxed(id), careerDone: CAREER.map(r => r.id) });

describe('false start', () => {
  const setup = careerSetup('d1r1'), car = makeOwnedCar('hibana');
  it('every start needs warm tyres: neither an early tap nor waiting skips the warm-up', () => {
    const sim = new RaceSim(setup, car, { seed: 5, assist: true, autoStage: true });
    expect(sim.step(1 / 60, input({ launch: true }))[0]).toEqual({ t: 'phase', phase: 'burnout' });
    for (let i = 0; i < 60 * 20; i++) sim.step(1 / 60, input({ launch: i % 30 === 0 }));
    expect(sim.phase).toBe('burnout');
    for (let i = 0; i < 60 * 4; i++) sim.step(1 / 60, input({ throttle: 1 }));
    expect(sim.phase).toBe('burnout');
    sim.step(1 / 60, input({ launch: true }));
    expect(sim.phase).toBe('stage');
    expect(sim.snapshot().cars[0]).toMatchObject({ distance: 0, launched: false });
    for (let i = 0; i < 60 * 60 && !sim.done; i++) sim.step(1 / 60, sim.aiInput(0.8));
    expect(sim.result({ ...newProfile(), cars: [car] }).et).toBeGreaterThan(9);
  });
});

describe('seasons', () => {
  it('the final opens a new season with 25 other races, again and again', () => {
    let p = { ...champion('kumotori'), careerDone: CAREER.slice(0, 24).map(r => r.id) };
    for (let n = 2; n <= 4; n++) {
      const last = nextCareerRace(p)!;
      p = applyResult(p, careerSetup(last.id, {}, careerRaces(p)), res(true));
      expect(p.season.n).toBe(n);
      const races = careerRaces(p);
      expect(races).toHaveLength(25);
      expect(new Set(races.map(r => r.id)).size).toBe(25);
      expect(nextCareerRace(p)?.id).toBe(`s${n}d1r1`);
      expect(races[24].purse).toBeGreaterThan(races[0].purse);
      p = { ...p, careerDone: [...p.careerDone, ...races.slice(0, 24).map(r => r.id)] };
    }
  });
  it('a season begun with both tracks open goes to the tunnel and the airfield once each; a running season stays where it is', () => {
    const away = (p: Profile) => careerRaces(p).filter(r => r.track === 'tunnel' || r.track === 'airfield');
    const few = champion('kumotori'), many = { ...few, stats: { ...few.stats, races: 30 } };
    expect(away(advanceSeason({ ...few, stats: { ...few.stats, races: 3 } }))).toHaveLength(0);
    let p = advanceSeason(many);
    for (let n = 2; n <= 12; n++) {
      const l = away(p);
      expect(l.map(r => r.track).sort(), `season ${n}`).toEqual(['airfield', 'tunnel']);
      expect(l.every(r => !r.boss)).toBe(true);
      expect(careerRaces(migrateProfile(JSON.parse(JSON.stringify(p)))!).map(r => r.track)).toEqual(careerRaces(p).map(r => r.track));
      p = advanceSeason({ ...p, careerDone: [...p.careerDone, ...careerRaces(p).map(r => r.id)] });
    }
    const { away: _, ...old } = p.season, before = careerRaces(p), kept = careerRaces({ ...p, season: old });
    expect(away({ ...p, season: old })).toHaveLength(0);
    kept.forEach((r, i) => { expect(r).toMatchObject({ id: before[i].id, format: before[i].format, weather: before[i].weather, purse: before[i].purse }); });
  });
  it('a fully tuned player still meets many different cars, race builds stay with their owners', () => {
    const p = advanceSeason(champion('kumotori')), races = careerRaces(p);
    const cars = races.map(r => r.rival.car);
    expect(new Set(cars.map(c => c.carId)).size).toBeGreaterThanOrEqual(6);
    for (const c of cars) expect(carPerf(c).et).toBeLessThan(p.season.et + 1.6);
    expect(races.filter(r => r.boss).every(r => r.rival.car.works === undefined)).toBe(true);
    expect(cars.some(c => (c.works ?? 1) > 1.2)).toBe(true);
  });
  it('a finished save from before the seasons continues, and a season survives saving', () => {
    const { season: _s, challenges: _c, ...old } = champion('vexhammer');
    const p = migrateProfile(JSON.parse(JSON.stringify(old)))!;
    expect(p.season.n).toBe(2);
    expect(p.challenges).toEqual([]);
    const again = migrateProfile(JSON.parse(JSON.stringify(p)))!;
    expect(again.season).toEqual(p.season);
    expect(careerRaces(again)[7].rival.car).toEqual(careerRaces(p)[7].rival.car);
  });
  it.each(['duskrider', 'kumotori', 'amagumo'] as CarId[])('an average player can win season 2 with %s, but not in their sleep', id => {
    const p = advanceSeason(champion(id)), races = careerRaces(p);
    const rate = (i: number) => winRate(careerSetup(races[i].id, {}, races), p, AVERAGE, 100);
    const start = rate(0), end = rate(24);
    console.log(id, carPerf(p.cars[0]).et.toFixed(2), 'first', start, races[0].rival.car.carId, 'final', end, races[24].rival.car.carId);
    expect(start).toBeGreaterThan(0.5);
    expect(end).toBeGreaterThan(0.2);
    expect(end).toBeLessThan(0.98);
  });
});

describe('challenges', () => {
  it('turn up after races, at most three, in different cities and of different kinds', () => {
    let p = two();
    for (let i = 1; i <= 8; i++) {
      p = applyResult(p, quick, res(i % 2 === 0));
      expect(p.challenges).toHaveLength(Math.max(0, Math.min(MAX_CHALLENGES, i - 1)));
    }
    expect(new Set(p.challenges.map(c => c.track)).size).toBe(3);
    expect(new Set(p.challenges.map(c => c.kind)).size).toBe(3);
    p = applyResult(declineChallenge(p, p.challenges[0].id), quick, res(true));
    expect(p.challenges).toHaveLength(3);
  });
  it('are won once, a series takes three wins, a lost one may be tried again', () => {
    let p: Profile = { ...two(), challenges: [{ id: 'x', kind: 'series', track: 'bern', seed: 9, round: 1, et: 13.5, purse: 1000 }] };
    const purses: number[] = [];
    p = applyResult(p, challengeSetup(p.challenges[0]), res(false));
    expect(p.challenges[0].round).toBe(1);
    for (let round = 1; round <= 3; round++) {
      const s = challengeSetup(p.challenges[0]);
      purses.push(s.purse);
      p = applyResult(p, s, res(true));
      expect(p.challenges.find(c => c.id === 'x')?.round).toBe(round < 3 ? round + 1 : undefined);
    }
    expect(purses[2]).toBeGreaterThan(purses[1]); expect(purses[1]).toBeGreaterThan(purses[0]);
  });
  it('car for car hands over the car that was shown, or takes the own one', () => {
    const p: Profile = { ...two(), challenges: [{ id: 'x', kind: 'pink', track: 'bern', seed: 77, round: 1, et: 11, purse: 1000 }] };
    const s = challengeSetup(p.challenges[0]), theirs = s.rival!.car.carId;
    expect(s.pinkSlip).toBe(true);
    const won = applyResult(p, s, res(true, { carWon: theirs }));
    expect(won.cars.some(c => c.carId === theirs)).toBe(true);
    const lost = applyResult(p, s, res(false));
    expect(lost.cars).toHaveLength(1);
    expect(lost.challenges.some(c => c.id === 'x')).toBe(false);
    expect(challengeBlocked({ ...p, cars: p.cars.slice(0, 1) }, p.challenges[0])).toBe('pink');
  });
  it('a race that is already won pays nothing a second time', () => {
    const c = { id: 'x', kind: 'series' as const, track: 'bern' as const, seed: 9, round: 1, et: 14, purse: 1000 };
    let p: Profile = { ...maxed('hibana'), challenges: [c] };
    const first = challengeSetup(c), win = () => { const sim = new RaceSim(first, p.cars[0], { seed: 3, assist: true, autoStage: true }); for (let i = 0; i < 6000 && !sim.done; i++) sim.step(1 / 60, sim.aiInput(1)); return sim.result(p); };
    const one = win();
    expect(one.win).toBe(true); expect(one.cash).toBeGreaterThan(800);
    p = applyResult(p, first, one);
    expect(p.challenges[0].round).toBe(2);
    const two = win();
    expect(two.win).toBe(true); expect(two.cash).toBeLessThan(10);
    expect(applyResult(p, first, two).challenges[0].round).toBe(2);
  });
  it('a damaged price limit does not break the map', () => {
    const c = { id: 'x', kind: 'pink' as const, track: 'bern' as const, seed: 9, round: 1, et: 14, purse: 1000, limit: 5 };
    const p = newestSave(JSON.stringify({ ...newProfile(), cars: [makeOwnedCar('hibana')], challenges: [c] }))!.profile;
    expect(challengeSetup(p.challenges[0]).rival).toBeTruthy();
  });
  it('closing the app with a car at stake loses it, like leaving', () => {
    const c = { id: 'x', kind: 'pink' as const, track: 'bern' as const, seed: 9, round: 1, et: 14, purse: 1000, limit: 15000 };
    const p: Profile = { ...two(), challenges: [c] }, text = JSON.stringify(packSave({ profile: p, rev: 4, stake: 0, slip: challengeSetup(c).stageId }));
    const best = newestSave(text)!, after = settleStake(best.profile, best.stake, best.slip);
    expect(after.cars.map(x => x.carId)).toEqual(['stormjaw']); expect(after.challenges).toHaveLength(0);
    expect(newestSave(JSON.stringify(packSave({ profile: p, rev: 5, stake: 0 })))!.slip).toBe('');
  });
  it.each(['hibana', 'yamori', 'kumotori'] as CarId[])('car for car is a risk with %s: cars of similar value, no sure win', id => {
    let gain = 0, wins = 0, n = 0;
    for (let seed = 1; seed < 400 && n < 10; seed++) {
      const car = makeOwnedCar(id, Object.fromEntries(Object.keys(fullUpgrades()).map(k => [k, 3]))); car.tune = autoTune(car);
      const p: Profile = { ...newProfile(), cars: [car, makeOwnedCar('stormjaw')] }, c = makeChallenge(p, seed);
      if (c.kind !== 'pink') continue;
      const s = challengeSetup(c), rate = winRate(s, p, AVERAGE, 12), theirs = s.rival!.car;
      expect(CAR_SPECS[theirs.carId].price).toBeLessThanOrEqual(CAR_SPECS[id].price * 1.5);
      gain += rate * sellValue(theirs) - (1 - rate) * sellValue(car); wins += rate; n++;
    }
    expect(n).toBe(10);
    expect(wins / n, `win rate, gain ${Math.round(gain / n)}`).toBeLessThan(0.85); expect(wins / n).toBeGreaterThan(0.3);
    expect(gain / n, `win rate ${wins / n}`).toBeLessThan(quickPurse(carPerf(makeOwnedCar(id, Object.fromEntries(Object.keys(fullUpgrades()).map(k => [k, 3])))).rating) * 4);
  });
  it('car for car: the rival stakes a model the player does not have yet, as long as there is one', () => {
    const c = { id: 'x', kind: 'pink' as const, track: 'bern' as const, round: 1, et: 13.5, purse: 1000, limit: 29250 };
    for (let seed = 1; seed <= 20; seed++) {
      expect(['yamori', 'duskrider']).not.toContain(challengeSetup({ ...c, seed, owned: ['yamori', 'duskrider'] }).rival!.car.carId);
      expect(challengeSetup({ ...c, seed, owned: [...CAR_IDS] }).rival).toBeTruthy();
    }
    const p = migrateProfile(JSON.parse(JSON.stringify({ ...two(), challenges: [{ ...c, seed: 3, owned: ['yamori'] }] })))!;
    expect(p.challenges[0].owned).toEqual(['yamori']);
  });
  it('the other scene needs a car from there', () => {
    const p = two(), c = { id: 'x', kind: 'scene' as const, track: 'bern' as const, seed: 7, round: 1, et: 14, purse: 1000, scene: 'muscle' as const };
    expect(challengeBlocked(p, c)).toBe('scene');
    expect(challengeBlocked({ ...p, active: 1 }, c)).toBe(null);
  });
  it.each(['hibana', 'yamori', 'gravelhorn', 'vexhammer', 'amagumo'] as CarId[])('every kind is fair for an average player in %s', id => {
    const table: string[] = [];
    for (const level of [1, 5]) {
      const car = makeOwnedCar(id, Object.fromEntries(Object.keys(fullUpgrades()).map(k => [k, level])));
      car.tune = autoTune(car);
      const p: Profile = { ...newProfile(), cars: [car, makeOwnedCar('stormjaw')], careerDone: ['d2r3'] };
      const seen = new Map<string, number>();
      for (let seed = 1; seed < 60 && seen.size < CHALLENGE_KINDS.length; seed++) {
        const c = makeChallenge(p, seed);
        if (seen.has(c.kind) || c.kind === 'scene') { if (c.kind === 'scene') seen.set('scene', NaN); continue; }
        seen.set(c.kind, winRate(challengeSetup(c), p, AVERAGE, 32));
      }
      table.push(`${id} ${level} ${carPerf(car).et.toFixed(2)} ${[...seen].map(([k, v]) => `${k}=${v.toFixed(2)}`).join(' ')}`);
    }
    console.log(table.join('\n'));
    for (const m of table.join(' ').matchAll(/(\w+)=([\d.]+)/g)) expect(+m[2], `${m[1]}\n${table.join('\n')}`).toBeGreaterThan(0.15);
  });
  it('broken entries in a save are dropped', () => {
    const p = migrateProfile({ ...two(), challenges: [{ id: 'a', kind: 'nope', track: 'bern' }, 5, null, { id: 'b', kind: 'duel', track: 'basel', seed: 'x' }] })!;
    expect(p.challenges).toHaveLength(1);
    expect(challengeSetup(p.challenges[0]).rival).toBeTruthy();
  });
});

it('every car can be bought from the first level on, the price is the only limit', () => {
  for (const id of DEALER_CARS) {
    const p = { ...newProfile(), cash: CAR_SPECS[id].price };
    expect(buyCar(p, id).ok).toBe(true);
  }
});
