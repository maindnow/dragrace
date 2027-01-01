/** Upgrades, fine tuning and performance figures. */
import { CAR_IDS, RACE_DISTANCE, UPGRADE_IDS } from '../core/types';
import type { RaceFormat, CarId, CarPerf, CarSpec, CarVisual, FineTune, Lang, OwnedCar, UpgradeId, Upgrades } from '../core/types';
import { CAR_SPECS } from './cars';
import { CarSim, STEP, torqueAt } from './dynamics';
import { Driver } from './ai';
import { defaultVisual } from './styling';
import { clamp } from './rng';

export interface UpgradeDef { id: UpgradeId; name: Record<Lang, string>; info: Record<Lang, string>; max: 5; costFactor: number }
const def = (id: UpgradeId, costFactor: number, de: string, en: string, infoDe: string, infoEn: string): UpgradeDef =>
  ({ id, costFactor, max: 5, name: { de, en }, info: { de: infoDe, en: infoEn } });

export const UPGRADES: UpgradeDef[] = [
  def('engine', 1.4, 'Motor', 'Engine', 'Mehr Kraft bei jeder Drehzahl und höhere Drehzahlgrenze. Verträgt auch mehr Ladedruck.', 'More pull at every rpm and a higher rev limit. Also survives more boost.'),
  def('turbo', 1.3, 'Turbo / Lader', 'Turbo / Charger', 'Viel Zusatzkraft. Ein grösserer Turbo braucht länger, bis er drückt.', 'Big extra power. A bigger turbo takes longer to spool.'),
  def('intake', 0.6, 'Ansaugung', 'Intake', 'Der Motor atmet besser, vor allem bei hoher Drehzahl.', 'The engine breathes better, mostly at high rpm.'),
  def('exhaust', 0.6, 'Auspuff', 'Exhaust', 'Etwas mehr Leistung und ein viel besserer Klang.', 'A bit more power and a much better sound.'),
  def('ecu', 0.8, 'Steuergerät', 'ECU', 'Neue Software: mehr Leistung und mehr Drehzahl.', 'New software: more power and more revs.'),
  def('gearbox', 1.0, 'Getriebe', 'Gearbox', 'Schnellere Gangwechsel und weniger Verlust.', 'Faster shifts and less loss.'),
  def('nitro', 0.9, 'Nitro', 'Nitrous', 'Lachgas: ein kräftiger Schub auf Knopfdruck.', 'Nitrous oxide: a strong push at the touch of a button.'),
  def('tires', 1.0, 'Reifen', 'Tyres', 'Mehr Haftung. Weniger durchdrehende Räder beim Start.', 'More grip. Less wheelspin at the start.'),
  def('weight', 1.1, 'Leichtbau', 'Weight', 'Jedes Kilo weniger macht das Auto schneller.', 'Every kilo less makes the car quicker.'),
  def('suspension', 0.7, 'Fahrwerk', 'Suspension', 'Die Kraft kommt besser auf die Strasse. Liegt tiefer.', 'Puts power down better. Sits lower.'),
];

/** the first stages are cheap, the last ones cost more than the next car: from stage 3 on a better car is the better deal */
const STAGE_PRICE = [500, 1300, 3500, 7500, 13000];
const TIER_PRICE = [1, 1.15, 1.35, 1.65, 2.1];

/** price in CHF of upgrading to `nextStage` (1..5); 0 if there is no such stage */
export function upgradePrice(carId: CarId, id: UpgradeId, nextStage: number): number {
  const d = UPGRADES.find(u => u.id === id);
  if (!d || !(nextStage >= 1 && nextStage <= 5)) return 0;
  const raw = STAGE_PRICE[Math.round(nextStage) - 1] * d.costFactor * TIER_PRICE[CAR_SPECS[carId].tier - 1];
  return Math.round(raw / 50) * 50;
}

