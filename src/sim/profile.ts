/** Player profile: persistence, economy reducers, level curve. All reducers are pure. */
import { CAR_IDS, RACE_FORMATS, RESTORE_STEPS, TRACK_IDS, UPGRADE_IDS, WEATHERS } from '../core/types';
import type { Bests, CarId, CarVisual, Challenge, Cup, RaceFormat, Weather, ChallengeKind, FineTune, OwnedCar, Profile, RaceResult, RaceSetup, Settings, Lang, TrackId, UpgradeId } from '../core/types';
import { CAR_SPECS, CLASSICS } from './cars';
import { autoTune, cleanUpgrades, clampTune, defaultTune, knownAutoTune, makeOwnedCar, upgradePrice } from './tuning';
import { defaultVisual, maxRimSize, partCount, visualCost } from './styling';
import { CHALLENGE_KINDS, MAX_CHALLENGES, SERIES, advanceSeason, stillOpen, updateChallenges } from './league';
import { barnPrice, buyFind, finishStep, nextStep, stepPrice, stepReady, updateBarn, withRestoration } from './barn';
import { cupOffer, cupOpen, enterCup, updateCup } from './cup';
import { withBest, workshopCar } from './formats';
import { clamp } from './rng';

export const START_CASH = 15000;
export const SAVE_KEY = 'neon402.profile';
const MAX_CASH = 1e9;

/* ── levels ── */
/** total respect needed to reach a level (level 1 = 0) */
export const xpForLevel = (level: number): number => { const n = Math.max(0, Math.floor(level) - 1); return 200 * n + 40 * n * n; };
export function levelForXp(xp: number): number {
  let l = 1;
  while (l < 99 && xp >= xpForLevel(l + 1)) l++;
  return l;
}
export function levelProgress(p: Profile): { level: number; into: number; need: number; frac: number } {
  const level = levelForXp(p.respectXp);
  const into = p.respectXp - xpForLevel(level), need = xpForLevel(level + 1) - xpForLevel(level);
  return { level, into, need, frac: clamp(into / need, 0, 1) };
}

/* ── create / sanitise / persist ── */
export const defaultSettings = (lang: Lang = 'de'): Settings => ({
  lang, quality: 'auto', music: 0.7, sfx: 0.9, haptics: true, showFps: false, autoStage: true, motionBlur: true, assist: true, raceCam: 'chase',
});

/** new players own no car yet; the start cash buys one of STARTER_CARS */
export function newProfile(lang: Lang = 'de'): Profile {
  return {
    version: 1, cash: START_CASH, respectXp: 0, level: 1, cars: [], active: 0, careerDone: [], season: { n: 1, et: 0, wet: 0, purse: 0 }, challenges: [],
    stats: { races: 0, wins: 0, perfectShifts: 0, bestEt: null, earned: 0 },
    daily: { lastClaim: null, streak: 0, challengeDone: null }, tutorialDone: false,
    cup: null, cups: { entered: 0, won: 0 }, barn: null, barnAt: 0, finds: 0, found: [], seen: [], met: [],
    settings: defaultSettings(lang),
  };
}

type Obj = Record<string, unknown>;
const obj = (v: unknown): Obj => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Obj) : {});
const num = (v: unknown, d: number, lo = 0, hi = MAX_CASH): number => (typeof v === 'number' && Number.isFinite(v) ? clamp(v, lo, hi) : d);
const int = (v: unknown, d: number, lo = 0, hi = MAX_CASH): number => Math.round(num(v, d, lo, hi));
const str = <T extends string | null>(v: unknown, d: T): string | T => (typeof v === 'string' ? v : d);
const bool = (v: unknown, d: boolean): boolean => (typeof v === 'boolean' ? v : d);
const etOrNull = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) && v > 0 ? v : null);

