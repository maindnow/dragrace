/**
 * NEON 402 – GameAudio: engine synthesis (AudioWorklet), SFX, music, master bus.
 *
 * Graph:
 *   music: source -> trackGain -> duck -> musicVol ----------------\
 *   sfx:   source -> gain ------------------------> sfxVol --------> pre -> compressor -> limiter -> trim -> softclip -> out
 *   engine: worklet -> air low-pass -> distance gain -> pan -> sfxVol /
 */
import type { AudioApi, EngineVoice, Sfx } from '../core/types';
import workletSource from './engine.worklet.js?raw';

type MusicKind = 'menu' | 'garage' | 'race';
type TrackEntry = string | { file: string; loopStart?: number; loopEnd?: number };
interface Manifest {
  music: Record<MusicKind, TrackEntry[]>;
  sfx: Partial<Record<Sfx, string[]>>;
}

export interface GameAudioOptions {
  /** inject a context (offline tests); default: a new AudioContext on unlock() */
  context?: BaseAudioContext;
  /** directory of manifest.json, relative to the document */
  baseUrl?: string;
}

type EngineState = Parameters<AudioApi['updateEngine']>[1];

interface Voice {
  node: AudioWorkletNode;
  air: BiquadFilterNode;
  gain: GainNode;
  pan: StereoPannerNode;
  lastDist: number;
  lastTime: number;
  doppler: number;
}

const LANE_OFFSET = 3.6; // m, lateral distance between the lanes
const SOUND_SPEED = 343;
const ENGINE_GAIN = 0.85;
/** sounds that keep their pitch */
const FIXED_PITCH: ReadonlySet<Sfx> = new Set<Sfx>(['treeAmber', 'treeGreen', 'treeRed', 'win', 'lose', 'levelUp']);
const STINGERS: ReadonlySet<Sfx> = new Set<Sfx>(['win', 'lose', 'levelUp']);

const clamp = (v: number, lo: number, hi: number) => (v < lo ? lo : v > hi ? hi : Number.isFinite(v) ? v : lo);

export class GameAudio implements AudioApi {
  private ctx: BaseAudioContext | null;
  private readonly base: string;
  private ready: Promise<void> | null = null;
  private manifest: Manifest | null = null;
  private workletOk = false;
  private suspended = false;

  private musicVol!: GainNode;
  private sfxVol!: GainNode;
  private pre!: GainNode;
  private echo: GainNode | null = null;
  private echoLevel = 0;
  private duck!: GainNode;
  private musicLevel = 0.7;
  private sfxLevel = 1;

  private readonly sfxBuffers = new Map<Sfx, AudioBuffer[]>();

  private wantMusic: MusicKind | 'none' = 'none';
  private music: { src: AudioBufferSourceNode; gain: GainNode; kind: MusicKind } | null = null;
  private musicToken = 0;
  private loadingKind: MusicKind | null = null;
  private readonly lastTrack: Partial<Record<MusicKind, string>> = {};

  private readonly wantVoices: (EngineVoice | null)[] = [null, null];
  private readonly voices: (Voice | null)[] = [null, null];

  constructor(opts: GameAudioOptions = {}) {
    this.ctx = opts.context ?? null;
    this.base = opts.baseUrl ?? 'assets/audio/';
  }

  /* ───────────── lifecycle ───────────── */

  unlock(): Promise<void> {
    if (!this.ctx) {
      this.ctx = new AudioContext({ latencyHint: 'interactive' });
    }
    this.tryResume();
    if (!this.ready) {
      // silent one-sample buffer: satisfies autoplay rules inside the gesture
      const s = this.ctx.createBufferSource();
      s.buffer = this.ctx.createBuffer(1, 1, this.ctx.sampleRate);
      s.connect(this.ctx.destination);
      s.start();
      this.buildGraph();
      this.ready = this.load();
    }
    return this.ready;
  }

