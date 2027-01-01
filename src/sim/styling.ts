/** Paint, parts and other cosmetics with prices in CHF. */
import { PART_COUNTS } from '../core/types';
import type { CarId, CarVisual, Lang, PaintFinish, PartSlot, VinylId } from '../core/types';

export interface Named { name: Record<Lang, string> }
export interface PaintColor extends Named { id: string; hex: string }
const paint = (id: string, hex: string, de: string, en: string): PaintColor => ({ id, hex, name: { de, en } });

export const PAINTS: PaintColor[] = [
  paint('alpine', '#f2f4f5', 'Alpweiss', 'Alpine White'),
  paint('silver', '#b9c0c7', 'Silberpfeil', 'Silver Arrow'),
  paint('gunmetal', '#4b535c', 'Gunmetal', 'Gunmetal'),
  paint('midnight', '#0b0c10', 'Mitternacht', 'Midnight'),
  paint('rosso', '#c4101c', 'Feuerrot', 'Fire Red'),
  paint('cherry', '#6d0a18', 'Schwarzkirsche', 'Black Cherry'),
  paint('tangerine', '#ff6a13', 'Mandarine', 'Tangerine'),
  paint('copper', '#a9582b', 'Kupfer', 'Copper'),
  paint('sunburst', '#ffc400', 'Sonnengelb', 'Sunburst'),
  paint('gold', '#b8953f', 'Gold', 'Gold'),
  paint('acid', '#b6ff00', 'Giftgrün', 'Acid Green'),
  paint('racing', '#0a5c36', 'Renngrün', 'Racing Green'),
  paint('teal', '#00a3a1', 'Petrol', 'Teal'),
  paint('turquoise', '#4fb3ad', 'Türkis', 'Turquoise'),
  paint('ice', '#8fd8ff', 'Gletscher', 'Glacier'),
  paint('cyan', '#00c8ff', 'Neon Cyan', 'Neon Cyan'),
  paint('bayside', '#1248c4', 'Hafenblau', 'Harbour Blue'),
  paint('navy', '#0d1b4c', 'Tiefsee', 'Deep Sea'),
  paint('violet', '#5b21b6', 'Ultraviolett', 'Ultraviolet'),
  paint('grape', '#3a1150', 'Aubergine', 'Aubergine'),
  paint('magenta', '#e0128a', 'Magenta', 'Magenta'),
  paint('rose', '#ff8fb8', 'Kirschblüte', 'Cherry Blossom'),
  paint('cream', '#efe3c8', 'Rahm', 'Cream'),
  paint('sand', '#c9b38c', 'Wüstensand', 'Desert Sand'),
  paint('olive', '#5d6236', 'Armeegrün', 'Army Olive'),
  paint('brown', '#3d2314', 'Espresso', 'Espresso'),
];

export const FINISHES: (Named & { id: PaintFinish; price: number })[] = [
  { id: 'gloss', price: 0, name: { de: 'Glanz', en: 'Gloss' } },
  { id: 'metallic', price: 600, name: { de: 'Metallic', en: 'Metallic' } },
  { id: 'matte', price: 900, name: { de: 'Matt', en: 'Matte' } },
  { id: 'pearl', price: 1400, name: { de: 'Perleffekt', en: 'Pearl' } },
  { id: 'candy', price: 2200, name: { de: 'Candy', en: 'Candy' } },
  { id: 'chrome', price: 5000, name: { de: 'Chrom', en: 'Chrome' } },
];

export const VINYLS: (Named & { id: VinylId; price: number })[] = [
  { id: 'none', price: 0, name: { de: 'Ohne', en: 'None' } },
  { id: 'stripes', price: 400, name: { de: 'Rennstreifen', en: 'Racing Stripes' } },
  { id: 'sideblade', price: 500, name: { de: 'Seitenklinge', en: 'Side Blade' } },
  { id: 'checker', price: 500, name: { de: 'Zielflagge', en: 'Chequered' } },
  { id: 'splash', price: 700, name: { de: 'Farbspritzer', en: 'Splash' } },
  { id: 'tribal', price: 800, name: { de: 'Tribal', en: 'Tribal' } },
  { id: 'flames', price: 900, name: { de: 'Flammen', en: 'Flames' } },
  { id: 'kanji', price: 900, name: { de: 'Kanji', en: 'Kanji' } },
  { id: 'circuit', price: 1200, name: { de: 'Platine', en: 'Circuit' } },
];

