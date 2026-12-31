/**
 * The night league: official races on closed-off streets in five Swiss cities,
 * plus quick races, the daily race and time trials. All people and crews are fictional.
 */
import { CAR_IDS, UPGRADE_IDS } from '../core/types';
import type { CarId, CarVisual, Lang, OwnedCar, Profile, RaceSetup, Rival, TrackId, UpgradeId, Upgrades } from '../core/types';
import { CAR_SPECS } from './cars';
import { applyUpgrades, autoTune, carPerf, defaultTune, makeOwnedCar, noUpgrades, wetEt } from './tuning';
import { defaultVisual } from './styling';
import { dayNumber } from './profile';
import { clamp, hashString, makeRng } from './rng';

type L = Record<Lang, string>;
export interface District { n: number; name: L; track: TrackId; canton: string; crew: string; info: L }

export const DISTRICTS: District[] = [
  { n: 1, name: { de: 'Zürich – Langstrasse', en: 'Zurich – Langstrasse' }, track: 'zurich', canton: 'ZH', crew: 'Kreis 4 Kollektiv',
    info: { de: 'Die Strecke ist gesperrt, die Nachtliga eröffnet. Tuner gegen alte V8.', en: 'Road closed, night league open. Tuners against old V8s.' } },
  { n: 2, name: { de: 'Basel – Kleinhüningen', en: 'Basel – Kleinhüningen' }, track: 'basel', canton: 'BS', crew: 'Hafen Hemis',
    info: { de: 'Zwischen Kränen und Containern regiert das Muscle Car.', en: 'Between cranes and containers the muscle car rules.' } },
  { n: 3, name: { de: 'Bern – Lorraine', en: 'Bern – Lorraine' }, track: 'bern', canton: 'BE', crew: 'Aare Turbo Club',
    info: { de: 'Turbos, Allrad und viel Geduld beim Schrauben.', en: 'Turbos, all-wheel drive and lots of patient wrenching.' } },
  { n: 4, name: { de: 'Genf – Pâquis', en: 'Geneva – Pâquis' }, track: 'geneva', canton: 'GE', crew: 'Les Gros Blocs',
    info: { de: 'Am See zählt nur Hubraum. Sagt jedenfalls die Crew.', en: 'By the lake only displacement counts. So says the crew.' } },
  { n: 5, name: { de: 'Lausanne – Flon', en: 'Lausanne – Flon' }, track: 'lausanne', canton: 'VD', crew: 'Flon Syndicate',
    info: { de: 'Das Finale. Die Besten aus beiden Welten.', en: 'The final. The best of both worlds.' } },
];

const PRIORITY: UpgradeId[] = ['tires', 'engine', 'weight', 'turbo', 'gearbox', 'intake', 'exhaust', 'ecu', 'suspension', 'nitro'];
/** distributes 0..50 upgrade stages evenly, most important first */
export function buildUpgrades(points: number): Upgrades {
  const u = noUpgrades();
  const n = Math.round(clamp(points, 0, 50));
  for (let i = 0; i < n; i++) u[PRIORITY[i % PRIORITY.length]]++;
  return u;
}

function rivalCar(carId: CarId, points: number, visual: Partial<CarVisual>): OwnedCar {
  const upgrades = buildUpgrades(points);
  const tune = defaultTune(carId);
  tune.tirePressure = Math.round(applyUpgrades(CAR_SPECS[carId], upgrades, tune).pressureOpt * 20) / 20;
  return makeOwnedCar(carId, upgrades, { ...defaultVisual(carId), ...visual }, tune);
}

interface Look { paint: string; finish?: CarVisual['paint']['finish']; vinyl?: CarVisual['vinyl']['id']; rim?: number; neon?: string | null }
function styled(carId: CarId, look: Look, district: number, n: number): Partial<CarVisual> {
  const base = defaultVisual(carId);
  return {
    paint: { color: look.paint, finish: look.finish ?? 'metallic', secondary: '#0b0c10' },
    vinyl: { id: look.vinyl ?? 'none', color: '#0b0c10', color2: '#f2f4f5' },
    rim: { ...base.rim, id: look.rim ?? (district + n) % 8, size: Math.min(3, district - 1) },
    parts: {
      bumperF: district >= 3 ? 2 : district - 1, bumperR: district >= 3 ? 1 : 0, skirt: district >= 2 ? 1 : 0,
      hood: (district + n) % 3, spoiler: Math.min(3, district - 1), wide: district >= 4 ? 1 : 0,
    },
    neon: look.neon ?? null, rideHeight: Math.min(1, district * 0.18), tint: 0.2 + district * 0.12,
    plate: `${DISTRICTS[district - 1].canton} ${10000 + ((district * 7919 + n * 3571) % 89999)}`,
  };
}