export function noUpgrades(): Upgrades {
  return { engine: 0, turbo: 0, intake: 0, exhaust: 0, ecu: 0, gearbox: 0, nitro: 0, tires: 0, weight: 0, suspension: 0 };
}
export function fullUpgrades(): Upgrades {
  return { engine: 5, turbo: 5, intake: 5, exhaust: 5, ecu: 5, gearbox: 5, nitro: 5, tires: 5, weight: 5, suspension: 5 };
}
export function cleanUpgrades(u: Partial<Upgrades> | undefined): Upgrades {
  const out = noUpgrades();
  for (const id of UPGRADE_IDS) out[id] = Math.round(clamp(Number(u?.[id]), 0, 5));
  return out;
}

export const TUNE_LIMITS = {
  finalDrive: [0.8, 1.25], gears: [0.85, 1.15], tirePressure: [0.9, 2.4], nitroShot: [0, 1], boost: [0, 1],
} as const;

export function clampTune(t: Partial<FineTune> | undefined, carId: CarId): FineTune {
  const n = (v: unknown, [lo, hi]: readonly [number, number], d: number) =>
    typeof v === 'number' && Number.isFinite(v) ? clamp(v, lo, hi) : d;
  return {
    finalDrive: n(t?.finalDrive, TUNE_LIMITS.finalDrive, 1),
    gears: CAR_SPECS[carId].gears.map((_, i) => n(t?.gears?.[i], TUNE_LIMITS.gears, 1)),
    tirePressure: n(t?.tirePressure, TUNE_LIMITS.tirePressure, 2),
    nitroShot: n(t?.nitroShot, TUNE_LIMITS.nitroShot, 0.5),
    boost: n(t?.boost, TUNE_LIMITS.boost, 0.5),
  };
}

export function defaultTune(carId: CarId): FineTune { return clampTune(undefined, carId); }

export interface EffectiveSpec extends CarSpec {
  stages: Upgrades;
  gripMu: number; efficiency: number; inertia: number;
  turboLag: number; safeBoost: number; boost: number;
  nitroTorque: number; nitroDuration: number; nitroShot: number;
  tirePressure: number; pressureOpt: number;
}

const TIRE_MU = [1.0, 1.09, 1.19, 1.3, 1.43, 1.57];
/** tyre/chassis advantage per car: [stock, with stage-5 tyres] */
const CAR_GRIP: Record<CarId, [number, number]> = {
  hibana: [1.03, 1.03], stormjaw: [0.95, 1], kagero: [1, 1], duskrider: [1.19, 1.04], yamori: [1, 1],
  gravelhorn: [1.45, 1.02], akatombo: [1.52, 1.04], kumotori: [1.06, 1.056], vexhammer: [1.74, 1.335], amagumo: [1.62, 1.0],
  tsumuji: [1.06, 1.0], coldharrow: [1.14, 1.01], oboro: [1.02, 1.02], slagrunner: [1.42, 1.05],
  bramblefang: [1.12, 1.03], gallowmane: [1.363, 1.03], yoarashi: [1.04, 1.03], nightrasp: [1.5, 1.2], tetsuarashi: [1.45, 1.04],
  // narrow cross-ply tyres, but little weight to move
  minazuki: [1.05, 1.04], cindercrow: [1.0, 1.02], velvetthorn: [1.14, 1.05], finnegale: [1.34, 1.06], gratvogel: [1.3, 1.05], silberfluh: [1.5, 1.2],
};
const NITRO_TORQUE = [0, 0.1, 0.15, 0.2, 0.26, 0.32];
const NITRO_SECONDS = [0, 2.5, 3, 3.5, 4, 4.5];

const peakPower = (curve: [number, number][]) => curve.reduce((m, [rpm, nm]) => Math.max(m, rpm * nm), 0);

