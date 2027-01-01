// Screenshots + layout checks of every UI screen. Run: node tests/ui/shots.mjs [filter]
// Env: SIZES=952x427,800x360  LANGS=de,en
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';

const require = createRequire(import.meta.url);
let playwright;
try { playwright = require('playwright'); } catch { playwright = createRequire('/opt/node22/lib/node_modules/')('playwright'); }

const root = fileURLToPath(new URL('../../', import.meta.url));
const out = fileURLToPath(new URL('./shots/', import.meta.url));
mkdirSync(out, { recursive: true });
const filter = process.argv[2] ?? '';
const SIZES = (process.env.SIZES ?? '952x427,800x360,1280x720,1440x900').split(',').map(s => s.split('x').map(Number));
const LANGS = (process.env.LANGS ?? 'de,en').split(',');

const server = await createServer({ root, logLevel: 'error', server: { host: '127.0.0.1', port: Number(process.env.PORT ?? 5391), strictPort: false, hmr: false, watch: null }, optimizeDeps: { entries: ['dev/ui.html'] } });
await server.listen();
const base = `${server.resolvedUrls.local[0]}dev/ui.html`;
const browser = await playwright.chromium.launch();

const dev = (page, fn, arg) => page.evaluate(fn, arg);
const show = s => async page => { await dev(page, s => window.__dev.ui.show(s), s); await page.waitForTimeout(300); }; // the UI ignores taps right after a screen change
const tap = (sel, n = 0) => page => page.locator(sel).nth(n).click();
const seq = (...steps) => async page => { for (const s of steps) await s(page); };
const race = (until, id = 'd2r3') => async page => {
  await dev(page, id => { window.__dev.manual(true); window.__dev.careerRace(id); }, id);
  await page.waitForTimeout(60);
  if (until) await dev(page, u => window.__dev.advance(u), until);
};
const dev2 = fn => page => dev(page, fn);
const format = (f, until, mission, offer = 1) => async page => {
  await dev(page, ([f, m, o]) => { window.__dev.manual(true); window.__dev.formatRace(f, 'clear', m, o); }, [f, mission, offer]);
  await page.waitForTimeout(60);
  if (until) await dev(page, u => window.__dev.advance(u), until);
};
const cup = (round, state) => async page => {
  await dev(page, ([round, state]) => { const d = window.__dev; d.host.joinCup(); const p = d.profile(); d.setProfile({ ...p, cup: { ...p.cup, round, state } }); d.ui.show('cup'); }, [round, state]);
};
const wait = ms => page => page.waitForTimeout(ms);

/** the handicap race of the career, as it looks once its format was explained */
const dominik = seq(show('career'), page => page.locator('.panel-left .item', { hasText: 'Dominik' }).click(), tap('.strip .btn.primary'), wait(320));

