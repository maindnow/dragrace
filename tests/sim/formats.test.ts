import { describe, expect, it, vi } from 'vitest';
import { CITY_IDS, RACE_DISTANCE, RACE_FORMATS, ROLL_LEAD, ROLL_SPEED, SITE_IDS, TRACK_IDS, WEATHERS } from '../../src/core/types';
import type { OwnedCar, Profile, RaceFormat, RaceSetup, TrackId } from '../../src/core/types';
import {
  CAREER, RaceSim, UNLOCKS, applyResult, autoTune, bestOf, buildUpgrades, careerRaces, careerSetup, dailyRace, districtOf, formatEt, makeOwnedCar,
  metres, openFormats, openTracks, pickTrack, pickWeather, quickRaces, advanceSeason, withBest,
} from '../../src/sim';
import { CARS, input, race } from './helpers';
import { AVERAGE, BEGINNER, GOOD, garage, maxed, winRate } from './people';

// simulated races: slow on a busy machine
vi.setConfig({ testTimeout: 300000 });

const car = (id: Parameters<typeof makeOwnedCar>[0] = 'yamori', points = 20): OwnedCar => { const c = makeOwnedCar(id, buildUpgrades(points)); c.tune = autoTune(c); return c; };
const setup = (format: RaceFormat, seed = 1, c = car()): RaceSetup => quickRaces(garage(c), seed, { format, weather: 'clear', track: 'bern' })[1].setup;

describe('distances', () => {
  it('every format ends where it should, in a sensible time', () => {
    const et = {} as Record<RaceFormat, number>;
    for (const f of RACE_FORMATS) {
      const c = car(), { sim, result, events } = race(setup(f, 1, c), garage(c), 0.9);
      expect(sim.snapshot().cars[0].distance, f).toBeGreaterThanOrEqual(RACE_DISTANCE[f]);
      et[f] = result.et;
      expect(events.some(e => e.t === 'split' && e.mark === '1/4'), f).toBe(f !== 'sprint');
      expect(result.quarter > 0, f).toBe(f !== 'sprint');
      if (f === 'kilometre') { expect(result.quarter).toBeLessThan(result.et); expect(result.quarter).toBeGreaterThan(8); }
      // the forecast of the workshop is a little quicker than a good driver
      expect(result.et - formatEt(c, f, false), f).toBeGreaterThan(-0.05);
      expect(result.et - formatEt(c, f, false), f).toBeLessThan(0.8);
    }
    expect(et.sprint).toBeLessThan(et.roll);
    expect(et.roll).toBeLessThan(et.quarter);
    expect(et.quarter).toBeLessThan(et.kilometre);
    expect([metres('sprint'), metres('quarter'), metres('kilometre')]).toEqual([201, 402, 1000]);
  });
});

describe('rolling start', () => {
  const start = (over: Partial<RaceSetup> = {}) => new RaceSim({ ...setup('roll'), ...over }, car(), { seed: 1, assist: true, autoStage: true });
  const green = (sim: RaceSim) => { while (sim.snapshot().wait![0] > 0) sim.step(1 / 60, input()); };

  it('skips the warm-up and the clutch: both roll in side by side', () => {
    const sim = start(), a = sim.snapshot();
    expect(sim.rolling).toBe(true);
    expect(a.phase).toBe('stage');
    for (const c of a.cars) { expect(c!.distance).toBeCloseTo(-ROLL_LEAD, 0); expect(c!.speed).toBeCloseTo(ROLL_SPEED, 1); expect(c!.gear).toBeGreaterThan(0); }
    green(sim);
    const b = sim.snapshot();
    for (const c of b.cars) { expect(c!.speed).toBeCloseTo(ROLL_SPEED, 1); expect(Math.abs(c!.distance)).toBeLessThan(3); }
  });
  it('gas before the green is a false start, a pedal held since the menu is not', () => {
    const early = start();
    early.step(1 / 60, input());
    while (!early.done) early.step(1 / 60, input({ throttle: 1 }));
    expect(early.result(garage(car()))).toMatchObject({ foul: true, win: false, cash: 0 });
    const held = start();
    green(held);
    expect(held.snapshot().cars[0].launched).toBe(false);
  });
  it('the right gear is worth time', () => {
    const run = (shifts: number) => {
      const sim = start({ rival: null, mode: 'timetrial' });
      let n = 0;
      for (let i = 0; i < 3000 && !sim.done; i++) {
        const s = sim.snapshot();
        sim.step(1 / 60, s.wait![0] > 0 ? input({ shiftDown: shifts < 0 && n-- > shifts, shiftUp: shifts > 0 && n++ < shifts && i % 20 === 0 }) : { ...sim.aiInput(0.95), throttle: 1 });
      }
      return sim.result(garage(car())).et;
    };
    const good = Math.min(run(-1), run(0));
    expect(run(1)).toBeGreaterThan(good + 0.1);
  });
});