export const RIMS: (Named & { id: number; price: number })[] = [
  ['Serie', 'Stock', 0], ['Fünfstern', 'Five Star', 900], ['Doppelspeiche', 'Twin Spoke', 1200], ['Vielspeiche', 'Mesh', 1500],
  ['Tiefbett', 'Deep Dish', 1800], ['Turbine', 'Turbine', 2200], ['Drag Star', 'Drag Star', 2600], ['Schmiede Pro', 'Forged Pro', 3400],
].map(([de, en, price], id) => ({ id, price: price as number, name: { de: de as string, en: en as string } }));

/** CHF per extra inch */
export const RIM_SIZE_PRICE = 350;

const part = (de: string, en: string, price: number) => ({ name: { de, en }, price });
export const PARTS: Record<PartSlot, (Named & { price: number })[]> = {
  bumperF: [part('Serie', 'Stock', 0), part('Street', 'Street', 1100), part('Attack', 'Attack', 2400)],
  bumperR: [part('Serie', 'Stock', 0), part('Diffusor', 'Diffuser', 1300)],
  skirt: [part('Serie', 'Stock', 0), part('Sport-Schweller', 'Sport Skirts', 900)],
  hood: [part('Serie', 'Stock', 0), part('Lufteinlass', 'Scoop', 1000), part('Carbon', 'Carbon', 2500)],
  spoiler: [part('Serie', 'Stock', 0), part('Lippe', 'Lip', 500), part('Flügel', 'Wing', 1400), part('GT-Flügel', 'GT Wing', 2800)],
  wide: [part('Serie', 'Stock', 0), part('Breitbau', 'Wide Body', 6500)],
};

/** what fits a car, where that is less than usual. The classics come as they were built: raise a number once the model has the part. */
const NO_PARTS: Record<PartSlot, number> = { bumperF: 1, bumperR: 1, skirt: 1, hood: 1, spoiler: 1, wide: 1 };
const PART_LIMITS: Partial<Record<CarId, Partial<Record<PartSlot, number>>>> = {
  minazuki: NO_PARTS, cindercrow: NO_PARTS, velvetthorn: NO_PARTS, finnegale: NO_PARTS, gratvogel: NO_PARTS, silberfluh: NO_PARTS,
};
/** how many versions of a part there are for this car, the stock one included */
export const partCount = (carId: CarId, slot: PartSlot): number => PART_LIMITS[carId]?.[slot] ?? PART_COUNTS[slot];
/** extra inches the wheel arches have room for */
export const maxRimSize = (carId: CarId): number => (PART_LIMITS[carId] ? 1 : 3);

export const STYLE_PRICES = {
  paint: 400, secondary: 200, vinylColor: 100, rimColor: 250, neon: 1200, tint: 200, rideHeight: 350, camber: 250,
  caliper: 200, headlight: 300, plate: 100,
};

export const NEON_COLORS: PaintColor[] = [
  paint('cyan', '#00e5ff', 'Cyan', 'Cyan'), paint('magenta', '#ff1fa8', 'Magenta', 'Magenta'), paint('violet', '#8b3dff', 'Violett', 'Violet'),
  paint('blue', '#2455ff', 'Blau', 'Blue'), paint('green', '#39ff14', 'Grün', 'Green'), paint('amber', '#ffae00', 'Bernstein', 'Amber'),
  paint('red', '#ff2030', 'Rot', 'Red'), paint('white', '#e8f4ff', 'Weiss', 'White'),
];
export const CALIPER_COLORS: PaintColor[] = [
  paint('red', '#c4101c', 'Rot', 'Red'), paint('yellow', '#ffc400', 'Gelb', 'Yellow'), paint('blue', '#1248c4', 'Blau', 'Blue'),
  paint('green', '#39b54a', 'Grün', 'Green'), paint('black', '#15161a', 'Schwarz', 'Black'), paint('silver', '#b9c0c7', 'Silber', 'Silver'),
];
export const HEADLIGHT_COLORS: PaintColor[] = [
  paint('white', '#f4f8ff', 'Weiss', 'White'), paint('xenon', '#cfe4ff', 'Xenon', 'Xenon'), paint('ice', '#7fc8ff', 'Eisblau', 'Ice Blue'),
  paint('yellow', '#ffd23a', 'Gelb', 'Yellow'), paint('violet', '#b48cff', 'Violett', 'Violet'),
];

