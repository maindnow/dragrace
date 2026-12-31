/**
 * Plays the shipped build from an empty save like a new player: every menu step and every driving input is a real touch event.
 * Only the clock is stepped by the test (software rendering is far too slow for real time).
 * usage: npx vite build && npx vite preview --port 4173 &  node tests/e2e/journey.mjs [baseUrl] [outDir]
 */
import { createRequire } from 'module';
import { mkdirSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const url = process.argv[2] ?? 'http://127.0.0.1:4173/', out = process.argv[3] ?? '/tmp/journey';
mkdirSync(out, { recursive: true });

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] });
const context = await browser.newContext({ viewport: { width: 952, height: 427 }, deviceScaleFactor: 1, hasTouch: true, isMobile: true, locale: 'de-CH' });
const page = await context.newPage();
const cdp = await context.newCDPSession(page);
const errors = [], failed = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', e => errors.push(String(e)));
page.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
const t0 = Date.now(), log = (...a) => console.log(`${((Date.now() - t0) / 1000).toFixed(0)}s`.padStart(5), ...a);
const check = (ok, what) => { log(ok ? 'ok  ' : 'FAIL', what); if (!ok) failed.push(what); return ok; };
const g = (fn, arg) => page.evaluate(fn, arg);
const profile = () => g(() => structuredClone(window.neon402.profile));
const screen = () => g(() => window.neon402.ui.current);
const shot = n => page.screenshot({ path: `${out}/${n}.png`, timeout: 180000 });
const until = (fn, arg, ms = 240000) => page.waitForFunction(fn, arg, { timeout: ms, polling: 200 });
const text = sel => page.locator(sel).first().innerText();

/** one real finger on the middle of an element */
async function tap(sel, { nth = 0, has } = {}) {
  await page.waitForTimeout(350); // the UI ignores accidental double taps
  await until(() => !window.neon402.ui.loader); // title → garage is covered while the scene changes
  let loc = page.locator(sel);
  if (has) loc = loc.filter({ hasText: has });
  loc = loc.nth(nth);
  await loc.scrollIntoViewIfNeeded({ timeout: 120000 });
  const b = await loc.boundingBox();
  await finger('touchStart', [{ x: b.x + b.width / 2, y: b.y + b.height / 2, id: 9 }]);
  await finger('touchEnd', []);
  await page.waitForTimeout(150);
}
const finger = (type, touchPoints) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints });

/** the clock belongs to the test during a race; drawing is skipped between steps */
const freeze = on => g(on => { window.neon402.hidden = on; window.neon402.last = performance.now(); }, on);
const step = (cond, max = 60) => g(([cond, max]) => {
  const game = window.neon402, f = new Function('s', 'c', 'z', `return ${cond}`), frame = game.view.frame;
  game.view.frame = () => {};
  let i = 0;
  for (; i < max && game.sim; i++) { const s = game.sim.snapshot(); if (f(s, s.cars[0], s.cars[0].zone)) break; game.tick(1 / 60); }
  game.view.frame = frame;
  const s = game.sim?.snapshot();
  return s ? { phase: s.phase, t: s.raceTime, ...s.cars[0], ticks: i } : null;
}, [cond, max]);

