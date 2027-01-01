/**
 * Barn finds: now and then somebody knows of a forgotten car. It costs a fraction, but it is rusty and weak, and the five steps of
 * the restoration have to be paid one by one, with a race in between. In the end it is cheaper than the same model from the dealer,
 * it took longer, and it is a one-off. Two of three finds are classics that no dealer has.
 */
import { CAR_IDS, RESTORE_STEPS } from '../core/types';
import type { BarnFind, CarId, CarVisual, OwnedCar, Profile, Restoration, RestoreStep } from '../core/types';
import { CAR_SPECS, CLASSICS, DEALER_CARS } from './cars';
import { defaultVisual } from './styling';
import { makeOwnedCar } from './tuning';
import { unlocked, workshopCar } from './formats';
import { makeRng } from './rng';

/** shares of the dealer price: the find itself, then each step */
export const BARN_SHARE = 0.18;
export const STEP_SHARE: Record<RestoreStep, number> = { engine: 0.2, chassis: 0.14, body: 0.13, paint: 0.09, interior: 0.06 };
/** power and grip by number of finished steps */
const POWER = [0.62, 0.78, 0.87, 0.93, 0.97, 1];
const RUST = [1, 1, 0.9, 0.45, 0, 0];
/** races between two finds */
export const BARN_GAP = 10;

const round = (v: number) => Math.round(v / 50) * 50;
export const barnPrice = (id: CarId): number => round(CAR_SPECS[id].price * BARN_SHARE);
export const stepPrice = (id: CarId, step: RestoreStep): number => round(CAR_SPECS[id].price * STEP_SHARE[step]);
export const nextStep = (r: Restoration): RestoreStep | null => RESTORE_STEPS[r.done.length] ?? null;
/** everything a car from the barn will have cost in the end */
export const barnTotal = (id: CarId): number => barnPrice(id) + RESTORE_STEPS.reduce((s, x) => s + stepPrice(id, x), 0);
export const isOneOff = (c: OwnedCar): boolean => !!c.restore && !nextStep(c.restore);

/** faded colours an old car comes in; light and cool ones, so the rust stands out */
const FADED = ['#8fa3a8', '#c9c2ae', '#7f9a86', '#a8b4bd', '#b58f86'];
/** paint jobs that no shop sells */
const ONE_OFFS: [string, CarVisual['paint']['finish'], string, string][] = [
  ['#1f4f46', 'pearl', '#d9c38a', '#b8953f'], ['#7a1630', 'pearl', '#f0e2c4', '#b9c0c7'], ['#24405f', 'pearl', '#e8b15a', '#b8953f'], ['#d8cfb8', 'pearl', '#7a1630', '#4b535c'],
];

/** state that follows from the steps done, so a save can never contradict itself */
export function withRestoration(car: OwnedCar, r: Restoration): OwnedCar {
  const { works: _, ...rest } = car, n = r.done.length;
  return { ...rest, restore: r, ...(n < 5 ? { works: POWER[n] } : {}), visual: { ...car.visual, rust: RUST[n] } };
}

export function buyFind(p: Profile, find: BarnFind): Profile {
  const look: CarVisual = { ...defaultVisual(find.carId), paint: { color: FADED[CAR_IDS.indexOf(find.carId) % FADED.length], finish: 'matte', secondary: '#3d2314' }, tint: 0, plate: 'ZH 1' };
  look.plate = `ZH ${1000 + (find.seed % 8999)}`;
  const car = withRestoration(makeOwnedCar(find.carId, {}, look), { done: [], paid: find.price, at: p.stats.races });
  return { ...p, cash: p.cash - find.price, cars: [...p.cars, car], active: p.cars.length, barn: null,
    found: CLASSICS.filter(id => id === find.carId || p.found.includes(id)) };
}

export function finishStep(car: OwnedCar, cost: number, races: number): OwnedCar {
  const r = car.restore!, step = nextStep(r)!;
  const next = withRestoration(car, { done: [...r.done, step], paid: r.paid + cost, at: races });
  if (step !== 'paint') return next;
  // a classic gets back what it left the factory in
  if (CAR_SPECS[car.carId].barnOnly) { const { paint, vinyl, rim } = defaultVisual(car.carId); return { ...next, visual: { ...next.visual, paint, vinyl, rim: { ...next.visual.rim, color: rim.color } } }; }
  const [color, finish, secondary, rim] = ONE_OFFS[(CAR_IDS.indexOf(car.carId) * 7 + r.paid) % ONE_OFFS.length];
  return { ...next, visual: { ...next.visual, paint: { color, finish, secondary }, vinyl: { id: 'stripes', color: secondary, color2: secondary }, rim: { ...next.visual.rim, color: rim } } };
}

/** a step needs a race after the one before */
export const stepReady = (p: Profile, car: OwnedCar): boolean => !!car.restore && (car.restore.done.length === 0 || p.stats.races > car.restore.at);

/**
 * Which car turns up next. Two of three finds are classics the player has never had, so all six are found after eight finds. Only then
 * may one that was sold or lost come back, as rusty and as expensive as the first time, in every other find. Null if the player owns everything.
 */
export function nextFind(p: Profile, u: number): CarId | null {
  const owned = (id: CarId) => p.cars.some(c => c.carId === id), top = Math.max(...p.cars.map(c => CAR_SPECS[c.carId].price));
  const price = (id: CarId) => CAR_SPECS[id].price, cheap = (a: CarId, b: CarId) => price(a) - price(b);
  const away = CLASSICS.filter(id => !owned(id)).sort(cheap), fresh = away.filter(id => !p.found.includes(id));
  const regular = DEALER_CARS.filter(id => !owned(id)).sort(cheap);
  // classics: nothing far beyond the garage as long as there is something closer to it
  const near = fresh.filter(id => price(id) <= top * 1.8), old = near.length ? near : fresh.slice(0, 1);
  // dealer cars: something the player would like to have
  const fits = regular.filter(id => price(id) >= top * 1.2 && price(id) <= top * 2.6), modern = fits.length ? fits : regular.slice(-4);
  const turn = fresh.length ? p.finds % 3 < 2 : p.finds % 2 === 0, classics = fresh.length ? old : away;
  const pool = (turn && classics.length) || !modern.length ? classics : modern;
  return pool[Math.floor(u * pool.length)] ?? null;
}

/** called after every race: lets a new find turn up, forgets one the player got elsewhere */
export function updateBarn(p: Profile): Profile {
  if (p.barn) return p.cars.some(c => c.carId === p.barn!.carId) ? { ...p, barn: null } : p;
  if (!unlocked(p, 'barn') || !p.cars.length || p.cars.some(workshopCar) || (p.barnAt > 0 && p.stats.races < p.barnAt + BARN_GAP)) return p;
  const carId = nextFind(p, makeRng(p.stats.races * 977 + 5)());
  return carId ? { ...p, barn: { carId, price: barnPrice(carId), seed: p.stats.races }, barnAt: p.stats.races, finds: p.finds + 1 } : p;
}
