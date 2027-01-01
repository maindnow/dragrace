/**
 * What keeps the career going: a new season after every final, and challenges that turn up on the map after a race.
 * Both are stored as a few numbers in the profile; rivals are rebuilt from those, always the same way.
 */
import { CAR_IDS, CITY_IDS, RACE_FORMATS } from '../core/types';
import type { Bests, CarId, CarScene, Challenge, ChallengeKind, Lang, OwnedCar, Profile, RaceFormat, RaceSetup, Rival, TrackId } from '../core/types';
import { CAREER, districtOf, FORMAT_RULE, formatSkill, generateRival, quickPurse, rivalTarget, type CareerRace } from './career';
import { openFormats, openTracks, pickFormat, pickWeather, unlocked } from './formats';
import { CAR_SPECS, DEALER_CARS } from './cars';
import { carPerf, formatEt, makeOwnedCar, wetEt } from './tuning';
import { canPinkSlip, paidPrice } from './profile';
import { cupStage } from './cup';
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
/** races of a season that leave the classic 402 m: by city, never the boss, which one and which format changes every season */
const SPECIALS = [1, 2, 2, 2, 1];
function seasonFormat(n: number, r: CareerRace): RaceFormat {
  const nth = (r.index - 1 + 4 * 25 - n * 3 - r.district) % 4, others = RACE_FORMATS.filter(f => f !== 'quarter');
  return r.boss || nth >= SPECIALS[r.district - 1] ? 'quarter' : others[(n + r.district + nth * 2) % others.length];
}
/** one race each on the two tracks outside the cities, in other cities every season; never the boss */
const seasonTrack = (n: number, r: CareerRace): TrackId => {
  const at = (k: number) => r.district === 1 + (n * 2 + k) % 5 && r.index === 1 + (n + k) % 4;
  return at(0) ? 'airfield' : at(3) ? 'tunnel' : r.track;
};
/** the 25 races of the season the player is in; the cast returns with cars measured against the player's best one */
export function careerRaces(p: Profile): CareerRace[] {
  const s = p.season;
  if (s.n <= 1) return CAREER;
  const key = JSON.stringify(s);
  if (cache?.key === key) return cache.races;
  const races = CAREER.map((r, i): CareerRace => {
    const id = `s${s.n}${r.id}`, rng = makeRng(hashString(id)), f = i / (CAREER.length - 1);
    // an average player wins the first races nearly always, the final about every third time
    const level = clamp(0.45 + 0.14 * f + Math.min(0.1, 0.015 * (s.n - 2)), 0, 0.9);
    // seasons begun before 1.4 know only the time over 402 m and stay classic
    const format = s.by ? seasonFormat(s.n, r) : 'quarter', plain = format === 'quarter';
    // 20 races without a boss, 30 % of them wet as ever: where 8 are driven differently, every other one of the rest
    const wet = !r.boss && plain && rng() < (s.by ? 0.5 : 0.3), line = TAUNTS[Math.floor(rng() * TAUNTS.length)];
    const weather = wet ? 'rain' as const : s.by && !r.boss ? pickWeather(1, rng(), 0) : 'clear' as const;
    const own = wet ? s.wet : plain || format === 'handicap' ? s.et : s.by![format]!, 
      // a better car does not help in a handicap race, so it must never be a wall
      skill = format === 'handicap' ? Math.min(0.2, formatSkill(level, format)) : formatSkill(level, format);
    const target = rivalTarget(own, 0.45 - 0.2 * f + SWING[r.index - 1] + (r.boss ? 0.02 : 0), format, rng());
    let car: OwnedCar | null = null;
    const rival: Rival = {
      ...r.rival, id: `rival-${id}`, skill, taunt: line,
      // finding a fitting car takes a few simulated runs, so it waits until someone looks at this race
      get car() { return (car ??= generateRival(makeRng(hashString(id + 'car')), target, skill, r.rival.car.carId, r.district, { wet, builds: !r.boss, format }).car); },
    };
    return { ...r, id, track: s.away ? seasonTrack(s.n, r) : r.track, wet, weather, format, purse: round(s.purse * (1 + 1.2 * f) * (r.boss ? 2 : 1), 100), rival };
  });
  cache = { key, races };
  return races;
}

