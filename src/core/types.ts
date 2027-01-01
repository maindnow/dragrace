/**
 * NEON 402 – shared contract. Owned by the orchestrator.
 * Every module (sim, render, audio, ui) depends on this file and never on each other.
 * Units: SI (m, s, kg, W, Nm) unless the name says otherwise.
 * World: +Y up, cars face -Z, the start line is z = 0, the finish is z = -402.336.
 */
export const QUARTER_MILE = 402.336;
export const EIGHTH_MILE = 201.168;

/** Asian tuner scene (hibana, kagero, yamori, kumotori, akatombo, amagumo) and American muscle (stormjaw, duskrider, gravelhorn, vexhammer) */
export type CarId = 'hibana' | 'kagero' | 'yamori' | 'kumotori' | 'akatombo' | 'amagumo' | 'stormjaw' | 'duskrider' | 'gravelhorn' | 'vexhammer' | 'tsumuji' | 'oboro' | 'coldharrow' | 'slagrunner'
  | 'gallowmane' | 'bramblefang' | 'nightrasp' | 'yoarashi' | 'tetsuarashi'
  | 'cindercrow' | 'velvetthorn' | 'finnegale' | 'silberfluh' | 'gratvogel' | 'minazuki';
export const CAR_IDS: CarId[] = ['hibana', 'stormjaw', 'tsumuji', 'kagero', 'coldharrow', 'duskrider', 'yamori', 'gravelhorn', 'oboro', 'akatombo', 'slagrunner', 'kumotori', 'vexhammer', 'amagumo',
  'bramblefang', 'gallowmane', 'yoarashi', 'nightrasp', 'tetsuarashi',
  'minazuki', 'cindercrow', 'velvetthorn', 'finnegale', 'gratvogel', 'silberfluh'];
/** classic = the old cars that only turn up in barns */
export type CarScene = 'asia' | 'muscle' | 'classic';
/** closed-off streets in Swiss cities, one per career district */
export type CityId = 'zurich' | 'basel' | 'bern' | 'geneva' | 'lausanne';
/** tracks outside the cities, built in code for any distance (render/sites.ts); they open up after some races */
export type SiteId = 'tunnel' | 'airfield';
export type TrackId = CityId | SiteId;
export const CITY_IDS: CityId[] = ['zurich', 'basel', 'bern', 'geneva', 'lausanne'], SITE_IDS: SiteId[] = ['tunnel', 'airfield'];
export const TRACK_IDS: TrackId[] = [...CITY_IDS, ...SITE_IDS];
/** rain = wet road; fog = damp road that still grips like a dry one; dawn = just before sunrise, dry */
export type Weather = 'clear' | 'rain' | 'fog' | 'dawn';
export const WEATHERS: Weather[] = ['clear', 'rain', 'fog', 'dawn'];
/** quarter = classic 402 m; roll = 402 m from 80 km/h; handicap = 402 m, the slower car leaves first; sprint = 201 m; kilometre = 1000 m */
export type RaceFormat = 'quarter' | 'roll' | 'handicap' | 'sprint' | 'kilometre';
export const RACE_FORMATS: RaceFormat[] = ['quarter', 'roll', 'handicap', 'sprint', 'kilometre'];
export const RACE_DISTANCE: Record<RaceFormat, number> = { quarter: QUARTER_MILE, roll: QUARTER_MILE, handicap: QUARTER_MILE, sprint: EIGHTH_MILE, kilometre: 1000 };
/** rolling start: both cars begin ROLL_LEAD m before the start line (distance -ROLL_LEAD) at ROLL_SPEED and cross it side by side on green */
export const ROLL_SPEED = 80 / 3.6, ROLL_LEAD = 60;
export type Lang = 'de' | 'en';

/* ───────────── visuals ───────────── */
export type PaintFinish = 'gloss' | 'metallic' | 'pearl' | 'candy' | 'matte' | 'chrome';
export type VinylId = 'none' | 'stripes' | 'sideblade' | 'tribal' | 'flames' | 'splash' | 'kanji' | 'circuit' | 'checker';
export interface CarVisual {
  carId: CarId;
  paint: { color: string; finish: PaintFinish; secondary: string };
  vinyl: { id: VinylId; color: string; color2: string };
  rim: { id: number; color: string; size: number };      // id 0..7, size 0..3 (+0..3 inch)
  /** index per slot, 0 = stock */
  parts: { bumperF: number; bumperR: number; skirt: number; hood: number; spoiler: number; wide: number };
  neon: string | null;                                    // underglow colour
  tint: number;                                           // 0..1 window tint
  rideHeight: number;                                     // 0 (stock) .. 1 (slammed)
  camber: number;                                         // 0..1
  caliper: string;
  headlight: string;
  plate: string;                                          // Swiss style, canton + digits, max 10 chars, e.g. 'ZH 402402'
  rust: number;                                           // 0 (as new) .. 1 (barn find: matte, rusty)
}
export type PartSlot = keyof CarVisual['parts'];
/** number of options per slot incl. stock – every car GLB ships all of them */
export const PART_COUNTS: Record<PartSlot, number> = { bumperF: 3, bumperR: 2, skirt: 2, hood: 3, spoiler: 4, wide: 2 };
export const RIM_COUNT = 8;