function cleanVisual(raw: unknown, carId: CarId): CarVisual {
  const d = defaultVisual(carId), v = obj(raw), paint = obj(v.paint), vinyl = obj(v.vinyl), rim = obj(v.rim), parts = obj(v.parts);
  return {
    carId,
    paint: { color: str(paint.color, d.paint.color), finish: str(paint.finish, d.paint.finish) as CarVisual['paint']['finish'], secondary: str(paint.secondary, d.paint.secondary) },
    vinyl: { id: str(vinyl.id, 'none') as CarVisual['vinyl']['id'], color: str(vinyl.color, d.vinyl.color), color2: str(vinyl.color2, d.vinyl.color2) },
    rim: { id: int(rim.id, 0, 0, 7), color: str(rim.color, d.rim.color), size: int(rim.size, 0, 0, maxRimSize(carId)) },
    parts: {
      bumperF: int(parts.bumperF, 0, 0, partCount(carId, 'bumperF') - 1), bumperR: int(parts.bumperR, 0, 0, partCount(carId, 'bumperR') - 1), skirt: int(parts.skirt, 0, 0, partCount(carId, 'skirt') - 1),
      hood: int(parts.hood, 0, 0, partCount(carId, 'hood') - 1), spoiler: int(parts.spoiler, 0, 0, partCount(carId, 'spoiler') - 1), wide: int(parts.wide, 0, 0, partCount(carId, 'wide') - 1),
    },
    neon: str(v.neon, null), tint: num(v.tint, d.tint, 0, 1), rideHeight: num(v.rideHeight, 0, 0, 1), camber: num(v.camber, 0, 0, 1),
    caliper: str(v.caliper, d.caliper), headlight: str(v.headlight, d.headlight), plate: str(v.plate, d.plate).slice(0, 10), rust: num(v.rust, 0, 0, 1),
  };
}

const sameTune = (a: FineTune, b: FineTune): boolean =>
  (['finalDrive', 'tirePressure', 'nitroShot', 'boost'] as const).every(k => Math.abs(a[k] - b[k]) < 1e-6) &&
  a.gears.length === b.gears.length && a.gears.every((g, i) => Math.abs(g - b.gears[i]) < 1e-6);

/** car ids used up to version 1.1.1, so that older saves keep their cars */
const OLD_IDS: Record<string, CarId> = {
  civra: 'hibana', camaru: 'stormjaw', rz7: 'kagero', mustero: 'duskrider', lanza: 'yamori',
  charrok: 'gravelhorn', suprex: 'akatombo', skyra: 'kumotori', hellion: 'vexhammer', aventis: 'amagumo',
};

function cleanCar(raw: unknown): OwnedCar | null {
  const c = obj(raw);
  const id = (typeof c.carId === 'string' && Object.hasOwn(OLD_IDS, c.carId) ? OLD_IDS[c.carId] : c.carId) as CarId;
  if (!CAR_IDS.includes(id)) return null;
  const tune = clampTune(obj(c.tune) as Partial<FineTune>, id);
  // saves from before the flag: only a tune that is neither the default nor the automatic one is the player's own
  const manual = typeof c.tuneManual === 'boolean' ? c.tuneManual
    : (!sameTune(tune, defaultTune(id)) && !sameTune(tune, autoTune({ carId: id, upgrades: cleanUpgrades(obj(c.upgrades)) }))) || undefined;
  const car: OwnedCar = {
    carId: id, visual: { ...cleanVisual(c.visual, id), rust: 0 }, upgrades: cleanUpgrades(obj(c.upgrades)), tune,
    bestEt: etOrNull(c.bestEt), topSpeedKmh: num(c.topSpeedKmh, 0, 0, 1000), races: int(c.races, 0), wins: int(c.wins, 0),
    ...(manual === undefined ? {} : { tuneManual: manual }), ...cleanBests(c.bests),
  };
  const r = c.restore === undefined ? null : obj(c.restore);
  return r ? withRestoration(car, { done: RESTORE_STEPS.slice(0, Array.isArray(r.done) ? Math.min(5, r.done.length) : 0), paid: int(r.paid, barnPrice(id)), at: int(r.at, 0) }) : car;
}

