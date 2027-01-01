// Offline render check in Chromium against a vite production build.
// usage: node tests/audio/render-check.mjs [outDir]     writes WAVs + report.json, exit 1 on failure
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { cpSync, mkdirSync, readFileSync, writeFileSync, existsSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { build } from 'vite';

const root = fileURLToPath(new URL('../..', import.meta.url));
const out = process.argv[2] ?? join(tmpdir(), 'neon402-audio');
const dist = join(out, 'dist');
mkdirSync(out, { recursive: true });
await build({ configFile: false, root: join(root, 'tests/audio/harness'), base: './', publicDir: false, logLevel: 'warn',
  build: { outDir: dist, emptyOutDir: true, target: 'es2022', assetsInlineLimit: 0 } });
cpSync(join(root, 'public/assets/audio'), join(dist, 'assets/audio'), { recursive: true });
const workletAsset = readdirSync(join(dist, 'assets')).find((f) => f.startsWith('engine.worklet') && f.endsWith('.js'));

const mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.ogg': 'audio/ogg' };
const server = createServer((req, res) => {
  const p = join(dist, decodeURIComponent(req.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!existsSync(p)) { res.writeHead(404).end(); return; }
  res.writeHead(200, { 'content-type': mime[extname(p)] ?? 'application/octet-stream' });
  res.end(readFileSync(p));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));

const { chromium } = createRequire(import.meta.url)('playwright');
const browser = await chromium.launch();
const page = await browser.newPage();
const problems = [];
page.on('console', (m) => { if (m.type() === 'warning' || m.type() === 'error') problems.push(m.text()); });
page.on('pageerror', (e) => problems.push(String(e)));
await page.goto(`http://127.0.0.1:${server.address().port}/`);
await page.waitForFunction(() => window.harness);

const V = (cylinders, layout, turbo, idle, limiter, exhaust = 3) => ({ cylinders, layout, turbo, idle, limiter, exhaust });
const ENGINES = {
  i4: V(4, 'I', true, 850, 8600), i6: V(6, 'I', true, 750, 7800), v8: V(8, 'V', false, 750, 7000),
  v10: V(10, 'V', false, 900, 8600), v12: V(12, 'V', false, 950, 9000), rotary: V(2, 'R', true, 950, 9200),
};
const eventsPerRev = (v) => (v.layout === 'R' ? v.cylinders : v.cylinders / 2);

const floats = (b) => { const u = Buffer.from(b, 'base64'); return new Float32Array(u.buffer, u.byteOffset, u.length / 4); };
function wav(path, l, r) {
  const h = Buffer.alloc(44), n = l.length;
  h.write('RIFF', 0); h.writeUInt32LE(36 + n * 8, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16);
  h.writeUInt16LE(3, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(48000, 24); h.writeUInt32LE(48000 * 8, 28);
  h.writeUInt16LE(8, 32); h.writeUInt16LE(32, 34); h.write('data', 36); h.writeUInt32LE(n * 8, 40);
  const d = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) { d[2 * i] = l[i]; d[2 * i + 1] = r[i]; }
  writeFileSync(path, Buffer.concat([h, Buffer.from(d.buffer)]));
}
/** magnitude of one frequency (Hann window, Goertzel style) */
function bin(x, f, sr = 48000) {
  let re = 0, im = 0;
  for (let i = 0; i < x.length; i++) {
    const w = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (x.length - 1));
    re += x[i] * w * Math.cos((2 * Math.PI * f * i) / sr); im += x[i] * w * Math.sin((2 * Math.PI * f * i) / sr);
  }
  return Math.hypot(re, im) / x.length;
}
const stats = (l, r) => {
  let peak = 0, sum = 0, nan = 0;
  for (const c of [l, r]) for (const v of c) { if (!Number.isFinite(v)) nan++; else { peak = Math.max(peak, Math.abs(v)); sum += v * v; } }
  return { peak: +peak.toFixed(3), rmsDb: +(10 * Math.log10(sum / (2 * l.length) + 1e-20)).toFixed(1), nan };
};
const lufs = (file) => {
  const r = execFileSync('sh', ['-c', `ffmpeg -nostats -i "${file}" -af ebur128=peak=true -f null - 2>&1`]).toString();
  const sum = r.slice(r.lastIndexOf('Summary:'));
  return { lufs: +/I:\s+(-?[\d.]+) LUFS/.exec(sum)[1], truePeak: +/Peak:\s+(-?[\d.]+) dBFS/.exec(sum)[1] };
};

const report = { workletAsset, engines: {}, mixes: {}, cpu: {} };
const fails = [];
if (!workletAsset) fails.push('worklet not emitted as a separate asset by the production build');

for (const [name, v] of Object.entries(ENGINES)) {
  // rev sweep: idle, pull to the limiter, bounce, lift off
  const res = await page.evaluate((a) => window.harness.render(a), {
    seconds: 12, voice: v, segs: [
      { dur: 2, rpm: [v.idle, v.idle], throttle: 0 },
      { dur: 6, rpm: [v.idle, v.limiter - 200], throttle: 1, boost: 0.8, speed: 30 },
      { dur: 1, rpm: [v.limiter, v.limiter], throttle: 1, boost: 1, speed: 45 },
      { dur: 3, rpm: [v.limiter * 0.8, v.idle], throttle: 0, speed: 30 },
    ],
  });
  const l = floats(res.left), r = floats(res.right);
  wav(join(out, `sweep_${name}.wav`), l, r);
  const s = stats(l, r);
  // firing frequency tracking during the pull: level at k*f_fire against the level between the orders
  const track = [];
  for (let t = 2.5; t <= 7.5; t += 0.5) {
    const seg = l.subarray(Math.round((t - 0.05) * 48000), Math.round((t + 0.05) * 48000));
    const rpm = v.idle + (v.limiter - 200 - v.idle) * (t - 2) / 6;
    const f = (rpm / 60) * eventsPerRev(v);
    // chirp inside the window: search +-4 % around the expected frequency
    const near = (hz) => Math.max(...[0.96, 0.98, 1, 1.02, 1.04].map((k) => bin(seg, hz * k)));
    const on = (near(f) + near(2 * f) + near(3 * f)) / 3;
    const off = (bin(seg, f * 0.75) + bin(seg, f * 1.25) + bin(seg, f * 1.75) + bin(seg, f * 2.25) + bin(seg, f * 2.75)) / 5;
    track.push(20 * Math.log10(on / (off + 1e-12)));
  }
  const good = track.filter((d) => d > 6).length / track.length;
  report.engines[name] = { ...s, firingOverFloorDb: +(track.reduce((a, b) => a + b) / track.length).toFixed(1), trackedShare: +good.toFixed(2) };
  if (s.nan || s.peak >= 0.999 || s.rmsDb < -40 || good < 0.8) fails.push(`${name}: ${JSON.stringify(report.engines[name])}`);
}

const race = [
  { dur: 2, rpm: [3500, 4500], throttle: 0.7, slip: 0.9 },
  { dur: 2.5, rpm: [4500, 8300], throttle: 1, slip: 0.3, speed: 25, boost: 0.7 },
  { dur: 0.3, rpm: [8300, 6000], throttle: 0, speed: 27, boost: 0.6 },
  { dur: 2.5, rpm: [6000, 8300], throttle: 1, speed: 45, boost: 1, nitro: true },
  { dur: 2.7, rpm: [8300, 2000], throttle: 0, speed: 60 },
];
const sfxList = [[0.2, 'treeAmber'], [0.7, 'treeAmber'], [1.2, 'treeAmber'], [1.7, 'treeGreen'], [4.5, 'shiftPerfect'], [4.55, 'blowoff'], [4.8, 'nitroStart'], [7.4, 'backfire'], [8, 'win'], [9, 'cash']];
const mixes = {
  raceFull: { seconds: 11, voice: ENGINES.v8, rival: ENGINES.i4, segs: race, sfx: sfxList, music: 'race' },
  raceEngines: { seconds: 10, voice: ENGINES.i4, rival: ENGINES.v8, segs: race },
  tunnelEngines: { seconds: 10, voice: ENGINES.i4, rival: ENGINES.v8, segs: race, echo: 1 },
  openBang: { seconds: 2, segs: [{ dur: 2, rpm: [0, 0], throttle: 0 }], sfx: [[0.2, 'treeAmber']] },
  tunnelBang: { seconds: 2, segs: [{ dur: 2, rpm: [0, 0], throttle: 0 }], sfx: [[0.2, 'treeAmber']], echo: 1 },
  menuMusic: { seconds: 40, segs: [{ dur: 40, rpm: [0, 0], throttle: 0 }], music: 'menu' },
};
for (const [name, cfg] of Object.entries(mixes)) {
  const res = await page.evaluate((a) => window.harness.render(a), cfg);
  const l = floats(res.left), r = floats(res.right);
  const file = join(out, `${name}.wav`);
  wav(file, l, r);
  report.mixes[name] = { ...stats(l, r), ...lufs(file), tailDb: stats(l.subarray(48000 * 0.9, 48000 * 1.1), r.subarray(48000 * 0.9, 48000 * 1.1)).rmsDb };
  const m = report.mixes[name];
  if (m.nan || m.peak >= 0.999 || m.rmsDb < (name.endsWith('Bang') ? -60 : -40)) fails.push(`${name}: ${JSON.stringify(m)}`);
}

if (report.mixes.tunnelBang.tailDb < report.mixes.openBang.tailDb + 12) fails.push(`tunnel: no reverb ${report.mixes.openBang.tailDb} -> ${report.mixes.tunnelBang.tailDb} dB`);

// CPU: share of one core of this machine, both voices at full load
for (const [name, pair] of [['v8+i4', [ENGINES.v8, ENGINES.i4]], ['v12+rotary', [ENGINES.v12, ENGINES.rotary]]]) {
  const secs = 60;
  const ms = [];
  for (let i = 0; i < 3; i++) ms.push(await page.evaluate(([p, s]) => window.harness.cpu(p, s), [pair, secs]));
  const share = Math.min(...ms) / (secs * 1000) * 100;
  report.cpu[name] = `${share.toFixed(2)} % of one core (both voices, incl. graph)`;
  if (share > 4) fails.push(`cpu ${name}: ${share.toFixed(2)} % (limit 4 % here, ~10 % on a phone)`);
}

report.problems = problems;
if (problems.length) fails.push('console problems: ' + problems.join(' | '));
report.fails = fails;
writeFileSync(join(out, 'report.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
await browser.close();
server.close();
process.exit(fails.length ? 1 : 0);
