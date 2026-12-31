// usage: node render.mjs still|full <scale> shot[:u,u] ...
import { createRequire } from 'module'; import { mkdirSync, writeFileSync, existsSync } from 'fs';
const { chromium } = createRequire('/usr/local/lib/node_modules_global/x')('playwright'); import { SHOTS, BEAT } from './shots.mjs';
const [mode, scale, ...list] = process.argv.slice(2), sc = +scale, out = new URL('./f/', import.meta.url).pathname;
const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'] });
for (const it of list) {
  const [n, us] = it.split(':'), s = SHOTS[n], W = Math.round((s.w ?? 1080) * sc), H = Math.round((s.h ?? 1920) * sc), t0 = Date.now();
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 }); let bad = 0; p.on('console', m => { if (m.type() === 'error' && /load texture|KTX|basis/i.test(m.text())) bad++; }); p.on('pageerror', e => console.log(n, 'ERR', String(e).slice(0, 300)));
  await p.goto(`http://127.0.0.1:5199/dev/render.html?quality=ultra&${s.q}`); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 240000 });
  const err = await p.evaluate(() => window.__error); if (bad) { console.log(n, 'ABBRUCH: Texturen fehlen', bad); process.exit(1); } if (err) { console.log(n, err.slice(0, 400)); continue; }
  const dur = s.b * BEAT + (mode === 'full' ? .2 : 0), N = Math.ceil(dur * 30);
  await p.evaluate(([s, garage]) => {
    const { view } = window.__film; let u = 0, T = 0; const k = s.cam, sm = x => x * x * (3 - 2 * x);
    const at = u => { let i = 0; while (i < k.length - 2 && u > k[i + 1][0]) i++; const a = k[i], b = k[i + 1], f = Math.max(0, (u - a[0]) / (b[0] - a[0])); const e = k.length > 2 ? sm(Math.min(1, f)) : f; return a.map((v, j) => v + (b[j] - v) * e); };
    const cam = c => { const q = at(u), g = view.cars[0].group.position, v = garage ? 0 : .012; T += 1 / 60; const n = Math.sin(T * 31) * .5 + Math.sin(T * 53 + 1) * .3, m = Math.sin(T * 37 + 2) * .5 + Math.sin(T * 61) * .3; c.clearViewOffset(); c.position.set(g.x + q[1] + n * v, q[2] + m * v, g.z + q[3]); c.up.set(0, 1, 0); c.lookAt(g.x + q[4] + m * v, q[5] + n * v, g.z + q[6]); c.fov = q[7]; };
    view.gcam.update = (dt, c) => cam(c); view.rcam.update = (dt, c) => cam(c);
    Object.defineProperty(view.rcam, 'heroCam', { get: () => false }); Object.defineProperty(view.rcam, 'finishCam', { get: () => false });
    let rt = null;
    window.__go = (uu, local) => { // advance to local seconds, step 1/60
      const F = window.__film; if (garage) { if (rt === null) { rt = 0; u = 0; for (let i = 0; i < 40; i++) view.step(1 / 60, null); } while (rt < local + 1e-6) { u = uu; view.step(1 / 60, null); rt += 1 / 60; } }
      else { const goal = s.t0 + local * s.rate; if (rt === null) { rt = Math.max(-3.9, s.t0 - 2.4); u = 0; F.reset(); F.advance(rt); } const dt = local === 0 ? 1 / 60 : s.rate / 60; while (rt < goal - 1e-6) { u = uu; rt = Math.min(goal, rt + dt); F.advance(rt); view.step(dt, F.snap); } }
      view.draw(); return document.getElementById('c').toDataURL('image/jpeg', .96).slice(23);
    };
  }, [s, s.q.includes('scene=garage')]);
  if (mode === 'still') for (const u of (us ?? '0.1,0.9').split(',')) writeFileSync(`${out}still_${n}_${u}.jpg`, Buffer.from(await p.evaluate(([u, l]) => window.__go(u, l), [+u, +u * dur]), 'base64'));
  else { mkdirSync(out + n, { recursive: true }); for (let i = 0; i < N; i++) { const l = i / 30; const d = await p.evaluate(([u, l]) => window.__go(u, l), [Math.min(1.1, l / (s.b * BEAT)), l]); writeFileSync(`${out}${n}/${String(i).padStart(4, '0')}.jpg`, Buffer.from(d, 'base64')); if (i === 5) console.log(n, 'ms/frame', ((Date.now() - t0) / 6) | 0); } }
  console.log(n, mode, ((Date.now() - t0) / 1000).toFixed(0) + 's'); await p.close();
}
await b.close();
