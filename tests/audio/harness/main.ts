/** Offline render harness, built with vite and driven by ../render-check.mjs (Playwright). */
import { GameAudio } from '../../../src/audio';
import type { EngineVoice, Sfx } from '../../../src/core/types';

const SR = 48000;
type Seg = { dur: number; rpm: [number, number]; throttle: number; boost?: number; slip?: number; speed?: number; nitro?: boolean };

/** Full production path: GameAudio graph, worklet, assets – rendered into an OfflineAudioContext. */
async function render(opts: {
  seconds: number; voice?: EngineVoice; rival?: EngineVoice; segs: Seg[]; music?: 'menu' | 'garage' | 'race';
  sfx?: [number, Sfx][]; musicVol?: number; sfxVol?: number; master?: boolean; echo?: number;
}) {
  const ctx = new OfflineAudioContext(2, Math.round(opts.seconds * SR), SR);
  const audio = new GameAudio({ context: ctx, baseUrl: 'assets/audio/' });
  if (opts.master === false) {
    // analysis path: bypass the master bus by sending compressors and shaper straight through
    ctx.createDynamicsCompressor = () => ctx.createGain() as unknown as DynamicsCompressorNode;
    ctx.createWaveShaper = () => ctx.createGain() as unknown as WaveShaperNode;
  }
  audio.setVolumes(opts.musicVol ?? 1, opts.sfxVol ?? 1);
  if (opts.music) audio.playMusic(opts.music);
  await audio.unlock();
  if (opts.echo) audio.setEcho(opts.echo);
  if (opts.music) await new Promise((r) => setTimeout(r, 900)); // music decode
  if (opts.voice) audio.startEngine(0, opts.voice);
  if (opts.rival) audio.startEngine(1, opts.rival);

  const step = 1 / 60;
  const at = (t: number) => {
    let acc = 0;
    for (const s of opts.segs) {
      if (t < acc + s.dur) {
        const q = (t - acc) / s.dur;
        return { rpm: s.rpm[0] + (s.rpm[1] - s.rpm[0]) * q, throttle: s.throttle, slip: s.slip ?? 0, speed: s.speed ?? 0, nitro: !!s.nitro, boost: s.boost ?? 0 };
      }
      acc += s.dur;
    }
    const l = opts.segs[opts.segs.length - 1];
    return { rpm: l.rpm[1], throttle: l.throttle, slip: 0, speed: l.speed ?? 0, nitro: false, boost: 0 };
  };
  const apply = (t: number) => {
    const s = at(t);
    audio.updateEngine(0, { ...s, relDistance: 0 });
    if (opts.rival) audio.updateEngine(1, { ...s, rpm: s.rpm * 0.93, relDistance: 40 - (80 * t) / opts.seconds });
    for (const [when, name] of opts.sfx ?? []) if (when >= t && when < t + step) audio.sfx(name);
  };
  apply(0);
  const frames = Math.floor(opts.seconds / step);
  for (let i = 1; i < frames; i++) {
    const t = i * step;
    void ctx.suspend(t).then(() => { apply(t); void ctx.resume(); });
  }
  const t0 = performance.now();
  const buf = await ctx.startRendering();
  const ms = performance.now() - t0;
  return { ms, left: b64(buf.getChannelData(0)), right: b64(buf.getChannelData(1)) };
}

/** Raw render cost: N engine worklets, no automation callbacks. */
async function cpu(voices: EngineVoice[], seconds: number) {
  const ctx = new OfflineAudioContext(2, Math.round(seconds * SR), SR);
  await ctx.audioWorklet.addModule(new URL('../../../src/audio/engine.worklet.js', import.meta.url).href);
  voices.forEach((v, i) => {
    const n = new AudioWorkletNode(ctx, 'neon-engine', { numberOfInputs: 0, outputChannelCount: [1], processorOptions: { ...v, wind: i === 0, seed: i + 1 } });
    const set = (k: string, x: number) => { n.parameters.get(k)!.value = x; };
    set('rpm', v.limiter * 0.88); set('throttle', 1); set('boost', 0.8); set('slip', 0.5); set('speed', 60); set('nitro', 1);
    n.connect(ctx.destination);
  });
  const t0 = performance.now();
  await ctx.startRendering();
  return performance.now() - t0;
}

function b64(f: Float32Array): string {
  const u = new Uint8Array(f.buffer, f.byteOffset, f.byteLength);
  let s = '';
  for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768));
  return btoa(s);
}

Object.assign(window, { harness: { render, cpu } });
