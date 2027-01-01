/** False start in the shipped build: the run is cut, the race begins again with the warm-up, the second start counts once. usage: node tests/e2e/falsestart.mjs [baseUrl] */
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 952, height: 427 }, locale: 'de-CH' });
let failed = 0;
const check = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) failed++; };
await page.goto(process.argv[2] ?? 'http://127.0.0.1:4173/');
await page.waitForFunction(() => window.neon402?.ui?.current === 'title', null, { timeout: 90000 });
const r = await page.evaluate(async () => {
  const g = window.neon402, out = {};
  g.view.setQuality('low');
  g.ui.host.buyCar('hibana');
  const cash = g.profile.cash;
  await g.startRace({ mode: 'timetrial', track: 'zurich', wet: false, weather: 'clear', format: 'quarter', rival: null, purse: 0, bet: 0, pinkSlip: false });
  g.hidden = true;
  g.view.frame = () => {};
  const run = (stop, max = 6000) => { let n = 0; while (g.sim && !stop() && n++ < max) g.tick(1 / 60); return n / 60; };
  for (let i = 0; i < 3; i++) {
    g.autopilot = 1; run(() => g.sim.phase === 'countdown'); g.autopilot = null;
    const old = g.sim;
    g.ui.input.pedal = 0.6; g.ui.input.launch();
    run(() => g.foulFor >= 0, 5);
    out.moved = Math.max(out.moved ?? 0, (run(() => g.foulFor > 1), old.snapshot().cars[0].distance));
    out.wait = run(() => g.sim !== old, 300);
  }
  const c = g.sim.snapshot().cars[0];
  Object.assign(out, { fouls: g.fouls, phase: g.sim.phase, d: c.distance, temp: c.tireTemp, pedal: g.ui.input.pedal, paddle: (g.tick(1 / 60), document.querySelector('.paddle').textContent), screen: g.ui.current, racesBefore: g.profile.cars[0].races });
  g.autopilot = 1; run(() => false, 9000);
  return { ...out, after: g.ui.current, foul: g.ui.ctx.mem.result?.result.foul, races: g.profile.cars[0].races, cash: g.profile.cash - cash, errors: g.errors };
});
console.log(JSON.stringify(r));
check(r.fouls === 3 && r.phase === 'burnout' && r.d === 0, 'three false starts, each time the race begins again with the warm-up');
check(r.moved > 0.3, 'the car jumps over the line first');
check(r.temp < 0.45 && r.pedal === 0.6 && /Aufwärmen/.test(r.paddle), 'cold tyres and the same button as always, the thumb stays on the pedal');
check(r.screen === 'race' && r.racesBefore === 0, 'a false start is not a result');
check(r.after === 'result' && r.foul === false && r.races === 1, 'the clean run counts once');
check(!r.errors.length, 'no errors');
await browser.close();
process.exit(failed ? 1 : 0);