/** drives one race with a thumb on the pedal and a thumb on the paddle */
async function drive(name, { nitro = false } = {}) {
  await until(() => (window.neon402.sim && window.neon402.ui.current === 'race') || window.neon402.errors.length);
  const broken = await g(() => window.neon402.errors);
  if (broken.length) { console.log(`race did not start: ${broken[0]}`); await browser.close(); process.exit(1); }
  await freeze(true);
  const box = async s => page.locator(s).boundingBox();
  const pedal = await box('.pedal'), paddle = await box('.paddle'), nos = await box('.nitrobtn');
  const at = th => ({ id: 1, x: pedal.x + pedal.width / 2, y: pedal.y + pedal.height * (0.9 - 0.75 * th) });
  const left = { id: 2, x: paddle.x + paddle.width / 2, y: paddle.y + paddle.height / 2 };
  let th = 1;
  const press = async (p, hold = 2) => { // second finger while the gas stays down
    const gas = th > 0 ? [at(th)] : [];
    await finger('touchStart', [...gas, p]); await step('false', hold); await finger('touchEnd', [p]); // ends only this finger
  };
  await finger('touchStart', [at(1)]);
  await step('c.tireTemp>=0.72', 600);
  await shot(`${name}-burnout`);
  await press(left);
  await step("s.phase==='countdown'", 400);
  let s;
  for (let i = 0; i < 120; i++) { // hold the needle in the green like a careful player
    s = await step("s.phase==='race'", 4);
    if (s.phase === 'race') break;
    const mid = (s.zone.perfectLo + s.zone.perfectHi) / 2;
    th = Math.min(1, Math.max(0.05, th + (mid - s.rpm) / 16000));
    if (Math.abs(mid - s.rpm) > 40) await finger('touchMove', [at(th)]);
  }
  check(s.phase === 'race' && !s.launched, `${name}: waited for green`);
  await step('false', 15); // reaction
  await press(left);
  await finger('touchEnd', [at(th)]); th = 0; // letting go means full throttle
  let shifts = 0, boosted = false;
  await shot(`${name}-launch`);
  for (;;) {
    s = await step('c.finished||(z&&!c.shifting&&c.rpm>=(z.perfectLo+z.perfectHi)/2)' + (nitro && !boosted ? '||(c.gear===2&&!c.shifting)' : ''), 60 * 40);
    if (!s || s.finished) break;
    if (nitro && !boosted && s.gear === 2 && s.rpm < s.zone.perfectLo) {
      boosted = true;
      await finger('touchStart', [{ id: 3, x: nos.x + nos.width / 2, y: nos.y + nos.height / 2 }]);
      check((await step('c.nitroActive', 30)).nitroActive, `${name}: nitro button works`);
      await step('c.nitroLeft<=0||(z&&c.rpm>=z.perfectLo)', 300);
      await finger('touchEnd', []);
      await step('false', 1);
      continue;
    }
    await press(left); shifts++;
    if (shifts > 12) break;
  }
  await shot(`${name}-finish`);
  await step('false', 60 * 25);
  await freeze(false);
  await until(() => window.neon402.ui.current === 'result');
  await page.waitForTimeout(2500);
  await shot(`${name}-result`);
  const r = await g(() => window.neon402.ui.ctx.mem.result.result);
  log(`${name}: ${r.win ? 'WIN' : r.foul ? 'FOUL' : 'lost/solo'} et ${r.et.toFixed(2)} react ${r.reaction.toFixed(3)} margin ${r.margin?.toFixed(2)} perfect ${r.perfectShifts}/${r.shifts} cash ${r.cash} ${r.bonuses.map(b => b.id)}`);
  check(r.shifts === shifts && r.perfectShifts === shifts, `${name}: every tap became a perfect shift (${r.perfectShifts}/${shifts})`);
  return r;
}

await page.goto(url);
await until(() => window.neon402?.ui?.current === 'title' || window.neon402?.errors?.length || document.querySelector('[role=alert]'));
if (!check((await screen()) === 'title', 'title screen appears')) { await browser.close(); process.exit(1); }
await shot('01-title');
await tap('.tapzone');
check((await screen()) === 'starter', 'new player picks a car');
await shot('02-starter');
await tap('.starter .btn.primary');
let p = await profile();
check(p.cars.length === 1 && p.cash === 6000, `starter bought, CHF ${p.cash} left`);
check(await page.locator('.dialog').isVisible(), 'driving lesson is offered');
await shot('03-lesson');
await tap('.dialog .btn.primary');
await drive('10-lesson');
check((await profile()).tutorialDone, 'lesson done');
await tap('.resbar .btn.primary');
check((await screen()) === 'home', 'back in the garage');
await shot('11-home');

await tap('.btn.menu', { nth: 0 }); await shot('12-career');
await tap('.strip .btn.primary'); check((await screen()) === 'versus', 'versus'); await shot('13-versus');
p = await profile();
await tap('.versus .go');
let r = await drive('20-first-race');
check(r.win, 'first career race won with a stock car');
let q = await profile();
check(q.cash === p.cash + r.cash && q.careerDone[0] === 'd1r1', 'prize money booked, stage done');
await tap('.resbar .btn.primary');

