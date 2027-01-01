/**
 * The night league: official races on closed-off streets in five Swiss cities,
 * plus quick races, the daily race and time trials. All people and crews are fictional.
 */
import { UPGRADE_IDS } from '../core/types';
import type { CarId, CarVisual, HabitId, Lang, OwnedCar, Profile, RaceFormat, RaceSetup, Rival, TrackId, UpgradeId, Upgrades, Weather } from '../core/types';
import { CAR_SPECS, DEALER_CARS } from './cars';
import { applyUpgrades, autoTune, carPerf, defaultTune, formatEt, makeOwnedCar, noUpgrades } from './tuning';
import { defaultVisual, maxRimSize, partCount } from './styling';
import { dayNumber } from './profile';
import { isWet, openFormats, openTracks, pickFormat, pickTrack, pickWeather, unlocked } from './formats';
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

/** tracks may exist without a district of the career; races there are driven by a crew from anywhere */
export const districtOf = (track: TrackId, seed = 0): number => (DISTRICTS.find(d => d.track === track)?.n ?? 1 + (seed % DISTRICTS.length));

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
  const base = defaultVisual(carId), fit = (slot: keyof CarVisual['parts'], v: number) => Math.min(v, partCount(carId, slot) - 1);
  return {
    paint: { color: look.paint, finish: look.finish ?? 'metallic', secondary: '#0b0c10' },
    vinyl: { id: look.vinyl ?? 'none', color: '#0b0c10', color2: '#f2f4f5' },
    rim: { ...base.rim, id: look.rim ?? (CAR_SPECS[carId].barnOnly ? 0 : (district + n) % 8), size: Math.min(maxRimSize(carId), district - 1) },
    parts: {
      bumperF: fit('bumperF', district >= 3 ? 2 : district - 1), bumperR: fit('bumperR', district >= 3 ? 1 : 0), skirt: fit('skirt', district >= 2 ? 1 : 0),
      hood: fit('hood', (district + n) % 3), spoiler: fit('spoiler', Math.min(3, district - 1)), wide: fit('wide', district >= 4 ? 1 : 0),
    },
    neon: look.neon ?? null, rideHeight: Math.min(1, district * 0.18), tint: 0.2 + district * 0.12,
    plate: `${DISTRICTS[district - 1].canton} ${10000 + ((district * 7919 + n * 3571) % 89999)}`,
  };
}

/**
 * Strength goes up and down on purpose: slow cars with sharp drivers, quick cars with sloppy ones.
 * Every race can be won with a better car or with more tuning.
 * In a handicap race no car helps, only driving, so those two rivals have to be beatable by anyone.
 * [name, car, upgrade points, skill, color, look, taunt de, taunt en, defeat de, defeat en] */