const format = (v: unknown): RaceFormat | undefined => RACE_FORMATS.find(f => f === v);
const weather = (v: unknown): Weather | undefined => WEATHERS.find(w => w === v);
/** best times over the other formats; nothing at all if there are none */
function cleanBests(raw: unknown, key = 'bests'): { bests?: Bests; by?: Bests } {
  const o = obj(raw), out: Bests = {};
  for (const k of Object.keys(o)) { const f = format(k), t = etOrNull(o[k]); if (f && f !== 'quarter' && t) out[f] = t; }
  return Object.keys(out).length ? { [key]: out } : {};
}
const strings = (v: unknown): string[] => (Array.isArray(v) ? [...new Set(v.filter((x): x is string => typeof x === 'string'))] : []);

function cleanCup(raw: unknown): Cup | null {
  const c = obj(raw), car = cleanCar(c.car), track = TRACK_IDS.find(t => t === c.track);
  if (!car || !track) return null;
  return {
    seed: int(c.seed, 1, 0, 2 ** 31), track, weather: weather(c.weather) ?? 'clear', format: format(c.format) ?? 'quarter', purse: int(c.purse, 500, 0, 1e6), fee: int(c.fee, 0, 0, 1e6),
    car, et: num(c.et, 12, 4, 40), round: int(c.round, 0, 0, 2),
    state: c.state === 'lost' || c.state === 'won' ? c.state : 'open', ...(c.v === 2 ? { v: 2 as const } : {}),
  };
}

function cleanChallenges(raw: unknown): Challenge[] {
  if (!Array.isArray(raw)) return [];
  return raw.map(obj).filter(c => typeof c.id === 'string' && CHALLENGE_KINDS.includes(c.kind as ChallengeKind) && TRACK_IDS.includes(c.track as TrackId)).slice(0, MAX_CHALLENGES).map(c => ({
    id: c.id as string, kind: c.kind as ChallengeKind, track: c.track as TrackId, seed: int(c.seed, 1, 0, 2 ** 31), round: int(c.round, 1, 1, SERIES),
    ...(format(c.format) ? { format: format(c.format) } : {}), ...(weather(c.weather) ? { weather: weather(c.weather) } : {}),
    et: num(c.et, 12, 4, 40), purse: int(c.purse, 500, 0, 1e6),
    ...(c.scene === 'asia' || c.scene === 'muscle' ? { scene: c.scene } : {}), ...(typeof c.from === 'string' ? { from: c.from } : {}),
    ...(c.kind === 'pink' ? { limit: int(c.limit, 15000, 9000, 1e6) } : {}),
    ...(Array.isArray(c.owned) ? { owned: CAR_IDS.filter(id => (c.owned as unknown[]).includes(id)) } : {}),
  }));
}

/** upgrades any stored shape to the current version and repairs broken fields; null if it is not a profile */
export function migrateProfile(raw: unknown): Profile | null {
  const r = obj(raw);
  const version = r.version === undefined ? 0 : r.version;
  if ((version !== 0 && version !== 1) || !Array.isArray(r.cars)) return null; // unknown or future format
  const d = newProfile(), stats = obj(r.stats), daily = obj(r.daily), s = obj(r.settings);
  const cars: OwnedCar[] = [];
  for (const c of r.cars) {
    const car = cleanCar(c);
    if (car && !cars.some(o => o.carId === car.carId)) cars.push(car);
  }
  const respectXp = int(r.respectXp, 0), season = obj(r.season), n = int(season.n, 1, 1, 999), careerDone = strings(r.careerDone);
  const barn = obj(r.barn), cups = obj(r.cups), find = CAR_IDS.find(id => id === barn.carId);
  const p: Profile = {
    version: 1, cash: int(r.cash, d.cash), respectXp, level: levelForXp(respectXp), cars,
    active: int(r.active, 0, 0, Math.max(0, cars.length - 1)),
    careerDone,
    season: n > 1 ? { n, et: num(season.et, 9, 6, 20), wet: num(season.wet, 10, 6, 25), purse: int(season.purse, 5000, 0, 1e6), ...cleanBests(season.by, 'by'), ...(season.away === true ? { away: true as const } : {}) } : d.season,
    challenges: cleanChallenges(r.challenges),
    stats: { races: int(stats.races, 0), wins: int(stats.wins, 0), perfectShifts: int(stats.perfectShifts, 0), bestEt: etOrNull(stats.bestEt), earned: int(stats.earned, 0), ...cleanBests(stats.bests) },
    daily: { lastClaim: str(daily.lastClaim, null), streak: int(daily.streak, 0, 0, 7), challengeDone: str(daily.challengeDone, null) },
    tutorialDone: bool(r.tutorialDone, false),
    cup: cleanCup(r.cup), cups: { entered: int(cups.entered, 0), won: int(cups.won, 0) },
    barn: find ? { carId: find, price: barnPrice(find), seed: int(barn.seed, 1) } : null, barnAt: int(r.barnAt, 0),
    finds: int(r.finds, 0), found: CLASSICS.filter(id => strings(r.found).includes(id) || cars.some(c => c.carId === id)), seen: strings(r.seen),
    // saves from before the habits: whoever was beaten has been met
    met: [...new Set([...strings(r.met), ...careerDone.map(baseRace)])],
    settings: {
      lang: s.lang === 'en' ? 'en' : 'de',
      quality: (['auto', 'low', 'medium', 'high', 'ultra'] as const).find(q => q === s.quality) ?? 'auto',
      music: num(s.music, d.settings.music, 0, 1), sfx: num(s.sfx, d.settings.sfx, 0, 1),
      haptics: bool(s.haptics, true), showFps: bool(s.showFps, false), autoStage: bool(s.autoStage, true),
      motionBlur: bool(s.motionBlur, true), assist: bool(s.assist, true), raceCam: s.raceCam === 'low' ? 'low' : 'chase',
    },
  };
  return cars.length ? advanceSeason(p) : p; // saves from before the seasons may have every race won
}

