/**
 * The race formats, a whole tournament with the app closed in between, and a barn find, in the shipped build.
 * usage: node tests/e2e/formats.mjs [baseUrl] [outDir]
 */
import { createRequire } from 'module';
import { mkdirSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const url = process.argv[2] ?? 'http://127.0.0.1:4173/', out = process.argv[3];
if (out) mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 915, height: 412 }, locale: 'de-CH' });
let failed = 0;
page.setDefaultTimeout(240000);
const pageErrors = [];
page.on('pageerror', e => pageErrors.push(String(e)));
const check = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) failed++; };
const shot = n => (out ? page.screenshot({ path: `${out}/${n}.png`, timeout: 120000 }) : null);
const ready = () => page.waitForFunction(() => window.neon402?.ui?.current === 'title' && !window.neon402.ui.loader, null, { timeout: 240000 });
const g = (fn, arg) => page.evaluate(fn, arg);
const profile = () => g(() => structuredClone(window.neon402.profile));
const click = async sel => { await page.waitForTimeout(400); await page.waitForFunction(() => !window.neon402.ui.loader, null, { timeout: 240000, polling: 200 }); await page.locator(sel).first().click(); };
const racing = () => page.waitForFunction(() => window.neon402.sim && window.neon402.ui.current === 'race' && !window.neon402.loadingRace, null, { timeout: 240000 });
/** steps the clock until `cond` holds, with the bot at the wheel (or nobody) */
const run = (cond, bot = 1) => g(([cond, bot]) => {
  const g = window.neon402, f = g.view.frame, stop = new Function('s', 'g', `return ${cond}`);
  g.hidden = true; g.view.frame = () => {}; g.autopilot = bot;
  let n = 0; while (g.sim && !stop(g.sim.snapshot(), g) && n++ < 12000) g.tick(1 / 60);
  g.view.frame = f; g.autopilot = null; g.hidden = false; g.last = performance.now();
  const s = g.sim?.snapshot(); return s ? { phase: s.phase, v: s.cars[0].speed, x: s.cars[0].distance, gear: s.cars[0].gear, wait: s.wait } : null;
}, [cond, bot]);

await page.goto(url); await ready();
await g(() => {
  const g = window.neon402, h = g.ui.host; g.view.setQuality('low');
  g.commit({ ...g.profile, cash: 1e6, tutorialDone: true, stats: { ...g.profile.stats, races: 12 } });
  h.updateSettings({ quality: 'low' });
  for (const id of ['hibana', 'yamori']) h.buyCar(id);
});

/** through the explanations and the versus screen */
const versus = async () => { await page.waitForTimeout(600); while (await page.locator('.dialog').count()) { await click('.dialog .btn.primary'); await page.waitForTimeout(600); } if (await page.locator('.versus .go').count()) await click('.versus .go'); };

/* ── every format, from the quick race screen ── */
const label = { sprint: /201/, kilometre: /1000/, roll: /80 km\/h|Roll/i, handicap: /Handicap/i };
for (const format of ['sprint', 'roll', 'handicap', 'kilometre']) {
  await g(format => { const g = window.neon402; g.ui.ctx.mem.pick = { ...g.ui.ctx.mem.pick, format, track: 'bern', weather: format === 'roll' ? 'fog' : 'clear' }; g.ui.show('quick'); }, format);
  await page.waitForTimeout(300);
  await click('.strip .btn.primary'); await page.waitForTimeout(600);
  check(await page.locator('.dialog').count() === 1, `${format}: is explained the first time`); await shot(`f-${format}-info`);
  await click('.dialog .btn.primary'); await click('.versus .go'); await racing();
  const s = await g(() => ({ setup: window.neon402.setup, phase: window.neon402.sim.phase, text: document.querySelector('.hud')?.innerText ?? '' }));
  check(s.setup.format === format, `${format}: starts from the quick race screen`);
  check(format === 'roll' ? s.phase === 'stage' : s.phase === 'burnout', `${format}: ${format === 'roll' ? 'no warm-up' : 'warm-up first'} (${s.phase})`);
  check(label[format].test(s.text), `${format}: is announced on the screen`);
  await shot(`f-${format}-start`);
  if (format === 'roll') { const r = await run("s.phase==='countdown'"); check(Math.abs(r.v * 3.6 - 80) < 1 && r.gear > 0, `roll: 80 km/h, gear ${r.gear}`); }
  if (format === 'handicap') { const r = await run("s.phase==='countdown' && Math.min(...s.wait) < 0.5"); check(Math.abs(r.wait[0] - r.wait[1]) > 0.01, `handicap: the lanes get green at different times, ${r.wait.map(x => x.toFixed(2))}`); await shot('f-handicap-wait'); }
  await run('s.cars[0].distance > 150'); await shot(`f-${format}-run`);
  await run('false');
  await page.waitForFunction(() => window.neon402.ui.current === 'result', null, { timeout: 240000 });
  await page.waitForTimeout(1500); await shot(`f-${format}-result`);
  const p = await profile(), c = p.cars[p.active];
  check(c.bests?.[format] > 0 && c.bestEt === null, `${format}: its own best time ${c.bests?.[format]?.toFixed(2)}, 402 m untouched`);
}