const DEFAULT_PAINT: Record<CarId, [string, PaintFinish]> = {
  hibana: ['#f2f4f5', 'gloss'], stormjaw: ['#c4101c', 'gloss'], kagero: ['#ffc400', 'gloss'], duskrider: ['#1248c4', 'metallic'],
  yamori: ['#b9c0c7', 'metallic'], gravelhorn: ['#0b0c10', 'gloss'], akatombo: ['#ff6a13', 'metallic'], kumotori: ['#1248c4', 'metallic'],
  vexhammer: ['#5b21b6', 'metallic'], amagumo: ['#c4101c', 'pearl'],
  minazuki: ['#f2f4f5', 'gloss'], cindercrow: ['#0b0c10', 'matte'], velvetthorn: ['#3a1150', 'gloss'], finnegale: ['#4fb3ad', 'gloss'], gratvogel: ['#6d0a18', 'gloss'], silberfluh: ['#b9c0c7', 'metallic'],
  tsumuji: ['#8fd8ff', 'gloss'], oboro: ['#00a3a1', 'metallic'], coldharrow: ['#4b535c', 'metallic'], slagrunner: ['#a9582b', 'metallic'],
  bramblefang: ['#0a5c36', 'metallic'], gallowmane: ['#0d1b4c', 'metallic'], yoarashi: ['#f2f4f5', 'gloss'], nightrasp: ['#c4101c', 'metallic'], tetsuarashi: ['#b9c0c7', 'metallic'],
};

/** second colour and wheel colour where they belong to the car: cream roof, red wheels */
const DEFAULT_TRIM: Partial<Record<CarId, { secondary?: string; rim?: string }>> = {
  cindercrow: { rim: '#c4101c' }, velvetthorn: { secondary: '#3a1150' }, finnegale: { secondary: '#efe3c8', rim: '#4fb3ad' }, silberfluh: { secondary: '#b9c0c7' }, gratvogel: { secondary: '#6d0a18' },
};

export function defaultVisual(carId: CarId): CarVisual {
  const [color, finish] = DEFAULT_PAINT[carId] ?? DEFAULT_PAINT.hibana;
  return {
    carId,
    paint: { color, finish, secondary: DEFAULT_TRIM[carId]?.secondary ?? '#0b0c10' },
    vinyl: { id: 'none', color: '#0b0c10', color2: '#f2f4f5' },
    rim: { id: 0, color: DEFAULT_TRIM[carId]?.rim ?? '#b9c0c7', size: 0 },
    parts: { bumperF: 0, bumperR: 0, skirt: 0, hood: 0, spoiler: 0, wide: 0 },
    neon: null, tint: 0.2, rideHeight: 0, camber: 0, caliper: '#15161a', headlight: '#f4f8ff', plate: 'ZH 402402', rust: 0,
  };
}

/** price of changing a car from one look to another; going back to stock parts is free */
export function visualCost(from: CarVisual, to: CarVisual): number {
  const p = STYLE_PRICES;
  let cost = 0;
  if (from.paint.color !== to.paint.color) cost += p.paint;
  if (from.paint.finish !== to.paint.finish) cost += FINISHES.find(f => f.id === to.paint.finish)?.price ?? 0;
  if (from.paint.secondary !== to.paint.secondary) cost += p.secondary;
  if (from.vinyl.id !== to.vinyl.id) cost += VINYLS.find(v => v.id === to.vinyl.id)?.price ?? 0;
  else if (to.vinyl.id !== 'none' && (from.vinyl.color !== to.vinyl.color || from.vinyl.color2 !== to.vinyl.color2)) cost += p.vinylColor;
  if (from.rim.id !== to.rim.id) cost += RIMS[to.rim.id]?.price ?? 0;
  if (from.rim.color !== to.rim.color) cost += p.rimColor;
  if (to.rim.size > from.rim.size) cost += (to.rim.size - from.rim.size) * RIM_SIZE_PRICE;
  for (const slot of Object.keys(PART_COUNTS) as PartSlot[]) {
    if (from.parts[slot] !== to.parts[slot]) cost += PARTS[slot][to.parts[slot]]?.price ?? 0;
  }
  if (from.neon !== to.neon && to.neon !== null) cost += p.neon;
  if (from.tint !== to.tint) cost += p.tint;
  if (from.rideHeight !== to.rideHeight) cost += p.rideHeight;
  if (from.camber !== to.camber) cost += p.camber;
  if (from.caliper !== to.caliper) cost += p.caliper;
  if (from.headlight !== to.headlight) cost += p.headlight;
  if (from.plate !== to.plate) cost += p.plate;
  return Math.round(cost);
}
