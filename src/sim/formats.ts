/** Race formats, weather and what opens up when. Everything that depends on the distance of a race goes through here. */
import { RACE_DISTANCE, RACE_FORMATS, TRACK_IDS } from '../core/types';
import type { Bests, OwnedCar, Profile, RaceFormat, TrackId, Weather } from '../core/types';

export const isWet = (w: Weather): boolean => w === 'rain';
/** `u` and `v` are two random numbers; the share of rain is given, a third of the dry nights is foggy or grey */
export const pickWeather = (u: number, v: number, rain: number): Weather => (u < rain ? 'rain' : v < 0.17 ? 'fog' : v < 0.34 ? 'dawn' : 'clear');
export const pickTrack = (u: number): TrackId => TRACK_IDS[Math.min(TRACK_IDS.length - 1, Math.floor(u * TRACK_IDS.length))];

/** best time of a car or a player over one format; the classic 402 m have their own field since version 1 */
export const bestOf = (x: { bestEt: number | null; bests?: Bests }, f: RaceFormat): number | null => (f === 'quarter' ? x.bestEt : x.bests?.[f] ?? null);
export function withBest<T extends { bestEt: number | null; bests?: Bests }>(x: T, f: RaceFormat, et: number): T {
  const old = bestOf(x, f);
  if (old !== null && old <= et) return x;
  return f === 'quarter' ? { ...x, bestEt: et } : { ...x, bests: { ...x.bests, [f]: et } };
}

/** whole metres as the player knows them: 201, 402, 1000 */
export const metres = (f: RaceFormat): number => Math.floor(RACE_DISTANCE[f]);

/* ── one new thing at a time: races (without time trials) until something shows up in the menus ── */
export const UNLOCKS = { setup: 3, mission: 4, roll: 5, cup: 6, handicap: 7, barn: 8, kilometre: 9 } as const;
export const unlocked = (p: Profile, what: keyof typeof UNLOCKS): boolean => p.stats.races >= UNLOCKS[what];
/** formats the player may pick or be challenged to; a career race may introduce one earlier */
export const openFormats = (p: Profile): RaceFormat[] => RACE_FORMATS.filter(f =>
  f === 'quarter' || p.seen.includes(f) || (f === 'sprint' ? unlocked(p, 'setup') : unlocked(p, f)));

/** mostly the classic run, every now and then something else */
export function pickFormat(u: number, v: number, pool: RaceFormat[], share: number): RaceFormat {
  const other = pool.filter(f => f !== 'quarter');
  return u < share && other.length ? other[Math.min(other.length - 1, Math.floor(v * other.length))] : 'quarter';
}

export const workshopCar = (c: OwnedCar): boolean => !!c.restore && c.restore.done.length < 5;