/* ───────────── performance / tuning ───────────── */
export type UpgradeId = 'engine' | 'turbo' | 'intake' | 'exhaust' | 'ecu' | 'gearbox' | 'nitro' | 'tires' | 'weight' | 'suspension';
export const UPGRADE_IDS: UpgradeId[] = ['engine', 'turbo', 'intake', 'exhaust', 'ecu', 'gearbox', 'nitro', 'tires', 'weight', 'suspension'];
export type Upgrades = Record<UpgradeId, number>;         // 0..5
export interface FineTune {
  finalDrive: number;      // multiplier 0.8..1.25
  gears: number[];         // multiplier per gear 0.85..1.15
  tirePressure: number;    // bar 0.9..2.4
  nitroShot: number;       // 0..1 long+soft .. short+violent
  boost: number;           // 0..1
}
export interface OwnedCar { carId: CarId; visual: CarVisual; upgrades: Upgrades; tune: FineTune; bestEt: number | null; topSpeedKmh: number; races: number; wins: number;
  /** true once the player has changed the fine tune by hand; otherwise it is re-optimised after every upgrade */
  tuneManual?: boolean;
  /** rivals only: a one-off race build, 1 = none, 2 = twice the power on matching tyres. Never passed on to the player. */
  works?: number;
  /** best times over the other formats; bestEt stays the classic 402 m */
  bests?: Bests;
  /** barn find: steps done so far, money put in, race count at the last step. All five done = one-off */
  restore?: Restoration }
export type Bests = Partial<Record<Exclude<RaceFormat, 'quarter'>, number>>;
export type RestoreStep = 'engine' | 'chassis' | 'body' | 'paint' | 'interior';
export const RESTORE_STEPS: RestoreStep[] = ['engine', 'chassis', 'body', 'paint', 'interior'];
export interface Restoration { done: RestoreStep[]; paid: number; at: number }
export interface CarSpec {
  id: CarId; brand: string; model: string; year: number; tagline: Record<Lang, string>;
  tier: 1 | 2 | 3 | 4 | 5; price: number; respect: number; // price in CHF, required respect level
  scene: CarScene;
  /** never sold by the dealer and never staked; the price is only the base for restoration and sale */
  barnOnly?: true;
  /** two sentences shown when the restoration is done */
  story?: Record<Lang, string>;
  massKg: number; drivetrain: 'FWD' | 'RWD' | 'AWD';
  engine: { label: string; cylinders: number; layout: 'I' | 'V' | 'R'; idle: number; redline: number; limiter: number;
            /** normalised torque curve, [rpm, Nm] */ curve: [number, number][]; turbo: boolean };
  gears: number[]; finalDrive: number; wheelRadius: number; cdA: number; wheelbase: number; cgHeight: number; frontWeight: number;
}
/** result of spec + upgrades + tune */
export interface CarPerf { hp: number; nm: number; massKg: number; gripMu: number; et: number; trapKmh: number; zeroTo100: number; rating: number; curve: { rpm: number; nm: number; hp: number }[] }

