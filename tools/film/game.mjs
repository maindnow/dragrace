// real app with HUD, played by the built-in autopilot. usage: node game.mjs
import { createRequire } from 'module'; import { mkdirSync } from 'fs';
const { chromium } = createRequire('/usr/local/lib/node_modules_global/x')('playwright');
const out = new URL('./f/', import.meta.url).pathname, only = process.argv.slice(2);
const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'] });
const CL = { g1: { track: 'zurich', wet: true, car: 0, rival: 1, until: "s.phase==='countdown'", n: 160 }, g2: { track: 'geneva', wet: true, car: 1, rival: 2, until: 's.cars[0].distance>70', n: 160 }, g3: { track: 'bern', wet: false, car: 2, rival: 0, until: 's.cars[0].distance>235', n: 160 } };
for (const [n, c] of Object.entries(CL)) { if (only.length && !only.includes(n)) continue; const t0 = Date.now();
  const p = await b.newPage({ viewport: { width: 952, height: 427 }, deviceScaleFactor: 1.25, hasTouch: true, locale: 'de-CH' }); p.on('pageerror', e => console.log(n, String(e).slice(0, 200))); mkdirSync(out + n, { recursive: true });
  await p.goto('http://127.0.0.1:4201/'); await p.waitForFunction(() => window.neon402?.ui?.current === 'title', null, { timeout: 200000 });
  await p.evaluate(c => { const g = window.neon402; g.profile = { ...g.profile, cash: 5e6, level: 30, respectXp: 9e6, tutorialDone: true, settings: { ...g.profile.settings, quality: 'ultra' } }; const h = g.ui.host; for (const id of ['akatombo', 'kumotori', 'vexhammer']) h.buyCar(id);
    const V = [['#ff6a13', 'ZH 402', '#ff6a13'], ['#0b4fd6', 'BE 402', '#19c8ff'], ['#c81e1e', 'VD 402', '#ff2030']]; g.profile.cars.forEach((o, i) => { o.visual.paint.color = V[i][0]; o.visual.plate = V[i][1]; o.visual.neon = V[i][2]; o.visual.parts = { ...o.visual.parts, spoiler: 2, wide: 1, bumperF: 1, skirt: 1 }; o.upgrades = { ...o.upgrades, engine: 4, nitro: 4, tires: 4, turbo: 3 }; });
    g.profile.active = c.car; g.view.setQuality('ultra'); g.autopilot = .97; const rival = structuredClone(g.profile.cars[c.rival]);
    h.startRace({ mode: 'quick', track: c.track, wet: c.wet, purse: 1000, bet: 0, pinkSlip: false, rival: { id: 'x', name: 'Rivale', crew: '', boss: false, car: rival, skill: .75, taunt: { de: '', en: '' }, defeat: { de: '', en: '' }, color: '#fff' } }); }, c);
  await p.waitForFunction(() => window.neon402.sim, null, { timeout: 200000 });
  console.log(n, await p.evaluate(c => { const g = window.neon402; g.hidden = true; const f = new Function('s', 'return ' + c.until), vf = g.view.frame; g.view.frame = (dt, s) => g.view.step(dt, s); let i = 0; for (; i < 3000 && g.sim && !f(g.sim.snapshot()); i++) { g.hidden = false; g.tick(1 / 60); g.hidden = true; } g.view.frame = vf; return i; }, c));
  for (let i = 0; i < c.n; i++) {
    await p.evaluate(() => { const g = window.neon402, vf = g.view.frame; g.view.frame = (dt, s) => g.view.step(dt, s); g.tick(1 / 60); g.view.frame = (dt, s) => { g.view.step(dt, s); g.view.draw(); }; g.tick(1 / 60); g.view.frame = vf; for (const a of document.getAnimations()) { a.pause(); a.currentTime = (+a.currentTime || 0) + 33.33; } });
    await p.screenshot({ path: `${out}${n}/${String(i).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 94, timeout: 60000 }); if (i === 10) console.log(n, ((Date.now() - t0) / 1000) | 0, 's at frame 10');
  }
  console.log(n, 'done', ((Date.now() - t0) / 1000) | 0); await p.close(); }
await b.close();
