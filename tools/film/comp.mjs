// node comp.mjs 916|45 still beats...   |  node comp.mjs 916|45 video part parts
import { createRequire } from 'module'; import { readdirSync, existsSync } from 'fs'; import { spawn } from 'child_process';
const { chromium } = createRequire('/usr/local/lib/node_modules_global/x')('playwright'); const [r, mode, ...a] = process.argv.slice(2), dir = new URL('.', import.meta.url).pathname, H = r === '45' ? 1350 : 1920;
const COUNTS = {}; for (const d of readdirSync(dir + 'f')) if (!d.includes('.')) COUNTS[d] = readdirSync(dir + 'f/' + d).length;
const b = await chromium.launch({ args: ['--allow-file-access-from-files'] }), p = await b.newPage({ viewport: { width: 1080, height: H }, deviceScaleFactor: 1 }); p.on('pageerror', e => console.log('ERR', String(e).slice(0, 300)));
await p.addInitScript(c => { window.COUNTS = c; }, COUNTS); await p.goto(`file://${dir}comp.html?${r}`); await p.evaluate(() => Promise.all([...document.fonts].map(f => f.load())));
const B = 60 / 145, total = await p.evaluate(() => TOTAL), sk = f => p.evaluate(f => seek(f).catch(e => console.log(String(e))), f);
if (mode === 'still') for (const x of a) { await sk(Math.round(+x * B * 30)); await p.screenshot({ path: `${dir}c/${r}_${x.padStart(5, '0')}.jpg`, type: 'jpeg', quality: 90 }); }
else { const [i, n] = a.map(Number), from = Math.floor(total * i / n), to = Math.floor(total * (i + 1) / n);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '12', '-pix_fmt', 'yuv420p', `${dir}c/${r}_part${i}.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = from; f < to; f++) { await sk(f); const d = await p.screenshot({ type: 'jpeg', quality: 97 }); if (!ff.stdin.write(d)) await new Promise(z => ff.stdin.once('drain', z)); } ff.stdin.end(); await new Promise(z => ff.on('close', z)); console.log(r, 'part', i, to - from, 'of', total); }
await b.close();