/** 's3d1r2' → 'd1r2': the rival is the same in every season */
export const baseRace = (id: string): string => id.replace(/^s\d+/, '');

export interface StorageAdapter { getItem(key: string): string | null; setItem(key: string, value: string): void }

function defaultStorage(): StorageAdapter | null {
  try { return (globalThis as { localStorage?: StorageAdapter }).localStorage ?? null; } catch { return null; }
}
function read(storage: StorageAdapter, key: string): Profile | null {
  try {
    const text = storage.getItem(key);
    return text ? migrateProfile(JSON.parse(text)) : null;
  } catch { return null; }
}

/** falls back to the backup copy, then to a new profile */
export function loadProfile(storage: StorageAdapter | null = defaultStorage()): Profile {
  if (!storage) return newProfile();
  const main = read(storage, SAVE_KEY);
  if (main) return main;
  try {
    const broken = storage.getItem(SAVE_KEY);
    if (broken) storage.setItem(SAVE_KEY + '.corrupt', broken);
  } catch { /* storage full or blocked */ }
  return read(storage, SAVE_KEY + '.bak') ?? newProfile();
}

/** what is written to disk: `rev` counts saves, `stake` is the bet of a race that is running right now, `slip` the race a car is staked in */
export interface SaveGame { profile: Profile; rev: number; stake: number; slip?: string }
export const packSave = (s: SaveGame): Profile => ({ ...s.profile, rev: s.rev, stake: s.stake, slip: s.slip || undefined } as Profile);

/** the newer valid copy wins: WebView storage can lag behind the native file when the app is killed */
export function newestSave(...copies: (string | null)[]): SaveGame | null {
  let best: SaveGame | null = null;
  for (const text of copies) {
    if (!text) continue;
    try {
      const raw: unknown = JSON.parse(text), profile = migrateProfile(raw);
      if (!profile) continue;
      const rev = int(obj(raw).rev, 0, 0, Number.MAX_SAFE_INTEGER);
      if (!best || rev > best.rev) best = { profile, rev, stake: int(obj(raw).stake, 0), slip: str(obj(raw).slip, '') };
    } catch { /* damaged copy */ }
  }
  return best;
}

/** the app was closed in the middle of a race with a bet or a car at stake: it is lost, like leaving through the menu */
export function settleStake(p: Profile, stake: number, slip = ''): Profile {
  const next = { ...p, cash: Math.max(0, p.cash - stake) };
  // a tournament race that was running is lost like any other
  if (slip.startsWith('cup:')) return updateCup(next, slip, false);
  if (!slip || !canPinkSlip(p)) return next;
  return { ...next, cars: p.cars.filter((_, i) => i !== p.active), active: 0, challenges: p.challenges.filter(c => !slip.startsWith(`${c.id}:`)) };
}

