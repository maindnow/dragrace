import { describe, expect, it } from 'vitest';
import {
  CAREER, DAILY_REWARDS, DISTRICTS, PAINTS, SAVE_KEY, START_CASH, applyVisual, autoTune, buyCar, buyUpgrade, careerUnlocked, claimDaily, dailyRace,
  defaultTune, defaultVisual, formatChf, levelForXp, loadProfile, newProfile, quickRaces, saveProfile, sellCar, setTune, visualCost, withBet, xpForLevel,
} from '../../src/sim';
import type { StorageAdapter } from '../../src/sim';

const memory = (): StorageAdapter & { data: Map<string, string> } => {
  const data = new Map<string, string>();
  return { data, getItem: k => data.get(k) ?? null, setItem: (k, v) => void data.set(k, v) };
};

describe('fine tune after buying parts', () => {
  const rich = () => buyCar({ ...newProfile(), cash: 1e6 }, 'hibana').profile;
  const tuneOf = (p: ReturnType<typeof rich>) => p.cars[0].tune;

  it('is re-optimised automatically until the player tunes by hand', () => {
    let p = buyUpgrade(rich(), 0, 'engine').profile;
    expect(tuneOf(p)).toEqual(autoTune(p.cars[0]));
    expect(p.cars[0].tuneManual).toBe(false);
    p = setTune(p, 0, { ...tuneOf(p), tirePressure: 2.3 }).profile;
    expect(p.cars[0].tuneManual).toBe(true);
    p = buyUpgrade(p, 0, 'tires').profile;
    expect(tuneOf(p).tirePressure).toBe(2.3);
  });

  it('"auto" hands it back to the workshop', () => {
    let p = setTune(rich(), 0, { ...tuneOf(rich()), tirePressure: 2.3 }).profile;
    p = setTune(p, 0, autoTune(p.cars[0])).profile;
    expect(p.cars[0].tuneManual).toBe(false);
    p = buyUpgrade(p, 0, 'tires').profile;
    expect(tuneOf(p)).toEqual(autoTune(p.cars[0]));
  });

  it('migrates old saves: only a tune the player changed counts as manual', () => {
    const load = (tirePressure: number) => {
      const store = memory(), p = rich();
      delete p.cars[0].tuneManual;
      p.cars[0].tune = { ...p.cars[0].tune, tirePressure };
      saveProfile(p, store);
      return loadProfile(store).cars[0];
    };
    expect(load(defaultTune('hibana').tirePressure).tuneManual).toBeUndefined();
    expect(load(2.35).tuneManual).toBe(true);
  });
});

describe('shop', () => {
  it('buys, upgrades, styles and sells without ever going negative', () => {
    let p = newProfile();
    expect(p.cash).toBe(START_CASH);
    expect(buyCar(p, 'amagumo')).toMatchObject({ ok: false, error: 'level' });
    p = buyCar(p, 'hibana').profile;
    expect(buyCar(p, 'hibana').error).toBe('owned');
    expect(sellCar(p, 0).error).toBe('lastCar');
    const up = buyUpgrade(p, 0, 'tires');
    expect(up.ok).toBe(true);
    expect(up.profile.cash).toBe(p.cash - up.cost);
    expect(p.cars[0].upgrades.tires).toBe(0); // reducers do not mutate
    const poor = { ...p, cash: 10 };
    expect(buyUpgrade(poor, 0, 'engine')).toMatchObject({ ok: false, error: 'cash', profile: poor });

    const look = defaultVisual('hibana');
    look.paint.color = PAINTS[4].hex;
    look.parts.spoiler = 2;
    const styled = applyVisual(p, 0, look);
    expect(styled.cost).toBe(visualCost(p.cars[0].visual, look));
    expect(styled.cost).toBeGreaterThan(0);
    expect(applyVisual(styled.profile, 0, look).cost).toBe(0);
    expect(applyVisual(p, 0, defaultVisual('kagero')).error).toBe('invalid');

    const tuned = setTune(p, 0, { finalDrive: 99, gears: [NaN], tirePressure: -1, nitroShot: 2, boost: NaN }).profile.cars[0].tune;
    expect(tuned).toEqual({ finalDrive: 1.25, gears: [1, 1, 1, 1, 1, 1], tirePressure: 0.9, nitroShot: 1, boost: 0.5 });
  });

  it('formats money the Swiss way', () => {
    expect(formatChf(12500)).toBe("CHF 12'500");
    expect(formatChf(1234567.4)).toBe("CHF 1'234'567");
    expect(formatChf(-500)).toBe('CHF -500');
    expect(formatChf(NaN)).toBe('CHF 0');
  });

  it('has a level curve', () => {
    for (let l = 1; l < 30; l++) {
      expect(levelForXp(xpForLevel(l))).toBe(l);
      expect(xpForLevel(l + 1)).toBeGreaterThan(xpForLevel(l));
    }
  });
});

