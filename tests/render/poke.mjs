/**
 * Measures how far the tyres stand out past the fender lip, for all cars, front and rear, stock and wide body, with the least camber.
 * top: upper 70° of the arch, max/min: whole 130° (towards the ends the bumper curves inwards). All in mm, positive = stands out.
 * Fails if the tyre stands out at the top, more than 8 mm near the ends of the arch, or sits deeper than 60 mm.
 * Classics (tools/blender/classics.json) have no wide body and may sit deeper under their wings; open wheels have no arch to stand out of.
 * usage: node tests/render/poke.mjs <baseUrl of a build> [carId,carId…]
 */
import { createRequire } from 'module'; import { readFileSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 320, height: 144 } }); p.setDefaultTimeout(120000);
await p.goto(process.argv[2] ?? 'http://127.0.0.1:4173/');
await p.waitForFunction(() => window.neon402?.ui?.current === 'title' && !window.neon402.ui.loader, null, { polling: 200 });
await p.evaluate(() => { const g = window.neon402; g.profile = { ...g.profile, tutorialDone: true, cash: 9e6, level: 40, respectXp: 9e6 }; g.ui.host.updateSettings({ quality: 'low' }); g.hidden = true; });
const CL = JSON.parse(readFileSync(new URL('../../tools/blender/classics.json', import.meta.url), 'utf8'));
let bad = 0;
for (const id of process.argv[3]?.split(',') ?? 'amagumo stormjaw gravelhorn hibana vexhammer yamori duskrider kagero kumotori akatombo tsumuji oboro coldharrow slagrunner gallowmane bramblefang nightrasp yoarashi tetsuarashi minazuki cindercrow velvetthorn finnegale gratvogel silberfluh'.split(' ')) for (const wide of CL.cars[id] ? [0] : [0, 1]) {
  if (CL.cars[id]?.open) { console.log('ok  ', id.padEnd(8), 'open wheels'); continue; }
  const r = await p.evaluate(async ([id, wide]) => {
    const g = window.neon402, v = structuredClone(g.profile.cars[0]?.visual ?? (g.ui.host.buyCar('hibana'), g.profile.cars[0].visual));
    v.carId = id; v.camber = 0; v.rideHeight = 0; v.parts = { bumperF: 0, bumperR: 0, skirt: 0, hood: 0, spoiler: 0, wide };
    // other parts first: the wheels must not wander when parts are swapped
    await g.view.showGarage({ ...v, parts: { ...v.parts, wide: 1, spoiler: 1 } }, 'hero'); await g.view.showGarage({ ...v, parts: { ...v.parts, wide: 1, spoiler: 2 } }, 'hero');
    await g.view.showGarage(v, 'hero'); const c = g.view.cars[0]; c.update(0, null, 0, 0);
    const tyre = c.spinM.geometry.attributes, M = c.spinM.instanceMatrix.array, N = 13;
    return [1, 3].map(i => {
      const w = c.wheels[i], e = M.subarray(i * 16, i * 16 + 16), T = Array(N).fill(-9), F = Array(N).fill(-9), bin = (y, z) => { const a = Math.atan2(y, z) * 180 / Math.PI; return a < 25 || a > 155 ? -1 : Math.floor((a - 25) / 10); };
      for (let k = 0; k < tyre.position.count; k++) { const x = tyre.position.getX(k), y = tyre.position.getY(k), z = tyre.position.getZ(k), X = e[0] * x + e[4] * y + e[8] * z + e[12], Y = e[1] * x + e[5] * y + e[9] * z, Z = e[2] * x + e[6] * y + e[10] * z; if (Math.hypot(Y, Z) < w.r * 0.8) continue; const j = bin(Y, Z); if (j >= 0) T[j] = Math.max(T[j], X); }
      // fender: outermost painted surface seen from the side, on five rings just outside the wheel opening
      const pts = []; for (let j = 0; j < N; j++) for (let r = 0; r < 5; r++) { const a = (30 + j * 10) * Math.PI / 180, R = w.r + 0.03 + r * 0.01; pts.push([w.pos.y + Math.sin(a) * R, w.pos.z + Math.cos(a) * R, j]); }
      for (const h of c.hi) if (h.name === 'car_paint') { const a = h.geometry.attributes.position, I = h.geometry.index, n = I ? I.count : a.count, v = k => I ? I.getX(k) : k;
        for (let k = 0; k < n; k += 3) { const A = v(k), B = v(k + 1), C = v(k + 2), ax = a.getX(A); if (ax < 0.4) continue; const ay = a.getY(A), az = a.getZ(A); if (Math.hypot(ay - w.pos.y, az - w.pos.z) > w.r + 0.5) continue;
          const by = a.getY(B) - ay, bz = a.getZ(B) - az, cy = a.getY(C) - ay, cz = a.getZ(C) - az, D = by * cz - bz * cy; if (Math.abs(D) < 1e-12) continue;
          for (const [y, z, j] of pts) { const u = ((y - ay) * cz - (z - az) * cy) / D, t = (by * (z - az) - bz * (y - ay)) / D; if (u >= 0 && t >= 0 && u + t <= 1) F[j] = Math.max(F[j], ax + u * (a.getX(B) - ax) + t * (a.getX(C) - ax)); } } }
      const d = T.map((t, j) => (F[j] < 0 ? NaN : Math.round((t - F[j]) * 1000))).filter(x => !Number.isNaN(x));
      return { top: Math.max(...d.slice(3, -3)), max: Math.max(...d), min: Math.min(...d), n: d.length, x: +w.pos.x.toFixed(3) };
    });
  }, [id, wide]);
  const ok = r.every(q => q.top <= 0 && q.max <= 8 && q.max >= -(CL.cars[id] ? CL.deepest : 60) && q.n > 10); if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', id.padEnd(8), wide ? 'wide ' : 'stock', 'front', JSON.stringify(r[0]), 'rear', JSON.stringify(r[1]));
}
await b.close(); process.exit(bad ? 1 : 0);