/** [name, state, steps] */
const SCENES = [
  ['00-loading', 'fresh', page => dev(page, () => window.__dev.ui.loading(0.62, ''))],
  ['01-title', 'rich', show('title')],
  ['02-starter', 'fresh', show('starter')],
  ['03-tutorial-ask', 'fresh', seq(show('starter'), tap('.strip .btn'), wait(100))],
  ['04-home', 'rich', show('home')],
  ['05-dealer-asia', 'rich', seq(show('dealer'), tap('.panel-left .item', 1))],
  ['06-dealer-muscle', 'rich', seq(show('dealer'), tap('.tabs .btn', 1), tap('.panel-left .item', 3))],
  ['07-upgrades', 'rich', seq(show('upgrades'), tap('.panel-left .item', 1))],
  ['08-finetune', 'rich', seq(show('finetune'), wait(150))],
  ['09-style-paint', 'rich', seq(show('style'), tap('.swatches .sw', 6))],
  ['10-style-picker', 'rich', seq(show('style'), tap('.chip.wide'), page => page.locator('.picker').scrollIntoViewIfNeeded())],
  ['11-style-vinyl', 'rich', seq(show('style'), tap('.cat', 1), tap('.chips .chip', 4))],
  ['12-style-rim', 'rich', seq(show('style'), tap('.cat', 2))],
  ['13-style-parts', 'rich', seq(show('style'), tap('.cat', 3))],
  ['14-style-neon', 'rich', seq(show('style'), tap('.cat', 4), tap('.swatches .sw', 0))],
  ['15-style-stance', 'rich', seq(show('style'), tap('.cat', 5))],
  ['16-style-detail', 'rich', seq(show('style'), tap('.cat', 6))],
  ['17-style-plate', 'rich', seq(show('style'), tap('.cat', 7))],
  ['18-career', 'rich', show('career')],
  ['19-career-boss', 'rich', seq(show('career'), tap('.panel-left .item', 4))],
  ['20-quick', 'rich', show('quick')],
  ['21-daily', 'rich', show('daily')],
  ['22-timetrial', 'rich', show('timetrial')],
  ['23-versus', 'rich', seq(show('career'), tap('.strip .btn.primary'))],
  ['24-race-burnout', 'rich', race(null)],
  ['25-race-countdown', 'rich', race('countdown')],
  ['26-race-launch', 'rich', seq(race('launched'), wait(250))],
  ['27-race-shift', 'rich', seq(race('shift'), wait(1200))],
  ['28-race-run', 'rich', seq(race('gear3'), wait(150))],
  ['29-pause', 'rich', seq(race('launched'), tap('.pausebtn'))],
  ['30-tutorial', 'fresh', seq(show('starter'), tap('.strip .btn'), tap('.dialog .btn.primary'), wait(100))],
  ['31-result-win', 'rich', seq(race('result', 'd1r1'), wait(2200))],
  ['32-result-lose', 'rich', seq(race('result', 'd5r5'), wait(2200))],
  ['33-pinkslip', 'rich', async page => {
    await dev(page, () => {
      const d = window.__dev, p = d.profile();
      const full = Object.fromEntries(Object.keys(p.cars[0].upgrades).map(k => [k, 5]));
      d.setProfile({ ...p, cars: [{ ...p.cars[0], upgrades: full }, p.cars[1]] });
      d.manual(true);
      d.careerRace('d1r5', true);
      d.advance('result');
    });
    await page.waitForTimeout(700);
  }],
  ['34-settings', 'rich', show('settings')],
  ['35-reset-dialog', 'rich', seq(show('settings'), tap('.btn.danger'))],
  ['40-home-veteran', 'veteran', show('home')],
  ['41-quick-picks', 'veteran', seq(show('quick'), tap('.stepper .btn', 1))],
  ['42-timetrial-format', 'veteran', seq(show('timetrial'), tap('.stepper .btn', 1))],
  ['43-versus-info', 'veteran', seq(show('career'), tap('.panel-left .item', 2), tap('.strip .btn.primary'), wait(100))],
  ['44-versus-handicap', 'veteran', seq(dominik, tap('.dialog .btn.primary'))],
  ['45-missions', 'veteran', seq(dominik, tap('.dialog .btn.primary'), tap('.mission'))],
  ['46-mission-picked', 'veteran', seq(dominik, tap('.dialog .btn.primary'), tap('.mission'), tap('.missions .item'))],
  ['50-roll-start', 'veteran', format('roll', 'rolling')],
  ['51-roll-countdown', 'veteran', seq(format('roll', null), dev2(() => { for (let i = 0; i < 100; i++) window.__dev.step(1 / 60); }), wait(350))],
  ['52-roll-run', 'veteran', seq(format('roll', 'launched'), wait(250))],
  ['53-sprint', 'veteran', format('sprint', null, 'noSpin')],
  ['54-kilometre', 'veteran', seq(format('kilometre', 'gear3'), wait(1200))],
  ['55-handicap-banner', 'veteran', seq(format('handicap', null), dev2(() => window.__dev.step(0.1)), wait(300))],
  ['56-handicap-waiting', 'veteran', seq(format('handicap', 'waiting', undefined, 2), dev2(() => window.__dev.step(0.02)))],
  ['57-result-roll', 'veteran', seq(format('roll', 'result', 'allPerfect'), wait(2200))],
  ['58-result-km', 'veteran', seq(format('kilometre', 'result', 'close', 0), wait(2200))],
  ['60-cup-offer', 'veteran', show('cup')],
  ['61-cup-open', 'veteran', seq(show('cup'), tap('.strip .btn.primary'), wait(300))],
  ['62-cup-final', 'veteran', seq(cup(2, 'open'), wait(300))],
  ['63-cup-lost', 'veteran', seq(cup(1, 'lost'), wait(300))],
  ['64-cup-won', 'veteran', seq(cup(2, 'won'), wait(300))],
  ['70-barn-find', 'veteran', seq(show('home'), tap('.tile', 3), wait(300))],
  ['71-barn-steps', 'veteran', seq(show('home'), tap('.tile', 3), wait(300), tap('.strip .btn.primary'), wait(300), tap('.strip .btn.primary'), wait(400))],
  ['72-classics-unknown', 'veteran', seq(show('home'), tap('.tile', 3), wait(300), tap('.panel-left > .item'), wait(300), tap('[data-scroll] .item', 4), wait(300))],
  ['73-classics-found', 'veteran', seq(show('home'), tap('.tile', 3), wait(300), tap('.panel-left > .item'), wait(300), tap('[data-scroll] .item', 2), wait(300))],
  ['74-classics-sold', 'veteran', seq(show('home'), tap('.tile', 3), wait(300), tap('.panel-left > .item'), wait(300), tap('[data-scroll] .item', 3), wait(300))],
  ['75-classic-story', 'veteran', seq(dev2(() => window.__dev.almostDone('silberfluh')), show('home'), tap('.tile', 3), wait(300), tap('.strip .btn.primary'), wait(500))],
  ['76-classic-rival', 'veteran', seq(dev2(() => window.__dev.guest()), wait(300))],
  ['77-classic-style', 'veteran', seq(dev2(() => { const d = window.__dev, p = d.profile(); d.setProfile({ ...p, active: p.cars.findIndex(c => c.carId === 'cindercrow') }); }), show('style'), wait(300))],
  ['36-credits', 'rich', seq(show('settings'), tap('.setactions .btn', 1))],
];

