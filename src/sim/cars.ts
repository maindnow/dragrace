import type { CarId, CarSpec } from '../core/types';

/** Fictional cars loosely based on real archetypes. Torque curves are full-boost values. */
export const CAR_SPECS: Record<CarId, CarSpec> = {
  hibana: {
    id: 'hibana', brand: 'Kitsuro', model: 'Hibana', year: 1998, tier: 1, price: 9000, respect: 1, scene: 'asia',
    tagline: { de: 'Klein, leicht, gierig nach Drehzahl.', en: 'Small, light, hungry for revs.' },
    massKg: 1085, drivetrain: 'FWD',
    engine: { label: '1.6 L I4 High-Rev', cylinders: 4, layout: 'I', idle: 900, redline: 8400, limiter: 8700, turbo: false,
      curve: [[900, 95], [2000, 128], [3000, 141], [4000, 147], [5000, 150], [6000, 164], [7000, 172], [7600, 174], [8200, 168], [8700, 153]] },
    gears: [3.47, 2.31, 1.76, 1.42, 1.19, 1.0], finalDrive: 5.66, wheelRadius: 0.31, cdA: 0.66, wheelbase: 2.62, cgHeight: 0.5, frontWeight: 0.62,
  },
  stormjaw: {
    id: 'stormjaw', brand: 'Ironvale', model: 'Stormjaw', year: 1969, tier: 1, price: 9500, respect: 1, scene: 'muscle',
    tagline: { de: 'V8, Heckantrieb, grosses Grinsen.', en: 'V8, rear drive, big grin.' },
    massKg: 1680, drivetrain: 'RWD',
    engine: { label: '5.7 L Small-Block V8', cylinders: 8, layout: 'V', idle: 750, redline: 5800, limiter: 6200, turbo: false,
      curve: [[750, 261], [1800, 386], [2600, 438], [3200, 458], [4000, 438], [4800, 396], [5400, 344], [6200, 271]] },
    gears: [3.15, 2.08, 1.55, 1.24, 1.0], finalDrive: 4.55, wheelRadius: 0.34, cdA: 0.88, wheelbase: 2.74, cgHeight: 0.54, frontWeight: 0.56,
  },
  kagero: {
    id: 'kagero', brand: 'Shirokaze', model: 'Kagero', year: 1996, tier: 2, price: 16000, respect: 2, scene: 'asia',
    tagline: { de: 'Zwei Rotoren, zwei Lader, null Geduld.', en: 'Two rotors, two turbos, zero patience.' },
    massKg: 1340, drivetrain: 'RWD',
    engine: { label: '1.3 L Twin-Turbo Rotary', cylinders: 2, layout: 'R', idle: 850, redline: 8000, limiter: 8500, turbo: true,
      curve: [[850, 121], [2000, 197], [3000, 258], [4000, 293], [5000, 308], [6000, 301], [6500, 293], [7500, 265], [8500, 222]] },
    gears: [3.47, 2.31, 1.76, 1.42, 1.19, 1.0], finalDrive: 5.29, wheelRadius: 0.32, cdA: 0.62, wheelbase: 2.43, cgHeight: 0.46, frontWeight: 0.5,
  },
  duskrider: {
    id: 'duskrider', brand: 'Ironvale', model: 'Duskrider', year: 2020, tier: 2, price: 26000, respect: 3, scene: 'muscle',
    tagline: { de: 'Moderner V8. Laut ist ein Argument.', en: 'Modern V8. Loud is an argument.' },
    massKg: 1790, drivetrain: 'RWD',
    engine: { label: '5.0 L V8', cylinders: 8, layout: 'V', idle: 800, redline: 7400, limiter: 7600, turbo: false,
      curve: [[800, 311], [2000, 457], [3000, 519], [4000, 565], [4600, 587], [5500, 565], [6500, 514], [7000, 483], [7600, 430]] },
    gears: [3.4, 2.28, 1.74, 1.41, 1.18, 1.0], finalDrive: 4.66, wheelRadius: 0.34, cdA: 0.77, wheelbase: 2.72, cgHeight: 0.5, frontWeight: 0.53,
  },
  yamori: {
    id: 'yamori', brand: 'Tenrai', model: 'Yamori', year: 2006, tier: 2, price: 30000, respect: 4, scene: 'asia',
    tagline: { de: 'Allrad-Rallyebiest mit vier Türen.', en: 'All-wheel rally beast with four doors.' },
    massKg: 1480, drivetrain: 'AWD',
    engine: { label: '2.0 L Turbo I4', cylinders: 4, layout: 'I', idle: 850, redline: 7600, limiter: 7900, turbo: true,
      curve: [[850, 130], [2000, 240], [3000, 370], [3500, 392], [4500, 385], [5500, 355], [6500, 312], [7200, 272], [7900, 230]] },
    gears: [3.3, 2.25, 1.72, 1.4, 1.18, 1.0], finalDrive: 5.06, wheelRadius: 0.32, cdA: 0.74, wheelbase: 2.63, cgHeight: 0.5, frontWeight: 0.59,
  },
  gravelhorn: {
    id: 'gravelhorn', brand: 'Dunmarrow', model: 'Gravelhorn', year: 1970, tier: 3, price: 40000, respect: 5, scene: 'muscle',
    tagline: { de: 'Big Block. Kleine Kurvenliebe.', en: 'Big block. Little love for corners.' },
    massKg: 1780, drivetrain: 'RWD',
    engine: { label: '7.2 L Big-Block V8', cylinders: 8, layout: 'V', idle: 750, redline: 5800, limiter: 6200, turbo: false,
      curve: [[750, 452], [1800, 617], [2500, 689], [3200, 720], [4000, 689], [4800, 637], [5400, 576], [6200, 463]] },
    gears: [3.15, 2.08, 1.55, 1.24, 1.0], finalDrive: 4.1, wheelRadius: 0.34, cdA: 0.9, wheelbase: 2.97, cgHeight: 0.55, frontWeight: 0.55,
  },
  akatombo: {
    id: 'akatombo', brand: 'Kitsuro', model: 'Akatombo', year: 1997, tier: 3, price: 46000, respect: 6, scene: 'asia',
    tagline: { de: 'Der Reihensechser, der alles aushält.', en: 'The straight six that takes anything.' },
    massKg: 1560, drivetrain: 'RWD',
    engine: { label: '3.0 L Twin-Turbo I6', cylinders: 6, layout: 'I', idle: 750, redline: 6800, limiter: 7200, turbo: true,
      curve: [[750, 192], [2000, 363], [3000, 444], [3600, 479], [4500, 472], [5600, 454], [6400, 408], [7200, 343]] },
    gears: [3.47, 2.31, 1.76, 1.42, 1.19, 1.0], finalDrive: 4.42, wheelRadius: 0.33, cdA: 0.66, wheelbase: 2.55, cgHeight: 0.47, frontWeight: 0.52,
  },
  kumotori: {
    id: 'kumotori', brand: 'Tenrai', model: 'Kumotori', year: 2002, tier: 4, price: 68000, respect: 7, scene: 'asia',
    tagline: { de: 'Elektronik, Allrad und sehr böse Absichten.', en: 'Electronics, all-wheel drive and bad intentions.' },
    massKg: 1590, drivetrain: 'AWD',
    engine: { label: '2.6 L Twin-Turbo I6', cylinders: 6, layout: 'I', idle: 900, redline: 8000, limiter: 8300, turbo: true,
      curve: [[900, 180], [2500, 350], [3500, 480], [4400, 535], [5500, 525], [6800, 470], [7500, 415], [8300, 345]] },
    gears: [3.4, 2.28, 1.74, 1.41, 1.18, 1.0], finalDrive: 4.8, wheelRadius: 0.33, cdA: 0.7, wheelbase: 2.67, cgHeight: 0.48, frontWeight: 0.55,
  },
  vexhammer: {
    id: 'vexhammer', brand: 'Dunmarrow', model: 'Vexhammer', year: 2021, tier: 4, price: 95000, respect: 9, scene: 'muscle',
    tagline: { de: 'Kompressor, 800 PS, Reifen auf Abruf.', en: 'Supercharged, 800 hp, tyres on standby.' },
    massKg: 2040, drivetrain: 'RWD',
    engine: { label: '6.2 L Supercharged V8', cylinders: 8, layout: 'V', idle: 800, redline: 6300, limiter: 6500, turbo: false,
      curve: [[800, 560], [2000, 800], [3000, 920], [4000, 980], [4800, 975], [5500, 940], [6300, 860], [6500, 820]] },
    gears: [3.2, 2.2, 1.7, 1.39, 1.17, 1.0], finalDrive: 3.49, wheelRadius: 0.34, cdA: 0.86, wheelbase: 2.95, cgHeight: 0.52, frontWeight: 0.56,
  },
  amagumo: {
    id: 'amagumo', brand: 'Shirokaze', model: 'Amagumo', year: 2020, tier: 5, price: 220000, respect: 11, scene: 'asia',
    tagline: { de: 'Mittelmotor. Allrad. Endgegner.', en: 'Mid-engine. All-wheel drive. Final boss.' },
    massKg: 1680, drivetrain: 'AWD',
    engine: { label: '3.5 L Mid-Engine Twin-Turbo V6', cylinders: 6, layout: 'V', idle: 900, redline: 8000, limiter: 8300, turbo: true,
      curve: [[900, 330], [2500, 600], [3500, 740], [4500, 765], [5500, 745], [6500, 700], [7500, 630], [8300, 550]] },
    gears: [3.68, 2.51, 1.94, 1.58, 1.34, 1.16, 1.0], finalDrive: 4.37, wheelRadius: 0.34, cdA: 0.68, wheelbase: 2.63, cgHeight: 0.43, frontWeight: 0.43,
  },
};

export const STARTER_CARS: CarId[] = ['hibana', 'stormjaw'];
