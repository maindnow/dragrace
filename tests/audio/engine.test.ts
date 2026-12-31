/** Fast checks without a browser. The full render check is tests/audio/render-check.mjs. */
import { describe, expect, it } from 'vitest';
import code from '../../src/audio/engine.worklet.js?raw';
import manifest from '../../public/assets/audio/manifest.json';
import type { Sfx } from '../../src/core/types';

const SR = 48000;
type Params = Record<string, Float32Array>;
type Proc = { process(i: unknown[], o: Float32Array[][], p: Params): boolean };
type Ctor = { new (o: unknown): Proc; parameterDescriptors: { name: string; defaultValue: number }[] };

function load(): Ctor {
  let ctor: Ctor | undefined;
  const Base = class { port: { onmessage: unknown } = { onmessage: null }; };
  new Function('AudioWorkletProcessor', 'registerProcessor', 'sampleRate', code)(Base, (_: string, c: Ctor) => { ctor = c; }, SR);
  return ctor!;
}

function render(cylinders: number, layout: 'I' | 'V' | 'R', values: Record<string, number>, seconds = 1.5) {
  const C = load();
  const p = new C({ processorOptions: { cylinders, layout, turbo: true, idle: 900, limiter: 9000, exhaust: 3, wind: true } });
  const params: Params = {};
  for (const d of C.parameterDescriptors) params[d.name] = new Float32Array([values[d.name] ?? d.defaultValue]);
  const out = new Float32Array(Math.floor((seconds * SR) / 128) * 128);
  const block = [[new Float32Array(128)]];
  for (let i = 0; i < out.length; i += 128) { p.process([], block, params); out.set(block[0][0], i); }
  return out;
}

/** magnitude of one frequency, Hann window */
function bin(x: Float32Array, f: number) {
  let re = 0, im = 0;
  for (let i = 0; i < x.length; i++) {
    const w = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (x.length - 1));
    re += x[i] * w * Math.cos((2 * Math.PI * f * i) / SR); im += x[i] * w * Math.sin((2 * Math.PI * f * i) / SR);
  }
  return Math.hypot(re, im) / x.length;
}

const engines: [string, number, 'I' | 'V' | 'R', number][] = [
  ['I4', 4, 'I', 2], ['I6', 6, 'I', 3], ['V8', 8, 'V', 4], ['V10', 10, 'V', 5], ['V12', 12, 'V', 6], ['rotary', 2, 'R', 2],
];

describe('engine worklet', () => {
  it.each(engines)('%s: fundamental follows the firing frequency, output is clean', (_n, cyl, layout, perRev) => {
    for (const rpm of [2500, 5000, 7500]) {
      const x = render(cyl, layout, { rpm, throttle: 1 }).subarray(SR / 2);
      expect(x.every((v) => Number.isFinite(v) && Math.abs(v) < 1)).toBe(true);
      const f = (rpm / 60) * perRev;
      const on = (bin(x, f) + bin(x, 2 * f) + bin(x, 3 * f)) / 3;
      const off = (bin(x, f * 0.75) + bin(x, f * 1.25) + bin(x, f * 1.75) + bin(x, f * 2.25) + bin(x, f * 2.75)) / 5;
      expect(20 * Math.log10(on / off)).toBeGreaterThan(8);
    }
  });

  it('is silent with the engine off and stays bounded with everything at once', () => {
    expect(render(8, 'V', { rpm: 0 }).every((v) => Math.abs(v) < 1e-6)).toBe(true);
    const x = render(8, 'V', { rpm: 9000, throttle: 1, boost: 1, slip: 1, speed: 120, nitro: 1, doppler: 1.18 });
    expect(x.every((v) => Number.isFinite(v) && Math.abs(v) < 1)).toBe(true);
  });
});

describe('audio manifest', () => {
  const sfx: Sfx[] = ['uiTap', 'uiBack', 'uiBuy', 'uiDeny', 'treeAmber', 'treeGreen', 'treeRed', 'shift', 'shiftPerfect', 'shiftBad',
    'blowoff', 'backfire', 'nitroStart', 'win', 'lose', 'cash', 'levelUp', 'spray', 'wrench', 'crowd'];
  it('covers every sound and every music kind', () => {
    for (const name of sfx) expect((manifest.sfx as Record<string, string[]>)[name]?.length, name).toBeGreaterThan(0);
    expect(manifest.music.menu.length).toBeGreaterThan(0);
    expect(manifest.music.garage.length).toBeGreaterThan(0);
    expect(manifest.music.race.length).toBe(3);
  });
});
