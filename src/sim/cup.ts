/**
 * Knock-out tournament: eight drivers, three rounds, one car that stays as it was entered. Everybody but the player is a rival from the
 * league and follows from the seed, and so do the other pairings. The state is a few numbers in the profile, so it survives closing the app.
 */
import type { Cup, Profile, RaceSetup, Rival } from '../core/types';
import { CAREER, CAREER_140, FORMAT_RULE, formatSkill, generateRival, quickPurse, rebuildCar, rivalTarget, districtOf } from './career';
import { isWet, openFormats, openTracks, pickFormat, pickTrack, pickWeather } from './formats';
import { carPerf, formatEt } from './tuning';
import { hashString, makeRng } from './rng';

const round = (v: number, to: number): number => Math.round(v / to) * to;
export const CUP_ROUNDS = 3;
/** in purses of a medium quick race: what it costs to enter, and what each won round pays */
export const CUP_FEE = 0.9;
export const CUP_PRIZES = [0.9, 1.6, 3.6];
/** seven rivals by place in the bracket (the player is place 0): seconds over 402 m against the player's car, and skill */
const FIELD: [offset: number, skill: number][] = [[0.42, 0.48], [0.26, 0.52], [0.34, 0.5], [0.14, 0.6], [0.3, 0.5], [0.22, 0.55], [0.18, 0.56]];

export type CupOffer = Pick<Cup, 'seed' | 'track' | 'weather' | 'format' | 'fee' | 'purse'>;
/** the next tournament; it stays the same until the player enters, so there is nothing to gain from looking again */
export function cupOffer(p: Profile): CupOffer {
  const seed = 1 + p.cups.entered, rng = makeRng(hashString(`cup:${seed}`)), car = p.cars[p.active];
  const weather = pickWeather(rng(), rng(), 0.2), track = pickTrack(rng(), openTracks(p));
  const format = pickFormat(rng(), rng(), openFormats(p), isWet(weather) ? 0 : 0.5), purse = quickPurse(car ? carPerf(car).rating : 100);
  return { seed, track, weather, format, purse, fee: round(purse * CUP_FEE, 50) };
}
export const cupPrize = (c: Pick<Cup, 'purse' | 'format'>, n: number): number => round(c.purse * CUP_PRIZES[n] * FORMAT_RULE[c.format].pay, 50);
export const cupStage = (c: Cup): string => `cup:${c.seed}:${c.round}`;
export const cupOpen = (p: Profile): boolean => p.cup?.state === 'open';

/** books the entry; profile.ts has the rule for the money */
export function enterCup(p: Profile, offer: CupOffer): Profile {
  const car = structuredClone(p.cars[p.active]);
  return {
    ...p, cash: p.cash - offer.fee, cups: { ...p.cups, entered: p.cups.entered + 1 },
    cup: { ...offer, car, et: Math.round(formatEt(car, offer.format, isWet(offer.weather)) * 1000) / 1000, round: 0, state: 'open', v: 2 },
  };
}

/** after a tournament race, or after one that was left: on to the next round, or out */
export function updateCup(p: Profile, stage: string, win: boolean): Profile {
  const c = p.cup;
  if (!c || c.state !== 'open' || cupStage(c) !== stage) return p;
  if (!win) return { ...p, cup: { ...c, state: 'lost' } };
  return c.round < CUP_ROUNDS - 1 ? { ...p, cup: { ...c, round: c.round + 1 } }
    : { ...p, cup: { ...c, state: 'won' }, cups: { ...p.cups, won: p.cups.won + 1 } };
}

/* ── the field ── */
let cache: { key: string; field: Rival[] } | null = null;
/** seven rivals of the league, each with the car they are known for as long as it can be built to the strength of their place */
export function cupField(c: Cup): Rival[] {
  const key = `${c.seed}/${c.et}/${c.format}/${c.weather}/${c.v ?? 1}`;
  if (cache?.key === key) return cache.field;
  const rng = makeRng(hashString(`field:${c.seed}`)), wet = isWet(c.weather), pool = c.v ? [...CAREER] : [...CAREER_140];
  for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
  // some names come back with a second car (Big Reto 2.0); one is enough
  const names = new Set<string>();
  const field = FIELD.map(([offset, skill], i): Rival => {
    const target = rivalTarget(c.et, offset, c.format, rng());
    let at = pool.findIndex(r => !names.has(r.rival.name.replace(' 2.0', '')) && !!rebuildCar(r.rival.car, target, c.format, wet));
    if (at < 0) at = pool.findIndex(r => !names.has(r.rival.name.replace(' 2.0', '')));
    const { rival } = pool.splice(at, 1)[0];
    names.add(rival.name.replace(' 2.0', ''));
    const car = rebuildCar(rival.car, target, c.format, wet)
      ?? generateRival(makeRng(c.seed * 31 + i), target, skill, rival.car.carId, districtOf(c.track, c.seed), { wet, builds: true, format: c.format }).car;
    return { ...rival, id: `cup-${i}`, car, boss: false, skill: formatSkill(skill, c.format) };
  });
  cache = { key, field };
  return field;
}

/** a pairing of the bracket; places are 0 (player) to 7. `times`: reaction and run together, only for races without the player */
export interface Pairing { a: number; b: number; times: [number, number] | null; winner: number | null }
/** the whole bracket as far as it is decided; every round is driven at the same time as the player's race */
export function cupBracket(c: Cup): Pairing[][] {
  const field = cupField(c), wet = isWet(c.weather), rounds: Pairing[][] = [];
  const time = (place: number, n: number): number => {
    const r = field[place - 1], rng = makeRng(hashString(`run:${c.seed}:${n}:${place}`)), bad = 1 - r.skill;
    return Math.round((formatEt(r.car, c.format, wet) + 0.1 + bad * (0.45 + 0.5 * rng())) * 100) / 100;
  };
  let left = [0, 1, 2, 3, 4, 5, 6, 7];
  for (let n = 0; n < CUP_ROUNDS; n++) {
    const pairs: Pairing[] = [];
    for (let i = 0; i < left.length; i += 2) {
      const [a, b] = [left[i], left[i + 1]];
      if (a === 0) { pairs.push({ a, b, times: null, winner: n < c.round || c.state === 'won' ? 0 : c.state === 'lost' ? b : null }); continue; }
      const decided = n < c.round || c.state !== 'open';
      if (!decided) { pairs.push({ a, b, times: null, winner: null }); continue; }
      const times: [number, number] = [time(a, n), time(b, n)];
      // nobody wants to see a dead heat
      if (times[0] === times[1]) times[1] += 0.01;
      pairs.push({ a, b, times, winner: times[0] < times[1] ? a : b });
    }
    rounds.push(pairs);
    if (pairs.some(x => x.winner === null) || (c.state === 'lost' && n === c.round)) break;
    left = pairs.map(x => x.winner!);
  }
  return rounds;
}

/** place of the next opponent in the field */
export function cupRival(c: Cup): Rival {
  const pair = cupBracket(c)[c.round]?.[0];
  return cupField(c)[(pair?.b ?? 1) - 1];
}
export function cupSetup(c: Cup): RaceSetup {
  return {
    mode: 'cup', track: c.track, wet: isWet(c.weather), weather: c.weather, format: c.format, rival: cupRival(c),
    purse: cupPrize(c, c.round), bet: 0, pinkSlip: false, stageId: cupStage(c),
  };
}