await tap('.topbar .btn.icon'); // back to the garage
await tap('.btn.tile', { nth: 0 }); await tap('.panel-left .item', { nth: 6 }); // nitro
p = await profile();
await shot('30-upgrades'); await tap('.strip .btn.primary');
q = await profile();
check(q.cars[0].upgrades.nitro === 1 && q.cash < p.cash, 'nitro stage 1 bought');
await tap('.topbar .btn.icon');

await tap('.btn.tile', { nth: 1 }); await tap('.est + .actions .btn.primary');
q = await profile();
check(q.cars[0].tune.finalDrive !== 1 || q.cars[0].tune.tirePressure !== 2, 'automatic tune applied');
const sl = await page.locator('.finetune input[type=range]').nth(1).boundingBox();
await finger('touchStart', [{ id: 1, x: sl.x + sl.width / 2, y: sl.y + sl.height / 2 }]);
for (let i = 1; i <= 5; i++) await finger('touchMove', [{ id: 1, x: sl.x + sl.width * (0.5 - i * 0.05), y: sl.y + sl.height / 2 }]);
await finger('touchEnd', []); await page.waitForTimeout(500);
check((await profile()).cars[0].tune.tirePressure !== q.cars[0].tune.tirePressure, 'tyre pressure slider works by touch');
await shot('31-finetune'); await tap('.topbar .btn.icon');

await tap('.btn.tile', { nth: 2 }); await tap('.swatches .sw', { nth: 4 }); await tap('.cat', { nth: 7 }); await tap('.cantons .chip', { has: 'BE' });
await page.waitForTimeout(1500); await shot('32-style');
p = await profile(); await tap('.strip .btn.primary'); q = await profile();
check(q.cash === p.cash - 500 && q.cars[0].visual.plate.startsWith('BE') && q.cars[0].visual.paint.color === '#c4101c', 'paint and plate bought for CHF 500');
await tap('.topbar .btn.icon');

await tap('.btn.tile', { nth: 3 }); await tap('.tabs .btn', { nth: 1 }); await tap('.panel-left .item', { nth: 0 }); await page.waitForTimeout(1500);
await shot('33-dealer');
check(await page.locator('.actions .btn').first().isDisabled(), 'a car that is too expensive cannot be bought');
await tap('.topbar .btn.icon');

await tap('.btn.menu', { nth: 1 }); await tap('.panel-left .item', { nth: 0 }); await tap('.strip .chip', { nth: 1 });
await shot('40-quick');
p = await profile();
await tap('.strip .btn.primary'); await tap('.versus .go');
r = await drive('41-quick', { nitro: true });
q = await profile();
check(r.bonuses.some(b => b.id === 'bet') && q.cash === p.cash + r.cash, `bet settled (${r.bonuses.find(b => b.id === 'bet')?.cash})`);
await tap('.resbar .btn.primary');
await tap('.topbar .btn.icon');

await tap('.btn.menu', { nth: 2 }); await shot('50-daily');
p = await profile(); await tap('.panel-left .btn.primary'); q = await profile();
check(q.cash === p.cash + 500 && q.daily.streak === 1, 'daily bonus claimed'); await shot('51-daily-claimed');
await tap('.topbar .btn.icon');

await tap('.topbar .btn.icon'); check((await screen()) === 'settings', 'settings'); await shot('60-settings');
await tap('.setrow .chip', { has: 'English' });
check((await text('.topbar .title')).toLowerCase() === 'settings', 'language switches to English'); await shot('61-settings-en');
await tap('.setrow .chip', { has: 'Deutsch' });
await tap('.setrow.toggle', { nth: 0 });
p = await profile();
check(p.settings.lang === 'de' && !p.settings.haptics, 'settings stored');

await page.reload();
await until(() => window.neon402?.ui?.current === 'title');
q = await profile();
check(JSON.stringify(q) === JSON.stringify(p), 'the save survives a restart unchanged');
await tap('.tapzone');
check((await screen()) === 'home', 'returning player lands in the garage'); await shot('70-home-again');

errors.push(...await g(() => window.neon402.errors));
check(errors.length === 0, `no errors ${JSON.stringify([...new Set(errors)].slice(0, 8))}`);
console.log(failed.length ? `\n${failed.length} FAILED\n- ${failed.join('\n- ')}` : '\nall good');
await browser.close();
process.exit(failed.length ? 1 : 0);
