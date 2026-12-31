/**
 * Deterministic screenshots of the renderer.
 *   node tests/render/shots.mjs [set] [--url http://host:port] [--size 1520x680] [--out dir] [--only regex]
 * set: standard (garage + 5 cities), pairs (feature on/off, same camera and time, quality high), cars, all
 * Starts its own vite server unless --url is given. Writes PNGs, a stats.json and, for pairs, the changed-pixel share.
 */
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), args = process.argv.slice(2), opt = (k, d) => { const i = args.indexOf('--' + k); return i < 0 ? d : args[i + 1]; };
let pw; for (const base of [root + '/', '/opt/node-tools/']) { try { pw = createRequire(base)('playwright'); break; } catch { /* next */ } }
if (!pw) throw new Error('playwright not found');
const set = args[0] && !args[0].startsWith('--') ? args[0] : 'all', [W, H] = opt('size', '1520x680').split('x').map(Number), out = path.resolve(opt('out', path.join(root, 'tests/render/out'))), only = opt('only') ? new RegExp(opt('only')) : null;
mkdirSync(out, { recursive: true });

export const CITIES = ['zurich', 'basel', 'bern', 'geneva', 'lausanne'];
const WET = { zurich: 1, basel: 1, bern: 0, geneva: 0, lausanne: 0 };
const standard = {
  garage_hero: 'scene=garage&focus=hero', garage_rear: 'scene=garage&focus=rear&neon=19c8ff', garage_wheel: 'scene=garage&focus=wheel', garage_side: 'scene=garage&focus=side&vinyl=tribal',
  ...Object.fromEntries(CITIES.flatMap((c) => [[c + '_stage', `scene=race&track=${c}&t=-1&cam=cinematic&wet=${WET[c]}`], [c + '_launch', `scene=race&track=${c}&t=0.7&wet=${WET[c]}`], [c + '_run', `scene=race&track=${c}&t=6&wet=${WET[c]}`]])),
  zurich_finish: 'scene=race&track=zurich&t=9.6&wet=1',
};
/** feature → scene in which it matters; each one is rendered twice */
const pairs = {
  noise: 'scene=race&t=-1&wet=1&cam=side&car=gravelhorn&paint=c98a1b&finish=metallic', normal: 'scene=race&track=bern&t=-1&cam=low&wet=1', rough: 'scene=race&t=1.8&cam=low&wet=1', ao: 'scene=race&t=-1&wet=0&cam=side&neon=&rneon=000000', hdri: 'scene=race&t=1.2&wet=0',
  shadow: 'scene=race&track=bern&t=3.4&wet=0&car=kumotori&paint=c8ccd2&neon=&rneon=000000', reflection: 'scene=race&t=1.8&cam=low&wet=1', sss: 'scene=race&t=1.0&wet=0', particles: 'scene=race&track=bern&t=0.45&wet=0', volumetric: 'scene=race&track=basel&t=1.6&wet=1', motionblur: 'scene=race&t=6.4&wet=1', grade: 'scene=race&t=1.8&wet=1',
};
const jobs = [];
if (set === 'standard' || set === 'all') for (const [n, q] of Object.entries(standard)) jobs.push([n, q]);
if (set === 'cars' || set === 'all') { const ids = readFileSync(path.join(root, 'src/core/types.ts'), 'utf8').match(/CarId\s*=\s*([^;]+);/)?.[1].match(/'(\w+)'/g)?.map((s) => s.slice(1, -1)) ?? []; for (const c of ids) jobs.push(['car_' + c, `scene=garage&focus=hero&car=${c}`]); }
if (set === 'pairs' || set === 'all') for (const [f, q] of Object.entries(pairs)) jobs.push([`pair_${f}_on`, q], [`pair_${f}_off`, `${q}&off=${f}`]);

let url = opt('url'), srv; if (!url) { srv = spawn('npx', ['vite', '--port', '5188', '--strictPort', '--host', '127.0.0.1'], { cwd: root, stdio: 'ignore', detached: true }); url = 'http://127.0.0.1:5188'; for (let i = 0; i < 60; i++) { try { await fetch(url); break; } catch { await new Promise((r) => setTimeout(r, 500)); } } }
const b = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const stats = {}, img = {}; let bad = 0;
try {
  for (const [name, q] of jobs) {
    if (only && !only.test(name)) continue;
    const p = await b.newPage({ viewport: { width: W, height: H } }), err = []; p.on('pageerror', (e) => err.push(e.message)); p.on('console', (m) => { const t = m.text(); if (m.type() === 'error' || /GL_INVALID|not valid/.test(t)) err.push(t.slice(0, 400)); });
    await p.goto(`${url}/dev/render.html?quality=${opt('quality', 'high')}&${q}`); await p.waitForFunction('window.__ready||window.__error', null, { timeout: 600000 }).catch((e) => err.push(String(e)));
    const s = await p.evaluate('({e:window.__error,s:window.__stats})'); if (s.e) err.push(s.e); const png = await p.screenshot({ path: path.join(out, name + '.png') }); img[name] = png.toString('base64'); stats[name] = { ...s.s, errors: err }; if (err.length) bad++;
    console.log(name.padEnd(24), s.s ? `${s.s.drawCalls} draws  ${s.s.triangles} tris` : 'FAILED', err.join(' | ').slice(0, 300)); await p.close();
  }
  const p = await b.newPage();
  for (const f of Object.keys(pairs)) { const a = img[`pair_${f}_on`], c = img[`pair_${f}_off`]; if (!a || !c) continue;
    const d = await p.evaluate(async ([x, y]) => { const px = async (s) => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode(); const k = document.createElement('canvas'); k.width = i.width; k.height = i.height; const g = k.getContext('2d'); g.drawImage(i, 0, 0); return g.getImageData(0, 0, i.width, i.height).data; }; const A = await px(x), B = await px(y); let n = 0, s = 0; for (let i = 0; i < A.length; i += 4) { const e = Math.abs(A[i] - B[i]) + Math.abs(A[i + 1] - B[i + 1]) + Math.abs(A[i + 2] - B[i + 2]); s += e; if (e > 30) n++; } return [n / (A.length / 4), s / A.length * 4 / 3]; }, [a, c]);
    stats[`pair_${f}`] = { changedPixels: d[0], meanDiff: d[1] }; console.log(`pair ${f.padEnd(12)} changed pixels ${(d[0] * 100).toFixed(1)} %  mean difference ${d[1].toFixed(1)}/255`); }
} finally { await b.close(); if (srv) try { process.kill(-srv.pid); } catch { /* gone */ } }
writeFileSync(path.join(out, 'stats.json'), JSON.stringify(stats, null, 1)); if (bad) process.exitCode = 1;
