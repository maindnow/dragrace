/**
 * Nebelfluh tunnel (invented): start inside the mountain, the last 48 m and the finish outside, whatever the distance.
 * Tiled walls, raw concrete above, strip lamps every 12 m, call niches, escape doors, jet fans, cable racks; outside a rock face and a valley.
 */
import * as THREE from 'three';
import type { CityJson } from './assets';
import { rng } from './gl/textures';
import { barriers, crag, fbm, people, portalAt, ridge, shuffle, SIDES, signMesh, smooth, V, Yard, type C3, type Sign, type Site } from './sites';

/** half of the cross section, from the walkway to the crown. Rows 0..4 wall with plinth, tiles and stripe, then the vault */
const VAULT = [[7.60, 0.16], [7.66, 0.55], [7.82, 1.7], [7.88, 2.86], [7.87, 3.08], [7.60, 4.2], [7.00, 5.2], [6.05, 6.1], [4.8, 6.8], [3.3, 7.28], [1.7, 7.52], [0, 7.6]], STRIPE = 4;
const FROM = -150, STEP = 12, LX = 2.75, LY = 7.0;

export function tunnel(distance: number, atlas: THREE.Texture): Site {
  const S = new Yard(200, /Ridge|Valley/), R = rng(11), end = portalAt(distance), signs: Sign[] = [], ramp = (s: number, a: number, b: number) => smooth(s, a - 7, a) * (1 - smooth(s, b, b + 7));
  // wider in the start zone on both sides, then a lay-by on the right every 150 m
  const bays: [number, number][] = []; for (let s = 130; s < end - 60; s += 150) bays.push([s, s + 34]);
  const wide = (s: number, q: number) => { let w = 2.9 * ramp(s, -9, 40); if (q > 0) for (const [a, b] of bays) w = Math.max(w, 2.9 * ramp(s, a, b)); return w; };
  /** x of the wall at height y */
  const wallX = (s: number, q: number, y: number, inset = 0) => { let i = 0; while (i < VAULT.length - 2 && VAULT[i + 1][1] < y) i++; const [xa, ya] = VAULT[i], [xb, yb] = VAULT[i + 1], t = THREE.MathUtils.clamp((y - ya) / (yb - ya), 0, 1); return q * (xa + (xb - xa) * t + wide(s, q) * (1 - smooth(y, 3.2, 7.6)) - inset); };
  // niches: call boxes every 75 m on alternating sides, doors to the escape gallery in between
  const niches: { s: number; q: number; door: boolean }[] = []; for (const q of SIDES) niches.push({ s: 18, q, door: false }); for (let s = 78, i = 0; s < end - 14; s += 37.5, i++) niches.push({ s, q: i & 2 ? 1 : -1, door: i % 2 === 1 }); for (const s of [-30, -72]) niches.push({ s, q: 1, door: false });
  const half = (n: { door: boolean }) => (n.door ? 1.0 : 1.35);

  /* ── light: strip lamps in pairs ── */
  const lamps: { x: number; y: number; s: number }[] = []; for (let s = FROM + 6; s < end - 1; s += STEP) for (const q of SIDES) lamps.push({ x: q * LX, y: LY, s });
  const d = V(0, 0, 0), near = (s: number) => { const i = Math.max(0, Math.floor((s - FROM - 6) / STEP) - 2) * 2; return lamps.slice(i, i + 12); };
  S.light = (p, n) => {
    let e = 0; const s = -p.z; if (s > end + 1) { const k = Math.exp(-(s - end) / 12), a = Math.exp(-((s - distance) ** 2 + (Math.abs(p.x) - 9) ** 2) / 900) * 0.10 * Math.max(0.2, -n.x * Math.sign(p.x)); return 0.24 * k + 0.05 + a; }
    for (const l of near(s)) { d.set(l.x - p.x, l.y - p.y, -l.s - p.z); const r2 = d.lengthSq() + 1.2; e += Math.max(0, d.dot(n)) * Math.max(0.10, d.y / Math.sqrt(r2)) / (r2 * Math.sqrt(r2)) * 26; }
    if (p.y > 1) e *= 1 + 0.30 * Math.cos((s - FROM - 6) / STEP * 2 * Math.PI) * smooth(p.y, 1, 3.5) * (1 - 0.6 * smooth(p.y, 5.5, 7.5)); return Math.min(1.7, e + 0.035 + 0.07 * Math.max(wide(s, 1), wide(s, -1)) / 2.9);
  };

  /* ── lining ── */
  const cols = (from: number, to: number) => { // stations every 3 m, block joints every 12 m, narrow joints between the tile panels
    const l: { s: number; k: number }[] = []; for (let s = from; s < to - 0.01;) { const g = (Math.floor(s / 3 + 1e-4) + 1) * 3, big = Math.abs(s / 12 - Math.round(s / 12)) < 1e-3, on = Math.abs(s / 3 - Math.round(s / 3)) < 1e-3; if (on && s > from) { const w = big ? 0.07 : 0.018; l.push({ s: s - w - 0.01, k: 1 }, { s: s - w, k: big ? 0.18 : 0.5 }, { s: s + w, k: big ? 0.18 : 0.5 }, { s: s + w + 0.01, k: 1 }); } else l.push({ s, k: 1 }); s = Math.min(g, to); }
    l.push({ s: to, k: 1 }); return l;
  };
  for (const q of SIDES) {
    const mine = niches.filter((n) => n.q === q).sort((a, b) => a.s - b.s), ring = (st: { s: number }[], k0: number, k1: number) => st.map(({ s }) => VAULT.slice(k0, k1).map(([x, y]) => V(q * (x + wide(s, q) * (1 - smooth(y, 3.2, 7.6))), y + (y > 3.2 ? wide(s, q) * 0.14 : 0), -s)));
    let a = FROM; for (const b of [...mine.map((n) => [n.s - half(n), n.s + half(n)]), [end, end]]) {
      const st = cols(a, b[0]), dirt = (s: number, y: number) => 0.72 + 0.34 * fbm(s * 0.35, y * 2 + q * 4);
      S.sheet('Plinth', ring(st, 0, 2), (i, j, p) => { const k = st[i].k * (j ? 0.55 : 0.30) * dirt(-p.z, 0); return [k, k * 0.98, k * 0.94]; }, q > 0, (_i, j) => (j ? 1 : 0.5));
      S.sheet('TunnelTiles', ring(st, 1, 4), (i, j, p) => { const k = st[i].k * dirt(-p.z, p.y) * (j ? 1 : 0.62); return [0.95 * k, 0.93 * k, 0.86 * k]; }, q > 0);
      S.sheet('Paint', ring(st, 3, 5), (i) => { const k = 0.5 + 0.5 * st[i].k; return [0.80 * k, 0.30 * k, 0.015 * k]; }, q > 0); a = b[1];
    }
    const sv = cols(FROM, end).filter((t) => t.k > 0.9 || t.k < 0.4);
    S.sheet('TunnelVault', ring(sv, STRIPE, VAULT.length), (i, j, p) => { const k = sv[i].k * (0.50 + 0.85 * fbm(-p.z * 0.19 + q * 9, j * 0.55)) * (1 - 0.25 * smooth(j, 4, 7)); return [0.92 * k, 0.92 * k, 0.90 * k]; }, q > 0);
    // kerb, walkway with cable duct covers
    const fl = Array.from({ length: Math.ceil((end - FROM) / 3) + 1 }, (_, i) => Math.min(end, FROM + i * 3));
    S.sheet('Stone', fl.map((s) => [V(q * 6.5, -0.02, -s), V(q * 6.53, 0.14, -s), V(q * 6.72, 0.16, -s), V(q * 7.2, 0.16, -s), V(wallX(s, q, 0.16) + q * 0.05, 0.16, -s)]), (i, j) => { const k = (j < 2 ? 0.85 : j === 2 ? 0.62 : 0.42) * (0.85 + 0.3 * fbm(i * 0.9, j)); return [k, k * 0.98, k * 0.94]; }, q > 0, (_i, j) => (j === 4 ? 0.5 : 1));
    const pipe = (y: number, inset: number, r: number, c: C3, step = 1, seg = 6) => { const st = fl.filter((_, i) => i % step === 0 || i === fl.length - 1); S.sheet('Metal', st.map((s) => Array.from({ length: seg + 1 }, (_, k) => { const a = k / seg * Math.PI * 2; return V(wallX(s, q, y, inset) + Math.cos(a) * r, y + (y > 3.2 ? wide(s, q) * 0.14 : 0) + Math.sin(a) * r, -s); })), () => c, false); };
    if (q < 0) pipe(3.45, 0.17, 0.085, [0.50, 0.022, 0.016], 2);
    // cable rack: two rails, four cables, a bracket every 3 m
    for (const [o, r, c] of [[0.16, 0.035, 0.03], [0.27, 0.028, 0.02], [0.36, 0.045, 0.025], [0.46, 0.022, 0.16]]) pipe(4.72, o, r, [c, c, c], 2, r > 0.03 ? 5 : 3); for (const o of [0.10, 0.52]) pipe(4.66, o, 0.022, [0.42, 0.43, 0.44], 2, 3);
    for (const s of fl) if (s > FROM && s < end && s % 6 === 0) { const x = wallX(s, q, 4.66), y = 4.63 + wide(s, q) * 0.14; S.bar('Metal', V(x, y, -s), V(x - q * 0.56, y, -s), 0.02, [0.42, 0.43, 0.44], 4); S.bar('Metal', V(x - q * 0.5, y, -s), V(wallX(s, q, 4.15), 4.2 + wide(s, q) * 0.14, -s), 0.016, [0.42, 0.43, 0.44], 4); }
    // the light strips hang on a rail
    S.sheet('Metal', [FROM, ...fl.filter((s) => s % 48 === 0 && s > FROM && s < end), end].map((s) => [[-0.20, 7.18], [-0.20, 7.10], [0.20, 7.10], [0.20, 7.18]].map(([x, y]) => V(q * LX + x, y, -s))), () => [0.16, 0.16, 0.17], false);
  }
  // water marks below the joints, on both halves of the vault
  for (let s = FROM + 12; s < end - 6; s += 12) for (const q of SIDES) if (R() < 0.62) { const w = 0.8 + R() * 1.6, y1 = 5.4 + R() * 1.5, rows = [y1, 4.9, 4.2, 3.5, 3.12].filter((y) => y <= y1), lo = s - w / 2 + 0.3 * (R() - 0.5), u0 = 384 + 128 * R() * 0.4, wd = (y: number) => wide(s, q) * 0.14 * (y > 3.2 ? 1 : 0), B = S.buf('Stain', s), o = B.A.length, n = V(0, 0, 0);
    rows.forEach((y, i) => { const x = wallX(s, q, y, 0.012); n.set(-q, -0.15 - 0.2 * (y - 3), 0).normalize(); for (const t of [0, 1]) { const p = V(x, y + wd(y), -(lo + t * w)); B.vert(p, n, (u0 + t * 70) / 1024, 1 - (385 + 62 * i / (rows.length - 1)) / 512, [1, 1, 1], 1, S.light(p, n)); } }); for (let i = 0; i < rows.length - 1; i++) { const k = o + i * 2; if (q > 0) B.I.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); else B.I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } }

  /* ── niches ── */
  for (const n of niches) {
    const q = n.q, h = half(n), x0 = (y: number) => wallX(n.s, q, y), dep = n.door ? 0.55 : 1.25, xb = x0(0.16) + q * dep, top = 2.86, c: C3 = n.door ? [0.50, 0.52, 0.50] : [0.80, 0.82, 0.78], L = n.door ? 0.75 : 1.5, ys = [0.16, 0.55, 1.7, top];
    S.sheet('Niche', [n.s - h, n.s + h].map((s) => [V(xb, 0.16, -s), V(xb, top, -s)]), (_i, j) => (j ? c : [c[0] * 0.55, c[1] * 0.55, c[2] * 0.55]), q > 0, undefined, L);
    for (const e of [-1, 1]) S.sheet('Niche', ys.map((y) => [V(x0(y), y, -(n.s + e * h)), V(xb, y, -(n.s + e * h))]), () => [c[0] * 0.8, c[1] * 0.8, c[2] * 0.8], e * q > 0, undefined, L * 0.7);
    S.sheet('Niche', [n.s - h, n.s + h].map((s) => [V(x0(top), top, -s), V(xb, top, -s)]), () => [0.3, 0.3, 0.3], q < 0, undefined, L * 0.5); S.sheet('Niche', [n.s - h, n.s + h].map((s) => [V(x0(0.16), 0.17, -s), V(xb, 0.17, -s)]), () => [0.3, 0.3, 0.29], q > 0, undefined, L * 0.6);
    // steel frame, light above
    for (const e of [-1, 1]) S.box('Metal', x0(1.5) - q * 0.02, 1.52, n.s + e * (h + 0.06), 0.22, 2.75, 0.12, n.door ? [0.03, 0.28, 0.12] : [0.62, 0.20, 0.02]); S.box('Metal', x0(top) - q * 0.02, top + 0.06, n.s, 0.24, 0.14, 2 * h + 0.24, n.door ? [0.03, 0.28, 0.12] : [0.62, 0.20, 0.02]);
    S.box(n.door ? 'LightGreen' : 'LightCool', x0(top) + q * 0.22, top - 0.05, n.s, 0.12, 0.05, 2 * h - 0.3, [1, 1, 1]);
    if (n.door) { S.box('Metal', xb - q * 0.05, 1.28, n.s, 0.08, 2.2, 1.5, [0.02, 0.22, 0.10], 0.9); S.box('LightCool', xb - q * 0.10, 1.75, n.s + 0.35, 0.02, 0.55, 0.22, [0.5, 0.5, 0.5]); S.box('Metal', xb - q * 0.12, 1.15, n.s - 0.55, 0.05, 0.05, 0.3, [0.7, 0.7, 0.7], 0.9); signs.push({ x: x0(3.4) - q * 0.22, y: 3.55, s: n.s, w: 1.5, h: 0.75, rot: -q * Math.PI / 2, cell: 'exit' }); for (const e of [-1, 1]) signs.push({ x: x0(3.4) - q * 0.75, y: 3.55, s: n.s + e * 0.08, w: 0.96, h: 0.48, rot: e < 0 ? 0 : Math.PI, cell: 'exit' }); S.box('Metal', x0(3.4) - q * 0.6, 3.83, n.s, 1.25, 0.06, 0.1, [0.1, 0.1, 0.1]); }
    else { S.box('Metal', xb - q * 0.16, 1.35, n.s - 0.55, 0.30, 1.3, 0.9, [0.72, 0.20, 0.015], 1.3); S.box('Metal', xb - q * 0.32, 1.5, n.s - 0.55, 0.03, 0.5, 0.5, [0.05, 0.05, 0.05], 1.3); for (const e of [0.35, 0.68]) S.shape('Metal', new THREE.CylinderGeometry(0.10, 0.10, 0.62, 9), new THREE.Matrix4().makeTranslation(xb - q * 0.18, 0.95, -n.s - e), [0.60, 0.02, 0.015], 1.3); signs.push({ x: xb - q * 0.33, y: 2.35, s: n.s - 0.55, w: 0.62, h: 0.62, rot: -q * Math.PI / 2, cell: 'sos' }); for (const e of [-1, 1]) signs.push({ x: x0(3.5) - q * 0.48, y: 3.55, s: n.s + e * 0.07, w: 0.72, h: 0.72, rot: e < 0 ? 0 : Math.PI, cell: 'sos' }); S.box('Metal', x0(3.5) - q * 0.48, 3.55, n.s, 0.8, 0.8, 0.10, [0.05, 0.05, 0.05]); }
  }

  /* ── equipment ── */
  for (const l of lamps) { S.box('Metal', l.x, l.y + 0.05, l.s, 0.34, 0.12, 4.3, [0.30, 0.30, 0.31]); S.box('LightWarm', l.x, l.y - 0.02, l.s, 0.24, 0.05, 4.1, [1, 1, 1]); }
  for (let s = FROM; s < end; s += 12) for (const q of SIDES) S.box(q > 0 ? 'LightAmber' : 'LightCool', q * 6.62, 0.19, s, 0.10, 0.05, 0.14, [0.4, 0.4, 0.4]);   // kerb markers
  const fan = (x: number, s: number) => { // jet fan: silencer, motor cone, blades, guard, four hangers
    const y = 6.62, at = (z: number) => new THREE.Matrix4().makeRotationX(Math.PI / 2).setPosition(x, y, -s + z); S.shape('Metal', new THREE.CylinderGeometry(0.60, 0.60, 2.2, 20, 1, true), at(0), [0.50, 0.51, 0.52]); for (const e of [-1, 1]) { S.shape('Metal', new THREE.CylinderGeometry(e > 0 ? 0.70 : 0.60, e > 0 ? 0.60 : 0.70, 0.9, 20, 1, true), at(e * 1.5), [0.62, 0.63, 0.64]); S.shape('Metal', new THREE.TorusGeometry(0.69, 0.035, 5, 20), new THREE.Matrix4().makeTranslation(x, y, -s + e * 1.95), [0.75, 0.52, 0.03]); }
    S.shape('Metal', new THREE.CircleGeometry(0.66, 20), new THREE.Matrix4().makeTranslation(x, y, -s + 1.45), [0.012, 0.012, 0.014], 0.1); S.shape('Metal', new THREE.ConeGeometry(0.20, 0.45, 12), at(1.75), [0.45, 0.45, 0.46]); for (let k = 0; k < 9; k++) S.shape('Metal', new THREE.BoxGeometry(0.13, 0.42, 0.02).translate(0, 0.40, 0).rotateY(0.5), new THREE.Matrix4().makeRotationZ(k / 9 * 6.283).setPosition(x, y, -s + 1.6), [0.34, 0.34, 0.35]);
    for (const e of [-0.9, 0.9]) for (const a of [-0.5, 0.5]) S.bar('Metal', V(x + a * 0.8, y + 0.5, -s + e), V(x + a * 1.1, 7.5, -s + e), 0.03, [0.3, 0.3, 0.31], 4);
  };
  for (let s = 66; s < end - 24; s += 96) for (const x of [-0.95, 0.95]) fan(x, s);
  const gate = (s: number, cell: 'arrow' | 'start', w: number, h: number) => { S.box('Metal', 0, 6.62, s + 0.14, 8.4, 0.10, 0.10, [0.35, 0.35, 0.36]); for (const x of [-4.1, 4.1]) S.bar('Metal', V(x, 6.6, -s - 0.14), V(x * 1.0, 7.15, -s - 0.14), 0.03, [0.35, 0.35, 0.36], 4); for (const x of [-2.2, 2.2]) { signs.push({ x, y: 6.1, s: s - 0.1, w, h, rot: 0, cell }); S.box('Metal', x, 6.1, s, w + 0.14, h + 0.14, 0.16, [0.02, 0.02, 0.02]); } };
  for (let s = 102; s < end - 8; s += 96) gate(s, 'arrow', 0.9, 0.9);
  for (let s = 45; s < end - 20; s += 50) for (const q of SIDES) if (!niches.some((n) => n.q === q && Math.abs(n.s - s) < 4)) signs.push({ x: wallX(s, q, 2.2, 0.03), y: 2.25, s, w: 1.1, h: 0.55, rot: -q * Math.PI / 2, cell: 'km' });
  // start zone: white work lights on both walls, tool boxes, speakers
  for (const q of SIDES) for (let s = -6; s < 42; s += 8) { const x = wallX(s, q, 4.0, 0.35); S.box('LightCool', x, 4.25, s, 0.14, 0.07, 2.8, [1, 1, 1]); S.box('Metal', x + q * 0.05, 4.33, s, 0.22, 0.08, 3.0, [0.2, 0.2, 0.2]); }
  for (const [a, b] of bays) for (let s = a + 3; s < b; s += 8) S.box('LightCool', wallX(s, 1, 4.0, 0.35), 4.25, s, 0.14, 0.07, 2.8, [1, 1, 1]);

  /* ── mouth: concrete block with a collar, name board, wing walls ── */
  const arch = new THREE.CatmullRomCurve3([...VAULT.map(([x, y]) => V(x, y, 0)), ...VAULT.slice(0, -1).reverse().map(([x, y]) => V(-x, y, 0))], false, 'centripetal').getSpacedPoints(44).map((p) => [p.x, p.y]), BW = 12.4, BH = 11.6, conc = (x: number, y: number, k = 1): C3 => { const g = k * (0.55 + 0.5 * fbm(x * 0.5, y * 0.35)) * (0.7 + 0.3 * smooth(y, 0, 2.5)); return [g, g * 0.98, g * 0.94]; };
  const grow = (t: number, z: number) => arch.map(([x, y]) => { const l = Math.hypot(x, y - 2) || 1; return V(x * (1 + t / l), Math.max(0, 2 + (y - 2) * (1 + t / l)), -end - z); });
  const frame = arch.map(([x, y]) => { const a = Math.atan2(y - 2, x), u = Math.cos(a), v = Math.sin(a), k = Math.min(BW / Math.max(1e-3, Math.abs(u)), v > 0 ? (BH - 2) / v : 1e9); return V(u * k, Math.max(0, 2 + v * k), -end - 0.5); });
  const mid = arch.map((_, i) => grow(0.9, 0.5)[i].lerp(frame[i], 0.5)); S.sheet('Concrete', [grow(0.9, 0.5), mid, frame], (_i, _j, p) => conc(p.x, p.y), true);
  S.sheet('Concrete', [grow(0, 0), grow(0, 2.4)], (_i, _j, p) => conc(p.x, p.y, 0.8), false); S.sheet('Concrete', [grow(0, 2.4), grow(0.45, 2.4)], (_i, _j, p) => conc(p.x, p.y, 1.25), true); S.sheet('Concrete', [grow(0.9, 0.5), grow(0.45, 2.4)], (_i, _j, p) => conc(p.x, p.y), false);
  S.sheet('LightAmber', [grow(0.18, 2.43), grow(0.28, 2.43)], () => [0.55, 0.55, 0.55], false);
  S.box('Concrete', 0, BH + 0.2, end - 0.1, 2 * BW + 0.8, 0.5, 1.6, [0.7, 0.69, 0.66]); for (let x = -BW; x <= BW + 0.1; x += BW / 8) S.bar('Metal', V(x, BH + 0.4, -end - 0.5), V(x, BH + 1.5, -end - 0.5), 0.03, [0.4, 0.4, 0.41], 4); for (const y of [0.95, 1.5]) S.bar('Metal', V(-BW, BH + y, -end - 0.5), V(BW, BH + y, -end - 0.5), 0.025, [0.4, 0.4, 0.41], 4);
  signs.push({ x: 0, y: 9.95, s: end + 0.62, w: 9.6, h: 1.2, rot: Math.PI, cell: 'nebelfluh' }); S.box('Metal', 0, 9.95, end + 0.54, 9.8, 1.4, 0.10, [0.03, 0.03, 0.03]); for (const x of [-10.2, 10.2]) { S.box('Metal', x, 6.0, end + 0.7, 0.5, 0.35, 0.3, [0.1, 0.1, 0.1]); S.box('LightCool', x, 5.98, end + 0.87, 0.4, 0.25, 0.04, [0.6, 0.6, 0.6]); }
  for (const q of SIDES) { const P = [0, 4, 8, 12, 16, 20, 24].map((t) => ({ t, h: q > 0 ? Math.max(3.6, BH - t * 0.42) : Math.max(1.1, BH - t * 0.62), x: q * (BW + t * 0.05) })); S.sheet('Concrete', P.map((p) => [V(p.x, 0, -end - 0.5 - p.t), V(p.x, p.h * 0.5, -end - 0.5 - p.t), V(p.x, p.h, -end - 0.5 - p.t), V(p.x + q * 0.6, p.h, -end - 0.5 - p.t)]), (_i, _j, p) => conc(-p.z, p.y, 1.1), q > 0); for (const t of [4, 8, 12, 16, 20]) S.box('Concrete', q * (BW + t * 0.05 - 0.05), P[t / 4].h / 2, end + 0.5 + t, 0.5, P[t / 4].h, 0.5, conc(t, 2, 0.9)); }

  /* ── rock above and beside the mouth ── */
  const grid = (x0: number, x1: number, nx: number, s0: number, s1: number, ns: number, f: (x: number, s: number) => THREE.Vector3, c: (p: THREE.Vector3) => C3, mat = 'Rock') => S.sheet(mat, Array.from({ length: ns + 1 }, (_, i) => Array.from({ length: nx + 1 }, (_, j) => f(x0 + (x1 - x0) * j / nx, s0 + (s1 - s0) * i / ns))), (_i, _j, p) => c(p), true);
  const rockC = (p: THREE.Vector3): C3 => { const g = fbm(p.x * 0.09, -p.z * 0.09 + p.y * 0.2), sn = smooth(p.y + g * 24, 52, 78), k = 0.55 + 0.8 * g; return [k * (1 - sn) + sn * 1.9, k * (1 - sn) + sn * 2.0, k * (1 - sn) * 0.98 + sn * 2.2]; };
  const cliff = (x: number, u: number) => { // u: 0 at the crest of the block .. 1 far up; the face leans back and breaks into ledges
    const y = u * 120, out = Math.max(0, Math.abs(x) - 30) * 0.15, led = crag(x * 0.045, y * 0.055), fine = crag(x * 0.16 + 9, y * 0.19); return V(x + (fine - 0.5) * 2.2, BH - 1.2 - out + y, -(end - 0.8 - y * 0.62 - 15 * led * Math.min(1, u * 6) - 3.2 * fine * Math.min(1, u * 14))); };
  S.sheet('Rock', Array.from({ length: 47 }, (_, i) => { const u = (i / 46) ** 1.5; return Array.from({ length: 65 }, (_, j) => cliff((j - 32) * 2.9, u)); }), (_i, _j, p) => rockC(p), false);
  for (const q of SIDES) S.sheet('Rock', Array.from({ length: 9 }, (_, i) => Array.from({ length: 30 }, (_, j) => { const top = cliff(q * (BW + 0.3 + j * 2.8), 0), t = i / 8, x = q * (BW + 0.3 + j * 2.8); return V(x + (crag(x * 0.3, t * 3) - 0.5) * 1.6 * t * (1 - t) * 4, top.y * t - (q < 0 ? 24 * (1 - t) * smooth(j, 0, 8) : 0), top.z * t + (-(end + 2.2 - 3 * crag(x * 0.15, t * 2 + 4)) * (1 - t))); })), (_i, _j, p) => rockC(p), q < 0);

  /* ── outside: rock on the right behind a retaining wall, open valley on the left ── */
  const far = end + 900, WX = 13.6, side = (x: number, s: number) => { const a = Math.max(0, x - WX), t = Math.min(1, a / 3); return 3.0 + a * (0.95 + 0.5 * fbm(s * 0.012, 3)) * Math.min(1, 0.5 + a / 40) + t * (7 * crag(x * 0.05, s * 0.032) + 2.6 * crag(x * 0.15, s * 0.11) - 3); };
  const stone = (x: number, s: number) => { const a = Math.min(1, Math.max(0, x - WX) / 3); return V(x + (crag(s * 0.13, x * 0.11) - 0.5) * 3 * a, side(x, s), -s); };
  grid(WX + 0.3, 85, 42, end + 0.6, end + 170, 74, stone, rockC); grid(WX + 0.3, 130, 26, end + 170, far, 66, stone, rockC);
  const wl = Array.from({ length: Math.ceil((far - end - 20) / 6) }, (_, i) => end + 20 + i * 6); S.sheet('Concrete', wl.map((s) => [V(WX - 0.25, 0, -s), V(WX - 0.1, 1.7, -s), V(WX, 3.35, -s), V(WX + 0.5, 3.35, -s)]), (i, j) => conc(wl[i], j * 1.6, 0.95), true); for (const s of wl) if (s < end + 190) { S.box('Concrete', WX - 0.2, 1.65, s, 0.34, 3.3, 0.42, conc(s, 2, 0.8)); S.bar('Metal', V(WX + 0.3, 3.3, -s), V(WX + 0.1, 5.4, -s), 0.05, [0.3, 0.3, 0.31], 4); } for (const y of [3.9, 4.5, 5.1]) S.sheet('Metal', wl.filter((s) => s < end + 190).map((s) => [V(WX + 0.2, y, -s), V(WX + 0.2, y + 0.03, -s)]), () => [0.35, 0.35, 0.36], true);
  grid(6.6, WX + 0.2, 4, end + 0.3, far, 90, (x, s) => V(x, 0.02, -s), (p) => { const k = 0.75 + 0.4 * fbm(p.x, p.z * 0.3); return [k, k, k]; }, 'Verge'); grid(-12.2, -6.6, 4, end + 0.3, far, 90, (x, s) => V(x, 0.02, -s), (p) => { const k = 0.75 + 0.4 * fbm(p.x, p.z * 0.3); return [k, k, k]; }, 'Verge');
  // stone parapet towards the valley, then the slope
  for (let s = end + 25; s < far; s += 6) { const k = 0.8 + 0.4 * R(); S.box('Concrete', -12.3, 0.45, s + 3, 0.5, 0.9, 5.7, [0.62 * k, 0.60 * k, 0.56 * k]); }
  grid(-420, -12.4, 44, end + 0.3, far, 74, (x, s) => { const a = -x - 12.4; return V(x, 0.05 - Math.min(40, a * 0.46) * (0.8 + 0.4 * fbm(x * 0.04, s * 0.03)) + 2.5 * (crag(x * 0.09, s * 0.06) - 0.5) * Math.min(1, a / 8), -s); }, (p) => { const g = fbm(p.x * 0.07, p.z * 0.07); return [0.5 + 0.5 * g, 0.55 + 0.5 * g, 0.5 + 0.4 * g]; }, 'Meadow');
  for (const [x0, x1, y] of [[-1600, 1600, -8]]) S.sheet('Valley', [far, far + 1300].map((s) => [x0, -400, -120, 120, 400, x1].map((x) => V(x, y, -s))), () => [0.03, 0.04, 0.026], true); S.sheet('Valley', [end - 40, far].map((s) => [V(-2200, -38, -s), V(-400, -36, -s)]), () => [0.03, 0.04, 0.026], true);
  for (let i = 0; i < 150; i++) { const s = end + 8 + R() * R() * 640, r = R() < 0.5, x = r ? WX + 9 + R() * 62 : -(20 + R() * R() * 90); S.fir(x, r ? side(x, s) - 0.6 : 0.05 - Math.min(40, (-x - 12.4) * 0.46) * 1.15, s, 6 + R() * 9, R, 0.02 + 0.10 * Math.exp(-(((s - distance) / 40) ** 2) - Math.abs(x) / 30), s < distance + 60 ? 7 : 5); }
  for (let i = 0; i < 28; i++) { const x = (R() - 0.5) * 120, u = 0.05 + R() * 0.45, p = cliff(x, u); S.fir(x, p.y - 1, -p.z + 1, 4 + R() * 7, R); }
  ridge(S, distance, 1250, 62, -38, 2); barriers(S, 'tunnel', -18, 42, distance); barriers(S, 'tunnel', Math.ceil((end + 7) / 3) * 3, distance + 620, distance);

  const J: CityJson = { lamps: [], props: [], trees: [], signs: [], wires: [], water: [], crowd: shuffle(people(R, -8, 38, 62, 8.0, 10.1), people(R, distance - 26, distance + 24, 48, 8.0, 11.6, 0.03)) };
  for (const l of lamps) J.lamps!.push({ pos: [l.x, l.y - 0.06, -l.s], color: '#ffdfbe', intensity: 1 });
  for (let s = end + 21, i = 0; s < distance + 560; s += 30, i++) { const q = i & 1 ? 1 : -1; J.lamps!.push({ pos: [q * 7.5, 8.2, -s], color: '#ffe6c0', intensity: 1.7 }); S.bar('Metal', V(q * 8.9, 0, -s), V(q * 8.7, 7.9, -s), 0.07, [0.20, 0.21, 0.22], 7); S.bar('Metal', V(q * 8.7, 7.85, -s), V(q * 7.4, 8.27, -s), 0.045, [0.20, 0.21, 0.22], 6); S.box('Metal', q * 7.5, 8.27, s, 0.75, 0.09, 0.28, [0.12, 0.12, 0.13]); }
  // work and team area at both ends
  const prop = (prop: string, x: number, s: number, rotY = 0, y = 0.16) => J.props!.push({ prop, pos: [x, y, -s], rotY });
  for (const q of SIDES) { if (q > 0) prop('flood_light', 9.9, 43.5, 2.4); prop('tool_chest', q * 10.15, -4, -q * Math.PI / 2); prop('barrel', q * 10.1, 46); prop('barrel', q * 9.6, 46.6); } prop('tool_cart', -9.9, 12, 1.2); if (end > 210) prop('covered_car', 9.5, 146, 0);
  prop('flood_light', 11.6, distance - 14, 2.6, 0.03); prop('flood_light', -11.3, distance + 12, 0.5, 0.03); prop('generator', 12.3, distance - 16, 0.3, 0.03); prop('shipping_container', 11.9, distance + 36, Math.PI / 2, 0.03); prop('barrel', 11.9, distance - 21, 0, 0.03);

  const lampC = V(1, 0.87, 0.70), cool = V(0.82, 0.95, 1);
  return { src: S.done(), json: J, atlas, extra: [signMesh(signs, 3.0, atlas)], mats: {
    TunnelTiles: { tex: 'tunnel_tiles', base: V(1.0, 1.0, 0.98), rough: 0.26, gloss: true, warm: lampC.clone().multiplyScalar(4.4), name: 'tunnel' }, TunnelVault: { tex: 'concrete_wall', base: V(1.15, 1.13, 1.10), rough: 0.85, warm: lampC.clone().multiplyScalar(4.4), name: 'vault' }, Plinth: { tex: 'concrete_wall', base: V(1.1, 1.08, 1.04), rough: 0.7, warm: lampC.clone().multiplyScalar(4.4), name: 'plinth' },
    Paint: { rough: 0.35, warm: lampC.clone().multiplyScalar(4.4), name: 'paint' }, Niche: { tex: 'concrete_wall', base: V(1.7, 1.7, 1.7), rough: 0.5, warm: cool.clone().multiplyScalar(2.6), name: 'niche' }, Stain: { stain: true, signs: true, warm: lampC.clone().multiplyScalar(4.4), name: 'stain' },
    Stone: { tex: 'concrete_wall', base: V(1.35, 1.35, 1.35), rough: 0.8, warm: lampC.clone().multiplyScalar(4.2), name: 'stone' }, Concrete: { tex: 'concrete_wall', base: V(1.25, 1.24, 1.20), rough: 0.85, warm: V(1, 0.84, 0.62).multiplyScalar(4.5), name: 'concrete' }, Metal: { rough: 0.42, metal: 0.4, warm: lampC.clone().multiplyScalar(4.4), name: 'metal' },
    Rock: { tex: 'rock', base: V(1.15, 1.12, 1.08), rough: 0.9, bump: 1.6, warm: V(1, 0.90, 0.78).multiplyScalar(3.4), name: 'rock' }, Verge: { tex: 'asphalt_city', base: V(1, 0.97, 0.92), rough: 0.95, warm: V(1, 0.90, 0.78).multiplyScalar(3.6), name: 'verge' }, Meadow: { tex: 'grass', base: V(0.30, 0.34, 0.28), rough: 1, warm: V(1, 0.84, 0.62).multiplyScalar(2), name: 'meadow' }, Valley: { rough: 1, name: 'valley' }, Ridge: { rough: 1, two: true, name: 'ridge' }, Foliage: { rough: 0.95, two: true, warm: V(1, 0.84, 0.62).multiplyScalar(3), name: 'fir' },
    LightWarm: { glow: V(1, 0.86, 0.68).multiplyScalar(14) }, LightAmber: { glow: V(1, 0.55, 0.16).multiplyScalar(12) }, LightCool: { glow: V(0.85, 0.95, 1).multiplyScalar(8) }, LightGreen: { glow: V(0.10, 1, 0.42).multiplyScalar(6) } } };
}
