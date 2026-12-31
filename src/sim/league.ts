/**
 * What keeps the career going: a new season after every final, and challenges that turn up on the map after a race.
 * Both are stored as a few numbers in the profile; rivals are rebuilt from those, always the same way.
 */
import { CAR_IDS } from '../core/types';
import type { CarId, CarScene, Challenge, ChallengeKind, Lang, OwnedCar, Profile, RaceSetup, Rival } from '../core/types';
import { CAREER, DISTRICTS, generateRival, quickPurse, type CareerRace } from './career';
import { CAR_SPECS } from './cars';
import { carPerf, makeOwnedCar, wetEt } from './tuning';
import { canPinkSlip } from './profile';
import { clamp, hashString, makeRng } from './rng';

type L = Record<Lang, string>;
const round = (v: number, to: number): number => Math.round(v / to) * to;
const fastest = (p: Profile): OwnedCar => p.cars.map(c => ({ c, et: carPerf(c).et })).sort((a, b) => a.et - b.et)[0]?.c ?? makeOwnedCar('hibana');

/* ── seasons ── */
const TAUNTS: L[] = [
  { de: 'Neue Saison, neuer Motor. Schau genau hin.', en: 'New season, new engine. Watch closely.' },
  { de: 'Den Winter habe ich in der Garage verbracht.', en: 'I spent the winter in the garage.' },
  { de: 'Letztes Mal hattest du Glück mit der Ampel.', en: 'Last time you got lucky with the lights.' },
  { de: 'Ich kenne jetzt jede Fuge auf dieser Strecke.', en: 'I know every joint in this road by now.' },
  { de: 'Meine Crew hat auf mich gewettet. Alles.', en: 'My crew bet on me. Everything.' },
  { de: 'Der Titel steht dir nicht. Gib ihn her.', en: 'The title does not suit you. Hand it over.' },
  { de: 'Neue Reifen, warmgefahren. Und du?', en: 'New tyres, warmed up. And you?' },
];

let cache: { key: string; races: CareerRace[] } | null = null;
/** seconds the rivals of one city are slower (+) or quicker (-): easy and hard nights take turns before the boss */
const SWING = [0.05, -0.1, 0.16, -0.12, 0];
/** the 25 races of the season the player is in; the cast returns with cars measured against the player's best one */
export function careerRaces(p: Profile): CareerRace[] {
  const s = p.season;
  if (s.n <= 1) return CAREER;
  const key = `${s.n}/${s.et}/${s.wet}/${s.purse}`;
  if (cache?.key === key) return cache.races;
  const races = CAREER.map((r, i): CareerRace => {
    const id = `s${s.n}${r.id}`, rng = makeRng(hashString(id)), f = i / (CAREER.length - 1);
    // an average player wins the first races nearly always, the final about every third time
    const skill = clamp(0.45 + 0.14 * f + Math.min(0.1, 0.015 * (s.n - 2)) + (r.boss ? 0.02 : 0), 0, 0.9);
    const wet = !r.boss && rng() < 0.3, target = (wet ? s.wet : s.et) + 0.45 - 0.2 * f + SWING[r.index - 1] - (r.boss ? 0.03 : 0);
    let car: OwnedCar | null = null;
    const rival: Rival = {
      ...r.rival, id: `rival-${id}`, skill, taunt: TAUNTS[Math.floor(rng() * TAUNTS.length)],
      // finding a fitting car takes a few simulated runs, so it waits until someone looks at this race
      get car() { return (car ??= generateRival(makeRng(hashString(id + 'car')), target, skill, r.rival.car.carId, r.district, { wet, builds: !r.boss }).car); },
    };
    return { ...r, id, wet, purse: round(s.purse * (1 + 1.2 * f) * (r.boss ? 2 : 1), 100), rival };
  });
  cache = { key, races };
  return races;
}

/** opens the next season once every race of the current one is won */
export function advanceSeason(p: Profile): Profile {
  if (!careerRaces(p).every(r => p.careerDone.includes(r.id))) return p;
  const car = fastest(p), perf = carPerf(car);
  return { ...p, season: { n: p.season.n + 1, et: Math.round(perf.et * 100) / 100, wet: Math.round(wetEt(car) * 100) / 100, purse: round(quickPurse(perf.rating) * 1.3, 100) } };
}