/** `works`: power factor of a rival's race build (see OwnedCar.works) */
export function applyUpgrades(spec: CarSpec, upgrades: Upgrades, tune: FineTune, works = 1): EffectiveSpec {
  const u = cleanUpgrades(upgrades);
  const t = clampTune(tune, spec.id);
  const turbo = spec.engine.turbo || u.turbo > 0;
  const limiter = spec.engine.limiter + u.engine * 100 + u.ecu * 80;
  const stretch = limiter / spec.engine.limiter;
  // supercharged and NA cars get a smaller step per turbo stage than factory turbo cars
  const chargeGain = (spec.engine.turbo ? 0.07 : 0.06) * u.turbo;
  const boostGain = turbo ? 0.3 * (t.boost - 0.5) : 0;
  const curve = spec.engine.curve.map(([rpm, nm]): [number, number] => {
    const rel = clamp((rpm - spec.engine.idle) / (spec.engine.limiter - spec.engine.idle), 0, 1);
    const factor = (1 + 0.045 * u.engine) * (1 + chargeGain) * (1 + u.intake * (0.006 + 0.012 * rel)) *
      (1 + 0.012 * u.exhaust) * (1 + 0.012 * u.ecu) * (1 + boostGain) * works;
    return [rpm > spec.engine.idle ? rpm * stretch : rpm, nm * factor];
  });
  const massKg = spec.massKg * (1 - 0.03 * u.weight);
  const shot = t.nitroShot;
  // the final drive is matched to the build (trap speed ~ cube root of power to weight),
  // so every build uses all its gears on the quarter mile
  const power = peakPower(curve) / (1 + boostGain); // nitro is too short to gear for
  const gearing = Math.cbrt((peakPower(spec.engine.curve) * massKg) / (power * spec.massKg)) * stretch;
  return {
    ...spec,
    massKg,
    cdA: spec.cdA * (1 - 0.008 * u.suspension),
    engine: { ...spec.engine, turbo, limiter, redline: spec.engine.redline + limiter - spec.engine.limiter, curve },
    gears: spec.gears.map((g, i) => g * t.gears[i]),
    finalDrive: spec.finalDrive * gearing * t.finalDrive,
    stages: u,
    gripMu: (1 + 0.5 * (works - 1)) * TIRE_MU[u.tires] * (CAR_GRIP[spec.id][0] + ((CAR_GRIP[spec.id][1] - CAR_GRIP[spec.id][0]) * u.tires) / 5),
    efficiency: (spec.drivetrain === 'FWD' ? 0.89 : spec.drivetrain === 'RWD' ? 0.87 : 0.84) + 0.007 * u.gearbox,
    inertia: (0.08 + spec.engine.cylinders * 0.007) * (1 - 0.04 * u.weight), // kg m² flywheel
    turboLag: spec.engine.turbo ? 0.28 + 0.06 * u.turbo + 0.22 * t.boost : 0.2 + 0.07 * u.turbo + 0.2 * t.boost,
    safeBoost: 0.45 + 0.08 * u.engine,
    boost: turbo ? t.boost : 0,
    nitroTorque: NITRO_TORQUE[u.nitro] * (0.65 + 0.8 * shot),
    nitroDuration: NITRO_SECONDS[u.nitro] * (1.4 - 0.75 * shot),
    nitroShot: shot,
    tirePressure: t.tirePressure,
    pressureOpt: clamp(2.05 - 0.17 * u.tires + (massKg - 1400) / 2500, 1.0, 2.25),
  };
}

export interface IdealRun { et: number; trapKmh: number; zeroTo100: number; sixtyFt: number }

/** 1000 m are driven with a longer final drive, otherwise every car would sit on the limiter from 600 m on */
const LONG_GEARING = 0.8;
export const forFormat = (eff: EffectiveSpec, format: RaceFormat): EffectiveSpec =>
  (format === 'kilometre' ? { ...eff, finalDrive: eff.finalDrive * LONG_GEARING } : eff);

/** flawless driver: warm tyres, perfect launch, perfect shifts, no reaction time. `eff` is the plain build, see forFormat */
export function idealRun(build: EffectiveSpec, wet = false, format: RaceFormat = 'quarter'): IdealRun {
  const eff = forFormat(build, format), distance = RACE_DISTANCE[format];
  return run(eff, wet, distance, format === 'roll' ? rollGear(eff, wet).best : 0);
}

