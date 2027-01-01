import { describe, expect, it, vi } from 'vitest';
import {
  CAREER, CUP_ROUNDS, RaceSim, applyResult, autoTune, buildUpgrades, buyUpgrade, cupBracket, cupField, cupOffer, cupOpen, cupPrize, cupRival, cupSetup, cupStage, joinCup, makeOwnedCar,
  migrateProfile, newestSave, packSave, raceCar, sellCar, setTune, settleStake, formatEt, quickPurse, carPerf, quickRaces,
} from '../../src/sim';
import type { CarId, Profile, RaceResult } from '../../src/core/types';
import { PEOPLE, drive, garage } from './people';

// simulated races: slow on a busy machine
vi.setConfig({ testTimeout: 300000 });

const player = (id: CarId = 'yamori', points = 20, over: Partial<Profile> = {}): Profile => {
  const c = makeOwnedCar(id, buildUpgrades(points)); c.tune = autoTune(c);
  const p = garage(c);
  return { ...p, cash: 50000, stats: { ...p.stats, races: 20, wins: 9 }, ...over };
};
const join = (p = player()) => joinCup(p).profile;
const end = (p: Profile, win: boolean): Profile => {
  const setup = cupSetup(p.cup!), r = new RaceSim(setup, raceCar(p, setup)!, { seed: 1, assist: true, autoStage: true }).result(p);
  return applyResult(p, setup, { ...r, win, foul: false, et: 12, cash: win ? setup.purse : 0 } as RaceResult);
};

