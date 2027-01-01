/** Side views of the classics as plain shapes, nose to the left: enough to guess, not enough to know. */
import type { CarId } from '../core/types';

interface Shape { /** outline without the wheels, 120 x 40 */ d: string; /** x, radius of front and rear wheel */ w: [number, number, number, number] }
const SHAPES: Partial<Record<CarId, Shape>> = {
  cindercrow: { d: 'M15 17 L18 14 L46 13 L49 12 L53 5 Q54 4 56 4 L79 4 Q83 4 86 8 Q94 13 99 24 L97 30 L30 30 L17 28 Z', w: [20, 6.6, 89, 9] },
  velvetthorn: { d: 'M7 27 Q6 19 12 16 Q24 12 43 12 L53 5 Q56 3.5 62 3.5 Q77 3.5 87 11 Q104 13 111 19 Q114 23 113 28 L110 31 L10 31 Z', w: [27, 7, 91, 6.6] },
  finnegale: { d: 'M4 20 Q4 16 9 15 L42 13 L51 6 Q53 4 57 4 L76 4 Q81 4 85 9 L88 12 L111 7 L116 6 L113 16 L116 20 L115 28 L112 31 L8 31 L4 27 Z', w: [26, 7, 90, 7] },
  gratvogel: { d: 'M7 25 Q7 20 14 18 Q32 13 52 13 L62 6 Q65 4.5 70 5 Q84 7 97 14 L108 16 Q112 19 111 25 L107 30 L12 30 Z', w: [26, 7.6, 91, 7.6] },
  silberfluh: { d: 'M8 23 Q8 13 15 11 Q19 10 24 11 L52 11 L59 5 Q62 3.5 67 3.5 Q82 4 96 14 Q108 22 115 30 L40 31 L14 30 Q8 28 8 23 Z', w: [22, 8, 88, 7.6] },
  minazuki: { d: 'M17 25 Q17 19 24 17 Q36 14 47 14 L55 7 Q57 5.5 62 5.5 L70 6 Q77 7 84 14 L99 16 Q103 18 102 25 L99 30 L21 30 Z', w: [35, 6.6, 86, 6.6] },
};

const NS = 'http://www.w3.org/2000/svg';
export function silhouette(id: CarId, cls = ''): SVGSVGElement {
  const s = SHAPES[id]!, svg = document.createElementNS(NS, 'svg'), ground = 36;
  svg.setAttribute('viewBox', '0 0 120 40');
  svg.setAttribute('class', `silhouette ${cls}`.trim());
  svg.setAttribute('aria-hidden', 'true');
  const add = (tag: string, a: Record<string, string | number>) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, String(a[k])); svg.append(e); };
  add('path', { d: s.d });
  // the gap round the wheel is drawn in the colour of the panel behind it
  for (const [x, r] of [[s.w[0], s.w[1]], [s.w[2], s.w[3]]]) { add('circle', { cx: x, cy: ground - r, r: r + 1.3, class: 'gap' }); add('circle', { cx: x, cy: ground - r, r }); }
  return svg;
}