export function saveProfile(profile: Profile, storage: StorageAdapter | null = defaultStorage()): boolean {
  if (!storage) return false;
  try {
    const previous = storage.getItem(SAVE_KEY);
    if (previous && read(storage, SAVE_KEY)) storage.setItem(SAVE_KEY + '.bak', previous);
    storage.setItem(SAVE_KEY, JSON.stringify(profile));
    return true;
  } catch { return false; }
}

/* ── reducers ── */
export type ShopError = 'cash' | 'owned' | 'max' | 'lastCar' | 'invalid' | 'restore' | 'wait';
export interface Outcome { ok: boolean; profile: Profile; cost: number; error?: ShopError }
const fail = (profile: Profile, error: ShopError, cost = 0): Outcome => ({ ok: false, profile, cost, error });
const done = (profile: Profile, cost: number): Outcome => ({ ok: true, profile, cost });
const withCar = (p: Profile, idx: number, car: OwnedCar, cost = 0): Profile =>
  ({ ...p, cash: p.cash - cost, cars: p.cars.map((c, i) => (i === idx ? car : c)) });

export function buyCar(p: Profile, carId: CarId): Outcome {
  const spec = CAR_SPECS[carId];
  if (!spec || spec.barnOnly) return fail(p, 'invalid');
  if (p.cars.some(c => c.carId === carId)) return fail(p, 'owned', spec.price);
  if (p.cash < spec.price) return fail(p, 'cash', spec.price);
  return done({ ...p, cash: p.cash - spec.price, cars: [...p.cars, makeOwnedCar(carId)], active: p.cars.length }, spec.price);
}

/** a barn find is worth what went into it, otherwise buying and selling finds would be a living */
export const paidPrice = (car: OwnedCar): number => Math.min(CAR_SPECS[car.carId].price, car.restore?.paid ?? Infinity);
/** 60 % of the car price plus 60 % of the money spent on upgrades; nobody pays more than four times a car's price for its parts */
export function sellValue(car: OwnedCar): number {
  let spent = 0;
  for (const id of UPGRADE_IDS) for (let s = 1; s <= car.upgrades[id]; s++) spent += upgradePrice(car.carId, id, s);
  return Math.round(paidPrice(car) * 0.6 + Math.min(spent * 0.6, CAR_SPECS[car.carId].price * 4));
}

export function sellCar(p: Profile, idx: number): Outcome {
  const car = p.cars[idx];
  if (!car) return fail(p, 'invalid');
  if (p.cars.length <= 1) return fail(p, 'lastCar');
  const value = sellValue(car);
  const cars = p.cars.filter((_, i) => i !== idx);
  const active = p.active > idx ? p.active - 1 : Math.min(p.active, cars.length - 1);
  return done({ ...p, cash: Math.min(MAX_CASH, p.cash + value), cars, active }, -value);
}

/** hands in the active car for another one; works with a single car too, so nobody is stuck with the first one */
export function tradeCar(p: Profile, carId: CarId): Outcome {
  const spec = CAR_SPECS[carId], old = p.cars[p.active];
  if (!spec || spec.barnOnly || !old) return fail(p, 'invalid');
  if (p.cars.some(c => c.carId === carId)) return fail(p, 'owned', spec.price);
  const cost = spec.price - sellValue(old);
  if (p.cash < cost) return fail(p, 'cash', cost);
  return done({ ...p, cash: Math.min(MAX_CASH, p.cash - cost), cars: p.cars.map((c, i) => (i === p.active ? makeOwnedCar(carId) : c)) }, cost);
}

export function selectCar(p: Profile, idx: number): Outcome {
  return p.cars[idx] ? done({ ...p, active: idx }, 0) : fail(p, 'invalid');
}