describe('tournament', () => {
  it('costs the fee, eight drivers, seven of them known from the league', () => {
    const p = player(), offer = cupOffer(p), q = join(p);
    expect(cupOffer(p)).toEqual(offer);
    expect(q.cash).toBe(p.cash - offer.fee);
    const field = cupField(q.cup!), names = CAREER.map(r => r.rival.name);
    expect(field).toHaveLength(7);
    expect(new Set(field.map(r => r.name)).size).toBe(7);
    for (const r of field) { expect(names).toContain(r.name); expect(r.who && r.habit).toBeTruthy(); }
    expect(joinCup(q).ok).toBe(false);
    expect(joinCup({ ...p, cash: offer.fee - 1 })).toMatchObject({ ok: false, error: 'cash' });
  });
  it('three rounds back to back with rising prizes; the bracket stays what it was', () => {
    let p = join();
    const met: string[] = [];
    for (let n = 0; n < CUP_ROUNDS; n++) {
      const before = cupBracket(p.cup!);
      expect(before[n][0]).toMatchObject({ a: 0, winner: null });
      expect(before).toHaveLength(n + 1);
      met.push(cupRival(p.cup!).name);
      expect(cupSetup(p.cup!).purse).toBe(cupPrize(p.cup!, n));
      if (n) expect(cupPrize(p.cup!, n)).toBeGreaterThan(cupPrize(p.cup!, n - 1));
      p = end(p, true);
      const after = cupBracket(p.cup!);
      expect(after.slice(0, n).map(r => r.slice(1))).toEqual(before.slice(0, n).map(r => r.slice(1)));
      for (const x of after[n]) expect(x.winner).not.toBeNull();
    }
    expect(new Set(met).size).toBe(3);
    expect(p.cup!.state).toBe('won');
    expect(p.cups).toEqual({ entered: 1, won: 1 });
    expect(cupOpen(p)).toBe(false);
    expect(joinCup(p).profile.cup!.seed).not.toBe(p.cup!.seed);
  });
  it('the other pairings are won by the quicker run', () => {
    const p = end(join(), true);
    for (const x of cupBracket(p.cup!)[0].slice(1)) { expect(x.times![0]).not.toBe(x.times![1]); expect(x.winner).toBe(x.times![0] < x.times![1] ? x.a : x.b); }
  });
  it('whoever loses is out, and so is whoever leaves or closes the app in the middle of a race', () => {
    const p = join();
    expect(end(p, false).cup!.state).toBe('lost');
    const s = newestSave(JSON.stringify(packSave({ profile: p, rev: 3, stake: 0, slip: cupStage(p.cup!) })))!;
    const back = settleStake(s.profile, s.stake, s.slip);
    expect(back.cup!.state).toBe('lost');
    expect(back.cars).toHaveLength(1);
    expect(back.cash).toBe(p.cash);
  });
  it('closing the app between two rounds changes nothing', () => {
    const p = end(join(), true), s = newestSave(JSON.stringify(packSave({ profile: p, rev: 3, stake: 0 })))!, back = settleStake(s.profile, s.stake, s.slip);
    expect(JSON.stringify(back.cup)).toBe(JSON.stringify(p.cup));
    expect(cupBracket(back.cup!)).toEqual(cupBracket(p.cup!));
  });
  it('car and tune are fixed at entry, whatever happens in the garage', () => {
    let p = join();
    const entered = raceCar(p, cupSetup(p.cup!))!;
    p = buyUpgrade(p, 0, 'engine').profile;
    p = setTune(p, 0, { ...p.cars[0].tune, tirePressure: 1.1 }).profile;
    const now = raceCar(p, cupSetup(p.cup!))!;
    expect(now.upgrades).toEqual(entered.upgrades);
    expect(now.tune).toEqual(entered.tune);
    // the car may even be gone; the race goes on and its best time has nowhere to go
    p = { ...p, cars: [...p.cars, makeOwnedCar('hibana')], active: 1 };
    const sold = sellCar(p, 0).profile, after = end(sold, true);
    expect(after.cup!.round).toBe(1);
    expect(after.cars[0].races).toBe(0);
    const kept = end(p, true);
    expect(kept.cars.map(c => c.races)).toEqual([p.cars[0].races + 1, 0]);
  });
  it('a broken state in the save never breaks the profile', () => {
    const p = join();
    for (const cup of [7, {}, { ...p.cup, car: null }, { ...p.cup, track: 'x' }]) expect(migrateProfile({ ...p, cup } as unknown)!.cup).toBeNull();
    expect(migrateProfile({ ...p, cup: { ...p.cup, round: 9 } } as unknown)!.cup!.round).toBe(2);
  });
  it('the field fits the car, from the first one to the last', () => {
    for (const [id, n] of [['hibana', 0], ['stormjaw', 10], ['gallowmane', 25], ['amagumo', 50]] as const) for (let s = 0; s < 4; s++) {
      const c = join(player(id, n, { cups: { entered: s, won: 0 } })).cup!;
      for (const r of cupField(c)) { const d = formatEt(r.car, c.format, c.weather === 'rain') - c.et; expect(d, `${id} ${s} ${r.name}`).toBeGreaterThan(-0.25); expect(d, `${id} ${s} ${r.name}`).toBeLessThan(1.3); }
    }
  });
  it('is worth it for good drivers, a risk for beginners, and not a money press', () => {
    for (const [name, who] of Object.entries(PEOPLE)) {
      let won = 0, money = 0, races = 0, n = 0;
      for (const [id, pts] of [['hibana', 10], ['yamori', 20], ['gallowmane', 25], ['kumotori', 40]] as const) for (let s = 0; s < 12; s++) {
        let p = player(id, pts, { cups: { entered: s, won: 0 }, cash: 1e6 });
        const B = quickPurse(carPerf(p.cars[0]).rating);
        p = joinCup(p).profile;
        while (cupOpen(p)) { const setup = cupSetup(p.cup!); p = applyResult(p, setup, drive(setup, p, who, s * 31 + p.cup!.round + pts)); races++; }
        if (p.cup!.state === 'won') won++;
        money += (p.cash - 1e6) / B; n++;
      }
      const title = won / n, per = money / races;
      if (name === 'BEGINNER') { expect(title).toBeLessThan(0.25); expect(per).toBeGreaterThan(0.2); expect(per).toBeLessThan(1.3); }
      if (name === 'AVERAGE') { expect(title).toBeGreaterThan(0.15); expect(title).toBeLessThan(0.5); }
      if (name === 'GOOD') expect(title).toBeGreaterThan(0.3);
      expect(per, name).toBeLessThan(2.4);
    }
    expect(quickRaces(player(), 1)).toHaveLength(3);
  });
});