describe('handicap', () => {
  it('a false start does not draw another opponent', () => {
    const c = car(), s = setup('handicap', 3, c), rt = (seed: number, rivalSeed?: number) => {
      const sim = new RaceSim(s, c, { seed, rivalSeed, assist: true, autoStage: true });
      let green = -1, t = 0;
      for (let i = 0; i < 60 * 60; i++) {
        sim.step(1 / 60, sim.aiInput(0.5)); t += 1 / 60;
        const snap = sim.snapshot();
        if (green < 0 && snap.wait && snap.wait[1] <= 0) green = t;
        if (green >= 0 && snap.cars[1]?.launched) return Math.round((t - green) * 60);
      }
      return -1;
    };
    const first = rt(11);
    expect(first).toBeGreaterThanOrEqual(0);
    for (const again of [12, 13, 14, 15, 16]) expect(Math.abs(rt(again, 11) - first)).toBeLessThanOrEqual(1);
    expect(new Set([12, 13, 14, 15, 16, 17].map(x => rt(x))).size).toBeGreaterThan(1);
  });
  it('the slower car leaves first, by what the two would drive apart, and the tree works per lane', () => {
    for (const seed of [1, 2, 3, 4]) {
      const c = car(), s = setup('handicap', seed, c), sim = new RaceSim(s, c, { seed, assist: true, autoStage: true });
      const gap = formatEt(c, 'handicap', false) - formatEt(s.rival!.car, 'handicap', false);
      expect(sim.headStart(0) - sim.headStart(1)).toBeCloseTo(-gap, 1);
      expect(Math.min(sim.headStart(0), sim.headStart(1))).toBe(0);
      const at: Record<number, number> = {};
      for (let i = 0; i < 3000 && !sim.done; i++) for (const e of sim.step(1 / 60, sim.aiInput(0.8))) if (e.t === 'tree' && e.light === 'green') at[e.lane === 'both' ? 9 : e.lane] = sim.snapshot().time;
      if (Math.abs(gap) > 0.1) expect(Math.abs(at[0] - at[1])).toBeCloseTo(Math.abs(gap), 1);
    }
  });
  it('the clock of the waiting car only counts once the tree runs', () => {
    const c = car(), sim = new RaceSim(setup('handicap', 1, c), c, { seed: 1, assist: true, autoStage: true });
    expect(sim.snapshot().phase).toBe('burnout');
    expect(Math.min(...sim.snapshot().wait!)).toBeGreaterThan(30);
  });
  it('the margin is the gap at the line, and the driver decides instead of the car', () => {
    const c = car(), s = setup('handicap', 1, c);
    const r = race(s, garage(c), 0.95).result;
    expect(r.margin!).toBeLessThan(1.2);
    const slow = { ...setup('handicap', 1, c), rival: { ...s.rival!, car: makeOwnedCar('hibana') } }, fast = { ...slow, rival: { ...s.rival!, car: maxed('amagumo').cars[0] } };
    const [a, b] = [slow, fast].map(x => winRate(x, garage(c), AVERAGE, 60));
    expect(Math.abs(a - b)).toBeLessThan(0.35);
  });
});