export function buyUpgrade(p: Profile, idx: number, id: UpgradeId): Outcome {
  const car = p.cars[idx];
  if (!car || !UPGRADE_IDS.includes(id)) return fail(p, 'invalid');
  if (workshopCar(car)) return fail(p, 'restore');
  const next = car.upgrades[id] + 1;
  if (next > 5) return fail(p, 'max');
  const cost = upgradePrice(car.carId, id, next);
  if (p.cash < cost) return fail(p, 'cash', cost);
  const upgraded: OwnedCar = { ...car, upgrades: { ...car.upgrades, [id]: next } };
  // as long as the player never tuned by hand, the workshop sets the car up for the new part
  if (!car.tuneManual) { upgraded.tune = autoTune(upgraded); upgraded.tuneManual = false; }
  return done(withCar(p, idx, upgraded, cost), cost);
}

export function applyVisual(p: Profile, idx: number, visual: CarVisual): Outcome {
  const car = p.cars[idx];
  if (!car || visual.carId !== car.carId) return fail(p, 'invalid');
  if (workshopCar(car)) return fail(p, 'restore');
  const next = { ...cleanVisual(visual, car.carId), rust: car.visual.rust };
  const cost = visualCost(car.visual, next);
  if (p.cash < cost) return fail(p, 'cash', cost);
  return done(withCar(p, idx, { ...car, visual: next }, cost), cost);
}

export function setTune(p: Profile, idx: number, tune: FineTune): Outcome {
  const car = p.cars[idx];
  if (!car) return fail(p, 'invalid');
  const next = clampTune(tune, car.carId);
  // choosing the automatic setup hands the fine tune back to the workshop (whoever chose it has computed it just before)
  const auto = knownAutoTune(car);
  return done(withCar(p, idx, { ...car, tune: next, tuneManual: !auto || !sameTune(next, auto) }), 0);
}

export function buyBarn(p: Profile): Outcome {
  const find = p.barn;
  if (!find) return fail(p, 'invalid');
  if (p.cars.some(c => c.carId === find.carId)) return fail(p, 'owned');
  if (p.cash < find.price) return fail(p, 'cash', find.price);
  return done(buyFind(p, find), find.price);
}
export const skipBarn = (p: Profile): Profile => ({ ...p, barn: null });

/** pays for the next step of a restoration; the workshop needs a race between two steps */
export function restoreCar(p: Profile, idx: number): Outcome {
  const car = p.cars[idx], step = car?.restore && nextStep(car.restore);
  if (!car || !step) return fail(p, 'invalid');
  const cost = stepPrice(car.carId, step);
  if (!stepReady(p, car)) return fail(p, 'wait', cost);
  if (p.cash < cost) return fail(p, 'cash', cost);
  return done(withCar(p, idx, finishStep(car, cost, p.stats.races), cost), cost);
}

/** entry to the next tournament with the active car, exactly as it stands there */
export function joinCup(p: Profile): Outcome {
  const offer = cupOffer(p);
  if (!p.cars[p.active] || cupOpen(p)) return fail(p, 'invalid');
  if (p.cash < offer.fee) return fail(p, 'cash', offer.fee);
  return done(enterCup(p, offer), offer.fee);
}

export const markSeen = (p: Profile, key: string): Profile => (p.seen.includes(key) ? p : { ...p, seen: [...p.seen, key] });

/** pink slips need a second car to fall back on, and nobody wants a wreck */
export const canPinkSlip = (p: Profile): boolean => p.cars.length >= 2 && !(p.cars[p.active] && workshopCar(p.cars[p.active]));

/** the car that drives this race: in a tournament the one that was entered, exactly as it was */
export function raceCar(p: Profile, setup: RaceSetup): OwnedCar | undefined {
  if (setup.mode !== 'cup' || !p.cup) return p.cars[p.active];
  const entered = p.cup.car, now = p.cars.find(c => c.carId === entered.carId);
  return now ? { ...entered, bestEt: now.bestEt, bests: now.bests, topSpeedKmh: now.topSpeedKmh, races: now.races, wins: now.wins } : entered;
}