/** runs in the page */
function audit() {
  const nui = document.querySelector('.nui');
  const issues = [];
  const vw = innerWidth, vh = innerHeight;
  const name = e => `${e.tagName.toLowerCase()}.${[...e.classList].join('.')} "${(e.textContent || e.getAttribute('aria-label') || '').trim().slice(0, 30)}"`;
  const visible = e => {
    for (let n = e; n && n !== document.body; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) === 0) return false;
    }
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  /** the part of the element that is not scrolled away; null if completely outside its scroll container */
  const clipped = e => {
    let r = e.getBoundingClientRect();
    let box = { l: r.left, t: r.top, r: r.right, b: r.bottom };
    for (let n = e.parentElement; n && n !== nui; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.overflowY === 'auto' || s.overflowY === 'hidden') {
        const c = n.getBoundingClientRect();
        box = { l: Math.max(box.l, c.left), t: Math.max(box.t, c.top), r: Math.min(box.r, c.right), b: Math.min(box.b, c.bottom) };
        if (box.r - box.l < 2 || box.b - box.t < 2) return null;
      }
    }
    return box;
  };
  const top = document.querySelector('.nui .veil') ?? document.querySelector('.nui .loader') ?? nui;
  const all = [...top.querySelectorAll('*')].filter(e => !(e instanceof SVGElement) && visible(e));

  for (const e of all) {
    const box = clipped(e);
    if (!box) continue;
    const s = getComputedStyle(e);
    const ownText = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (e.matches('.callout, .callout *, .orbit')) continue;
    if ((ownText || e.matches('button, input, canvas, .panel-left, .strip')) && (box.l < -1 || box.t < -1 || box.r > vw + 1 || box.b > vh + 1)) issues.push(`offscreen: ${name(e)}`);
    if (ownText) {
      if (parseFloat(s.fontSize) < 12) issues.push(`font ${s.fontSize}: ${name(e)}`);
      if (e.scrollWidth > e.clientWidth + 2 && e.clientWidth > 0 && s.overflowX !== 'visible') issues.push(`text clipped: ${name(e)}`);
    }
    if (/⟦|undefined|NaN|\[object/.test(ownText ? e.textContent : '')) issues.push(`bad text: ${name(e)}`);
    // non-scrolling containers must not be overfull
    if (e.matches('.panel-left, .strip, .dialog, .col') && s.overflowY === 'visible' && e.scrollHeight > e.clientHeight + 3) issues.push(`overfull ${e.scrollHeight - e.clientHeight}px: ${name(e)}`);
    if (e.matches('.strip, .btn, .chip, .item') && e.scrollWidth > e.clientWidth + 6) issues.push(`too wide ${e.scrollWidth - e.clientWidth}px: ${name(e)}`);
  }

  const controls = all.filter(e => e.matches('button, input, .pedal') && !e.matches('.tapzone'));
  for (const e of controls) {
    const r = e.getBoundingClientRect();
    if (r.width < 47.5 || r.height < 47.5) issues.push(`touch ${Math.round(r.width)}x${Math.round(r.height)}: ${name(e)}`);
    const box = clipped(e);
    if (!box || box.b - box.t < r.height - 2) continue; // partly scrolled out
    const hit = document.elementFromPoint((box.l + box.r) / 2, (box.t + box.b) / 2);
    if (hit && hit !== e && !e.contains(hit) && !hit.contains(e)) issues.push(`covered: ${name(e)} by ${name(hit)}`);
  }
  // panels and floating blocks must not collide
  const blocks = all.filter(e => e.matches('.mainmenu, .nameplate, .workshop, .topbar > *, .vs-card, .vs-head, .vsmark, .go, .earn, .resbar, .res-head h1, .res-head .sub, .wallet, .paddle, .downbtn, .pedal, .nitrobtn, .tach, .hint p, .coachbox, .tree, .progress, .pausebtn, .gap, .strip > *, .panel-left, .strip'));
  for (let i = 0; i < blocks.length; i++) for (let j = i + 1; j < blocks.length; j++) {
    const a = blocks[i], b = blocks[j];
    if (a.contains(b) || b.contains(a)) continue;
    if (a.matches('.strip, .panel-left') && b.matches('.strip, .panel-left')) continue;
    // the top bar deliberately sits on the side panel
    if ([a, b].some(e => e.matches('.panel-left')) && [a, b].some(e => e.parentElement.matches('.topbar'))) continue;
    const p = a.getBoundingClientRect(), q = b.getBoundingClientRect();
    const w = Math.min(p.right, q.right) - Math.max(p.left, q.left), h = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top);
    if (w > 4 && h > 4) issues.push(`overlap ${Math.round(w)}x${Math.round(h)}: ${name(a)} / ${name(b)}`);
  }
  return [...new Set(issues)];
}