describe('best times', () => {
  it('402 m stay apart from everything else', () => {
    const c = car();
    let p = garage(c);
    const s = setup('sprint', 1, c), r = race(s, p, 0.9).result;
    p = applyResult(p, s, r);
    expect(p.cars[0].bestEt).toBeNull();
    expect(p.stats.bestEt).toBeNull();
    expect(p.cars[0].bests).toEqual({ sprint: r.et });
    expect(bestOf(p.stats, 'sprint')).toBe(r.et);
    const q = setup('quarter', 1, c), rq = race(q, p, 0.9).result;
    p = applyResult(p, q, rq);
    expect(p.cars[0].bestEt).toBe(rq.et);
    expect(p.cars[0].bests).toEqual({ sprint: r.et });
    expect(withBest(p.stats, 'sprint', 99)).toBe(p.stats);
  });
});

describe('career and menus', () => {
  it('8 of 25 written races are driven differently, at most 2 per city, bosses never', () => {
    const other = CAREER.filter(r => r.format !== 'quarter');
    expect(other).toHaveLength(8);
    for (let d = 1; d <= 5; d++) expect(other.filter(r => r.district === d).length).toBeLessThanOrEqual(2);
    for (const r of CAREER.filter(x => x.boss)) expect(r).toMatchObject({ format: 'quarter', weather: 'clear' });
    for (const f of RACE_FORMATS) expect(CAREER.some(r => r.format === f), f).toBe(true);
    for (const r of CAREER) expect(r.wet).toBe(r.weather === 'rain');
  });
  it('the written career has as many wet races as before and all four kinds of weather', () => {
    expect(CAREER.filter(r => r.wet)).toHaveLength(8);
    for (const w of WEATHERS) expect(CAREER.some(r => r.weather === w), w).toBe(true);
  });
  it('later seasons mix formats, keep the bosses classic and the rain share', () => {
    let wet = 0, n = 0;
    for (let i = 2; i < 14; i++) {
      const p = { ...advanceSeason({ ...maxed('kumotori'), careerDone: CAREER.map(r => r.id) }) };
      const races = careerRaces({ ...p, season: { ...p.season, n: i } });
      for (const r of races) { n++; wet += r.wet ? 1 : 0; if (r.boss) expect(r.format).toBe('quarter'); }
      const other = races.filter(r => r.format !== 'quarter').length;
      expect(other).toBeGreaterThanOrEqual(6);
      expect(other).toBeLessThanOrEqual(10);
    }
    expect(wet / n).toBeGreaterThan(0.17);
    expect(wet / n).toBeLessThan(0.31);
  });
  it('a season begun before the formats existed stays as it was', () => {
    const p = advanceSeason({ ...maxed('kumotori'), careerDone: CAREER.map(r => r.id) });
    const { by: _, ...season } = p.season;
    expect(careerRaces({ ...p, season }).every(r => r.format === 'quarter' && (r.weather === 'rain' || r.weather === 'clear'))).toBe(true);
  });
  it('new formats open one by one within ten races', () => {
    const at = (races: number) => openFormats({ ...garage(car()), stats: { ...garage(car()).stats, races } });
    expect(at(0)).toEqual(['quarter']);
    let last = 1;
    for (let n = 0; n <= 10; n++) { expect(at(n).length - last).toBeLessThanOrEqual(1); last = at(n).length; }
    expect(at(10)).toHaveLength(RACE_FORMATS.length);
    expect(new Set(Object.values(UNLOCKS)).size).toBe(Object.values(UNLOCKS).length);
    const { airfield, tunnel, ...rest } = UNLOCKS; expect(Math.max(...Object.values(rest))).toBeLessThan(10); expect(Math.max(airfield, tunnel)).toBeLessThan(15);
  });
  it('whoever picks gets what was picked; new players get the classic', () => {
    for (const f of RACE_FORMATS) for (const w of WEATHERS) for (const q of quickRaces(garage(car()), 3, { format: f, weather: w, track: 'zurich' }))
      expect(q.setup).toMatchObject({ format: f, weather: w, wet: w === 'rain', track: 'zurich' });
    for (let s = 0; s < 30; s++) expect(quickRaces(garage(car()), s).every(q => q.setup.format === 'quarter')).toBe(true);
  });
  it('fog and dawn drive like dry', () => {
    const c = car(), s = setup('quarter', 1, c), et = (weather: RaceSetup['weather']) => race({ ...s, weather, wet: weather === 'rain' }, garage(c), 0.9).result.et;
    expect(et('fog')).toBe(et('clear'));
    expect(et('dawn')).toBe(et('clear'));
    expect(et('rain')).toBeGreaterThan(et('clear'));
  });
  it('rain keeps its share when weather is drawn', () => {
    let rain = 0;
    for (let i = 0; i < 1000; i++) if (pickWeather(i / 1000, (i * 7 % 1000) / 1000, 0.3) === 'rain') rain++;
    expect(rain).toBe(300);
  });
  it('tunnel and airfield come after a few races, then each track is drawn equally often', () => {
    const at = (races: number, seen: string[] = []): Profile => ({ ...garage(car()), seen, stats: { ...garage(car()).stats, races } });
    expect(openTracks(at(0))).toEqual(CITY_IDS);
    expect(openTracks(at(UNLOCKS.airfield))).toEqual([...CITY_IDS, 'airfield']);
    expect(openTracks(at(UNLOCKS.tunnel))).toEqual(TRACK_IDS);
    const count = (open: TrackId[]) => { const n: Record<string, number> = {}; for (let i = 0; i < 7000; i++) { const t = pickTrack(i / 7000, open); n[t] = (n[t] ?? 0) + 1; } return n; };
    expect(Object.keys(count(CITY_IDS)).sort()).toEqual([...CITY_IDS].sort());
    const all = count(TRACK_IDS); for (const t of TRACK_IDS) expect(Math.abs(all[t] - 1000), t).toBeLessThan(30);
    for (const [races, sites] of [[UNLOCKS.airfield - 1, []], [40, [...SITE_IDS]]] as const) {
      const used = new Set<TrackId>(), p = at(races);
      for (let s = 0; s < 120; s++) { for (const q of quickRaces(p, s)) used.add(q.setup.track); used.add(dailyRace(p, `2027-0${1 + s % 9}-${10 + s % 19}`).setup.track); }
      expect([...used].filter(t => (SITE_IDS as TrackId[]).includes(t)).sort()).toEqual([...sites].sort());
    }
    for (const t of SITE_IDS) { expect(districtOf(t, 3)).toBeGreaterThanOrEqual(1); expect(districtOf(t, 3)).toBeLessThanOrEqual(5); for (const f of RACE_FORMATS) expect(race({ ...setup(f), track: t }, at(20), 0.8).result.et).toBeGreaterThan(4); }
  });
});