export const careerRace = (p: Profile, id: string): CareerRace | undefined => careerRaces(p).find(r => r.id === id);
/** races unlock one after the other */
export function careerUnlocked(p: Profile, id: string): boolean {
  const races = careerRaces(p), i = races.findIndex(r => r.id === id);
  return i >= 0 && races.slice(0, i).every(r => p.careerDone.includes(r.id));
}
export const nextCareerRace = (p: Profile): CareerRace | null => careerRaces(p).find(r => !p.careerDone.includes(r.id)) ?? null;

/* ── challenges ── */
export const MAX_CHALLENGES = 3;
export const SERIES = 3;
interface KindRule { offset: number; skill: number; pay: number }
const KINDS: Record<ChallengeKind, KindRule> = {
  duel: { offset: 0.3, skill: 0.5, pay: 1.4 },
  rain: { offset: 0.42, skill: 0.5, pay: 1.6 },
  revenge: { offset: 0.25, skill: 0.48, pay: 2 },
  series: { offset: 0.45, skill: 0.45, pay: 0.9 },
  scene: { offset: 0.35, skill: 0.5, pay: 1.8 },
  pink: { offset: 0.18, skill: 0.56, pay: 0.5 },
};
export const CHALLENGE_KINDS = Object.keys(KINDS) as ChallengeKind[];

const LINES: Record<ChallengeKind, L> = {
  duel: { de: 'Ich habe von dir gehört. Heute Nacht, du und ich.', en: 'I have heard about you. Tonight, you and me.' },
  rain: { de: 'Trocken kann das jeder. Zeig es mir im Regen.', en: 'Anyone can do it in the dry. Show me in the rain.' },
  revenge: { de: 'Du schuldest mir eine Revanche.', en: 'You owe me a rematch.' },
  series: { de: 'Drei von uns. Einer nach dem anderen.', en: 'Three of us. One after the other.' },
  scene: { de: 'Fahr mal, was wir fahren.', en: 'Try driving what we drive.' },
  pink: { de: 'Mein Auto gegen deins. Traust du dich?', en: 'My car against yours. Do you dare?' },
};

/** a new challenge for the state the player is in; `seed` makes it repeatable */
export function makeChallenge(p: Profile, seed: number): Challenge {
  const rng = makeRng(hashString(`challenge:${seed}`)), car = p.cars[p.active] ?? makeOwnedCar('hibana'), perf = carPerf(car);
  const beaten = p.careerDone.filter(id => CAREER.some(r => r.id === id));
  const open = p.challenges;
  let kinds = CHALLENGE_KINDS.filter(k => !open.some(c => c.kind === k) && (k !== 'pink' || canPinkSlip(p)) && (k !== 'revenge' || beaten.length > 0));
  if (!kinds.length) kinds = ['duel'];
  const kind = kinds[Math.floor(rng() * kinds.length)];
  const free = DISTRICTS.filter(d => !open.some(c => c.track === d.track));
  const track = free[Math.floor(rng() * free.length)].track;
  const other: CarScene = CAR_SPECS[car.carId].scene === 'asia' ? 'muscle' : 'asia';
  // for the other scene the rival is measured against the best car the player has there
  const theirs = p.cars.filter(c => CAR_SPECS[c.carId].scene === other).map(c => carPerf(c)).sort((a, b) => a.et - b.et)[0];
  const ref = kind === 'scene' ? theirs ?? { ...perf, et: perf.et + 1.2 } : perf;
  return {
    id: `c${seed}`, kind, track, seed: Math.floor(rng() * 2 ** 31), round: 1,
    et: Math.round(((kind === 'rain' ? wetEt(car) : ref.et) + (rng() - 0.5) * 0.16) * 100) / 100, purse: quickPurse(ref.rating),
    ...(kind === 'scene' ? { scene: other } : {}),
    ...(kind === 'pink' ? { limit: Math.round(CAR_SPECS[car.carId].price * 1.5), owned: p.cars.map(x => x.carId) } : {}),
    ...(kind === 'revenge' ? { from: beaten[Math.floor(rng() * beaten.length)] } : {}),
  };
}