  /** one convolver for all effects together; it is built when a tunnel race is loaded and sleeps while nothing is sent */
  setEcho(k: number): void {
    this.echoLevel = k;
    const c = this.ctx;
    if (!c || !this.pre || (!k && !this.echo)) return;
    if (!this.echo) {
      const rate = c.sampleRate, n = Math.floor(rate * 1.1), ir = c.createBuffer(2, n, rate);
      for (let ch = 0; ch < 2; ch++) {
        const d = ir.getChannelData(ch);
        let low = 0, seed = 7 + ch * 31;
        for (let i = 0; i < n; i++) {
          seed = (seed * 16807) % 2147483647;
          const t = i / n, damp = 0.5 - 0.38 * t; // tiles swallow the highs first
          low += ((seed / 1073741823.5 - 1) - low) * damp;
          d[i] = low * Math.exp(-5.2 * t) * Math.min(1, i / (rate * 0.012));
        }
        // the first echoes of walls and vault
        for (const [ms, g] of [[23, 1.6], [37, -1.2], [52, 0.9], [71, -0.7]]) { const at = Math.floor((ms + ch * 3) * rate / 1000); for (let i = 0; i < 24; i++) d[at + i] += g * Math.sin((Math.PI * i) / 24); }
      }
      const conv = c.createConvolver();
      conv.buffer = ir;
      this.echo = c.createGain();
      this.echo.gain.value = 0;
      this.sfxVol.connect(this.echo).connect(conv).connect(this.pre);
    }
    this.echo.gain.setTargetAtTime(1.1 * k, c.currentTime, 0.08);
  }

  suspend(): void {
    this.suspended = true;
    const c = this.ctx;
    if (c && c instanceof AudioContext) void c.suspend().catch(() => {});
  }

  resume(): void {
    this.suspended = false;
    this.tryResume();
  }

  private tryResume(): void {
    const c = this.ctx;
    if (!this.suspended && c && typeof AudioContext !== 'undefined' && c instanceof AudioContext && c.state !== 'running') {
      void c.resume().catch(() => {});
    }
  }

  private buildGraph(): void {
    const c = this.ctx!;
    const pre = c.createGain();
    pre.gain.value = 0.8;
    const comp = c.createDynamicsCompressor();
    comp.threshold.value = -12; comp.knee.value = 8; comp.ratio.value = 2.5;
    comp.attack.value = 0.006; comp.release.value = 0.22;
    const lim = c.createDynamicsCompressor();
    lim.threshold.value = -3; lim.knee.value = 0; lim.ratio.value = 20;
    lim.attack.value = 0.001; lim.release.value = 0.09;
    const trim = c.createGain();
    trim.gain.value = 0.82; // Chrome's compressors add make-up gain
    const clip = c.createWaveShaper();
    // linear up to 0.8, then a soft knee that ends below full scale
    const n = 2049;
    const curve = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const x = (i / (n - 1)) * 2 - 1;
      const a = Math.abs(x);
      curve[i] = Math.sign(x) * (a < 0.8 ? a : 0.8 + 0.17 * Math.tanh((a - 0.8) / 0.17));
    }
    clip.curve = curve;
    pre.connect(comp).connect(lim).connect(trim).connect(clip).connect(c.destination);

