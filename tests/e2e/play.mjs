/** Plays the real game in Chromium at Pixel 9 Pro size. usage: node tests/e2e/play.mjs <outDir> [baseUrl] */
import { createRequire } from 'module';
import { mkdirSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2]?.startsWith('-') ? '/tmp/e2e' : process.argv[2] ?? '/tmp/e2e', url = process.argv[3] ?? 'http://127.0.0.1:4173/';
mkdirSync(out, { recursive: true });
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] });
const page = await b.newPage({ viewport: { width: 952, height: 427 }, deviceScaleFactor: 1, hasTouch: true });
const errs = [];
page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
page.on('pageerror', e => errs.push(String(e)));
const t0 = Date.now(), log = (...a) => console.log(((Date.now() - t0) / 1000).toFixed(1) + 's', ...a);
await page.goto(url);
await page.waitForFunction(() => window.neon402?.ui?.current === 'title' || window.neon402?.errors?.length, null, { timeout: 300000 });
log('title', await page.evaluate(() => window.neon402.errors));
const shot = async n => { await page.screenshot({ path: `${out}/${n}.png`, timeout: 120000 }); log('shot', n); };
await shot('01-title');
// give the player a garage, then use the real host API
await page.evaluate(async cars => {
  const g = window.neon402; g.profile = { ...g.profile, cash: 5e6, level: 30, respectXp: 9e6, tutorialDone: true };
  const h = g.ui.host; for (const c of cars) h.buyCar(c); h.selectCar(0); g.ui.show('home');
}, ['kumotori', 'amagumo', 'hibana']);
await page.waitForTimeout(6000); await shot('02-home');
for (const track of ['zurich', 'basel', 'bern', 'geneva', 'lausanne', 'tunnel', 'airfield']) {
  await page.evaluate(track => {
    const g = window.neon402; g.autopilot = 0.95;
    const rival = structuredClone(g.profile.cars[1]);
    g.ui.host.startRace({ mode: 'quick', track, wet: track === 'zurich', weather: track === 'zurich' ? 'rain' : 'clear', format: 'quarter', purse: 1000, bet: 0, pinkSlip: false,
      rival: { id: 'x', name: 'Test', crew: 'QA', boss: false, car: rival, skill: 0.6, taunt: { de: '', en: '' }, defeat: { de: '', en: '' }, color: '#fff' } });
  }, track);
  await page.waitForFunction(() => window.neon402.sim, null, { timeout: 300000 });
  const adv = async (cond, max) => page.evaluate(([cond, max]) => {
    const g = window.neon402, f = new Function('s', 'return ' + cond); const vf = g.view.frame; g.view.frame = (dt, s) => (g.view.step ? g.view.step(dt, s) : 0);
    let i = 0; for (; i < max * 60 && g.sim && !f(g.sim.snapshot()); i++) g.tick(1 / 60); g.view.frame = vf; if (g.sim) g.tick(1 / 60); return i;
  }, [cond, max]);
  await adv("s.phase==='countdown'", 40); await shot(`${track}-a-start`);
  await adv("s.cars[0].distance>25", 20); await shot(`${track}-b-launch`);
  await adv("s.cars[0].distance>230", 20); await shot(`${track}-c-run`);
  await adv("s.cars[0].finished", 30); await shot(`${track}-d-finish`);
  await adv("false", 12); 
  log(track, await page.evaluate(() => ({ screen: window.neon402.ui.current, stats: window.neon402.view.stats(), races: window.neon402.profile.stats.races, et: window.neon402.profile.stats.bestEt })));
}
await shot('90-result');
log('errors', JSON.stringify([...new Set([...errs, ...await page.evaluate(() => window.neon402.errors)])].slice(0, 12), null, 1));
await b.close();
