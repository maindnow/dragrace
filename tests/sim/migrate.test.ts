import { describe, expect, it } from 'vitest';
import save from './save-1.3.1.json';
import {
  CAREER, applyResult, applyVisual, autoTune, buyCar, buyUpgrade, careerRaces, careerSetup, claimDaily, joinCup, markSeen, migrateProfile, newProfile, newestSave, nextCareerRace, packSave,
  quickRaces, setTune,
} from '../../src/sim';
import type { Profile, RaceSetup } from '../../src/core/types';
import { GOOD, drive } from './people';

// written by version 1.3.1 itself: two cars, 14 races, 11 of them won in the career, tuned by hand
type Obj = Record<string, unknown>;
describe('saves of 1.3.1 and older', () => {
  const p = migrateProfile(save)!;

  it('keep every field they had', () => {
    const { cars, rev, stake, season, ...rest } = save as unknown as Obj & { cars: Obj[] };
    expect([typeof rev, typeof stake, typeof season]).toEqual(['number', 'number', 'object']);
    for (const [k, v] of Object.entries(rest)) expect((p as unknown as Obj)[k], k).toEqual(v);
    expect(p.season).toMatchObject({ n: 1 });
    cars.forEach((c, i) => {
      const { visual, ...own } = c;
      expect(p.cars[i]).toMatchObject(own);
      expect(p.cars[i].visual).toEqual({ ...(visual as Obj), rust: 0 });
    });
  });
  it('get sensible values for what is new, and races won stay won', () => {
    expect(p).toMatchObject({ cup: null, cups: { entered: 0, won: 0 }, barn: null, seen: [] });
    expect(p.met).toEqual(save.careerDone);
    expect(p.careerDone).toEqual(save.careerDone);
    expect(nextCareerRace(p)!.id).toBe(CAREER[save.careerDone.length].id);
    // best times count for the classic distance only
    expect(p.cars[1].bestEt).toBe(save.cars[1].bestEt);
    expect(p.cars[1].bests).toBeUndefined();
    expect(p.stats.bests).toBeUndefined();
  });
  it('loading twice changes nothing', () => {
    const s = newestSave(JSON.stringify(save))!;
    expect(s.rev).toBe(42);
    expect(migrateProfile(JSON.parse(JSON.stringify(packSave(s))))).toEqual(s.profile);
  });
  it('a later season of 1.3.1 stays classic until the next one', () => {
    const late = migrateProfile({ ...save, careerDone: ['s2d1r1'], season: { n: 2, et: 9.1, wet: 10.2, purse: 9000 } })!;
    expect(late.season).toEqual({ n: 2, et: 9.1, wet: 10.2, purse: 9000 });
    expect(careerRaces(late).every(r => r.format === 'quarter')).toBe(true);
    expect(late.met).toEqual(['d1r1']);
  });
  it('the first saves, with the old car names and without a version, still load', () => {
    const old = migrateProfile({ cash: 4321, respectXp: 900, cars: [{ carId: 'skyra', upgrades: { engine: 2 }, bestEt: 11.5 }], active: 0, careerDone: ['d1r1'] })!;
    expect(old.cars[0]).toMatchObject({ carId: 'kumotori', bestEt: 11.5 });
    expect(old.cash).toBe(4321);
    expect(old.met).toEqual(['d1r1']);
  });
  it('a new profile survives the round trip', () => {
    expect(migrateProfile(JSON.parse(JSON.stringify(newProfile())))).toEqual(newProfile());
  });
  it('whatever happens in the game, loading gives back the very same text', () => {
    let p = buyCar({ ...newProfile(), cash: 90000 }, 'hibana').profile;
    const same = (q: Profile) => { p = q; const text = JSON.stringify(p); expect(JSON.stringify(migrateProfile(JSON.parse(text)))).toBe(text); };
    const go = (s: RaceSetup, seed: number) => same(applyResult(p, s, drive(s, p, GOOD, seed)));
    same(p);
    go(careerSetup('d1r1'), 1);
    same(buyUpgrade(p, 0, 'nitro').profile);
    same(setTune(p, 0, autoTune(p.cars[0])).profile);
    same(applyVisual(p, 0, { ...p.cars[0].visual, plate: 'BE 1' }).profile);
    for (const [i, format] of (['quarter', 'sprint', 'roll', 'handicap', 'kilometre'] as const).entries()) go(quickRaces(p, i, { format })[1].setup, i);
    same(claimDaily(p, '2027-01-01').profile);
    same(joinCup(markSeen(p, 'info:cup')).profile);
  });
});