/** the gear to floor it in at 80 km/h, and what every other gear costs in seconds */
export function rollGear(eff: EffectiveSpec, wet = false): { best: number; loss: Record<number, number> } {
  const times = new CarSim(eff, wet).rollGears().map(g => ({ g, t: run(eff, wet, 130, g).et }));
  const best = times.reduce((a, b) => (b.t < a.t ? b : a));
  return { best: best.g, loss: Object.fromEntries(times.map(x => [x.g, x.t - best.t])) };
}

/** gear 0 = standing start, otherwise from 80 km/h in that gear */
function run(eff: EffectiveSpec, wet: boolean, distance: number, gear: number): IdealRun {
  const car = new CarSim(eff, wet);
  const driver = new Driver(1);
  if (gear) { car.startRoll(gear, gear, 0); car.rollLaunch(0); } else {
    car.tireTemp = 0.75;
    const throttle = driver.stageThrottle(car);
    for (let i = 0; i < 360; i++) car.idleStep(STEP, throttle);
    car.launch();
  }
  let t = 0, zeroTo100 = 0, sixtyFt = 0, et = 60, trap = 0;
  while (t < 60) {
    const input = driver.drive(car, STEP);
    if (input.shiftUp) car.shiftUp();
    const x0 = car.x, v0 = car.v;
    car.driveStep(STEP, input.throttle, input.nitro);
    t += STEP;
    if (!zeroTo100 && car.v >= 100 / 3.6) zeroTo100 = t - (STEP * (car.v - 100 / 3.6)) / Math.max(1e-9, car.v - v0);
    if (!sixtyFt && car.x >= 18.288) sixtyFt = t - (STEP * (car.x - 18.288)) / (car.x - x0);
    if (car.x >= distance) {
      const over = (car.x - distance) / (car.x - x0);
      et = t - STEP * over;
      trap = (car.v - (car.v - v0) * over) * 3.6;
      break;
    }
  }
  return { et, trapKmh: trap, zeroTo100: zeroTo100 || et, sixtyFt };
}

const perfCache = new Map<string, CarPerf>();
const perfKey = (c: Pick<OwnedCar, 'carId' | 'upgrades' | 'tune' | 'works'>) =>
  `${c.carId}|${UPGRADE_IDS.map(i => c.upgrades[i]).join('')}|${JSON.stringify(c.tune)}|${c.works ?? 1}`;

/** performance index 100..999 from the ideal quarter mile */
export const ratingFromEt = (et: number): number => Math.round(clamp((18 - et) * 100, 100, 999));

export function carPerf(car: Pick<OwnedCar, 'carId' | 'upgrades' | 'tune' | 'works'>): CarPerf {
  const key = perfKey(car);
  const hit = perfCache.get(key);
  if (hit) return hit;
  const eff = applyUpgrades(CAR_SPECS[car.carId], car.upgrades, car.tune, car.works);
  const curve: CarPerf['curve'] = [];
  let hp = 0, nm = 0;
  const { idle, limiter } = eff.engine;
  for (let i = 0; i <= 40; i++) {
    const rpm = idle + ((limiter - idle) * i) / 40;
    const t = torqueAt(eff.engine.curve, rpm);
    const p = (t * rpm * 2 * Math.PI) / 60 / 735.5; // PS
    hp = Math.max(hp, p); nm = Math.max(nm, t);
    curve.push({ rpm: Math.round(rpm), nm: Math.round(t), hp: Math.round(p) });
  }
  const run = idealRun(eff);
  const perf: CarPerf = {
    hp: Math.round(hp), nm: Math.round(nm), massKg: Math.round(eff.massKg), gripMu: Math.round(eff.gripMu * 100) / 100,
    et: run.et, trapKmh: run.trapKmh, zeroTo100: run.zeroTo100, rating: ratingFromEt(run.et), curve,
  };
  if (perfCache.size > 4000) perfCache.clear();
  perfCache.set(key, perf);
  return perf;
}

