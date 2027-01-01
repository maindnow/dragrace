/**
 * Fails if a race still compiles shaders after loading (checked on every drawn frame, because the programs are freed at the end), or breaks the draw call / triangle budget.
 *   node tests/e2e/warm.mjs <url> [track[:format],track]
 */
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const url = process.argv[2] ?? 'http://127.0.0.1:5173/';
const cities = (process.argv[3] ?? 'zurich,basel,bern,geneva,lausanne,tunnel,airfield').split(',');
const MAX_CALLS = 200, MAX_TRIS = 450_000;
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 476, height: 214 } });
page.setDefaultTimeout(300_000);
await page.goto(url);
await page.waitForFunction(() => window.neon402?.ui?.current === 'title' && !window.neon402.ui.loader);
let bad = 0;
for (const name of cities) {
  const [track, format = 'quarter'] = name.split(':');
  const r = await page.evaluate(async ([track, format]) => {
    const g = window.neon402, wait = f => new Promise(done => { const i = setInterval(() => { if (f()) { clearInterval(i); done(); } }, 50); });
    const visual = { carId: 'kumotori', paint: { color: '#0B4FD6', finish: 'metallic', secondary: '#0A0B0D' }, vinyl: { id: 'none', color: '#FFB02E', color2: '#DCEBFF' }, rim: { id: 1, color: '#C9CDD2', size: 1 }, parts: { bumperF: 1, bumperR: 1, skirt: 1, hood: 1, spoiler: 2, wide: 1 }, neon: '#4FB3FF', tint: 0.5, rideHeight: 0.5, camber: 0.2, caliper: '#FFB02E', headlight: '#EAF4FF', plate: 'ZH 402402' };
    const car = id => ({ carId: id, visual: { ...visual, carId: id }, upgrades: { ...window.upgrades }, tune: window.tune, bestEt: null, paid: 0 });
    if (!window.upgrades) { const own = g.profile.cars[0] ?? (g.profile = { ...g.profile, cash: 90000, tutorialDone: true }, g.ui.host.buyCar('hibana'), g.profile.cars[0]); window.upgrades = { ...own.upgrades, nitro: 2, turbo: 1 }; window.tune = own.tune; }
    g.profile = { ...g.profile, cars: [car('kumotori')], active: 0 }; g.autopilot = 0.95; g.hidden = false;
    g.ui.host.startRace({ mode: 'quick', track, wet: true, weather: 'rain', format, purse: 0, bet: 0, pinkSlip: false, rival: { id: 'x', name: 'Test', crew: '', boss: false, car: car('vexhammer'), skill: 0.8, taunt: { de: '', en: '' }, defeat: { de: '', en: '' }, color: '#fff' } });
    await wait(() => g.sim && !g.loadingRace && g.ui.current === 'race'); g.hidden = true;
    const names = () => g.view.renderer.info.programs.map(p => p.cacheKey), before = new Set(names()), late = new Set();
    let calls = 0, tris = 0, n = 0, drawn = 0; const step = g.view.frame;
    g.view.frame = (dt, s) => { g.view.step(dt, s); const busy = s && s.cars.some(c => c && (c.nitroActive || c.shifting)); if (n++ % (busy ? 12 : 30) === 0) { g.view.draw(); const st = g.view.stats(); calls = Math.max(calls, st.drawCalls); tris = Math.max(tris, st.triangles); drawn++; for (const k of names()) if (!before.has(k)) late.add(k); } };
    for (let i = 0; i < 6000 && g.sim; i++) g.tick(1 / 60);
    g.view.frame = step; g.hidden = false;
    await wait(() => g.view.mode === 'garage');
    return { calls, tris, drawn, programs: before.size, late: [...late].map(k => k.slice(0, 80)), errors: g.errors };
  }, [track, format]);
  const ok = !r.late.length && r.calls <= MAX_CALLS && r.tris <= MAX_TRIS && !r.errors.length;
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', name, JSON.stringify(r));
}
await browser.close();
process.exit(bad ? 1 : 0);
