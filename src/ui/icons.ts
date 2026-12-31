/** own icon set: 24 grid, 1.75 stroke, mitred corners */
const P: Record<string, string> = {
  back: 'M15 4l-8 8 8 8', next: 'M9 4l8 8-8 8', up: 'M4 15l8-8 8 8', down: 'M4 9l8 8 8-8',
  close: 'M5 5l14 14M19 5L5 19', check: 'M4 13l5 5L20 6', plus: 'M12 4v16M4 12h16', minus: 'M4 12h16',
  lock: 'M6 11h12v10H6zM8 11V7l2-3h4l2 3v4', play: 'M7 4l12 8-12 8z', pause: 'M8 4v16M16 4v16',
  flag: 'M5 22V3h14l-3 5 3 5H5', map: 'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15M15 6v15',
  camera: 'M3 7h4l2-3h6l2 3h4v13H3zM12 10a3.5 3.5 0 100 7 3.5 3.5 0 000-7z', bolt: 'M13 2L5 13h6l-1 9 9-12h-6z', clock: 'M9 2h6M12 5a8 8 0 100 16 8 8 0 000-16zM12 9v4l3 2',
  calendar: 'M4 5h16v16H4zM4 10h16M8 2v5M16 2v5', dealer: 'M3 20V9l9-5 9 5v11M7 20v-7h10v7M7 16h10',
  gauge: 'M4 18a9 9 0 1116 0M12 15l5-6', sliders: 'M6 3v7M6 14v7M3 12h6M12 3v11M12 18v3M9 16h6M18 3v3M18 10v11M15 8h6',
  spray: 'M8 9h8v12H8zM10 9V5h4v4M14 6h2M18 4h1M20 6h1M18 8h1', gear: 'M12 8.5a3.5 3.5 0 100 7 3.5 3.5 0 000-7zM10 2h4l.6 3 2.6 1.5 2.9-1 2 3.5-2.3 2v2l2.3 2-2 3.5-2.9-1-2.6 1.500-.6 3h-4l-.6-3-2.600-1.500-2.900 1-2-3.500 2.300-2v-2l-2.300-2 2-3.500 2.900 1L9.400 5z',
  engine: 'M7 8h9l3 3h2v7h-3l-2 2H9l-3-3H4v-6h3zM9 8V5h6v3M2 11v6', turbo: 'M12 6a7 7 0 107 7V6h-7zM12 10a3 3 0 100 6 3 3 0 000-6z',
  intake: 'M3 8h8l5 3h5v3h-5l-5 3H3zM7 8v9', exhaust: 'M2 13h9l2-3h7v8h-7l-2-3H2M17 6c2 0 2-3 4-3', chip: 'M6 6h12v12H6zM10 10h4v4h-4zM9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4',
  gearbox: 'M5 5v14M12 5v14M19 5v7M5 12h14', nitro: 'M8 8h8v13H8zM10 8V5h4v3M9 2h6M8 12h8', tire: 'M12 3a9 9 0 100 18 9 9 0 000-18zM12 8a4 4 0 100 8 4 4 0 000-8zM12 3v5M12 16v5M3 12h5M16 12h5',
  weight: 'M8 7h8l4 14H4zM12 3a2 2 0 100 4 2 2 0 000-4z', spring: 'M7 3h10M7 21h10M8 6l8 2-8 3 8 2-8 3 8 2',
  paint: 'M4 4h13v6H4zM17 7h3v6h-9v3M9 16h4v6H9z', vinyl: 'M3 20L14 4h3L6 20zM11 20L21 6v5l-6 9z', rim: 'M12 3a9 9 0 100 18 9 9 0 000-18zM12 3v18M4 8l16 8M20 8L4 16',
  parts: 'M3 17l2-6 5-1 3-4h5l3 7v4h-2M3 17h3M10 17h5M6 17a2 2 0 104 0 2 2 0 00-4 0zM15 17a2 2 0 104 0 2 2 0 00-4 0z', neon: 'M3 9h18l-2 5H5zM5 19l1-2M12 20v-3M19 19l-1-2',
  stance: 'M3 8h18M7 12v6M17 12v6M4 21h16M9 12l-2 3-2-3M19 12l-2 3-2-3', lamp: 'M11 5c-5 0-8 3-8 7s3 7 8 7zM14 7h7M14 12h7M14 17h7', plate: 'M2 7h20v10H2zM6 10v4M10 10h3v4h-3zM16 10h3l-2 4',
  share: 'M12 15V3M7 8l5-5 5 5M5 12v9h14v-9', retry: 'M5 9a8 8 0 11-1 5M4 3v6h6', garage: 'M3 21V8l9-5 9 5v13M6 21v-9h12v9M6 15h12M6 18h12',
  cash: 'M3 6h18v12H3zM12 9a3 3 0 100 6 3 3 0 000-6z', star: 'M12 3l2.600 6 6.400.6-4.800 4.300 1.400 6.300L12 17l-5.600 3.200 1.400-6.300L3 9.600 9.400 9z',
  vs: 'M3 6l5 12 5-12M21 7h-5l-1 4 6 2-1 5h-5', del: 'M9 5h12v14H9l-6-7zM12 9l6 6M18 9l-6 6', auto: 'M4 20L12 3l8 17M7 14h10', drop: 'M12 3l6 9a6 6 0 11-12 0z',
};

export type IconName = keyof typeof P;
export function icon(name: string, size = 22): SVGSVGElement {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('width', String(size));
  s.setAttribute('height', String(size));
  s.setAttribute('aria-hidden', 'true');
  s.classList.add('ic');
  const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  p.setAttribute('d', P[name] ?? P.close);
  s.append(p);
  return s;
}