/**
 * Strength goes up and down on purpose: slow cars with sharp drivers, quick cars with sloppy ones.
 * Every race can be won with a better car or with more tuning.
 * [name, car, upgrade points, skill, color, look, taunt de, taunt en, defeat de, defeat en] */
type Row = [string, CarId, number, number, string, Look, string, string, string, string];
const ROWS: Row[][] = [
  [
    ['Nina «Nitro» Keller', 'hibana', 0, 0, '#39ff14', { paint: '#b6ff00' }, 'Erstes Mal hier? Ich warte im Ziel.', 'First time here? I will wait at the finish.', 'Okay, du kannst was.', 'Okay, you can drive.'],
    ['Sandro «Schraube» Frei', 'stormjaw', 5, 0.5, '#ffae00', { paint: '#5d6236', finish: 'matte' }, 'Mein V8 ist älter als du. Und fitter.', 'My V8 is older than you. And fitter.', 'Er hatte heute Rückenweh.', 'He had a bad back today.'],
    ['Jules «Pixel» Ammann', 'hibana', 11, 0.3, '#00e5ff', { paint: '#00c8ff', vinyl: 'circuit' }, 'Ich habe jeden Meter berechnet.', 'I calculated every metre.', 'Da war wohl ein Rundungsfehler.', 'Must have been a rounding error.'],
    ['Lea «Kupfer» Baumann', 'stormjaw', 11, 0.4, '#ff6a13', { paint: '#a9582b', vinyl: 'stripes' }, 'Importe? Niedlich.', 'Imports? Cute.', 'Niedlich war das nicht.', 'That was not cute.'],
    ['Big Reto', 'stormjaw', 14, 0.45, '#ff2030', { paint: '#c4101c', finish: 'candy', vinyl: 'stripes', neon: '#ff2030' }, 'Die Langstrasse gehört dem Big Block. Setz dein Auto drauf, wenn du dich traust.', 'Langstrasse belongs to the big block. Bet your car if you dare.', 'Zürich ist deins. Basel wird dich fressen.', 'Zurich is yours. Basel will eat you.'],
  ],
  [
    ['Timo «Hafen» Wirz', 'duskrider', 0, 0.3, '#2455ff', { paint: '#1248c4' }, 'Hier riecht es nach Diesel und Niederlage.', 'It smells of diesel and defeat here.', 'Heute war es meine.', 'Today it was mine.'],
    ['Selin «Sirene» Aydin', 'kagero', 18, 0.4, '#ff1fa8', { paint: '#e0128a', vinyl: 'splash', neon: '#ff1fa8' }, 'Hör gut hin. Das sind zwei Rotoren.', 'Listen closely. Those are two rotors.', 'Du warst lauter.', 'You were louder.'],
    ['Dominik «Donner» Graf', 'stormjaw', 20, 0.75, '#ffae00', { paint: '#0b0c10', finish: 'gloss', vinyl: 'flames' }, 'Flammen sind kein Deko. Sie sind ein Versprechen.', 'Flames are not decoration. They are a promise.', 'Versprochen ist gebrochen.', 'Promise broken.'],
    ['Mara «Kran» Stucki', 'yamori', 11, 0.4, '#e8f4ff', { paint: '#f2f4f5', vinyl: 'checker' }, 'Vier Räder, null Ausreden.', 'Four wheels, zero excuses.', 'Gut. Eine Ausrede habe ich doch.', 'Fine. I do have one excuse.'],
    ['Captain Rolf', 'duskrider', 13, 0.5, '#ff2030', { paint: '#6d0a18', finish: 'candy', vinyl: 'stripes', neon: '#ff2030' }, 'Im Hafen legt nur an, wer Hubraum hat.', 'Only displacement docks in this harbour.', 'Leinen los. Bern wartet.', 'Cast off. Bern is waiting.'],
  ],
  [
    ['Fabienne «Boost» Roth', 'yamori', 12, 0.55, '#39ff14', { paint: '#0a5c36', neon: '#39ff14' }, 'Mein Ladedruck ist höher als dein Puls.', 'My boost is higher than your pulse.', 'Jetzt ist mein Puls höher.', 'Now my pulse is higher.'],
    ['Marco «Mutz» Aebi', 'gravelhorn', 20, 0.35, '#ffae00', { paint: '#ffc400', vinyl: 'sideblade' }, 'Gemütlich? Nur beim Reden.', 'Slow? Only when talking.', 'Gäng wie gäng: du gewinnst.', 'As ever: you win.'],
    ['Yuki «Drift» Zaugg', 'akatombo', 11, 0.8, '#00e5ff', { paint: '#f2f4f5', finish: 'pearl', vinyl: 'kanji' }, 'Geradeaus kann ich auch.', 'I can do straight lines too.', 'Kurven wären mir lieber gewesen.', 'I would have preferred corners.'],
    ['Priska «Aare» Lüthi', 'kumotori', 9, 0.45, '#8b3dff', { paint: '#3a1150', neon: '#8b3dff' }, 'Die Aare ist kalt. Ich bin kälter.', 'The Aare is cold. I am colder.', 'Ich taue langsam auf.', 'I am slowly thawing.'],
    ['Professor Turbo', 'kumotori', 12, 0.55, '#00e5ff', { paint: '#1248c4', finish: 'candy', vinyl: 'circuit', neon: '#00e5ff' }, 'Heute Lektion eins: Allrad schlägt Ego.', 'Lesson one today: all-wheel drive beats ego.', 'Ich muss mein Skript überarbeiten.', 'I need to rewrite my notes.'],
  ],
  [
    ['Chloé «Chrome» Favre', 'duskrider', 27, 0.6, '#e8f4ff', { paint: '#b9c0c7', finish: 'chrome' }, 'Schau dich ruhig in meinem Lack an.', 'Go ahead, look at yourself in my paint.', 'Ein Kratzer. In meiner Ehre.', 'A scratch. On my pride.'],
    ['Yannick «Lac» Rochat', 'akatombo', 30, 0.5, '#2455ff', { paint: '#0d1b4c', vinyl: 'splash', neon: '#2455ff' }, 'Ich fahre nur bei Sonnenuntergang. Und gewinne immer.', 'I only race at sunset. And always win.', 'Die Sonne ist untergegangen.', 'The sun has set.'],
    ['Amir «Kompressor» Haddad', 'gravelhorn', 29, 0.8, '#ff6a13', { paint: '#ff6a13', finish: 'candy', vinyl: 'flames' }, 'Sieben Liter. Frag nicht nach dem Verbrauch.', 'Seven litres. Do not ask about fuel economy.', 'Tank leer, Stolz auch.', 'Tank empty, pride too.'],
    ['Inès «Volt» Martin', 'kumotori', 21, 0.6, '#39ff14', { paint: '#15161a', finish: 'matte', vinyl: 'tribal', neon: '#39ff14' }, 'Du siehst mich nur beim Start.', 'You will only see me at the start.', 'Und am Ziel sah ich dich.', 'And at the finish I saw you.'],
    ['Madame Vulkan', 'vexhammer', 19, 0.6, '#ff2030', { paint: '#5b21b6', finish: 'candy', vinyl: 'stripes', neon: '#8b3dff' }, 'Achthundert Pferde. Sie haben Hunger.', 'Eight hundred horses. They are hungry.', 'Satt sind sie nicht. Lausanne gehört dir trotzdem noch nicht.', 'Still hungry. Lausanne is not yours yet.'],
  ],
  [
    ['Luca «Flash» Berset', 'yamori', 35, 0.7, '#ffae00', { paint: '#ffc400', vinyl: 'checker', neon: '#ffae00' }, 'Blinzeln kostet dich das Rennen.', 'Blink and you lose.', 'Ich habe geblinzelt.', 'I blinked.'],
    ['Zoé «Phantom» Dubois', 'akatombo', 48, 0.5, '#e8f4ff', { paint: '#f2f4f5', finish: 'pearl', vinyl: 'kanji', neon: '#e8f4ff' }, 'Niemand hat mich je überholt.', 'Nobody has ever passed me.', 'Bis eben.', 'Until just now.'],
    ['Big Reto 2.0', 'vexhammer', 19, 0.75, '#ff2030', { paint: '#c4101c', finish: 'chrome', vinyl: 'flames', neon: '#ff2030' }, 'Ich habe nachgerüstet. Sehr viel.', 'I upgraded. A lot.', 'Nächstes Jahr. Ganz sicher.', 'Next year. For sure.'],
    ['Kenji «Zero» Moser', 'kumotori', 31, 0.6, '#00e5ff', { paint: '#00c8ff', finish: 'candy', vinyl: 'circuit', neon: '#00e5ff' }, 'Reaktionszeit null. Gnade auch.', 'Zero reaction time. Zero mercy.', 'Du hast mich auf null gesetzt.', 'You zeroed me.'],
    ['Die Königin vom Flon', 'amagumo', 19, 0.7, '#ff1fa8', { paint: '#0b0c10', finish: 'chrome', vinyl: 'sideblade', neon: '#ff1fa8' }, 'Fünf Städte, eine Krone. Meine.', 'Five cities, one crown. Mine.', 'Nimm die Krone. Du hast sie verdient.', 'Take the crown. You earned it.'],
  ],
];