describe('saving', () => {
  it('round-trips and survives broken data', () => {
    const s = memory();
    const p = buyCar(newProfile('en'), 'stormjaw').profile;
    saveProfile(p, s);
    expect(loadProfile(s)).toEqual(p);
    saveProfile({ ...p, cash: 123 }, s);
    s.data.set(SAVE_KEY, '{broken');
    expect(loadProfile(s)).toEqual(p); // backup copy
    expect(s.data.get(SAVE_KEY + '.corrupt')).toBe('{broken');
    s.data.clear();
    s.data.set(SAVE_KEY, '{"version":99,"cars":[]}');
    expect(loadProfile(s)).toEqual(newProfile());
  });

  it('migrates old saves and repairs bad values', () => {
    const s = memory();
    s.data.set(SAVE_KEY, JSON.stringify({ cash: -5, respectXp: 'x', active: 7, cars: [{ carId: 'hibana', upgrades: { engine: 99 } }, { carId: 'nope' }] }));
    const p = loadProfile(s);
    expect(p).toMatchObject({ version: 1, cash: 0, respectXp: 0, level: 1, active: 0 });
    expect(p.cars).toHaveLength(1);
    expect(p.cars[0].upgrades.engine).toBe(5);
  });

  it('keeps the cars of saves with the names used before 1.2.0', () => {
    const old = { civra: 'hibana', camaru: 'stormjaw', rz7: 'kagero', mustero: 'duskrider', lanza: 'yamori', charrok: 'gravelhorn', suprex: 'akatombo', skyra: 'kumotori', hellion: 'vexhammer', aventis: 'amagumo' };
    const s = memory();
    s.data.set(SAVE_KEY, JSON.stringify({ version: 1, cash: 500, active: 3, cars: Object.keys(old).map(carId => ({ carId, upgrades: { engine: 3 }, visual: { ...defaultVisual('hibana'), carId, plate: 'ZH 7' } })) }));
    const p = loadProfile(s);
    expect(p.cars.map(c => c.carId)).toEqual(Object.values(old));
    expect(p.cars.map(c => c.visual.carId)).toEqual(Object.values(old));
    expect(p.cars.every(c => c.upgrades.engine === 3 && c.visual.plate === 'ZH 7')).toBe(true);
    expect(p.active).toBe(3);
    s.data.set(SAVE_KEY, JSON.stringify({ version: 1, cars: [{ carId: 'toString' }] }));
    expect(loadProfile(s).cars).toHaveLength(0);
  });

  it('works without or with a failing storage', () => {
    const broken: StorageAdapter = { getItem: () => { throw new Error('blocked'); }, setItem: () => { throw new Error('full'); } };
    expect(loadProfile(broken)).toEqual(newProfile());
    expect(saveProfile(newProfile(), broken)).toBe(false);
    expect(loadProfile(null)).toEqual(newProfile());
  });
});

describe('daily and career', () => {
  it('counts a seven day streak', () => {
    let p = newProfile();
    for (let day = 1; day <= 8; day++) {
      const r = claimDaily(p, `2026-03-0${day}`);
      expect(r.reward).toBe(DAILY_REWARDS[(day - 1) % 7]);
      p = r.profile;
      expect(claimDaily(p, `2026-03-0${day}`).claimed).toBe(false);
    }
    expect(claimDaily(p, '2026-03-01').claimed).toBe(false);
    expect(claimDaily(p, '2026-03-20').streak).toBe(1);
    expect(claimDaily(p, 'junk').claimed).toBe(false);
  });

  it('has 25 races in five Swiss cities, one after the other', () => {
    expect(CAREER).toHaveLength(25);
    expect(DISTRICTS.map(d => d.track)).toEqual(['zurich', 'basel', 'bern', 'geneva', 'lausanne']);
    for (const r of CAREER) {
      expect(r.boss).toBe(r.index === 5);
      expect(r.rival.car.visual.plate).toMatch(/^(ZH|BS|BE|GE|VD) \d{5}$/);
      expect(JSON.stringify(r.rival)).not.toContain('ß');
    }
    expect(careerUnlocked(newProfile(), 'd1r1')).toBe(true);
    expect(careerUnlocked(newProfile(), 'd1r2')).toBe(false);
  });

  it('keeps the daily race fixed per date and limits bets to the cash', () => {
    const p = buyCar(newProfile(), 'hibana').profile;
    expect(dailyRace(p, '2026-12-30')).toEqual(dailyRace(p, '2026-12-30'));
    const offer = quickRaces(p, 5)[1];
    expect(withBet(offer.setup, 1e9, p.cash).bet).toBe(p.cash);
    expect(withBet(offer.setup, -5, p.cash).bet).toBe(0);
  });
});
