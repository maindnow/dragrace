// Node micro benchmark: CPU time of EngineProcessor.process() without a browser.
import { readFileSync } from 'node:fs';
const sr = 48000;
const code = readFileSync(new URL('../../src/audio/engine.worklet.js', import.meta.url), 'utf8');
let Proc;
globalThis.AudioWorkletProcessor = class { constructor() { this.port = {}; } };
new Function('registerProcessor', 'sampleRate', code)((_n, c) => { Proc = c; }, sr);
const cases = [['V8 turbo', 8, 'V', true], ['V12', 12, 'V', false], ['I4 turbo', 4, 'I', true], ['rotary', 2, 'R', true]];
const out = [[new Float32Array(128)]];
for (const [name, cyl, layout, turbo] of cases) {
  const p = new Proc({ processorOptions: { cylinders: cyl, layout, turbo, idle: 900, limiter: 8500, exhaust: 5, wind: true } });
  const P = {}; for (const d of Proc.parameterDescriptors) P[d.name] = new Float32Array([d.defaultValue]);
  Object.assign(P, { rpm: [7500], throttle: [1], boost: [0.8], slip: [0.5], speed: [60], nitro: [1], doppler: [1] });
  for (let i = 0; i < 2000; i++) p.process([], out, P);
  const blocks = 20000, t0 = process.hrtime.bigint();
  for (let i = 0; i < blocks; i++) p.process([], out, P);
  const ms = Number(process.hrtime.bigint() - t0) / 1e6;
  console.log(`${name.padEnd(9)} worst case: ${(100 * ms / (blocks * 128 / sr * 1000)).toFixed(2)} % of one core per voice`);
}