/** opens the next season once every race of the current one is won */
export function advanceSeason(p: Profile): Profile {
  if (!careerRaces(p).every(r => p.careerDone.includes(r.id))) return p;
  const car = fastest(p), perf = carPerf(car), t = (f: RaceFormat) => Math.round(formatEt(car, f) * 100) / 100;
  const by: Bests = { sprint: t('sprint'), roll: t('roll'), kilometre: t('kilometre') };
  return { ...p, season: { n: p.season.n + 1, et: Math.round(perf.et * 100) / 100, wet: Math.round(wetEt(car) * 100) / 100, purse: round(quickPurse(perf.rating) * 1.3, 100), by, ...(openTracks(p).length > CITY_IDS.length + 1 ? { away: true as const } : {}) } };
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
  const free = openTracks(p).filter(t => !open.some(c => c.track === t));
  const track = free[Math.floor(rng() * free.length)];
  const other: CarScene = CAR_SPECS[car.carId].scene === 'asia' ? 'muscle' : 'asia';
  // for the other scene the rival is measured against the best car the player has there
  const theirs = p.cars.filter(c => CAR_SPECS[c.carId].scene === other).map(c => carPerf(c)).sort((a, b) => a.et - b.et)[0];
  const mine = kind === 'scene' ? p.cars.filter(c => CAR_SPECS[c.carId].scene === other).sort((a, b) => carPerf(a).et - carPerf(b).et)[0] : car;
  const ref = kind === 'scene' ? theirs ?? { ...perf, et: perf.et + 1.2 } : perf;
  const number = Math.floor(rng() * 2 ** 31), spread = (rng() - 0.5) * 0.16, from = beaten[Math.floor(rng() * beaten.length)];
  // cars change hands over the classic distance only, and nobody is asked to buy a car for a format they do not know
  const plain = kind === 'rain' || kind === 'pink' || !mine;
  const format = pickFormat(rng(), rng(), openFormats(p), plain ? 0 : 0.4), dull = pickWeather(1, rng(), 0);
  const own = kind === 'rain' ? wetEt(car) : format === 'quarter' ? ref.et : formatEt(mine, format);
  return {
    id: `c${seed}`, kind, track, seed: number, round: 1, format, weather: kind === 'rain' ? 'rain' : unlocked(p, 'setup') ? dull : 'clear',
    et: Math.round((own + spread) * 100) / 100, purse: quickPurse(ref.rating),
    ...(kind === 'scene' ? { scene: other } : {}),
    ...(kind === 'pink' ? { limit: Math.round(paidPrice(car) * 1.5), owned: p.cars.map(x => x.carId) } : {}),
    ...(kind === 'revenge' ? { from } : {}),
  };
}

/** a series counts every round once, so the round is part of the id */
const stage = (c: Challenge): string => `${c.id}:${c.round}`;
/** true if this race can still be won for money: challenges and the daily race pay once */
export function stillOpen(p: Profile, setup: RaceSetup): boolean {
  if (setup.mode === 'challenge') return p.challenges.some(c => stage(c) === setup.stageId);
  if (setup.mode === 'cup') return p.cup?.state === 'open' && cupStage(p.cup) === setup.stageId;
  return setup.mode !== 'daily' || !p.daily.challengeDone || setup.stageId !== `daily:${p.daily.challengeDone}`;
}

/**
 * nobody stakes a far more expensive car than yours, and a cheap one full of dear parts would be worth too much;
 * models the player already has are left out as long as there is another choice
 */
function notAtStake(c: Challenge): CarId[] {
  const limit = c.limit ?? 15000, floor = Math.min(limit * 0.6, 60000);
  const fits = DEALER_CARS.filter(id => CAR_SPECS[id].price <= limit && CAR_SPECS[id].price >= floor);
  const fresh = fits.filter(id => !c.owned?.includes(id));
  return CAR_IDS.filter(id => !(fresh.length ? fresh : fits).includes(id));
}

const setups = new Map<string, RaceSetup>();
export function challengeSetup(c: Challenge): RaceSetup {
  const key = JSON.stringify(c), known = setups.get(key);
  if (known) return known;
  const rule = KINDS[c.kind], district = districtOf(c.track, c.seed), format = c.format ?? 'quarter', weather = c.weather ?? (c.kind === 'rain' ? 'rain' : 'clear');
  const old = c.from ? CAREER.find(r => r.id === c.from)?.rival : undefined;
  const target = rivalTarget(c.et, rule.offset - 0.1 * (c.round - 1), format, makeRng(c.seed + c.round)());
  const skill = formatSkill(rule.skill + 0.03 * (c.round - 1), format);
  const drawn = generateRival(makeRng(c.seed + c.round * 7919), target, skill, old?.car.carId ?? (c.seed % 2 ? 'hibana' : 'stormjaw'), district, {
    wet: c.kind === 'rain', format, builds: c.kind !== 'pink',
    taken: c.kind === 'pink' ? notAtStake(c) : [],
  });
  const rival: Rival = { ...drawn, ...(old ? { name: old.name, crew: old.crew, color: old.color, defeat: old.defeat, who: old.who, habit: old.habit } : {}), id: `rival-${c.id}`, taunt: LINES[c.kind] };
  const pay = rule.pay * (c.kind === 'series' ? [1, 1.5, 3][c.round - 1] : 1);
  const setup: RaceSetup = { mode: 'challenge', track: c.track, wet: weather === 'rain', weather, format, rival, purse: round(c.purse * pay * FORMAT_RULE[format].pay, 50), bet: 0, pinkSlip: c.kind === 'pink', stageId: stage(c) };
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