let failures = 0, count = 0;
for (const [w, h] of process.env.FLOW_ONLY ? [] : SIZES) {
  for (const lang of LANGS) {
    // screenshots: German everywhere, English only on the phone size
    const shoot = lang === 'de' || (w === 952 && h === 427);
    const context = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: w < 1280 ? 2 : 1, hasTouch: w < 1280, isMobile: w < 1280 });
    const page = await context.newPage();
    const errors = [];
    page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.text()); });
    page.on('pageerror', e => errors.push(String(e)));
    for (const [scene, state, steps] of SCENES) {
      if (!scene.includes(filter)) continue;
      errors.length = 0;
      let issues = [];
      try {
        // the phone has its camera hole on the left
        await page.goto(`${base}?state=${state}&lang=${lang}${w === 952 ? '&safe=44' : ''}`);
        await page.waitForFunction(() => window.__dev);
        await page.evaluate(() => document.fonts.ready);
        await steps(page);
        await page.waitForTimeout(320);
        issues = await page.evaluate(audit);
        if (shoot) await page.screenshot({ path: `${out}${w}x${h}-${lang}-${scene}.png` });
      } catch (e) {
        issues.push(`scene failed: ${String(e.message).split('\n')[0]}`);
      }
      issues.push(...errors.map(e => `console: ${e}`));
      count++;
      if (issues.length) { failures++; console.log(`✗ ${w}x${h} ${lang} ${scene}\n    ${issues.slice(0, 8).join('\n    ')}`); }
    }
    await context.close();
  }
}

/* HUD cost per frame, CPU throttled 4× as a rough stand-in for a phone */
if (!filter) {
  const context = await browser.newContext({ viewport: { width: 952, height: 427 }, deviceScaleFactor: 3, hasTouch: true, isMobile: true });
  const page = await context.newPage();
  await page.goto(`${base}?state=rich`);
  await page.waitForFunction(() => window.__dev);
  const cdp = await context.newCDPSession(page);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  const ms = await page.evaluate(async () => {
    const d = window.__dev;
    d.manual(true); d.careerRace('d2r3'); d.advance('gear3');
    const sim = d.sim(), samples = [];
    for (let i = 0; i < 240; i++) {
      await new Promise(r => requestAnimationFrame(r));
      sim.step(1 / 60, sim.aiInput(0.9));
      const snap = sim.snapshot();
      const t0 = performance.now();
      d.ui.hud(snap, 1 / 60);
      samples.push(performance.now() - t0);
    }
    samples.sort((a, b) => a - b);
    return { median: samples[120], p95: samples[228] };
  });
  console.log(`HUD update (CPU 4x): median ${ms.median.toFixed(2)} ms, p95 ${ms.p95.toFixed(2)} ms`);
  if (ms.median > 1.5) failures++;
  await context.close();
}

