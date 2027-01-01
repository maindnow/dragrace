/**
 * Robustness of the shipped build with a fake Android shell: back button, pause, lost saves, missing sound, app kill with a bet, many races in a row.
 * usage: node tests/e2e/robust.mjs [baseUrl] [races=30]
 */
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const url = process.argv[2] ?? 'http://127.0.0.1:4173/', RACES = Number(process.argv[3] ?? 30);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--js-flags=--expose-gc'] });
const failed = [], t0 = Date.now();
const log = (...a) => console.log(`${((Date.now() - t0) / 1000).toFixed(0)}s`.padStart(5), ...a);
const check = (ok, what) => { log(ok ? 'ok  ' : 'FAIL', what); if (!ok) failed.push(what); };

const SHELL = () => {
  window.calls = [];
  window.NeonNative = {
    vibrate: (k, a) => { window.calls.push(['vibrate', k, a]); }, share: () => true, thermalStatus: () => window.heat ?? 0, keepScreenOn: on => window.calls.push(['screen', on]),
    deviceInfo: () => JSON.stringify({ platform: 'android', density: 3, lowRam: false, lang: 'de' }),
    saveBackup: j => { sessionStorage.setItem('native', j); return true; }, loadBackup: () => sessionStorage.getItem('native') ?? '', exit: () => window.calls.push(['exit']),
  };
};
async function open({ save, noAudio } = {}) {
  const ctx = await browser.newContext({ viewport: { width: 640, height: 288 }, hasTouch: true, isMobile: true, locale: 'de-CH' });
  const page = await ctx.newPage();
  page.errs = [];
  page.on('pageerror', e => page.errs.push(String(e)));
  await page.addInitScript(SHELL);
  if (save) await page.addInitScript(s => { if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1'); for (const k in s.local ?? {}) localStorage.setItem(k, s.local[k]); if (s.native) sessionStorage.setItem('native', s.native); } }, save);
  if (noAudio) await page.route('**/assets/audio/**', r => r.abort());
  await page.goto(url);
  await ready(page);
  return page;
}
const ready = p => p.waitForFunction(() => window.neon402?.ui?.current === 'title' && !window.neon402.ui.loader, null, { timeout: 300000, polling: 200 });
const setup = (p, patch = {}) => p.evaluate(patch => {
  const g = window.neon402, h = g.ui.host;
  if (!g.profile.cars.length) { h.buyCar('hibana'); }
  g.profile = { ...g.profile, cash: 50000, tutorialDone: true, settings: { ...g.profile.settings, quality: 'low' }, ...patch }; h.updateSettings({ quality: 'low' }); g.ui.show('home');
}, patch);
const START = `(o => { const g = window.neon402, rival = structuredClone(g.profile.cars[0]); g.ui.ctx.startRace({ mode: 'quick', track: 'zurich', wet: false, weather: 'clear', format: 'quarter', purse: 1000, bet: 0, pinkSlip: false,
  rival: { id: 'x', name: 'QA', crew: 'QA', boss: false, car: rival, skill: 0.5, taunt: { de: '', en: '' }, defeat: { de: '', en: '' }, color: '#fff' }, ...o }); })`;
const start = async (p, o = {}) => { await p.evaluate(`${START}(${JSON.stringify(o)})`); await running(p); };
const running = p => p.waitForFunction(() => window.neon402.sim && window.neon402.ui.current === 'race' && !window.neon402.loadingRace, null, { timeout: 300000, polling: 200 });
const run = (p, cond, dt = 1 / 60, bot = 0.9) => p.evaluate(([cond, dt, bot]) => {
  const g = window.neon402, f = new Function('s', `return ${cond}`), frame = g.view.frame; g.view.frame = () => {}; g.autopilot = bot;
  let i = 0; for (; i < 120 / dt && g.sim && !f(g.sim.snapshot()); i++) g.tick(dt);
  g.view.frame = frame; g.autopilot = null; return { i, phase: g.sim?.phase ?? null, screen: g.ui.current };
}, [cond, dt, bot]);
const back = p => p.evaluate(() => { window.dispatchEvent(new CustomEvent('nativeback')); const u = window.neon402.ui; return { s: u.current, overlay: u.overlay.childElementCount, exit: window.calls.filter(c => c[0] === 'exit').length }; });
const cash = p => p.evaluate(() => window.neon402.profile.cash);

/* ── back button ── */
let p = await open();
check((await back(p)).exit === 1, 'back on the title closes the app');
await setup(p);
for (const s of ['dealer', 'upgrades', 'finetune', 'style', 'career', 'quick', 'daily', 'timetrial', 'settings', 'cup']) {
  await p.evaluate(s => window.neon402.ui.show(s), s);
  const r = await back(p);
  if (r.s !== 'home') check(false, `back from ${s} leads to ${r.s}`);
}
let r = await back(p);
check(r.s === 'home' && r.overlay === 1 && r.exit === 1, 'back in the garage asks before closing');
r = await back(p); check(r.overlay === 0 && r.exit === 1, 'back closes the question');

/* ── two quick starts, background while loading, pause ── */
await p.evaluate(`${START}({ track: 'basel' }); ${START}({ track: 'zurich' })`);
r = await back(p); check(r.exit === 1, 'back while loading does nothing');
await p.evaluate(() => window.dispatchEvent(new CustomEvent('nativepause')));
await running(p);
check(await p.evaluate(() => window.neon402.setup.track === 'zurich' && window.neon402.paused), 'two starts: the last one counts; background while loading: race waits paused');
await p.evaluate(() => window.dispatchEvent(new CustomEvent('nativeresume')));
check(await p.evaluate(() => window.neon402.audio.suspended && window.neon402.paused), 'after coming back the race and its sound stay paused');
r = await back(p); check(r.overlay === 0 && !(await p.evaluate(() => window.neon402.paused || window.neon402.audio.suspended)), 'back in the pause menu continues the race');
await run(p, "s.phase==='race'&&s.raceTime>1.5");
await p.evaluate(() => { window.dispatchEvent(new CustomEvent('nativepause')); window.dispatchEvent(new CustomEvent('nativeresume')); });
const frozen = await p.evaluate(() => { const g = window.neon402, a = g.sim.snapshot().time; for (let i = 0; i < 30; i++) g.tick(1 / 60); return g.sim.snapshot().time === a; });
check(frozen, 'a paused race does not move');
await p.setViewportSize({ width: 700, height: 320 }); await p.waitForTimeout(500); await p.setViewportSize({ width: 640, height: 288 });
await back(p);
r = await run(p, 'false'); check(r.screen === 'result', 'race finishes after pause and resize');
await back(p);

/* ── scene changes overtaking each other: exactly one scene and both cars must remain ── */
const settled = () => p.waitForFunction(() => { const g = window.neon402; return !g.view.busy && !g.loadingRace && g.view.mode !== 'none'; }, null, { timeout: 300000, polling: 200 });
const stage = () => p.evaluate(() => { const v = window.neon402.view; return { mode: v.mode, garage: !!v.garage, track: v.track?.id ?? null, cars: v.cars.filter(Boolean).length, sets: v.scene.children.filter(c => c.type === 'Group').length }; });
const inRace = s => s.mode === 'race' && !s.garage && !!s.track && s.cars === 2;
await setup(p); await settled(); await start(p); await run(p, "s.phase==='race'&&s.raceTime>1");
await p.evaluate(() => { const g = window.neon402; g.ui.pause(); [...document.querySelectorAll('.pausebox button')].find(b => /Neu starten/.test(b.textContent)).click(); });
await running(p); await settled(); r = await stage(); check(inRace(r), `restart in the pause menu: city and rival are there ${JSON.stringify(r)}`);
await run(p, 'false'); await start(p, { track: 'bern' }); await settled(); r = await stage(); check(inRace(r) && r.track === 'bern', `next race right after the result ${JSON.stringify(r)}`);
await p.evaluate(() => { const g = window.neon402, h = g.ui.host; h.leaveRace(); g.ui.show('home'); h.updateSettings({ quality: 'medium' }); setTimeout(() => h.updateSettings({ quality: 'low' }), 150); });
await p.waitForTimeout(1500); await settled(); r = await stage(); check(r.mode === 'garage' && !r.track && r.sets === 2, `quality changed twice while the garage loads: one garage, one car ${JSON.stringify(r)}`);

/* ── vibration switch ── */
await setup(p, { settings: await p.evaluate(() => ({ ...window.neon402.profile.settings, haptics: false })) });
await p.evaluate(() => { window.calls.length = 0; });
await start(p); await run(p, 'false');
check(await p.evaluate(() => !window.calls.some(c => c[0] === 'vibrate' && c[1] !== 'stop')), 'vibration off means no vibration in the race');
check(await p.evaluate(() => window.calls.filter(c => c[0] === 'screen').at(-1)[1] === false), 'screen may sleep again after the race');
await back(p);

/* ── money at stake ── */
await setup(p, { cash: 10000 });
await start(p, { bet: 2000 });
await run(p, "s.phase==='race'");
await p.reload(); await ready(p);
check(await cash(p) === 8000, `killing the app in a race with a bet costs the bet (${await cash(p)})`);
await p.reload(); await ready(p); check(await cash(p) === 8000, 'but only once');
await setup(p, { cash: 10000 }); await start(p, { bet: 2000 }); await run(p, "s.phase==='race'");
await p.evaluate(() => { window.neon402.ui.pause(); }); await p.evaluate(() => document.querySelector('.pausebox .danger').click());
check(await cash(p) === 8000, 'giving up costs the bet');
await setup(p, { cash: 10000 }); await start(p, { bet: 2000 }); await run(p, "s.phase==='finish'", 1 / 60, 1);
const won = await p.evaluate(() => { const g = window.neon402; return g.sim.result(g.profile); });
await p.evaluate(() => { window.neon402.ui.pause(); document.querySelector('.pausebox .danger').click(); });
check(await cash(p) === 10000 + won.cash, `leaving after the finish line keeps the result (win ${won.win}, ${won.cash})`);
check(p.errs.length === 0 && (await p.evaluate(() => window.neon402.errors)).length === 0, `no errors ${JSON.stringify([...p.errs, ...await p.evaluate(() => window.neon402.errors)].slice(0, 5))}`);

/* ── many races: nothing may pile up ── */
await setup(p);
const cdp = await p.context().newCDPSession(p);
await cdp.send('Performance.enable');
const measure = async () => {
  await cdp.send('HeapProfiler.collectGarbage');
  const m = Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map(x => [x.name, x.value]));
  return { heapMB: +(m.JSHeapUsedSize / 1e6).toFixed(1), nodes: m.Nodes, listeners: m.JSEventListeners, ...await p.evaluate(() => { const i = window.neon402.view.renderer.info; return { geo: i.memory.geometries, tex: i.memory.textures, prog: i.programs?.length }; }) };
};
const TRACKS = ['zurich', 'basel', 'bern', 'geneva', 'lausanne', 'tunnel', 'airfield'], marks = [];
for (let i = 1; i <= RACES; i++) {
  await start(p, { track: TRACKS[i % TRACKS.length], wet: i % 3 === 0, weather: i % 3 === 0 ? 'rain' : 'clear' });
  await run(p, 'false', [1 / 120, 1 / 60, 1 / 30][i % 3]);
  await p.waitForTimeout(400);
  await p.evaluate(() => { const g = window.neon402; g.ui.host.leaveRace(); g.ui.show('home'); });
  await p.waitForFunction(() => !window.neon402.view.busy, null, { timeout: 120000 }).catch(() => {});
  if (i % 5 === 0) { marks.push(await measure()); log(`race ${i}`, JSON.stringify(marks.at(-1))); }
}
if (marks.length >= 3) {
  const a = marks[1], z = marks.at(-1);
  check(z.heapMB < a.heapMB * 1.25 + 5 && z.nodes < a.nodes * 1.3 + 300 && z.listeners < a.listeners * 1.3 + 50 && z.geo <= a.geo * 1.1 + 5 && z.tex <= a.tex * 1.1 + 5, `no leak over ${RACES} races`);
}
check((await p.evaluate(() => window.neon402.errors)).length === 0, 'no errors in the endurance run');
await p.context().close();

/* ── damaged and missing data ── */
const good = await (async () => { const q = await open(); await setup(q, { cash: 4242 }); await q.evaluate(() => window.neon402.save()); const s = await q.evaluate(() => sessionStorage.getItem('native')); await q.context().close(); return s; })();
p = await open({ save: { local: { 'neon402.profile': '{"version":1,"cars":[{' }, native: good } });
check(await cash(p) === 4242, 'damaged save: the native copy is used'); await p.context().close();
p = await open({ save: { local: { 'neon402.profile': 'garbage' }, native: 'garbage' } });
check(await cash(p) === 15000, 'both copies damaged: a new game starts'); await p.context().close();
p = await open({ noAudio: true }); await setup(p); await p.evaluate(() => window.neon402.ui.host.unlockAudio()); await start(p);
r = await run(p, 'false'); check(r.screen === 'result' && p.errs.length === 0 && (await p.evaluate(() => window.neon402.errors)).length === 0, 'playable without any sound file');
console.log(failed.length ? `\n${failed.length} FAILED\n- ${failed.join('\n- ')}` : '\nall good');
await browser.close();
process.exit(failed.length ? 1 : 0);