    this.musicVol = c.createGain();
    this.sfxVol = c.createGain();
    this.duck = c.createGain();
    this.duck.connect(this.musicVol).connect(pre);
    this.sfxVol.connect(pre);
    this.pre = pre;
    if (this.echoLevel > 0) this.setEcho(this.echoLevel);
    this.musicVol.gain.value = this.curve(this.musicLevel);
    this.sfxVol.gain.value = this.curve(this.sfxLevel);
  }

  private async load(): Promise<void> {
    const results = await Promise.allSettled([this.loadWorklet(), this.loadAssets()]);
    for (const r of results) if (r.status === 'rejected') console.warn('[audio]', r.reason);
    this.tryResume();
    for (const lane of [0, 1] as const) {
      const v = this.wantVoices[lane];
      if (v && !this.voices[lane]) this.createVoice(lane, v);
    }
    this.applyMusic();
  }

  private async loadWorklet(): Promise<void> {
    const c = this.ctx!;
    if (!c.audioWorklet) throw new Error('AudioWorklet unavailable (insecure origin?)');
    try {
      await c.audioWorklet.addModule(new URL('./engine.worklet.js', import.meta.url).href);
    } catch {
      const url = URL.createObjectURL(new Blob([workletSource], { type: 'text/javascript' }));
      try { await c.audioWorklet.addModule(url); } finally { URL.revokeObjectURL(url); }
    }
    this.workletOk = true;
  }

  private url(file: string): string {
    return new URL(this.base + file, document.baseURI).href;
  }

  private async decode(file: string): Promise<AudioBuffer> {
    const res = await fetch(this.url(file));
    if (!res.ok) throw new Error(`audio ${file}: ${res.status}`);
    return this.ctx!.decodeAudioData(await res.arrayBuffer());
  }

  private async loadAssets(): Promise<void> {
    const res = await fetch(this.url('manifest.json'));
    if (!res.ok) throw new Error(`audio manifest: ${res.status}`);
    this.manifest = (await res.json()) as Manifest;
    const jobs: Promise<void>[] = [];
    for (const [name, files] of Object.entries(this.manifest.sfx) as [Sfx, string[]][]) {
      jobs.push(Promise.all(files.map((f) => this.decode(f))).then((b) => { this.sfxBuffers.set(name, b); }));
    }
    await Promise.all(jobs);
  }

  /* ───────────── mix ───────────── */

  private curve(v: number): number { return Math.pow(clamp(v, 0, 1), 1.6); }

  setVolumes(music: number, sfx: number): void {
    this.musicLevel = music;
    this.sfxLevel = sfx;
    if (!this.ctx || !this.ready) return;
    const t = this.ctx.currentTime;
    this.musicVol.gain.setTargetAtTime(this.curve(music), t, 0.03);
    this.sfxVol.gain.setTargetAtTime(this.curve(sfx), t, 0.03);
  }

  private duckLevel(): number {
    if (this.wantVoices[0] || this.wantVoices[1]) return 0.42;
    return this.wantMusic === 'race' ? 0.75 : 1;
  }

  private updateDuck(tau = 0.25): void {
    if (!this.ctx || !this.ready) return;
    const t = this.ctx.currentTime;
    this.duck.gain.cancelScheduledValues(t); // drop a pending un-duck from a stinger
    this.duck.gain.setTargetAtTime(this.duckLevel(), t, tau);
  }

  /* ───────────── music ───────────── */

  playMusic(kind: MusicKind | 'none'): void {
    this.wantMusic = kind;
    this.updateDuck();
    this.applyMusic();
  }

  private stopMusic(fade: number): void {
    const m = this.music;
    if (!m || !this.ctx) return;
    this.music = null;
    const t = this.ctx.currentTime;
    m.gain.gain.cancelScheduledValues(t);
    m.gain.gain.setValueAtTime(m.gain.gain.value, t);
    m.gain.gain.linearRampToValueAtTime(0, t + fade);
    m.src.stop(t + fade + 0.05);
    m.src.onended = () => m.gain.disconnect();
  }

  private applyMusic(): void {
    if (!this.ctx || !this.manifest) return;
    const kind = this.wantMusic;
    if (kind !== 'none' && this.music?.kind === kind) { this.musicToken++; this.loadingKind = null; return; }
    if (kind !== 'none' && this.loadingKind === kind) return;
    const token = ++this.musicToken;
    this.loadingKind = null;
    if (kind === 'none') { this.stopMusic(0.8); return; }
    const list = this.manifest.music[kind] ?? [];
    if (!list.length) { this.stopMusic(0.8); return; }
    const names = list.map((e) => (typeof e === 'string' ? e : e.file));
    let i = Math.floor(Math.random() * list.length);
    if (list.length > 1 && names[i] === this.lastTrack[kind]) i = (i + 1) % list.length;
    const entry = list[i];
    const file = names[i];
    this.loadingKind = kind;
    // only the playing track stays decoded (a 90 s stereo buffer is ~35 MB)
    this.decode(file).then((buf) => {
      if (token !== this.musicToken || !this.ctx) return;
      this.loadingKind = null;
      this.stopMusic(1.4);
      const c = this.ctx;
      const src = c.createBufferSource();
      src.buffer = buf;
      src.loop = true;
      let offset = 0;
      if (typeof entry !== 'string' && entry.loopEnd) {
        src.loopStart = entry.loopStart ?? 0;
        src.loopEnd = Math.min(entry.loopEnd, buf.duration);
        offset = src.loopStart;
      }
      const g = c.createGain();
      const t = c.currentTime;
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(1, t + 1.2);
      src.connect(g).connect(this.duck);
      src.start(t, offset);
      this.music = { src, gain: g, kind };
      this.lastTrack[kind] = file;
    }).catch((e) => {
      if (token === this.musicToken) this.loadingKind = null;
      console.warn('[audio]', e);
    });
  }

  /* ───────────── sfx ───────────── */

  sfx(name: Sfx, gain = 1): void {
    const c = this.ctx;
    const list = this.sfxBuffers.get(name);
    if (!c || !list?.length || this.suspended) return;
    const src = c.createBufferSource();
    src.buffer = list[Math.floor(Math.random() * list.length)];
    if (!FIXED_PITCH.has(name)) src.playbackRate.value = 0.965 + Math.random() * 0.07;
    const g = c.createGain();
    g.gain.value = clamp(gain, 0, 2);
    src.connect(g).connect(this.sfxVol);
    src.onended = () => g.disconnect();
    src.start();
    if (STINGERS.has(name)) {
      const t = c.currentTime;
      this.duck.gain.cancelScheduledValues(t);
      this.duck.gain.setTargetAtTime(0.25, t, 0.03);
      this.duck.gain.setTargetAtTime(this.duckLevel(), t + src.buffer.duration * 0.8, 0.5);
    }
  }

  /* ───────────── engines ───────────── */

  startEngine(lane: 0 | 1, voice: EngineVoice): void {
    this.destroyVoice(lane);
    this.wantVoices[lane] = voice;
    this.updateDuck(0.4);
    if (this.workletOk) this.createVoice(lane, voice);
  }

  private createVoice(lane: 0 | 1, voice: EngineVoice): void {
    const c = this.ctx;
    if (!c || !this.workletOk) return;
    const node = new AudioWorkletNode(c, 'neon-engine', {
      numberOfInputs: 0,
      outputChannelCount: [1],
      processorOptions: {
        cylinders: voice.cylinders, layout: voice.layout, turbo: voice.turbo, idle: voice.idle,
        limiter: voice.limiter, exhaust: voice.exhaust, wind: lane === 0, seed: lane + 1,
      },
    });
    node.parameters.get('rpm')!.value = voice.idle;
    const air = c.createBiquadFilter();
    air.type = 'lowpass'; air.Q.value = 0.5; air.frequency.value = Math.min(20000, c.sampleRate * 0.45);
    const gain = c.createGain();
    const pan = c.createStereoPanner();
    const t = c.currentTime;
    gain.gain.setValueAtTime(0, t);
    gain.gain.linearRampToValueAtTime(ENGINE_GAIN * (lane === 0 ? 1 : 0.6), t + 0.15);
    pan.pan.value = lane === 0 ? 0 : 0.6;
    node.connect(air).connect(gain).connect(pan).connect(this.sfxVol);
    this.voices[lane] = { node, air, gain, pan, lastDist: 0, lastTime: -1, doppler: 1 };
  }

  private destroyVoice(lane: 0 | 1): void {
    const v = this.voices[lane];
    this.voices[lane] = null;
    this.wantVoices[lane] = null;
    if (!v || !this.ctx) return;
    const t = this.ctx.currentTime;
    v.gain.gain.cancelScheduledValues(t);
    v.gain.gain.setTargetAtTime(0, t, 0.05);
    setTimeout(() => {
      v.node.port.postMessage('stop');
      v.node.disconnect(); v.air.disconnect(); v.gain.disconnect(); v.pan.disconnect();
    }, 350);
  }

  stopEngines(): void {
    this.destroyVoice(0);
    this.destroyVoice(1);
    this.updateDuck(0.6);
  }

  updateEngine(lane: 0 | 1, s: EngineState): void {
    const v = this.voices[lane];
    const c = this.ctx;
    if (!v || !c) return;
    const P = v.node.parameters;
    // plain value writes: no automation events pile up; the worklet does the smoothing
    P.get('rpm')!.value = clamp(s.rpm, 0, 20000);
    P.get('throttle')!.value = clamp(s.throttle, 0, 1);
    P.get('boost')!.value = clamp(s.boost, 0, 1);
    P.get('slip')!.value = clamp(s.slip, 0, 1);
    P.get('speed')!.value = clamp(s.speed, 0, 200);
    P.get('nitro')!.value = s.nitro ? 1 : 0;
    if (lane === 0) return;

    // rival: distance, pan, doppler. relDistance = metres ahead (+) or behind (-) of the player
    const d = clamp(s.relDistance, -2000, 2000);
    const t = c.currentTime;
    const range = Math.hypot(d, LANE_OFFSET);
    if (v.lastTime >= 0 && t - v.lastTime > 0.004) {
      const prev = Math.hypot(v.lastDist, LANE_OFFSET);
      const radial = clamp((range - prev) / (t - v.lastTime), -60, 60); // + = moving away
      const target = clamp(SOUND_SPEED / (SOUND_SPEED + radial), 0.85, 1.18);
      v.doppler += (target - v.doppler) * 0.25;
      P.get('doppler')!.value = v.doppler;
    }
    if (v.lastTime < 0 || t - v.lastTime > 0.004) {
      v.lastDist = d; v.lastTime = t;
      v.gain.gain.setTargetAtTime(ENGINE_GAIN * 0.75 / (1 + Math.max(0, range - LANE_OFFSET) / 12), t, 0.03);
      v.pan.pan.setTargetAtTime(0.8 * LANE_OFFSET / range, t, 0.03);
      v.air.frequency.setTargetAtTime(Math.min(c.sampleRate * 0.45, 17000 / (1 + Math.abs(d) / 25)), t, 0.05);
    }
  }
}