export interface CareerRace { id: string; district: number; index: number; track: TrackId; wet: boolean; purse: number; boss: boolean; rival: Rival }

/** 8 of 25 races run in the rain, every city has at least one; bosses and the final stay dry */
const WET = new Set(['d1r4', 'd2r2', 'd2r4', 'd3r2', 'd3r4', 'd4r2', 'd4r4', 'd5r3']);
const DISTRICT_PURSE = [1500, 3000, 6000, 10500, 18000];

export const CAREER: CareerRace[] = ROWS.flatMap((rows, d) => rows.map((row, i): CareerRace => {
  const [name, carId, points, skill, color, look, tde, ten, dde, den] = row;
  const district = d + 1, index = i + 1, boss = i === 4;
  const id = `d${district}r${index}`;
  return {
    id, district, index, track: DISTRICTS[d].track, wet: WET.has(id), boss,
    purse: Math.round((DISTRICT_PURSE[d] * (1 + 0.12 * i) * (boss ? 2 : 1)) / 100) * 100,
    rival: {
      id: `rival-${id}`, name, crew: DISTRICTS[d].crew, boss, skill, color,
      car: rivalCar(carId, points, styled(carId, look, district, index)),
      taunt: { de: tde, en: ten }, defeat: { de: dde, en: den },
    },
  };
}));