/* ── tunnel and airfield: offered after a few races, explained once, every format from start to result ── */
await g(() => { const g = window.neon402; g.commit({ ...g.profile, stats: { ...g.profile.stats, races: 3 } }); g.ui.ctx.mem.pick = { ...g.ui.ctx.mem.pick, format: undefined, weather: undefined, track: 'tunnel' }; g.ui.show('quick'); });
check(!/Nebelfluh|Hochmoos/i.test(await g(() => document.querySelector('.nui')?.innerText ?? document.body.innerText)), 'after three races nobody hears of tunnel and airfield');
await g(() => { const g = window.neon402; g.commit({ ...g.profile, stats: { ...g.profile.stats, races: 30 } }); });
for (const [track, name] of [['tunnel', /Nebelfluh/i], ['airfield', /Hochmoos/i]]) for (const [format, weather] of [['quarter', 'rain'], ['sprint', 'fog'], ['roll', 'dawn'], ['kilometre', 'clear']]) {
  await g(([track, format, weather]) => { const g = window.neon402; g.ui.ctx.mem.pick = { ...g.ui.ctx.mem.pick, format, track, weather }; g.ui.show('quick'); }, [track, format, weather]);
  await click('.strip .btn.primary'); await page.waitForTimeout(600); const box = page.locator('.dialog');
  if (format === 'quarter') check(await box.count() === 1 && name.test(await box.innerText()), `${track}: is explained the first time`);
  await versus(); await racing();
  const s = await g(() => ({ ...window.neon402.setup, missing: window.neon402.view.assets.missing }));
  check(s.track === track && s.format === format && s.weather === weather && !s.missing.length, `${track}: ${format} in ${weather} ${s.missing}`);
  await run('s.cars[0].distance > 150'); await shot(`t-${track}-${format}`); await run('false');
  await page.waitForFunction(() => window.neon402.ui.current === 'result', null, { timeout: 240000 });
  if (format !== 'quarter') continue;
  check(await g(track => window.neon402.profile.seen.includes(`info:${track}`), track), `${track}: the explanation does not come back`);
}