/* behaviour: real taps through the menus, two-finger race input, keyboard, back button */
if (!filter) {
  const context = await browser.newContext({ viewport: { width: 952, height: 427 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  const page = await context.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  const check = (ok, what) => { if (!ok) { failures++; console.log(`✗ flow: ${what}`); } };
  const screenNow = () => page.evaluate(() => window.__dev.log.filter(l => l.startsWith('screen ')).at(-1)?.slice(7));
  const tapOn = async sel => { await page.waitForTimeout(350); await page.locator(sel).first().tap(); }; // the UI ignores taps right after a screen change
  await page.goto(`${base}?state=fresh`);
  await page.waitForFunction(() => window.__dev);
  await tapOn('.tapzone'); check(await screenNow() === 'starter', 'title → starter');
  await tapOn('.strip .btn'); check(await screenNow() === 'home', 'starter → home');
  check(await page.evaluate(() => window.__dev.profile().cars.length === 1), 'starter car bought');
  await tapOn('.dialog .btn:not(.primary)'); check(await page.evaluate(() => window.__dev.profile().tutorialDone), 'tutorial skippable');
  await tapOn('.btn.menu.primary'); await tapOn('.strip .btn.primary'); check(await screenNow() === 'versus', 'career → versus');
  await page.evaluate(() => window.__dev.manual(true));
  await tapOn('.btn.go'); check(await screenNow() === 'race', 'versus → race');

  // two fingers: right thumb on the pedal, left thumb on the paddle
  const cdp = await context.newCDPSession(page);
  const box = async sel => page.locator(sel).boundingBox();
  const pedal = await box('.pedal'), paddle = await box('.paddle');
  const finger = (b, fy, id) => ({ x: b.x + b.width / 2, y: b.y + b.height * fy, id });
  const touch = (type, touchPoints) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints });
  const read = () => page.evaluate(() => window.__dev.ui.readInput());
  await touch('touchStart', [finger(pedal, 0.55, 1)]);
  const half = await read();
  check(half.throttle > 0.2 && half.throttle < 0.8, `pedal is analog (got ${half.throttle.toFixed(2)})`);
  await touch('touchMove', [finger(pedal, 0.05, 1)]);
  check((await read()).throttle === 1, 'pedal top = full throttle');
  await touch('touchStart', [finger(pedal, 0.05, 1), finger(paddle, 0.5, 2)]);
  const both = await read();
  check(both.launch && both.throttle === 1, 'paddle works while the pedal is held');
  check(!(await read()).launch, 'launch is an edge');
  await touch('touchEnd', []);
  check((await read()).throttle === 0, 'released pedal before launch = no gas');

  await page.keyboard.down('Space'); check((await read()).throttle === 1, 'Space = gas'); await page.keyboard.up('Space');
  await page.keyboard.press('Enter'); check((await read()).launch, 'Enter = launch');
  await page.keyboard.press('ArrowRight'); check((await read()).shiftUp, 'ArrowRight = shift up');
  await page.keyboard.press('ArrowLeft'); check((await read()).shiftDown, 'ArrowLeft = shift down');
  await page.keyboard.down('KeyN'); check((await read()).nitro, 'N = nitro'); await page.keyboard.up('KeyN');

  await page.evaluate(() => { window.__dev.advance('launched'); });
  check((await read()).throttle === 1, 'full throttle by default after the launch');
  await page.evaluate(() => window.__dev.ui.back()); check(await page.locator('.pausebox').count() === 1, 'back pauses the race');
  await page.evaluate(() => window.__dev.ui.back()); check(await page.locator('.pausebox').count() === 0, 'back resumes');
  await page.evaluate(() => window.__dev.advance('result'));
  check(await screenNow() === 'result', 'race → result');
  await tapOn('.resbar .btn.primary'); check(await screenNow() === 'career', 'result → career');
  await page.evaluate(() => window.__dev.ui.back()); check(await screenNow() === 'home', 'back → home');
  check(await page.evaluate(() => window.__dev.ui.back()) === true && await page.locator('.dialog').count() === 1, 'back on home asks before quitting');
  check(errors.length === 0, `console errors: ${errors.join(' | ')}`);
  console.log('flow checks done');
  await context.close();
}

await browser.close();
await server.close();
console.log(`${count} scene renders, ${failures} with issues. Screenshots: ${out}`);
process.exit(failures ? 1 : 0);
