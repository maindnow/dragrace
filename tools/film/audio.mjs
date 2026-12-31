import { createRequire } from 'module'; import { writeFileSync } from 'fs';
const { chromium } = createRequire('/usr/local/lib/node_modules_global/x')('playwright'), b = await chromium.launch(), p = await b.newPage(); p.on('pageerror', e => console.log(String(e).slice(0, 300)));
await p.goto('http://127.0.0.1:5199/dev/audio.html'); await p.waitForFunction(() => window.ok, null, { timeout: 60000 });
const J = { e_hook: ['vexhammer', 2.4, [[0, 3200, 1, 0, 1], [1.3, 6300, 1, 0, 1], [1.7, 6500, 1, 0, 3], [2.4, 4200, .3, 0, 20]], []],
 e_nos: ['akatombo', 2.4, [[0, 5200, 1, 1, 0], [1.6, 7400, 1, 1, 0], [2.4, 5200, .4, 0, 14]], [[0, 'nitroStart']]],
 e_pass: ['kumotori', 2.2, [[0, 5000, 1, 0, 30], [.8, 6200, 1, 0, 0], [1.4, 6900, 1, 0, -25], [2.2, 7000, 1, 0, -60]], []],
 e_real: ['hibana', 2, [[0, 4800, 1, 0, 2], [1.24, 7600, 1, 0, 1], [2, 5200, .4, 0, 14]], []],
 e_game: ['vexhammer', 5.4, [[0, 3000, 1, 0, 0], [1.3, 6500, 1, 0, 0], [1.36, 4200, 1, 0, 0], [2.7, 6500, 1, 0, 0], [2.76, 4700, 1, 1, 0], [4.4, 6500, 1, 1, 0], [5.4, 3200, .1, 0, 18]], [[1.33, 'shiftPerfect'], [1.36, 'backfire'], [2.73, 'shiftPerfect'], [2.8, 'nitroStart']]],
 e_rev: ['gravelhorn', 4.4, [[0, 2600, .8, 0, 6], [2.2, 5200, 1, 0, 2], [3.0, 5600, 1, 0, 3], [4.4, 3000, .2, 0, 30]], []] };
for (const [n, a] of Object.entries(J)) { const d = Buffer.from(await p.evaluate(a => window.run(...a), a), 'base64'); writeFileSync(`a/${n}.raw`, d); console.log(n, d.length / 192000); }
await b.close();