describe('fairness of every format', () => {
  for (const f of RACE_FORMATS) it(`${f}: easy is easy, medium is fair, hard is hard; whoever drives better wins more`, () => {
    const rate = (who: typeof AVERAGE, offer: number) => {
      let sum = 0, n = 0;
      for (const [id, pts] of [['hibana', 8], ['yamori', 20], ['gallowmane', 25], ['kumotori', 40]] as const) for (const seed of [1, 2, 3]) {
        const c = car(id, pts); sum += winRate(quickRaces(garage(c), seed, { format: f, weather: 'clear', track: 'bern' })[offer].setup, garage(c), who, 12); n++;
      }
      return sum / n;
    };
    const [b, a, g] = [BEGINNER, AVERAGE, GOOD].map(w => rate(w, 1));
    expect(rate(BEGINNER, 0)).toBeGreaterThan(0.75);
    expect(b).toBeGreaterThan(0.4); expect(b).toBeLessThan(0.92);
    expect(a).toBeGreaterThan(0.75);
    expect(g).toBeGreaterThanOrEqual(a - 0.03); expect(a).toBeGreaterThanOrEqual(b);
    const hard = rate(AVERAGE, 2);
    expect(hard).toBeGreaterThan(0.05); expect(hard).toBeLessThan(0.5);
  });
  it('every car can be raced over every format', () => {
    for (const id of CARS) for (const f of RACE_FORMATS) expect(Number.isFinite(formatEt(makeOwnedCar(id), f, false)), `${id} ${f}`).toBe(true);
    expect(careerSetup('d2r1').format).toBe('roll');
  });
});