/** a series counts every round once, so the round is part of the id */
const stage = (c: Challenge): string => `${c.id}:${c.round}`;
/** true if this race can still be won for money: challenges and the daily race pay once */
export function stillOpen(p: Profile, setup: RaceSetup): boolean {
  if (setup.mode === 'challenge') return p.challenges.some(c => stage(c) === setup.stageId);
  return setup.mode !== 'daily' || !p.daily.challengeDone || setup.stageId !== `daily:${p.daily.challengeDone}`;
}

/**
 * nobody stakes a far more expensive car than yours, and a cheap one full of dear parts would be worth too much;
 * models the player already has are left out as long as there is another choice
 */
function notAtStake(c: Challenge): CarId[] {
  const limit = c.limit ?? 15000, floor = Math.min(limit * 0.6, 60000);
  const fits = CAR_IDS.filter(id => CAR_SPECS[id].price <= limit && CAR_SPECS[id].price >= floor);
  const fresh = fits.filter(id => !c.owned?.includes(id));
  return CAR_IDS.filter(id => !(fresh.length ? fresh : fits).includes(id));
}

const setups = new Map<string, RaceSetup>();
export function challengeSetup(c: Challenge): RaceSetup {
  const key = JSON.stringify(c), known = setups.get(key);
  if (known) return known;
  const rule = KINDS[c.kind], district = DISTRICTS.findIndex(d => d.track === c.track) + 1;
  const old = c.from ? CAREER.find(r => r.id === c.from)?.rival : undefined;
  const target = c.et + rule.offset - 0.1 * (c.round - 1), skill = rule.skill + 0.03 * (c.round - 1);
  const drawn = generateRival(makeRng(c.seed + c.round * 7919), target, skill, old?.car.carId ?? (c.seed % 2 ? 'hibana' : 'stormjaw'), district, {
    wet: c.kind === 'rain', builds: c.kind !== 'pink',
    taken: c.kind === 'pink' ? notAtStake(c) : [],
  });
  const rival: Rival = { ...drawn, ...(old ? { name: old.name, crew: old.crew, color: old.color, defeat: old.defeat } : {}), id: `rival-${c.id}`, taunt: LINES[c.kind] };
  const pay = rule.pay * (c.kind === 'series' ? [1, 1.5, 3][c.round - 1] : 1);
  const setup: RaceSetup = { mode: 'challenge', track: c.track, wet: c.kind === 'rain', rival, purse: round(c.purse * pay, 50), bet: 0, pinkSlip: c.kind === 'pink', stageId: stage(c) };
  if (setups.size > 24) setups.clear();
  setups.set(key, setup);
  return setup;
}

/** why the active car may not take part, or null */
export function challengeBlocked(p: Profile, c: Challenge): 'scene' | 'pink' | null {
  const id = p.cars[p.active]?.carId as CarId | undefined;
  if (c.scene && (!id || CAR_SPECS[id].scene !== c.scene)) return 'scene';
  return c.kind === 'pink' && !canPinkSlip(p) ? 'pink' : null;
}

export const declineChallenge = (p: Profile, id: string): Profile => ({ ...p, challenges: p.challenges.filter(c => c.id !== id) });

/** after a race: closes or continues the challenge that was driven and lets a new one turn up */
export function updateChallenges(p: Profile, setup: RaceSetup, win: boolean): Profile {
  if (setup.mode === 'timetrial') return p;
  let challenges = p.challenges;
  if (setup.mode === 'challenge') challenges = challenges.flatMap(c => {
    if (stage(c) !== setup.stageId) return [c];
    if (c.kind === 'series' && win && c.round < SERIES) return [{ ...c, round: c.round + 1 }];
    return win || c.kind === 'pink' ? [] : [c];
  });
  const next = { ...p, challenges };
  if (p.stats.races < 2 || !p.cars.length || challenges.length >= MAX_CHALLENGES) return next;
  return { ...next, challenges: [...challenges, makeChallenge(next, p.stats.races)] };
}
