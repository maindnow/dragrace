import { describe, expect, it, vi } from 'vitest';
import { MISSIONS, autoTune, buildUpgrades, careerSetup, cupSetup, joinCup, makeOwnedCar, missionDone, missionOffers, quickRaces } from '../../src/sim';
import type { CarId, MissionId, Profile } from '../../src/core/types';
import type { RaceFacts } from '../../src/sim';
import { AVERAGE, GOOD, drive, garage, type Person } from './people';

// simulated races: slow on a busy machine
vi.setConfig({ testTimeout: 300000 });

const IDS = Object.keys(MISSIONS) as MissionId[];
const builds = ([['stormjaw', 10], ['yamori', 20], ['gallowmane', 25], ['kumotori', 40]] as [CarId, number][]).map(([id, n]) => { const c = makeOwnedCar(id, buildUpgrades(n)); c.tune = autoTune(c); return c; });
const facts: RaceFacts = { win: true, margin: 1, perfect: 1, shifts: 3, spin: 0.5, nitro: 1, grade: 'good', reaction: 0.5, trap: 200, rivalTrap: 190, behind: false };

describe('missions', () => {
  it('each one looks at exactly what it says, and nothing counts without the win', () => {
    const met: Record<MissionId, Partial<RaceFacts>> = {
      noNitro: { nitro: 0 }, allPerfect: { perfect: 3 }, close: { margin: 0.19 }, noSpin: { spin: 0 }, slowTrap: { rivalTrap: 201 }, launch: { grade: 'perfect' }, comeback: { behind: true }, reaction: { reaction: 0.34 },
    };
    for (const id of IDS) {
      expect(missionDone(id, facts), id).toBe(false);
      expect(missionDone(id, { ...facts, ...met[id] }), id).toBe(true);
      expect(missionDone(id, { ...facts, ...met[id], win: false }), id).toBe(false);
      for (const other of IDS) if (other !== id) expect(missionDone(other, { ...facts, ...met[id] }), `${id} ${other}`).toBe(false);
    }
    expect(missionDone('reaction', { ...facts, reaction: -0.1 })).toBe(false);
  });
  it('three different offers that stay until the next race is over', () => {
    const p: Profile = garage(builds[1]), s = careerSetup('d1r1'), a = missionOffers(p, s, builds[1]);
    expect(new Set(a).size).toBe(3);
    expect(missionOffers(p, s, builds[1])).toEqual(a);
    const seen = new Set<string>();
    for (let n = 0; n < 30; n++) for (const id of missionOffers({ ...p, stats: { ...p.stats, races: n } }, s, builds[1])) seen.add(id);
    expect(seen.size).toBe(IDS.length);
  });
  it('only what can be done is offered, and never in a tournament', () => {
    const bare = makeOwnedCar('hibana'), p = garage(bare), q = (format: 'roll' | 'handicap') => quickRaces(p, 1, { format })[1].setup;
    for (let n = 0; n < 40; n++) {
      const at = { ...p, stats: { ...p.stats, races: n } };
      expect(missionOffers(at, q('roll'), bare)).not.toContain('noNitro');
      expect(missionOffers(at, q('roll'), bare)).not.toContain('noSpin');
      expect(missionOffers(at, q('handicap'), bare)).not.toContain('comeback');
    }
    expect(missionOffers(p, cupSetup(joinCup({ ...p, cash: 1e5 }).profile.cup!), bare)).toEqual([]);
  });
  it('done pays the share of the purse, missed pays the normal purse', () => {
    const c = builds[1], p = garage(c), base = quickRaces(p, 2)[0].setup, pay = (mission?: MissionId) => drive({ ...base, mission }, p, GOOD, 3);
    const plain = pay(), ok = pay('noNitro'), missed = pay('comeback');
    expect(ok.mission).toEqual({ id: 'noNitro', ok: true });
    expect(ok.bonuses.find(b => b.id === 'mission')!.cash).toBe(Math.round(base.purse * MISSIONS.noNitro.pay));
    expect(missed.mission?.ok).toBe(false);
    expect(missed.bonuses.some(b => b.id === 'mission')).toBe(false);
    expect(plain.mission).toBeUndefined();
  });
  it('a mission is worth a try but never a living: nobody earns half as much again with one', () => {
    const money = (who: Person, mission?: MissionId) => {
      let sum = 0, n = 0;
      for (const c of builds) for (let s = 1; s <= 10; s++) { const setup = { ...quickRaces(garage(c), s)[1].setup, mission }; sum += drive(setup, garage(c), who, s).cash / setup.purse; n++; }
      return sum / n;
    };
    for (const who of [AVERAGE, GOOD]) {
      const plain = money(who), all = IDS.map(id => money(who, id) / plain);
      expect(Math.max(...all)).toBeLessThan(1.35);
      expect(all.filter(x => x > 1).length).toBeGreaterThanOrEqual(6);
    }
  });
});
