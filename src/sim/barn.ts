/**
 * Barn finds: now and then somebody knows of a forgotten car. It costs a fraction, but it is rusty and weak, and the five steps of
 * the restoration have to be paid one by one, with a race in between. In the end it is cheaper than the same model from the dealer,
 * it took longer, and it is a one-off.
 */
import { CAR_IDS, RESTORE_STEPS } from '../core/types';
import type { BarnFind, CarId, CarVisual, OwnedCar, Profile, Restoration, RestoreStep } from '../core/types';
import { CAR_SPECS } from './cars';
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
export const BARN_GAP = 14;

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
  return { ...p, cash: p.cash - find.price, cars: [...p.cars, car], active: p.cars.length, barn: null };
}

export function finishStep(car: OwnedCar, cost: number, races: number): OwnedCar {
  const r = car.restore!, step = nextStep(r)!;
  const next = withRestoration(car, { done: [...r.done, step], paid: r.paid + cost, at: races });
  if (step !== 'paint') return next;
  const [color, finish, secondary, rim] = ONE_OFFS[(CAR_IDS.indexOf(car.carId) * 7 + r.paid) % ONE_OFFS.length];
  return { ...next, visual: { ...next.visual, paint: { color, finish, secondary }, vinyl: { id: 'stripes', color: secondary, color2: secondary }, rim: { ...next.visual.rim, color: rim } } };
}

/** a step needs a race after the one before */
export const stepReady = (p: Profile, car: OwnedCar): boolean => !!car.restore && (car.restore.done.length === 0 || p.stats.races > car.restore.at);

/** called after every race: lets a new find turn up, forgets one the player got elsewhere */
export function updateBarn(p: Profile): Profile {
  if (p.barn) return p.cars.some(c => c.carId === p.barn!.carId) ? { ...p, barn: null } : p;
  if (!unlocked(p, 'barn') || !p.cars.length || p.cars.some(workshopCar) || (p.barnAt > 0 && p.stats.races < p.barnAt + BARN_GAP)) return p;
  const rng = makeRng(p.stats.races * 977 + 5), top = Math.max(...p.cars.map(c => CAR_SPECS[c.carId].price));
  const free = CAR_IDS.filter(id => !p.cars.some(c => c.carId === id)).sort((a, b) => CAR_SPECS[a].price - CAR_SPECS[b].price);
  if (!free.length) return p;
  // something the player does not have yet and would like to have; old enough to have been forgotten is not asked of it
  const fits = free.filter(id => CAR_SPECS[id].price >= top * 1.2 && CAR_SPECS[id].price <= top * 2.6), pool = fits.length ? fits : free.slice(-4);
  const carId = pool[Math.floor(rng() * pool.length)];
  return { ...p, barn: { carId, price: barnPrice(carId), seed: p.stats.races }, barnAt: p.stats.races };
}