/** pink slips are only offered against district bosses */
export function careerSetup(id: string, opts: { pinkSlip?: boolean } = {}, races = CAREER): RaceSetup {
  const r = races.find(x => x.id === id) ?? races[0];
  return { mode: 'career', track: r.track, wet: r.wet, rival: r.rival, purse: r.purse, bet: 0, pinkSlip: !!opts.pinkSlip && r.boss, stageId: r.id };
}

/* ── quick race, daily, time trial ── */
export type Difficulty = 'easy' | 'medium' | 'hard';
export interface QuickOffer { difficulty: Difficulty; setup: RaceSetup; rivalEt: number; bets: number[] }

/** maxBet in purses: a safe win must not pay like a risky one */
const DIFFICULTY: Record<Difficulty, { offset: number; skill: number; pay: number; maxBet: number }> = {
  easy: { offset: 0.8, skill: 0.3, pay: 0.7, maxBet: 0.5 }, medium: { offset: 0.35, skill: 0.5, pay: 1, maxBet: 1 }, hard: { offset: -0.05, skill: 0.72, pay: 1.7, maxBet: 2 },
};

/** purse of a medium quick race for a car with this performance rating */
export const quickPurse = (rating: number): number => Math.round((600 * Math.pow(2, (clamp(rating, 100, 999) - 250) / 135)) / 50) * 50;

const NAMES = ['Ali', 'Bea', 'Cem', 'Dana', 'Elio', 'Flurin', 'Gina', 'Hannes', 'Ilir', 'Jana', 'Kim', 'Lorin', 'Mila', 'Noé', 'Oli', 'Pia', 'Quirin', 'Rahel', 'Sami', 'Tessa'];
const ALIAS = ['Turbo', 'Blitz', 'Kobra', 'Nebel', 'Komet', 'Pfeil', 'Funke', 'Orkan', 'Ghost', 'Neon', 'Viper', 'Rakete'];

