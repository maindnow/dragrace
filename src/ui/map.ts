/** stylised night map of Switzerland (own drawing from rough coordinates) */
import type { TrackId } from '../core/types';

/** tracks without an entry sit at the lower edge of the map */
export const CITY_POS: Partial<Record<TrackId, [number, number]>> = {
  zurich: [8.54, 47.37], basel: [7.59, 47.56], bern: [7.44, 46.95], geneva: [6.14, 46.2], lausanne: [6.63, 46.52],
  // invented places: a pass road in the Alps and a high valley in the east
  tunnel: [8.34, 46.46], airfield: [9.72, 46.77],
};

const W = 620, HG = 400, LON0 = 5.85, LAT0 = 47.9, KX = W / 4.75, KY = KX * 1.45;
export const project = ([lon, lat]: [number, number]): [number, number] => [(lon - LON0) * KX, (LAT0 - lat) * KY];
const place = (id: TrackId): [number, number] => CITY_POS[id] ?? [9.6, 45.95];
export const percent = (id: TrackId): [number, number] => { const [x, y] = project(place(id)); return [(x / W) * 100, (y / HG) * 100]; };

const BORDER = '5.96,46.13 6.06,46.24 6.10,46.33 6.07,46.46 6.13,46.56 6.45,46.77 6.43,46.93 6.66,47.02 6.95,47.24 7.06,47.34 6.90,47.36 6.99,47.49 7.14,47.49 7.38,47.43 7.52,47.52 7.59,47.59 7.68,47.53 7.82,47.59 8.10,47.56 8.23,47.61 8.42,47.57 8.56,47.62 8.45,47.68 8.57,47.80 8.73,47.75 8.86,47.69 9.17,47.66 9.42,47.58 9.56,47.49 9.67,47.45 9.65,47.36 9.53,47.27 9.48,47.17 9.50,47.05 9.62,47.06 9.88,47.01 10.13,46.85 10.23,46.93 10.38,46.99 10.47,46.93 10.49,46.62 10.39,46.55 10.24,46.63 10.05,46.54 10.16,46.42 10.14,46.23 9.96,46.38 9.72,46.29 9.54,46.31 9.45,46.50 9.25,46.45 9.28,46.33 9.16,46.17 9.01,46.03 9.02,45.82 8.91,45.83 8.79,45.98 8.86,46.07 8.72,46.10 8.60,46.12 8.45,46.25 8.44,46.46 8.30,46.41 8.14,46.29 8.09,46.14 7.87,45.93 7.55,45.98 7.10,45.87 6.90,46.04 6.79,46.14 6.86,46.35 6.80,46.39 6.55,46.45 6.30,46.39 6.25,46.31 6.31,46.20 6.12,46.14';
const LAKES = [
  '6.15,46.22 6.20,46.31 6.25,46.38 6.38,46.46 6.52,46.50 6.66,46.51 6.82,46.47 6.92,46.41 6.84,46.39 6.66,46.40 6.50,46.41 6.38,46.37 6.28,46.32 6.21,46.25',
  '6.64,46.78 6.78,46.88 6.90,46.98 7.03,47.01 6.95,46.93 6.76,46.80', '7.09,47.06 7.24,47.13 7.19,47.07',
  '8.54,47.36 8.66,47.28 8.80,47.22 8.93,47.21 8.82,47.24 8.70,47.25 8.60,47.33',
  '9.04,47.70 9.20,47.68 9.38,47.67 9.55,47.55 9.60,47.49 9.45,47.52 9.30,47.60 9.18,47.66',
  '8.31,47.05 8.44,47.02 8.55,47.00 8.62,46.92 8.58,46.91 8.55,46.98 8.44,46.97 8.36,46.99',
  '7.62,46.75 7.74,46.69 7.86,46.68 7.74,46.72', '7.89,46.70 8.05,46.76 7.99,46.72', '9.11,47.13 9.30,47.12 9.14,47.11',
  '8.85,46.17 8.76,46.12 8.68,46.05 8.73,46.07 8.80,46.11',
];

const pts = (s: string) => s.split(' ').map(p => project(p.split(',').map(Number) as [number, number]).map(v => v.toFixed(1)).join(',')).join(' ');

export function mapSvg(route: TrackId[], reached: number): string {
  const line = (ids: TrackId[]) => ids.map(id => project(place(id)).map(v => v.toFixed(1)).join(',')).join(' ');
  let grid = '';
  for (let x = 20; x < W; x += 40) grid += `<path d="M${x} 0V${HG}"/>`;
  for (let y = 20; y < HG; y += 40) grid += `<path d="M0 ${y}H${W}"/>`;
  return `<svg viewBox="0 0 ${W} ${HG}" aria-hidden="true">
<g stroke="rgba(220,235,255,.05)" stroke-width="1">${grid}</g>
<polygon points="${pts(BORDER)}" fill="#0C1118" stroke="rgba(220,235,255,.55)" stroke-width="1.6" stroke-linejoin="round"/>
<polygon points="${pts(BORDER)}" fill="none" stroke="rgba(220,235,255,.12)" stroke-width="7" stroke-linejoin="round"/>
<g fill="#123049" stroke="#4FB3FF" stroke-opacity=".5" stroke-width="1">${LAKES.map(l => `<polygon points="${pts(l)}"/>`).join('')}</g>
<polyline points="${line(route)}" fill="none" stroke="rgba(220,235,255,.4)" stroke-width="2" stroke-dasharray="3 7"/>
${reached > 1 ? `<polyline points="${line(route.slice(0, reached))}" fill="none" stroke="#FFB02E" stroke-width="3"/>` : ''}
</svg>`;
}

/** city marker drawn like a small rev counter: needle = races won */
export function markerSvg(won: number, total: number): string {
  const f = total ? won / total : 0;
  const at = (a: number, r: number) => `${(28 + Math.cos(a) * r).toFixed(1)},${(28 + Math.sin(a) * r).toFixed(1)}`;
  const a0 = Math.PI * 0.75, sweep = Math.PI * 1.5;
  let ticks = '';
  for (let i = 0; total && i <= total; i++) { const a = a0 + (sweep * i) / total; ticks += `<path d="M${at(a, 24)}L${at(a, 18)}" stroke="${i <= won && won ? '#FFB02E' : '#DCEBFF'}" stroke-width="2"/>`; }
  const end = a0 + sweep * f;
  const arc = f > 0 ? `<path d="M${at(a0, 24)}A24 24 0 ${sweep * f > Math.PI ? 1 : 0} 1 ${at(end, 24)}" fill="none" stroke="#FFB02E" stroke-width="3"/>` : '';
  return `<svg viewBox="0 0 56 56" width="52" height="52" aria-hidden="true"><circle class="dial" cx="28" cy="28" r="26"/>${ticks}${arc}<path d="M28,28L${at(end, 17)}" stroke="#FFB02E" stroke-width="3"/><circle cx="28" cy="28" r="3.5" fill="#DCEBFF"/></svg>`;
}