/* ───────────── race ───────────── */
export type RacePhase = 'burnout' | 'stage' | 'countdown' | 'race' | 'finish';
export type ShiftGrade = 'perfect' | 'good' | 'early' | 'late' | 'limiter';
export type LaunchGrade = 'perfect' | 'good' | 'bog' | 'spin' | 'foul';
export interface DriverInput {
  throttle: number;        // 0..1 analog pedal
  shiftUp: boolean;        // edge, consumed once per step
  shiftDown: boolean;
  nitro: boolean;          // held
  launch: boolean;         // edge – drops the clutch
}
export interface CarState {
  distance: number; speed: number; accel: number; rpm: number; gear: number; // gear 0 = N, 1..n
  throttle: number; slip: number;        // 0 = full grip .. 1 = heavy wheelspin
  nitroLeft: number; nitroActive: boolean; boost: number;   // 0..1
  tireTemp: number;                      // 0..1 (optimum ≈ 0.75)
  pitch: number;                         // rad, + = nose up (weight transfer / wheelie)
  engineHealth: number;                  // 0..1
  shifting: boolean; launched: boolean; finished: boolean;
  /** green window on the tach for the next shift / launch, in rpm */
  zone: { perfectLo: number; perfectHi: number; goodLo: number; goodHi: number } | null;
}
export type RaceEvent =
  | { t: 'tree'; lane: 0 | 1 | 'both'; light: 'prestage' | 'stage' | 'amber1' | 'amber2' | 'amber3' | 'green' | 'red' }
  | { t: 'launch'; lane: 0 | 1; grade: LaunchGrade; reaction: number }
  | { t: 'shift'; lane: 0 | 1; grade: ShiftGrade; gear: number }
  | { t: 'nitro'; lane: 0 | 1; on: boolean }
  | { t: 'backfire'; lane: 0 | 1 } | { t: 'blowoff'; lane: 0 | 1 } | { t: 'limiter'; lane: 0 | 1 }
  | { t: 'streak'; count: number } | { t: 'split'; lane: 0 | 1; mark: '60ft' | '1/8' | '1/4'; time: number; speed: number }
  | { t: 'finish'; lane: 0 | 1; et: number; trap: number } | { t: 'phase'; phase: RacePhase };
export interface RaceSnapshot { phase: RacePhase; time: number; raceTime: number; cars: [CarState, CarState | null];
  /** seconds until the green light of each lane, negative once it is on; the lanes only differ in a handicap race */
  wait?: [number, number] }
export interface Bonus { id: 'win' | 'perfectLaunch' | 'perfectShifts' | 'streak' | 'photoFinish' | 'personalBest' | 'cleanRun' | 'underdog' | 'topSpeed' | 'bet' | 'firstWin' | 'wheelie' | 'carSold' | 'mission'; label: Record<Lang, string>; cash: number; respect: number }
export interface RaceResult {
  win: boolean; foul: boolean; et: number; trapKmh: number; reaction: number; rivalEt: number | null; margin: number | null;
  sixtyFt: number; eighth: number; perfectShifts: number; shifts: number; bonuses: Bonus[]; cash: number; respect: number;
  carWon: CarId | null; levelUp: boolean; personalBest: boolean;
  /** time at 402 m, 0 if the race is shorter */
  quarter: number;
  mission?: { id: MissionId; ok: boolean };
}
/** optional task the player may pick before a race */
export type MissionId = 'noNitro' | 'allPerfect' | 'close' | 'noSpin' | 'slowTrap' | 'launch' | 'comeback' | 'reaction';
/** the one habit every named rival has */
export type HabitId = 'hothead' | 'jumpy' | 'nervy' | 'slowpoke' | 'saver' | 'rainshy';
export interface Rival { id: string; name: string; crew: string; boss: boolean; car: OwnedCar; skill: number; taunt: Record<Lang, string>; defeat: Record<Lang, string>; color: string;
  /** named rivals: career race they belong to (d1r1..d5r5) and their habit */
  who?: string; habit?: HabitId }
export interface RaceSetup { mode: 'career' | 'quick' | 'timetrial' | 'daily' | 'challenge' | 'cup'; track: TrackId; wet: boolean; /** wet === (weather === 'rain') */ weather: Weather; format: RaceFormat; rival: Rival | null; purse: number; bet: number; pinkSlip: boolean; stageId?: string; mission?: MissionId }