export function applyResult(p: Profile, setup: RaceSetup, result: RaceResult): Profile {
  const cashDelta = Number.isFinite(result.cash) ? Math.round(result.cash) : 0;
  const respectXp = p.respectXp + Math.max(0, Number.isFinite(result.respect) ? Math.round(result.respect) : 0);
  const validEt = !result.foul && Number.isFinite(result.et) && result.et > 0 && result.et < 45;
  const best = <T extends { bestEt: number | null; bests?: Bests }>(x: T): T => (validEt ? withBest(x, setup.format, result.et) : x);
  const driven = setup.mode === 'cup' && p.cup ? p.cars.findIndex(c => c.carId === p.cup!.car.carId) : p.active;
  const counts = setup.mode !== 'timetrial';
  const trap = Number.isFinite(result.trapKmh) ? result.trapKmh : 0;

  const cash = clamp(p.cash + cashDelta, 0, MAX_CASH);
  let cars = p.cars.map((c, i) => (i !== driven ? c : best({
    ...c, races: c.races + 1, wins: c.wins + (counts && result.win ? 1 : 0), topSpeedKmh: setup.format === 'quarter' ? Math.max(c.topSpeedKmh, trap) : c.topSpeedKmh,
  })));
  let active = p.active;

  // a boss already beaten gives no second car, so he must not take one either
  const replay = (!!setup.stageId && p.careerDone.includes(setup.stageId)) || !stillOpen(p, setup);
  if (setup.pinkSlip && setup.rival && !replay && canPinkSlip(p)) {
    if (result.win && result.carWon) {
      // a model already in the garage is paid out through the 'carSold' bonus
      if (!cars.some(c => c.carId === result.carWon)) {
        const r = setup.rival.car;
        const won = makeOwnedCar(r.carId, r.upgrades, structuredClone(r.visual));
        cars = [...cars, { ...won, tune: autoTune(won), tuneManual: false }];
      }
    } else if (!result.win) {
      cars = cars.filter((_, i) => i !== p.active);
      active = 0;
    }
  }

  const stage = setup.stageId;
  const next: Profile = {
    ...p, cash, respectXp, level: levelForXp(respectXp), cars, active,
    careerDone: setup.mode === 'career' && result.win && stage && !p.careerDone.includes(stage) ? [...p.careerDone, stage] : p.careerDone,
    stats: {
      ...best(p.stats), races: p.stats.races + (counts ? 1 : 0), wins: p.stats.wins + (counts && result.win ? 1 : 0),
      perfectShifts: p.stats.perfectShifts + Math.max(0, result.perfectShifts || 0),
      earned: p.stats.earned + Math.max(0, cashDelta),
    },
    daily: setup.mode === 'daily' && result.win && stage ? { ...p.daily, challengeDone: stage.replace('daily:', '') } : p.daily,
    seen: p.seen.includes(setup.format) || setup.format === 'quarter' ? p.seen : [...p.seen, setup.format],
    met: setup.rival?.who && !p.met.includes(setup.rival.who) ? [...p.met, setup.rival.who] : p.met,
  };
  const after = updateChallenges(advanceSeason(setup.mode === 'cup' && stage ? updateCup(next, stage, result.win) : next), setup, result.win);
  return counts ? updateBarn(after) : after;
}

export const DAILY_REWARDS = [500, 750, 1000, 1500, 2000, 3000, 5000];
export const dayNumber = (iso: string): number => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return m ? Math.floor(Date.UTC(+m[1], +m[2] - 1, +m[3]) / 86400000) : NaN;
};

/** 7-day login streak; `date` is the local calendar day 'YYYY-MM-DD' */
export function claimDaily(p: Profile, date: string): { profile: Profile; claimed: boolean; reward: number; streak: number } {
  const today = dayNumber(date), last = p.daily.lastClaim ? dayNumber(p.daily.lastClaim) : NaN;
  // not twice a day, and turning the clock back does not help; a claim far in the future (clock was wrong once) must not lock the bonus for good
  if (!Number.isFinite(today) || (today <= last && last - today < 8)) return { profile: p, claimed: false, reward: 0, streak: p.daily.streak };
  const streak = today - last === 1 ? (p.daily.streak % 7) + 1 : 1;
  const reward = DAILY_REWARDS[streak - 1];
  return {
    profile: { ...p, cash: Math.min(MAX_CASH, p.cash + reward), daily: { ...p.daily, lastClaim: date.slice(0, 10), streak } },
    claimed: true, reward, streak,
  };
}