const timeCache = new Map<string, number>();
/** ideal time over the distance of a format; a handicap race is a classic 402 m run with a head start */
export function formatEt(car: Pick<OwnedCar, 'carId' | 'upgrades' | 'tune' | 'works'>, format: RaceFormat = 'quarter', wet = false): number {
  const f = format === 'handicap' ? 'quarter' : format;
  if (f === 'quarter' && !wet) return carPerf(car).et;
  const key = `${f}${wet}${perfKey(car)}`;
  let et = timeCache.get(key);
  if (et === undefined) {
    et = idealRun(applyUpgrades(CAR_SPECS[car.carId], car.upgrades, car.tune, car.works), wet, f).et;
    if (timeCache.size > 4000) timeCache.clear();
    timeCache.set(key, et);
  }
  return et;
}
/** the quarter-mile time on a wet road; strong rear-wheel drive loses far more than all-wheel drive */
export const wetEt = (car: Pick<OwnedCar, 'carId' | 'upgrades' | 'tune' | 'works'>): number => formatEt(car, 'quarter', true);

const tuneCache = new Map<string, FineTune>();

/** the auto tune of this build if it has been computed before (never triggers the search) */
export function knownAutoTune(car: Pick<OwnedCar, 'carId' | 'upgrades'>): FineTune | null {
  return tuneCache.get(perfKey({ carId: car.carId, upgrades: cleanUpgrades(car.upgrades), tune: defaultTune(car.carId) })) ?? null;
}

/** searches the fine tune with the lowest ideal ET for this build */
export function autoTune(car: Pick<OwnedCar, 'carId' | 'upgrades'>): FineTune {
  const u = cleanUpgrades(car.upgrades);
  const key = perfKey({ carId: car.carId, upgrades: u, tune: defaultTune(car.carId) });
  const hit = tuneCache.get(key);
  if (hit) return { ...hit, gears: [...hit.gears] };
  const spec = CAR_SPECS[car.carId];
  const et = (t: FineTune) => idealRun(applyUpgrades(spec, u, t)).et;
  let best = defaultTune(car.carId);
  best.tirePressure = Math.round(applyUpgrades(spec, u, best).pressureOpt * 20) / 20;
  let bestEt = et(best);
  const tryTune = (change: Partial<FineTune>) => {
    const t = { ...best, ...change };
    const e = et(t);
    if (e < bestEt - 1e-5) { best = t; bestEt = e; }
  };
  const turbo = spec.engine.turbo || u.turbo > 0;
  for (let pass = 0; pass < 2; pass++) {
    const fine = pass === 1;
    for (const d of fine ? [-0.025, 0.025] : [-0.15, -0.1, -0.05, 0.05, 0.1, 0.15, 0.2]) {
      tryTune({ finalDrive: clamp((fine ? best.finalDrive : 1) + d, 0.8, 1.25) });
    }
    if (turbo) for (const d of fine ? [-0.05, 0.05] : [-0.3, -0.2, -0.1, 0.1, 0.2, 0.3, 0.4]) tryTune({ boost: clamp((fine ? best.boost : 0.5) + d, 0, 1) });
    if (u.nitro > 0) for (const v of fine ? [] : [0, 0.25, 0.75, 1]) tryTune({ nitroShot: v });
    for (const d of fine ? [-0.05, 0.05] : [-0.15, 0.15]) tryTune({ tirePressure: clamp(best.tirePressure + d, 0.9, 2.4) });
    for (const i of [0, spec.gears.length - 2, spec.gears.length - 1]) {
      for (const d of fine ? [] : [-0.07, 0.07]) tryTune({ gears: best.gears.map((g, k) => (k === i ? clamp(g + d, 0.85, 1.15) : g)) });
    }
  }
  if (tuneCache.size > 2000) tuneCache.clear();
  tuneCache.set(key, best);
  return { ...best, gears: [...best.gears] };
}

export function makeOwnedCar(carId: CarId, upgrades: Partial<Upgrades> = {}, visual?: CarVisual, tune?: FineTune): OwnedCar {
  const id = CAR_IDS.includes(carId) ? carId : 'hibana';
  return {
    carId: id, visual: visual ?? defaultVisual(id), upgrades: cleanUpgrades(upgrades), tune: tune ?? defaultTune(id),
    bestEt: null, topSpeedKmh: 0, races: 0, wins: 0,
  };
}