/* ───────────── settings / profile ───────────── */
export type Quality = 'auto' | 'low' | 'medium' | 'high' | 'ultra';
export interface Settings { lang: Lang; quality: Quality; music: number; sfx: number; haptics: boolean; showFps: boolean; autoStage: boolean; motionBlur: boolean; assist: boolean; raceCam: PlayerCam }
/** cameras the player can choose for the run */
export type PlayerCam = 'chase' | 'low';
export type ChallengeKind = 'duel' | 'rain' | 'revenge' | 'series' | 'scene' | 'pink';
/** a race someone offers the player on the map; the rival follows from these values */
export interface Challenge {
  id: string; kind: ChallengeKind; track: TrackId; seed: number; round: number; // round 1..3 of a series
  et: number; purse: number;                                                    // the car it was made for (rain: its time in the wet)
  scene?: CarScene; from?: string;                                              // allowed cars; career race the rival lost
  /** missing in saves up to 1.3.1 = classic, dry or rain by kind */ format?: RaceFormat; weather?: Weather;
  limit?: number; /** car for car: models the player already had */ owned?: CarId[];                                                               // car against car: highest price of the rival's car
}
/** knock-out tournament with eight drivers; everybody but the player follows from the seed */
export interface Cup {
  seed: number; track: TrackId; weather: Weather; format: RaceFormat;
  /** the car as it was entered; et = its ideal time in these conditions */
  car: OwnedCar; et: number; fee: number; purse: number;
  round: number; state: 'open' | 'lost' | 'won';
  /** 2 = entered since 1.5.0; older ones keep the cars their rivals had */
  v?: 2;
}
export interface BarnFind { carId: CarId; price: number; seed: number }
export interface Profile {
  version: 1; cash: number; respectXp: number; level: number; cars: OwnedCar[]; active: number;
  careerDone: string[];
  /** season 1 is the written career; later ones are measured against the best car at their start */
  season: { n: number; et: number; wet: number; purse: number; /** ideal times over the other formats, missing in seasons begun before 1.4 */ by?: Bests; /** begun after the two tracks outside the cities were open: two races are driven there */ away?: true }; challenges: Challenge[];
  stats: { races: number; wins: number; perfectShifts: number; bestEt: number | null; earned: number; bests?: Bests };
  daily: { lastClaim: string | null; streak: number; challengeDone: string | null }; tutorialDone: boolean; settings: Settings;
  cup: Cup | null; cups: { entered: number; won: number };
  barn: BarnFind | null; /** race count when the last barn find turned up */ barnAt: number;
  /** how many finds have turned up so far, and the classics taken home at least once (also if sold since) */ finds: number; found: CarId[];
  /** explanations already shown, and named rivals already met */
  seen: string[]; met: string[];
}

/* ───────────── render contract (src/render/index.ts exports `class View implements ViewApi`) ───────────── */
export type GarageFocus = 'hero' | 'front' | 'rear' | 'wheel' | 'side' | 'hood' | 'engine' | 'title';
export type RaceCam = 'chase' | 'low' | 'side' | 'hood' | 'cinematic' | 'title';
export interface ViewStats { fps: number; drawCalls: number; triangles: number; scale: number; quality: Exclude<Quality, 'auto'> }
export interface ViewApi {
  init(onProgress: (p: number, label: string) => void): Promise<void>;
  resize(): void;
  setQuality(q: Quality): void;
  setMotionBlur(on: boolean): void;
  /** switches to the garage showing one car; repeated calls update it live */
  showGarage(car: CarVisual, focus: GarageFocus): Promise<void>;
  /** user orbit/zoom in garage, deltas in px */
  orbit(dx: number, dy: number, zoom: number): void;
  /** distance: where the finish gantry, the finish camera and the boards stand, in m from the start line */
  setupRace(track: TrackId, weather: Weather, player: CarVisual, rival: CarVisual | null, distance: number): Promise<void>;
  /** title screen: both cars at the start line in the rain; frame() then takes null */
  showTitle(player: CarVisual, rival: CarVisual): Promise<void>;
  setRaceCam(cam: RaceCam): void;
  raceEvent(e: RaceEvent): void;
  /** call once per frame. In the garage pass null. */
  frame(dt: number, snap: RaceSnapshot | null): void;
  /** freeze-frame PNG for share / result screen */
  snapshot(): string;
  stats(): ViewStats;
}

/* ───────────── audio contract (src/audio/index.ts exports `class GameAudio implements AudioApi`) ───────────── */
export type Sfx = 'uiTap' | 'uiBack' | 'uiBuy' | 'uiDeny' | 'treeAmber' | 'treeGreen' | 'treeRed' | 'shift' | 'shiftPerfect' | 'shiftBad' | 'blowoff' | 'backfire' | 'nitroStart' | 'win' | 'lose' | 'cash' | 'levelUp' | 'spray' | 'wrench' | 'crowd';
export interface EngineVoice { cylinders: number; layout: 'I' | 'V' | 'R'; turbo: boolean; idle: number; limiter: number; exhaust: number }
export interface AudioApi {
  unlock(): Promise<void>;                               // call from first user gesture
  setVolumes(music: number, sfx: number): void;
  playMusic(kind: 'menu' | 'garage' | 'race' | 'none'): void;
  sfx(name: Sfx, gain?: number): void;
  startEngine(lane: 0 | 1, voice: EngineVoice): void;
  stopEngines(): void;
  updateEngine(lane: 0 | 1, s: { rpm: number; throttle: number; slip: number; speed: number; nitro: boolean; boost: number; relDistance: number }): void;
  /** reverb of a tunnel on engines and effects, 0 = open air .. 1 */
  setEcho(k: number): void;
  suspend(): void; resume(): void;
}