/**
 * one number for how quick a rival turns up: -1..0 badly set up (soft tyres, short gearing),
 * 0..50 upgrade stages, 51 everything fitted and set up properly
 */
function quickCar(carId: CarId, level: number, visual: Partial<CarVisual>): OwnedCar {
  const car = rivalCar(carId, Math.min(level, 50), visual);
  if (level < 0) {
    car.tune.finalDrive = 1 - 0.16 * level;
    car.tune.tirePressure += (car.tune.tirePressure - 0.9) * level;
  } else if (level > 50) car.tune = autoTune(car);
  return car;
}

/** strongest race build a rival may turn up with, as a power factor */
const MAX_WORKS = 2.2;
/** only these are fast enough to be worth a proper set-up */
const TOP_CARS: CarId[] = ['kumotori', 'vexhammer', 'amagumo'];

/**
 * a rival whose car is as close as possible to the wanted quarter-mile time.
 * `wet`: that time is meant for a wet road. `builds`: slower models may come as one-off race builds,
 * so that a fully tuned player still meets the whole field. `taken` cars are avoided, so that offers side by side are different cars.
 */
export function generateRival(rng: () => number, targetEt: number, skill: number, playerCar: CarId, district: number, opts: { taken?: CarId[]; wet?: boolean; builds?: boolean } = {}): Rival {
  const { taken = [], wet = false, builds = false } = opts;
  const time = (c: OwnedCar) => (wet ? wetEt(c) : carPerf(c).et);
  const et = (id: CarId, level: number) => time(quickCar(id, level, {}));
  const race = (id: CarId, works: number) => { const c = quickCar(id, 50, {}); return time(works > 1 ? { ...c, works } : c); };
  const scene = CAR_SPECS[playerCar].scene;
  const wantOther = rng() < 0.65;
  const free = CAR_IDS.filter(id => !taken.includes(id));
  // how far the wanted time lies outside the range this car can be built to
  const top = (id: CarId) => (TOP_CARS.includes(id) && targetEt < 9.5 ? 51 : 50);
  const miss = (id: CarId) => Math.max(0, (builds ? race(id, MAX_WORKS) : et(id, top(id))) - targetEt, targetEt - et(id, -1));
  const closest = Math.min(...free.map(miss));
  let pool = free.filter(id => miss(id) <= closest + 0.05);
  const rivals = pool.filter(id => (CAR_SPECS[id].scene !== scene) === wantOther);
  if (rivals.length) pool = rivals;
  const carId = pool[Math.floor(rng() * pool.length)];
  // higher levels are quicker: narrow the range down around the wanted time
  let level: number, works = 1;
  if (builds && targetEt < et(carId, 50)) {
    let lo = 1, hi = MAX_WORKS;
    for (let i = 0; i < 7; i++) { const mid = (lo + hi) / 2; if (race(carId, mid) > targetEt) lo = mid; else hi = mid; }
    level = 50; works = Math.round(hi * 100) / 100;
  } else if (targetEt >= et(carId, 0)) {
    let lo = -1, hi = 0;
    for (let i = 0; i < 6; i++) { const mid = (lo + hi) / 2; if (et(carId, mid) > targetEt) lo = mid; else hi = mid; }
    level = (lo + hi) / 2;
  } else if (targetEt <= et(carId, 50)) level = Math.abs(et(carId, top(carId)) - targetEt) < et(carId, 50) - targetEt ? top(carId) : 50;
  else {
    let lo = 0, hi = 50;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (et(carId, mid) > targetEt) lo = mid; else hi = mid; }
    level = Math.abs(et(carId, lo) - targetEt) < Math.abs(et(carId, hi) - targetEt) ? lo : hi;
  }
  const name = `${NAMES[Math.floor(rng() * NAMES.length)]} «${ALIAS[Math.floor(rng() * ALIAS.length)]}»`;
  const colors = ['#00e5ff', '#ff1fa8', '#8b3dff', '#39ff14', '#ffae00', '#ff2030'];
  const color = colors[Math.floor(rng() * colors.length)];
  const paints = ['#c4101c', '#1248c4', '#ffc400', '#0b0c10', '#f2f4f5', '#5b21b6', '#00a3a1', '#ff6a13'];
  const look: Look = { paint: paints[Math.floor(rng() * paints.length)], neon: rng() < 0.5 ? color : null };
  const d = DISTRICTS[district - 1];
  const car = quickCar(carId, level, styled(carId, look, district, 1 + Math.floor(rng() * 5)));
  return {
    id: `quick-${name}`, name, crew: d.crew, boss: false, skill, color,
    car: works > 1 ? { ...car, works } : car,
    taunt: { de: 'Bereit? Die Strecke ist gesperrt, die Ampel nicht.', en: 'Ready? The road is closed, the lights are not.' },
    defeat: { de: 'Sauber gefahren. Revanche?', en: 'Clean run. Rematch?' },
  };
}