/* ── a tournament over three rounds; the app is closed after the first ── */
await g(() => { const g = window.neon402; g.ui.show('cup'); });
const before = await profile();
await click('.strip .btn.primary, .cupbar .btn.primary, .screen .btn.primary');
let p = await profile();
check(p.cup?.state === 'open' && p.cash === before.cash - p.cup.fee, `entered for CHF ${p.cup?.fee}`);
const field = JSON.stringify(p.cup);
// the strongest possible driver against weak ones, so that the test reaches the final
const round = async () => {
  await g(() => window.neon402.ui.show('cup')); await click('.screen .btn.primary'); await versus();
  await racing(); await g(() => { const s = window.neon402.sim; s.rival.reaction = 2.5; });
  await run('false'); await page.waitForFunction(() => window.neon402.ui.current === 'result', null, { timeout: 240000 });
};
await round(); await page.waitForTimeout(1500); await shot('c-1-result');
p = await profile(); check(p.cup.round === 1 && p.cup.state === 'open', 'quarter final won, on to the next round');
const text = await g(() => document.querySelector('.resbar')?.innerText ?? '');
check(!/Nochmal|Garage und Tuning/.test(text), `no way around the bracket: ${text.replace(/\n/g, ' | ')}`);
await page.reload(); await ready();
const q = await profile();
check(JSON.stringify(q.cup) === JSON.stringify(p.cup) && q.cash === p.cash, 'closing the app between two rounds changes nothing');
check(JSON.stringify({ ...q.cup, round: 0 }) === field, 'same field, same car');
await g(() => window.neon402.view.setQuality('low'));
await round(); await round(); await page.waitForTimeout(1500); await shot('c-3-result');
p = await profile(); check(p.cup.state === 'won' && p.cups.won === 1, 'final won');
// the next one: killed in the middle of a race
await g(() => window.neon402.ui.show('cup')); await shot('c-4-over');
await g(() => { window.neon402.ui.host.joinCup(); window.neon402.ui.show('cup'); });
await click('.screen .btn.primary'); await versus();
await racing(); await run("s.phase==='race'");
const cars = (await profile()).cars.length;
await page.reload(); await ready();
p = await profile(); check(p.cup.state === 'lost' && p.cars.length === cars, 'killing the app during the race: out, but the car stays');

/* ── barn find ── */
await g(() => { const g = window.neon402; g.commit({ ...g.profile, cash: 1e6, barn: { carId: 'kagero', price: 2250, seed: 9 } }); g.ui.show('home'); });
const had = await profile();
let o = await g(() => window.neon402.ui.host.buyBarn()); p = await profile();
check(p.cars.at(-1).carId === 'kagero' && p.cars.at(-1).visual.rust === 1 && p.cash === had.cash - 2250, 'the find is in the garage, rusty');
for (let i = 0; i < 5; i++) {
  await g(() => { const g = window.neon402; g.ui.host.restoreCar(g.profile.cars.length - 1); g.commit({ ...g.profile, stats: { ...g.profile.stats, races: g.profile.stats.races + 1 } }); });
}
p = await profile();
check(p.cars.at(-1).restore.done.length === 5 && p.cars.at(-1).visual.rust === 0, 'five steps later it is a one-off');
await page.reload(); await ready();
check(JSON.stringify((await profile()).cars) === JSON.stringify(p.cars), 'and it survives a restart');

/* ── a classic, through the screens ── */
await g(() => { const g = window.neon402; g.commit({ ...g.profile, cash: 1e6, barn: { carId: 'cindercrow', price: 2700, seed: 9 } }); g.ui.ctx.mem.dealerTab = 'barn'; g.ui.ctx.mem.barnCar = undefined; g.ui.show('dealer'); });
await page.waitForTimeout(400);
for (let i = 0; i < 6; i++) {
  await click('.screen .strip .btn.primary'); await page.waitForTimeout(400);
  if (i) await g(() => { const g = window.neon402; g.commit({ ...g.profile, stats: { ...g.profile.stats, races: g.profile.stats.races + 1 } }); if (!document.querySelector('.dialog')) g.ui.show('dealer'); });
  await page.waitForTimeout(400);
}
const told = await g(() => document.querySelector('.dialog')?.textContent ?? '');
check(/Cindercrow · 1932/.test(told) && /Olten/.test(told), `its story after the last step ${told.slice(0, 40)}`);
p = await profile();
check(p.found.includes('cindercrow') && !p.cars.at(-1).visual.rust && p.cars.at(-1).visual.paint.color === '#0b0c10', 'found, restored, in its own colour');
await click('.dialog .btn.primary'); await page.waitForTimeout(300);
check(/1\/6/.test(await g(() => document.querySelector('.counter')?.textContent ?? '')), 'the collection counts it');
await page.reload(); await ready();
check((await profile()).found.join() === p.found.join(), 'and remembers it');

const errors = [...pageErrors, ...await g(() => window.neon402.errors)];
check(!errors.length, `no errors ${JSON.stringify([...new Set(errors)].slice(0, 4))}`);
console.log(failed ? `\n${failed} FAILED` : '\nall good');
await browser.close();
process.exit(failed ? 1 : 0);
