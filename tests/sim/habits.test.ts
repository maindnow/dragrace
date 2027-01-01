import { describe, expect, it, vi } from 'vitest';
import { CAREER, HABIT_IDS, JUMP_CHANCE, RaceSim, activeHabit, buildUpgrades, careerSetup, generateRival, makeOwnedCar, makeRng } from '../../src/sim';
import type { CarId, CarState, HabitId, RaceSetup, ShiftGrade } from '../../src/core/types';
import { input } from './helpers';

// simulated races: slow on a busy machine
vi.setConfig({ testTimeout: 300000 });

const CARS: CarId[] = ['stormjaw', 'kagero', 'yamori', 'kumotori', 'vexhammer'];
/** both drive the same car, so either may lead */
const setup = (id: CarId, habit: HabitId | undefined, wet = false, skill = 0.6): RaceSetup => {
  const car = makeOwnedCar(id, buildUpgrades(20));
  return { mode: 'quick', track: 'bern', wet, weather: wet ? 'rain' : 'clear', format: 'quarter', purse: 1, bet: 0, pinkSlip: false,
    rival: { ...generateRival(makeRng(1), 12, skill, 'hibana', 1), car, habit, skill } };
};
interface Seen { total: number; foul: boolean; reaction: number; shifts: ShiftGrade[]; nitroAt: number | null; lift: number; early: number }
/** `player`: how the other car is driven; 'none' stays at the line */
function watch(s: RaceSetup, seed: number, player: number | 'none' = 0.6): Seen {
  const sim = new RaceSim(s, s.rival!.car, { seed, assist: true, autoStage: true }), out: Seen = { total: 0, foul: false, reaction: 0, shifts: [], nitroAt: null, lift: 1, early: 0 };
  let r: CarState | null = null;
  for (let i = 0; i < 6000 && !r?.finished && !sim.done; i++) {
    const s0 = sim.snapshot();
    for (const e of sim.step(1 / 60, player === 'none' && s0.phase === 'race' ? input() : sim.aiInput(player === 'none' ? 0.6 : player))) {
      if (!('lane' in e) || e.lane !== 1) continue;
      if (e.t === 'launch') { out.reaction = e.reaction; out.foul = e.reaction < 0; }
      if (e.t === 'shift') out.shifts.push(e.grade);
      if (e.t === 'nitro' && e.on) out.nitroAt ??= r?.distance ?? 0;
      if (e.t === 'finish') out.total = e.et + out.reaction;
    }
    r = sim.snapshot().cars[1];
    if (r && r.distance > 300 && !r.shifting && !r.finished) out.lift = Math.min(out.lift, r.throttle);
  }
  return out;
}
const many = (habit: HabitId | undefined, wet = false, runs = 12, player?: number | 'none') => CARS.flatMap(id => Array.from({ length: runs }, (_, i) => watch(setup(id, habit, wet), i + 1, player)));
const mean = (v: number[]) => v.reduce((a, b) => a + b, 0) / v.length;
const time = (v: Seen[]) => mean(v.filter(x => !x.foul).map(x => x.total));

describe('habits are driven, not only written', () => {
  it('the hothead fires the nitro at once and lifts near the line, the saver waits for the end', () => {
    const hot = many('hothead', false, 6), none = many(undefined, false, 6), saver = many('saver', false, 6);
    const at = (v: Seen[]) => mean(v.map(x => x.nitroAt ?? 402));
    expect(at(hot)).toBeLessThan(at(none));
    expect(at(saver)).toBeGreaterThan(at(none) + 50);
    expect(mean(hot.map(x => x.lift))).toBeLessThan(0.97);
    expect(mean(hot.map(x => x.lift))).toBeLessThan(mean(none.map(x => x.lift)) - 0.03);
  });
  it('the jumpy one is quicker on the button, and false starts stay rare', () => {
    const jumpy = CARS.flatMap(id => Array.from({ length: 80 }, (_, i) => watch(setup(id, 'jumpy'), i + 1, 'none')));
    const fouls = jumpy.filter(x => x.foul).length / jumpy.length;
    expect(fouls).toBeGreaterThan(0.01);
    expect(fouls).toBeLessThan(JUMP_CHANCE * 1.8);
    expect(mean(jumpy.filter(x => !x.foul).map(x => x.reaction))).toBeLessThan(mean(many(undefined).map(x => x.reaction)) - 0.05);
    for (const h of HABIT_IDS) if (h !== 'jumpy') expect(many(h, h === 'rainshy', 8).some(x => x.foul), h).toBe(false);
  });
  it('the nervous one misses a shift only when somebody else leads', () => {
    const missed = (v: Seen[]) => mean(v.map(x => x.shifts.filter(g => g === 'late' || g === 'limiter' || g === 'early').length));
    expect(missed(many('nervy', false, 8, 1))).toBeGreaterThan(missed(many('nervy', false, 8, 'none')) + 0.3);
  });
  it('the slow starter shifts perfectly', () => {
    const perfect = (v: Seen[]) => { const all = v.flatMap(x => x.shifts); return all.filter(g => g === 'perfect').length / all.length; };
    expect(perfect(many('slowpoke', false, 8))).toBeGreaterThan(perfect(many(undefined, false, 8)) + 0.1);
  });
  it('a habit shows only where it can', () => {
    const r = setup('yamori', 'rainshy').rival!;
    expect(activeHabit(r, false)).toBeUndefined();
    expect(activeHabit(r, true)).toBe('rainshy');
    expect(activeHabit({ ...r, habit: 'saver', car: makeOwnedCar('yamori') }, false)).toBeUndefined();
  });
});

describe('habits are fair', () => {
  it('a rival with a habit is as strong on average as one without', () => {
    for (const wet of [false, true]) {
      const base = time(many(undefined, wet, 16));
      for (const h of HABIT_IDS) if (h !== 'rainshy' || wet) expect(Math.abs(time(many(h, wet, 16)) - base), `${h} ${wet ? 'wet' : 'dry'}`).toBeLessThan(0.1);
    }
  });
  it('every named rival has one, and every habit occurs', () => {
    for (const r of CAREER) { expect(r.rival.habit, r.id).toBeTruthy(); expect(r.rival.who).toBe(r.id); }
    for (const h of HABIT_IDS) expect(CAREER.some(r => r.rival.habit === h), h).toBe(true);
    // whoever fears the rain has to meet some
    for (const r of CAREER) if (r.rival.habit === 'rainshy') expect(r.wet, r.id).toBe(true);
    expect(careerSetup('d1r1').rival!.habit).toBeTruthy();
  });
});