const activeCar = (p: Profile): OwnedCar => p.cars[p.active] ?? makeOwnedCar('hibana');

export function quickRaces(profile: Profile, seed: number): QuickOffer[] {
  const car = activeCar(profile), perf = carPerf(car);
  const taken: CarId[] = [];
  const names: Difficulty[] = ['easy', 'medium', 'hard'];
  const found = names.map((difficulty, i) => {
    const rng = makeRng((seed >>> 0) * 31 + i);
    const district = 1 + Math.floor(rng() * 5);
    const rival = generateRival(rng, perf.et + DIFFICULTY[difficulty].offset, DIFFICULTY[difficulty].skill, car.carId, district, { taken });
    taken.push(rival.car.carId);
    return { rival, district, wet: rng() < 0.15, et: carPerf(rival.car).et };
  });
  // the slowest car is always the easy offer, the quickest the hard one
  found.sort((a, b) => b.et - a.et);
  return names.map((difficulty, i) => {
    const d = DIFFICULTY[difficulty], { district, wet, et } = found[i];
    const rival = { ...found[i].rival, skill: d.skill };
    const purse = Math.round((quickPurse(perf.rating) * d.pay) / 50) * 50;
    const setup: RaceSetup = { mode: 'quick', track: DISTRICTS[district - 1].track, wet, rival, purse, bet: 0, pinkSlip: false };
    const bets = [...new Set([0, 0.5, 1, 2].filter(m => m <= d.maxBet).map(m => Math.round(purse * m)).filter(b => b <= profile.cash))];
    return { difficulty, setup, rivalEt: et, bets };
  });
}

export function withBet(setup: RaceSetup, bet: number, cash: number): RaceSetup {
  return { ...setup, bet: setup.mode === 'quick' ? Math.round(clamp(bet, 0, Math.max(0, cash))) : 0 };
}

export const dailySeed = (date: string): number => hashString('neon402:' + date);

/** same track, weather and rival type for everyone on one day; strength follows the player's car */
export function dailyRace(profile: Profile, date: string): { setup: RaceSetup; done: boolean; seed: number } {
  const seed = dailySeed(date), rng = makeRng(seed), car = activeCar(profile), perf = carPerf(car);
  const district = 1 + Math.floor(rng() * 5);
  const wet = rng() < 0.25;
  const rival = generateRival(rng, perf.et + rng() * 0.6 - 0.1, 0.55 + rng() * 0.2, car.carId, district);
  // turning the clock back does not bring a won race back
  const ahead = profile.daily.challengeDone ? dayNumber(profile.daily.challengeDone) - dayNumber(date) : NaN;
  const done = ahead >= 0 && ahead < 8;
  return {
    done, seed,
    setup: { mode: 'daily', track: DISTRICTS[district - 1].track, wet, rival, purse: done ? 0 : quickPurse(perf.rating) * 3, bet: 0, pinkSlip: false, stageId: `daily:${date}` },
  };
}

/** alone against the clock; money only for a new personal best */
export function timeTrialSetup(profile: Profile, track: TrackId, wet = false): RaceSetup {
  return { mode: 'timetrial', track, wet, rival: null, purse: Math.round(quickPurse(carPerf(activeCar(profile)).rating) / 3), bet: 0, pinkSlip: false };
}

/** upgrade stages a car has in total (0..50) */
export const upgradeLevel = (u: Upgrades): number => UPGRADE_IDS.reduce((s, id) => s + u[id], 0);