type Row = [string, CarId, number, number, string, Look, string, string, string, string];
const ROWS: Row[][] = [
  [
    ['Nina «Nitro» Keller', 'hibana', 0, 0, '#39ff14', { paint: '#b6ff00' }, 'Erstes Mal hier? Ich warte im Ziel.', 'First time here? I will wait at the finish.', 'Okay, du kannst was.', 'Okay, you can drive.'],
    ['Sandro «Schraube» Frei', 'cindercrow', 0, 0.5, '#ffae00', { paint: '#5d6236', finish: 'matte' }, 'Mein V8 ist älter als du. Und fitter.', 'My V8 is older than you. And fitter.', 'Er hatte heute Rückenweh.', 'He had a bad back today.'],
    ['Jules «Pixel» Ammann', 'hibana', 11, 0.3, '#00e5ff', { paint: '#00c8ff', vinyl: 'circuit' }, 'Ich habe jeden Meter berechnet.', 'I calculated every metre.', 'Da war wohl ein Rundungsfehler.', 'Must have been a rounding error.'],
    ['Lea «Kupfer» Baumann', 'stormjaw', 11, 0.4, '#ff6a13', { paint: '#a9582b', vinyl: 'stripes' }, 'Importe? Niedlich.', 'Imports? Cute.', 'Niedlich war das nicht.', 'That was not cute.'],
    ['Big Reto', 'stormjaw', 14, 0.45, '#ff2030', { paint: '#c4101c', finish: 'candy', vinyl: 'stripes', neon: '#ff2030' }, 'Die Langstrasse gehört dem Big Block. Setz dein Auto drauf, wenn du dich traust.', 'Langstrasse belongs to the big block. Bet your car if you dare.', 'Zürich ist deins. Basel wird dich fressen.', 'Zurich is yours. Basel will eat you.'],
  ],
  [
    ['Timo «Hafen» Wirz', 'duskrider', 0, 0.3, '#2455ff', { paint: '#1248c4' }, 'Hier riecht es nach Diesel und Niederlage.', 'It smells of diesel and defeat here.', 'Heute war es meine.', 'Today it was mine.'],
    ['Selin «Sirene» Aydin', 'kagero', 18, 0.4, '#ff1fa8', { paint: '#e0128a', vinyl: 'splash', neon: '#ff1fa8' }, 'Hör gut hin. Das sind zwei Rotoren.', 'Listen closely. Those are two rotors.', 'Du warst lauter.', 'You were louder.'],
    ['Dominik «Donner» Graf', 'stormjaw', 20, 0.2, '#ffae00', { paint: '#0b0c10', finish: 'gloss', vinyl: 'flames' }, 'Flammen sind keine Deko. Sie sind ein Versprechen.', 'Flames are not decoration. They are a promise.', 'Versprochen ist gebrochen.', 'Promise broken.'],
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
    ['Chloé «Chrome» Favre', 'duskrider', 27, 0.12, '#e8f4ff', { paint: '#b9c0c7', finish: 'chrome' }, 'Schau dich ruhig in meinem Lack an.', 'Go ahead, look at yourself in my paint.', 'Ein Kratzer. In meiner Ehre.', 'A scratch. On my pride.'],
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

export interface CareerRace { id: string; district: number; index: number; track: TrackId; wet: boolean; weather: Weather; format: RaceFormat; purse: number; boss: boolean; rival: Rival }

/** 8 of 25 races run in the rain, every city has at least one; bosses and the final stay dry */
const WET = new Set(['d1r4', 'd2r2', 'd2r4', 'd3r2', 'd3r4', 'd4r2', 'd4r4', 'd5r3']);
const DULL: Record<string, Weather> = { d1r3: 'dawn', d2r3: 'fog', d3r1: 'dawn', d3r3: 'fog', d4r3: 'fog', d5r1: 'dawn', d5r4: 'fog' };
/** 8 of 25 races are driven differently, at most two per city; bosses keep the classic 402 m */
const SPECIAL: Record<string, RaceFormat> = {
  d1r3: 'sprint', d2r1: 'roll', d2r3: 'handicap', d3r1: 'kilometre', d4r1: 'handicap', d4r3: 'kilometre', d5r1: 'sprint', d5r2: 'roll',
};
/** every rival has one habit, it fits what they say */
const HABIT: Record<string, HabitId> = {
  d1r1: 'nervy', d1r2: 'slowpoke', d1r3: 'saver', d1r4: 'rainshy', d1r5: 'hothead',
  d2r1: 'slowpoke', d2r2: 'rainshy', d2r3: 'hothead', d2r4: 'nervy', d2r5: 'saver',
  d3r1: 'hothead', d3r2: 'slowpoke', d3r3: 'jumpy', d3r4: 'rainshy', d3r5: 'saver',
  d4r1: 'nervy', d4r2: 'rainshy', d4r3: 'hothead', d4r4: 'jumpy', d4r5: 'saver',
  d5r1: 'jumpy', d5r2: 'saver', d5r3: 'hothead', d5r4: 'jumpy', d5r5: 'nervy',
};
const DISTRICT_PURSE = [1500, 3000, 6000, 10500, 18000];

export const CAREER: CareerRace[] = ROWS.flatMap((rows, d) => rows.map((row, i): CareerRace => {
  const [name, carId, points, skill, color, look, tde, ten, dde, den] = row;
  const district = d + 1, index = i + 1, boss = i === 4;
  const id = `d${district}r${index}`;
  return {
    id, district, index, track: DISTRICTS[d].track, wet: WET.has(id), weather: WET.has(id) ? 'rain' : DULL[id] ?? 'clear', format: SPECIAL[id] ?? 'quarter', boss,
    purse: Math.round((DISTRICT_PURSE[d] * (1 + 0.12 * i) * (boss ? 2 : 1)) / 100) * 100,
    rival: {
      id: `rival-${id}`, name, crew: DISTRICTS[d].crew, boss, skill, color,
      car: rivalCar(carId, points, styled(carId, look, district, index)),
      taunt: { de: tde, en: ten }, defeat: { de: dde, en: den }, who: id, habit: HABIT[id],
    },
  };
}));

/** up to 1.4.0 Sandro drove a Stormjaw; a tournament that was running at the update goes on with it */
export const CAREER_140: CareerRace[] = CAREER.map(r => r.id !== 'd1r2' ? r
  : { ...r, rival: { ...r.rival, car: rivalCar('stormjaw', 5, styled('stormjaw', { paint: '#5d6236', finish: 'matte' }, 1, 2)) } });

/** pink slips are only offered against district bosses */
export function careerSetup(id: string, opts: { pinkSlip?: boolean } = {}, races = CAREER): RaceSetup {
  const r = races.find(x => x.id === id) ?? races[0];
  return { mode: 'career', track: r.track, wet: r.wet, weather: r.weather, format: r.format, rival: r.rival, purse: r.purse, bet: 0, pinkSlip: !!opts.pinkSlip && r.boss, stageId: r.id };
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

/**
 * What a format changes against the classic run. `gap`: how far a time gap of 402 m shrinks or grows over this distance,
 * `skill`: factor and offset for the rival's skill, `pay`: purse. Measured so that the same player wins equally often everywhere (tests/sim/formats.test.ts).
 */
export const FORMAT_RULE: Record<RaceFormat, { gap: number; skill: [number, number]; pay: number }> = {
  quarter: { gap: 1, skill: [1, 0], pay: 1 }, sprint: { gap: 0.8, skill: [1, 0], pay: 0.9 }, roll: { gap: 0.62, skill: [1, 0.06], pay: 1 },
  handicap: { gap: 0, skill: [1.6, -0.5], pay: 1.1 }, kilometre: { gap: 1.25, skill: [1, 0], pay: 1.15 },
};
/**
 * The time a rival should be good for over this format. `own` is the player's ideal time, `offset` the gap wanted over 402 m.
 * The head start of a handicap race swallows every gap, so there the cars may differ a lot, in both directions.
 */
export function rivalTarget(own: number, offset: number, format: RaceFormat, u: number): number {
  if (format !== 'handicap') return own + offset * FORMAT_RULE[format].gap;
  const d = 0.5 + Math.abs(u - 0.5) * 2;
  return own + (u < 0.5 ? -d * 0.8 : d);
}
export const formatSkill = (skill: number, format: RaceFormat): number => clamp(skill * FORMAT_RULE[format].skill[0] + FORMAT_RULE[format].skill[1], 0, 1);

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
const TOP_CARS: CarId[] = ['yoarashi', 'kumotori', 'nightrasp', 'vexhammer', 'tetsuarashi', 'amagumo'];
const TOP_TIME: Record<RaceFormat, number> = { quarter: 9.5, handicap: 9.5, sprint: 6.6, roll: 7.7, kilometre: 16.6 };

/** builds one model to a time: how close it gets, and the car. `builds` allows one-off race builds beyond 50 upgrade stages */
function builder(targetEt: number, format: RaceFormat, wet: boolean, builds: boolean) {
  const time = (c: OwnedCar) => formatEt(c, format, wet);
  const et = (id: CarId, level: number) => time(quickCar(id, level, {}));
  const race = (id: CarId, works: number) => { const c = quickCar(id, 50, {}); return time(works > 1 ? { ...c, works } : c); };
  const top = (id: CarId) => (TOP_CARS.includes(id) && targetEt < TOP_TIME[format] ? 51 : 50);
  return {
    /** how far the wanted time lies outside the range this car can be built to */
    miss: (id: CarId) => Math.max(0, (builds ? race(id, MAX_WORKS) : et(id, top(id))) - targetEt, targetEt - et(id, -1)),
    /** higher levels are quicker: narrow the range down around the wanted time */
    build(carId: CarId): { level: number; works: number } {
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
      return { level, works };
    },
  };
}

/** the car of a named rival, same model and looks, brought to a wanted time; null if the model cannot do it */
export function rebuildCar(car: OwnedCar, targetEt: number, format: RaceFormat, wet: boolean): OwnedCar | null {
  const b = builder(targetEt, format, wet, true);
  if (b.miss(car.carId) > 0.05) return null;
  const { level, works } = b.build(car.carId), built = quickCar(car.carId, level, car.visual);
  return works > 1 ? { ...built, works } : built;
}

/**
 * a rival whose car is as close as possible to the wanted time over this format (402 m unless given).
 * `wet`: that time is meant for a wet road. `builds`: slower models may come as one-off race builds,
 * so that a fully tuned player still meets the whole field. `taken` cars are avoided, so that offers side by side are different cars.
 */
export function generateRival(rng: () => number, targetEt: number, skill: number, playerCar: CarId, district: number, opts: { taken?: CarId[]; wet?: boolean; builds?: boolean; format?: RaceFormat } = {}): Rival {
  const { taken = [], wet = false, builds = false, format = 'quarter' } = opts;
  const { miss, build } = builder(targetEt, format, wet, builds);
  const scene = CAR_SPECS[playerCar].scene;
  const wantOther = rng() < 0.65;
  const free = DEALER_CARS.filter(id => !taken.includes(id));
  const closest = Math.min(...free.map(miss));
  let pool = free.filter(id => miss(id) <= closest + 0.05);
  const rivals = pool.filter(id => (CAR_SPECS[id].scene !== scene) === wantOther);
  if (rivals.length) pool = rivals;
  const carId = pool[Math.floor(rng() * pool.length)];
  const { level, works } = build(carId);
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

/** somebody from the league who now and then takes over an offer, in a classic, so that the player sees one before finding one */
const GUEST = {
  who: 'guest1', name: 'Elsbeth «Zündung» Notter', color: '#ffae00', habit: 'slowpoke' as HabitId, cars: ['gratvogel', 'minazuki'] as CarId[],
  taunt: { de: 'Ich habe den Wagen neu gekauft. Du warst noch nicht geplant.', en: 'I bought this car new. You were not planned yet.' },
  defeat: { de: 'Nächstes Mal löse ich die Handbremse.', en: 'Next time I will release the handbrake.' },
};
const GUEST_SHARE = 0.2;
/** the same strength as the rival she replaces; null if none of her cars can be built to it */
function guest(rival: Rival, target: number, format: RaceFormat, wet: boolean): Rival | null {
  const { cars, ...person } = GUEST;
  for (const id of cars) {
    const car = rebuildCar(makeOwnedCar(id, undefined, { ...defaultVisual(id), plate: 'AG 1962' }), target, format, wet);
    if (car) return { ...rival, ...person, id: `quick-${person.who}`, car };
  }
  return null;
}

const activeCar = (p: Profile): OwnedCar => p.cars[p.active] ?? makeOwnedCar('hibana');

/** what the player asked for in the quick race; whatever is missing is drawn, the format stays classic */
export interface QuickPick { format?: RaceFormat; weather?: Weather; track?: TrackId }
/** before fog and dawn were around it rained in the same share of races */
const RAIN = { quick: 0.15, daily: 0.25 };

export function quickRaces(profile: Profile, seed: number, pick: QuickPick = {}): QuickOffer[] {
  const car = activeCar(profile), perf = carPerf(car), format = pick.format ?? 'quarter';
  const taken: CarId[] = [], tracks = openTracks(profile);
  const names: Difficulty[] = ['easy', 'medium', 'hard'];
  const found = names.map((difficulty, i) => {
    const rng = makeRng((seed >>> 0) * 31 + i);
    const drawn = pickTrack(rng(), tracks), track = pick.track ?? drawn, u = rng();
    const weather = pick.weather ?? pickWeather(rng(), rng(), RAIN.quick);
    // the cars are compared on a dry road unless the player asks for rain: a shower is part of the game
    const wet = pick.weather === 'rain';
    const target = rivalTarget(formatEt(car, format, wet), DIFFICULTY[difficulty].offset, format, u);
    const rival = generateRival(rng, target, DIFFICULTY[difficulty].skill, car.carId, districtOf(track, seed + i), { taken, format, wet });
    taken.push(rival.car.carId);
    return { rival, track, weather, target, et: formatEt(rival.car, format, wet) };
  });
  const visit = makeRng((seed >>> 0) * 131 + 7), wetAsked = pick.weather === 'rain';
  if (visit() < GUEST_SHARE) {
    const f = found[Math.floor(visit() * 3)], g = guest(f.rival, f.target, format, wetAsked);
    if (g) { f.rival = g; f.et = formatEt(g.car, format, wetAsked); }
  }
  // the slowest car is always the easy offer, the quickest the hard one; in a handicap race the driver decides
  if (format !== 'handicap') found.sort((a, b) => b.et - a.et);
  return names.map((difficulty, i) => {
    const d = DIFFICULTY[difficulty], { track, weather, et } = found[i];
    const rival = { ...found[i].rival, skill: formatSkill(d.skill, format) };
    const purse = Math.round((quickPurse(perf.rating) * d.pay * FORMAT_RULE[format].pay) / 50) * 50;
    const setup: RaceSetup = { mode: 'quick', track, wet: isWet(weather), weather, format, rival, purse, bet: 0, pinkSlip: false };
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
  const track = pickTrack(rng(), openTracks(profile)), drawn = pickWeather(rng(), rng(), RAIN.daily);
  const weather = isWet(drawn) || unlocked(profile, 'setup') ? drawn : 'clear', wet = isWet(weather);
  const format = pickFormat(rng(), rng(), openFormats(profile), wet ? 0 : 0.45);
  const target = rivalTarget(formatEt(car, format), rng() * 0.6 - 0.1, format, rng());
  const rival = generateRival(rng, target, formatSkill(0.55 + rng() * 0.2, format), car.carId, districtOf(track, seed), { format });
  // turning the clock back does not bring a won race back
  const ahead = profile.daily.challengeDone ? dayNumber(profile.daily.challengeDone) - dayNumber(date) : NaN;
  const done = ahead >= 0 && ahead < 8;
  return {
    done, seed,
    setup: { mode: 'daily', track, wet, weather, format, rival, purse: done ? 0 : Math.round(quickPurse(perf.rating) * 3 * FORMAT_RULE[format].pay), bet: 0, pinkSlip: false, stageId: `daily:${date}` },
  };
}

/** alone against the clock; money only for a new personal best */
export function timeTrialSetup(profile: Profile, track: TrackId, weather: Weather = 'clear', format: RaceFormat = 'quarter'): RaceSetup {
  return { mode: 'timetrial', track, wet: isWet(weather), weather, format: format === 'handicap' ? 'quarter' : format, rival: null, purse: Math.round(quickPurse(carPerf(activeCar(profile)).rating) / 3), bet: 0, pinkSlip: false };
}

/** upgrade stages a car has in total (0..50) */
export const upgradeLevel = (u: Upgrades): number => UPGRADE_IDS.reduce((s, id) => s + u[id], 0);
