/** Challenges in the shipped build: no restart after the win, a staked car is lost when the app is killed, a won one never. usage: node tests/e2e/challenges.mjs [baseUrl] */
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 952, height: 427 }, locale: 'de-CH' });
let failed = 0;
const check = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) failed++; };
const ready = () => page.waitForFunction(() => window.neon402?.ui?.current === 'title', null, { timeout: 90000 });
const url = process.argv[2] ?? 'http://127.0.0.1:4173/';
await page.goto(url); await ready();
const prepare = challenges => page.evaluate(challenges => {
  const g = window.neon402; g.view.setQuality('low');
  if (!g.profile.cars.length) { g.commit({ ...g.profile, cash: 1e6, tutorialDone: true }); for (const id of ['hibana', 'amagumo']) g.ui.host.buyCar(id); }
  g.commit({ ...g.profile, challenges, stats: { ...g.profile.stats, races: 1 } });
  g.ui.ctx.mem.district = 3; g.ui.ctx.mem.stage = 'x'; g.ui.show('career');
}, challenges);
const start = async () => { await page.waitForTimeout(400); await page.locator('.strip .primary').click(); await page.waitForTimeout(400); await page.locator('.versus .go').click(); await page.waitForFunction(() => window.neon402.sim && window.neon402.ui.current === 'race' && !window.neon402.loadingRace, null, { timeout: 90000 }); };
const run = cond => page.evaluate(cond => { const g = window.neon402, f = g.view.frame; g.hidden = true; g.view.frame = () => {}; g.autopilot = 1; const stop = new Function('g', `return ${cond}`); let n = 0; while (g.sim && !stop(g) && n++ < 9000) g.tick(1 / 60); g.view.frame = f; g.autopilot = null; g.hidden = false; return g.sim?.snapshot().phase; }, cond);

await prepare([{ id: 'x', kind: 'duel', track: 'bern', seed: 5, round: 1, et: 13.5, purse: 2000 }]);
await start(); await run('g.sim.home');   // the opponent is still on his way
const menu = await page.evaluate(() => { const g = window.neon402; g.ui.back(); return [...document.querySelectorAll('.pausebox .btn')].map(b => b.textContent); });
check(menu.length === 3 && !menu.some(m => /Neu starten/.test(m)), `no restart once the race is decided: ${menu.join(', ')}`);
await page.locator('.pausebox .danger').click();
const won = await page.evaluate(() => ({ open: window.neon402.profile.challenges.map(c => c.id), wins: window.neon402.profile.stats.wins }));
check(won.wins === 1 && !won.open.includes('x'), 'leaving after the finish keeps the win and closes the challenge');

await prepare([{ id: 'x', kind: 'pink', track: 'bern', seed: 5, round: 1, et: 13.5, purse: 2000, limit: 15000 }]);
const before = await page.evaluate(() => window.neon402.profile.cars.map(c => c.carId));
await start(); check((await run("g.sim.phase === 'race'")) === 'race', 'the race for the cars is running');
await page.reload(); await ready();
const after = await page.evaluate(() => ({ cars: window.neon402.profile.cars.map(c => c.carId), open: window.neon402.profile.challenges.map(c => c.id), errors: window.neon402.errors }));
check(before.length === 2 && after.cars.length === 1 && !after.open.includes('x'), `killing the app in car against car costs the car: ${before} → ${after.cars}`);
await page.reload(); await ready();
check((await page.evaluate(() => window.neon402.profile.cars.length)) === 1, 'but only once');

// won, but the app dies before the result shows: the win and the car are already saved
const pink = [{ id: 'x', kind: 'pink', track: 'bern', seed: 5, round: 1, et: 13.5, purse: 2000, limit: 15000, owned: ['hibana', 'amagumo'] }];
const state = () => page.evaluate(() => { const g = window.neon402; return { cars: g.profile.cars.map(c => c.carId), active: g.profile.active, cash: g.profile.cash, open: g.profile.challenges.map(c => c.id), errors: g.errors }; });
await page.evaluate(() => { const g = window.neon402; g.commit({ ...g.profile, cash: 1e6 }); g.ui.host.buyCar('amagumo'); });
const own = await state();
await prepare(pink); await start();
const theirs = await page.evaluate(() => window.neon402.setup.rival.car.carId);
check(!own.cars.includes(theirs), `the rival stakes a model the player does not have: ${theirs}`);
check((await run('g.sim.home')) === 'race', 'the player is through, the opponent still drives');
// Android asks for a save when the app goes to the background; it must hold the result too
await page.evaluate(() => { Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true }); Object.defineProperty(document, 'hidden', { value: true, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); });
await page.reload(); await ready();
const kept = await state();
check(kept.cars.join() === [...own.cars, theirs].join() && !kept.open.includes('x') && kept.cash >= own.cash, `closing the app right after the finish keeps the won car: ${own.cars} → ${kept.cars}`);

// the same model again: sold, and the screen says so
await page.evaluate(id => window.neon402.commit({ ...window.neon402.profile, active: window.neon402.profile.cars.findIndex(c => c.carId === id) }), 'amagumo');
await prepare([{ ...pink[0], owned: [] }]);
const again = await state();
await start();
const second = await page.evaluate(() => window.neon402.setup.rival.car.carId);
await run('!g.sim');
await page.waitForSelector('.pinkslip', { timeout: 30000 });
const text = await page.locator('.pinkslip').innerText(), after2 = await state();
const dup = again.cars.includes(second);
check(dup ? after2.cars.length === again.cars.length && /schon/.test(text) && after2.cash > again.cash + 5000 : after2.cars.includes(second), `${dup ? 'a model already owned is sold with a clear note' : 'new model in the garage'}: ${second}, ${again.cars} → ${after2.cars}, CHF +${after2.cash - again.cash}`);
await page.screenshot({ path: process.env.SHOT ? process.env.SHOT + '-sold.png' : '/dev/null', type: 'png' }).catch(() => {});
await page.locator('.pinkslip .primary').click();

// a new model: one tap and the player sits in it
await prepare([{ ...pink[0], owned: after2.cars }]); await start();
const third = await page.evaluate(() => window.neon402.setup.rival.car.carId);
await run('!g.sim'); await page.waitForSelector('.pinkslip', { timeout: 30000 });
await page.screenshot({ path: process.env.SHOT ? process.env.SHOT + '-won.png' : '/dev/null', type: 'png' }).catch(() => {});
await page.locator('.pinkslip .btn', { hasText: 'Einsteigen' }).click();
const last = await state();
check(!after2.cars.includes(third) && last.cars[last.active] === third, `a new model stands in the garage and can be driven at once: ${third}`);
check(!after.errors.length && !last.errors.length, 'no errors');
await browser.close();
process.exit(failed ? 1 : 0);
