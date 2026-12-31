/**
 * NEON 402 – engine voice synthesiser (AudioWorklet, plain JS, no imports).
 *
 * Signal path per voice:
 *   firing events (crank phase) -> pressure pulse per exhaust bank + combustion noise
 *   -> exhaust pipe waveguide (one per bank) -> saturation -> body/muffler formants
 *   -> intake noise, turbo, blow-off, tyres, wind, nitro -> DC block -> soft clip.
 *
 * process() allocates nothing: all state lives in numeric fields and typed arrays.
 */
const PIPE_LEN = 4096; // power of two, delay lines
const PIPE_MASK = PIPE_LEN - 1;
const TAU = Math.PI * 2;

/** RBJ constant-peak band-pass, state variable kept in the instance. */
class BandPass {
  constructor() {
    this.b0 = 0; this.a1 = 0; this.a2 = 0;
    this.x1 = 0; this.x2 = 0; this.y1 = 0; this.y2 = 0;
  }
  set(freq, q) {
    const w = TAU * Math.min(freq, sampleRate * 0.45) / sampleRate;
    const alpha = Math.sin(w) / (2 * q);
    const inv = 1 / (1 + alpha);
    this.b0 = alpha * inv;
    this.a1 = -2 * Math.cos(w) * inv;
    this.a2 = (1 - alpha) * inv;
  }
  run(x) {
    const y = this.b0 * (x - this.x2) - this.a1 * this.y1 - this.a2 * this.y2 + 1e-20;
    this.x2 = this.x1; this.x1 = x; this.y2 = this.y1; this.y1 = y;
    return y;
  }
}

class EngineProcessor extends AudioWorkletProcessor {
  static get parameterDescriptors() {
    const k = (name, def, min, max) => ({ name, defaultValue: def, minValue: min, maxValue: max, automationRate: 'k-rate' });
    return [
      k('rpm', 0, 0, 20000), k('throttle', 0, 0, 1), k('boost', 0, 0, 1), k('slip', 0, 0, 1),
      k('speed', 0, 0, 200), k('nitro', 0, 0, 1), k('doppler', 1, 0.5, 2),
    ];
  }

  constructor(options) {
    super();
    const o = (options && options.processorOptions) || {};
    const layout = o.layout || 'I';
    const cyl = Math.max(1, Math.min(16, Math.round(o.cylinders || 4)));
    this.rotary = layout === 'R';
    // a rotor fires once per eccentric shaft turn = twice per 720 degrees
    const rotors = cyl <= 4 ? cyl : 2;
    this.events = this.rotary ? rotors * 2 : cyl;
    this.turbo = !!o.turbo;
    this.idle = o.idle || 900;
    this.limiter = o.limiter || 8000;
    const ex = o.exhaust || 0;
    this.exhaust = Math.max(0, Math.min(1, ex > 1 ? ex / 5 : ex * 0.2)); // upgrade level 0..5
    this.wind = !!o.wind;
    this.seed = ((o.seed || 1) * 2654435761) | 0 || 1;

    const n = this.events;
    const v8 = layout === 'V' && cyl === 8;
    const vee = layout === 'V';
    const six = layout === 'I' && cyl === 6;
    // exhaust bank of every firing event. V8 cross-plane (1-8-7-2-6-5-4-3): L R L R R L R L
    const v8Banks = [0, 1, 0, 1, 1, 0, 1, 0];
    this.bank = new Uint8Array(n);
    this.cylAmp = new Float32Array(n);
    this.cylOff = new Float32Array(n);
    // cylinder-to-cylinder spread; cross-plane pulses into a bank that fired 90 deg ago scavenge worse
    const spread = this.rotary ? 0.16 : v8 ? 0.14 : cyl >= 10 ? 0.04 : six ? 0.04 : 0.09;
    for (let i = 0; i < n; i++) {
      this.bank[i] = v8 ? v8Banks[i] : (vee || six) ? (i & 1) : 0;
      this.cylAmp[i] = 1 + spread * this.rand();
      this.cylOff[i] = (v8 ? 0.05 : 0.03) * this.rand(); // fraction of one firing interval
    }
    if (v8) {
      for (let i = 0; i < n; i++) {
        const prev = this.bank[(i + n - 1) % n];
        if (prev === this.bank[i]) this.cylAmp[i] *= 0.62;
        if (this.bank[i] === 1) this.cylAmp[i] *= 0.8;
      }
    }

    // character per engine family
    let pipeA = 1.55, pipeB = 1.55, refl = 0.42, pulse = 0.34, noise = 0.55, low = 130, mid = 620, scream = 0, lowG = 1.5, midG = 0.9, lpBase = 900;
    if (v8) { pipeA = 2.35; pipeB = 2.75; refl = 0.55; pulse = 0.42; noise = 0.7; low = 95; mid = 380; lowG = 2.6; midG = 1.0; lpBase = 700; }
    else if (vee && cyl >= 10) { pipeA = 1.15; pipeB = 1.19; refl = 0.36; pulse = 0.24; noise = 0.3; low = 180; mid = 950; scream = 1.0; lowG = 1.0; lpBase = 1600; }
    else if (vee) { pipeA = 1.6; pipeB = 1.72; refl = 0.45; scream = 0.3; mid = 700; }
    else if (six) { pipeA = 1.8; pipeB = 1.86; refl = 0.4; pulse = 0.36; noise = 0.35; low = 120; mid = 540; scream = 0.45; }
    else if (this.rotary) { pipeA = pipeB = 1.05; refl = 0.5; pulse = 0.2; noise = 0.95; low = 150; mid = 1150; scream = 0.5; midG = 1.3; lpBase = 1300; }
    this.pulse = pulse; this.noiseAmt = noise; this.screamAmt = scream; this.lowG = lowG; this.midG = midG; this.lpBase = lpBase;
    this.refl = refl + 0.08 * this.exhaust;
    this.dA = Math.min(PIPE_LEN - 2, Math.round(2 * pipeA / 343 * sampleRate));
    this.dB = Math.min(PIPE_LEN - 2, Math.round(2 * pipeB / 343 * sampleRate));
    this.pipe0 = new Float32Array(PIPE_LEN);
    this.pipe1 = new Float32Array(PIPE_LEN);
    this.w = 0;
    this.lp0 = 0; this.lp1 = 0;

    this.bpLow = new BandPass(); this.bpLow.set(low, 1.3);
    this.bpMid = new BandPass(); this.bpMid.set(mid, 1.6);
    this.bpScream = new BandPass();
    this.bpIntake = new BandPass();
    this.bpBov = new BandPass(); this.bpBov.set(2300, 1.4);
    this.bpSq1 = new BandPass(); this.bpSq1.set(980, 16);
    this.bpSq2 = new BandPass(); this.bpSq2.set(1630, 22);
    this.bpNos = new BandPass(); this.bpNos.set(1500, 0.8);

    // smoothed parameters
    this.rpm = 0; this.thr = 0; this.boost = 0; this.slip = 0; this.speed = 0; this.nitro = 0; this.dop = 1;
    // crank
    this.phase = 0; this.next = 0; this.ev = 0;
    // pulse generators per bank
    this.a0 = 0; this.a1 = 0; this.r0 = 0; this.r1 = 0;
    this.jit = 0;
    this.pop = 0; this.popDecay = 0.99; this.popBank = 0;
    this.cutT = 0; this.cut = false;
    this.tone = 0; this.tone2 = 0;
    this.boostPeak = 0; this.lastThr = 0; this.bovT = 0; this.bovLen = 1; this.bovPh = 0; this.bovCool = 0;
    this.turboPh = 0; this.turboPh2 = 0; this.sqPh = 0; this.wob = 0; this.wobT = 0;
    this.w1 = 0; this.w2 = 0; this.hp = 0;
    this.dcX = 0; this.dcY = 0;
    this.alive = true;
    this.port.onmessage = (e) => { if (e.data === 'stop') this.alive = false; };
  }

  /** uniform noise in [-1, 1) */
  rand() {
    let s = this.seed;
    s ^= s << 13; s ^= s >>> 17; s ^= s << 5;
    this.seed = s;
    return s * 4.656612873e-10;
  }

  process(_inputs, outputs, p) {
    const out = outputs[0][0];
    const len = out.length;
    const sr = sampleRate;

    // ---- control rate ----
    const k = 1 - Math.exp(-len / (0.018 * sr));
    const kSlow = 1 - Math.exp(-len / (0.07 * sr));
    const rpmFrom = this.rpm;
    const rpmTarget = p.rpm[0];
    this.rpm = rpmFrom < 50 ? rpmTarget : rpmFrom + (rpmTarget - rpmFrom) * k;
    const thrTarget = p.throttle[0];
    this.thr += (thrTarget - this.thr) * k;
    this.boost += (p.boost[0] - this.boost) * k;
    this.slip += (p.slip[0] - this.slip) * k;
    this.speed += (p.speed[0] - this.speed) * kSlow;
    this.nitro += (p.nitro[0] - this.nitro) * kSlow;
    this.dop += (p.doppler[0] - this.dop) * kSlow;

    const rpm = this.rpm, thr = this.thr, dop = this.dop;
    const running = rpm > 60;
    const rn = Math.min(1.1, rpm / this.limiter);
    const n = this.events;
    const cycleHz = rpm / 120;
    const fire = Math.max(8, cycleHz * n);
    const load = thr * (0.55 + 0.45 * rn);
    // 1 at idle, 0 well above: keeps the idle audible on a phone speaker
    const idleness = Math.max(0, 1 - Math.max(0, rpm - this.idle) / (0.45 * (this.limiter - this.idle))) * (1 - thr);

    // pressure pulse: decay and rise time follow the firing period
    const tau = Math.min(0.0065, Math.max(0.00022, this.pulse * (1.15 - 0.35 * thr) / fire));
    const tauR = tau * (0.34 - 0.24 * thr);
    const dA = Math.exp(-1 / (tau * sr));
    const dR = Math.exp(-1 / (tauR * sr));
    const pulseGain = (0.52 + 0.75 * thr) * (0.75 + 0.35 * rn);
    const noiseAmt = this.noiseAmt * (0.45 + 0.75 * thr + 0.8 * idleness);
    // idle is lumpy, high load is regular
    const rough = 0.04 + 0.2 * Math.max(0, 1 - (rpm - this.idle) / 1800) * (this.rotary ? 1.9 : 1);

    // rev limiter: hard ignition cut
    if (rpm > this.limiter - 90 && thrTarget > 0.4) {
      this.cutT += len / sr;
      const inCut = (this.cutT * 15) % 1 < 0.55;
      if (this.cut && !inCut) { this.pop = 1.1; this.popDecay = Math.exp(-1 / (0.006 * sr)); }
      this.cut = inCut;
    } else { this.cut = false; this.cutT = 0; }

    // overrun crackle and pops
    if (thr < 0.14 && rn > 0.36 && running) {
      const rate = (5 + 22 * this.exhaust) * (rn - 0.3);
      if (this.rand() * 0.5 + 0.5 < rate * len / sr) {
        this.pop = (1.25 + 0.9 * this.rand()) * (0.8 + this.exhaust);
        this.popDecay = Math.exp(-1 / ((0.0022 + 0.0022 * (this.rand() + 1)) * sr));
        this.popBank = this.rand() > 0 && this.dB !== this.dA ? 1 : 0;
      }
    }

    // turbo blow-off flutter on throttle lift
    this.boostPeak = Math.max(this.boost, this.boostPeak * Math.exp(-len / (0.25 * sr)));
    this.bovCool -= len / sr;
    if (this.turbo && this.lastThr > 0.55 && thrTarget < 0.25 && this.boostPeak > 0.3 && this.bovCool <= 0) {
      this.bovLen = 0.22 + 0.4 * this.boostPeak;
      this.bovT = this.bovLen; this.bovPh = 0; this.bovCool = 0.2;
    }
    this.lastThr = thrTarget;

    // filters that follow the engine
    const screamOn = this.screamAmt > 0;
    if (screamOn) this.bpScream.set(Math.min(7000, Math.max(300, fire * dop * (n >= 10 ? 3 : 4))), 3.5);
    this.bpIntake.set(350 + 2300 * rn, 1.3);

    const drive = 1.1 + 2.2 * load + 0.6 * this.exhaust;
    const lpHz = Math.min(15000, this.lpBase + 7500 * load + 2500 * rn + 2500 * this.exhaust);
    const lpK = 1 - Math.exp(-TAU * lpHz / sr);
    const refl = this.refl;
    const pipeLp = 1 - Math.exp(-TAU * (1800 + 2600 * thr) / sr);
    const lowG = this.lowG, midG = this.midG * (0.7 + 0.5 * this.exhaust + 1.3 * idleness);
    const screamG = this.screamAmt * rn * rn * (0.5 + 2.6 * thr);
    const intakeG = running ? thr * thr * (0.12 + 0.5 * rn) : 0;
    const level = running ? (0.3 + 0.12 * this.exhaust) * (0.62 + 0.38 * thr) * (0.72 + 0.28 * rn) * (1 + 2.4 * idleness) : 0;

    const boost = this.boost;
    const whistleG = this.turbo && running ? 0.05 * boost * boost * (0.4 + 0.6 * thr) : 0;
    const whistleInc = (1500 + 6200 * boost + 900 * rn) * dop / sr;

    const slip = this.slip > 0.05 ? this.slip - 0.05 : 0;
    const squealG = Math.min(1, slip * 1.6) * 0.75;
    if (squealG > 0.001) {
      this.wobT += len / sr;
      if (this.wobT > 0.045) { this.wobT = 0; this.wob = this.rand(); }
      const f = (900 + 140 * this.slip + 55 * this.wob) * dop;
      this.bpSq1.set(f, 18); this.bpSq2.set(f * 1.62, 24);
    }
    const sqInc = (905 + 140 * this.slip + 55 * this.wob) * dop / sr;

    const sp = Math.min(1.2, this.speed / 85);
    const windG = this.wind ? sp * sp * 0.9 : 0;
    const windK = 1 - Math.exp(-TAU * (180 + 1900 * sp) / sr);
    const nos = this.nitro;
    const nosG = nos > 0.001 ? nos * 0.2 : 0;

    // ---- audio rate ----
    const cycleInc = cycleHz * dop / sr;
    const rpmScale = rpm > 0 ? rpmFrom / rpm : 1; // linear ramp across the block
    const incFrom = rpmFrom < 50 ? cycleInc : cycleInc * rpmScale;
    const incStep = (cycleInc - incFrom) / len;
    let inc = incFrom;

    let phase = this.phase, next = this.next, ev = this.ev;
    let a0 = this.a0, a1 = this.a1, r0 = this.r0, r1 = this.r1;
    let lp0 = this.lp0, lp1 = this.lp1, w = this.w, tone = this.tone, tone2 = this.tone2, pop = this.pop;
    const popDecay = this.popDecay, popBank = this.popBank;
    const pipe0 = this.pipe0, pipe1 = this.pipe1, D0 = this.dA, D1 = this.dB;
    const amp = this.cut ? 0.07 : 1;

    for (let i = 0; i < len; i++) {
      inc += incStep;
      const white = this.rand();

      if (running) {
        phase += inc;
        while (phase >= next) {
          // sub-sample position of the event, so high rpm does not alias
          const frac = inc > 0 ? Math.min(1, (phase - next) / inc) : 0;
          const e = amp * this.cylAmp[ev] * (1 + rough * this.rand()) * pulseGain;
          const ea = e * Math.pow(dA, frac), er = e * Math.pow(dR, frac);
          if (this.bank[ev] === 0) { a0 += ea; r0 += er; } else { a1 += ea; r1 += er; }
          ev++;
          if (ev === n) { ev = 0; phase -= 1; }
          this.jit = this.cylOff[ev] + rough * 0.16 * this.rand();
          // next event = its slot on the even firing grid, plus per-cylinder offset
          next = (ev + this.jit) / n;
        }
      }

      a0 *= dA; r0 *= dR; a1 *= dA; r1 *= dR;
      let p0 = a0 - r0, p1 = a1 - r1;
      p0 += p0 * white * noiseAmt;
      p1 += p1 * white * noiseAmt;
      if (pop > 0.001) {
        const c = pop * (white * 0.9 + 0.2);
        if (popBank === 0) p0 += c; else p1 += c;
        pop *= popDecay;
      }

      // open-ended exhaust pipe: inverted, low-passed reflection
      lp0 += pipeLp * (pipe0[(w - D0) & PIPE_MASK] - lp0);
      lp1 += pipeLp * (pipe1[(w - D1) & PIPE_MASK] - lp1);
      const y0 = p0 - refl * lp0 + 1e-18;
      const y1 = p1 - refl * lp1 + 1e-18;
      pipe0[w] = y0; pipe1[w] = y1;
      w = (w + 1) & PIPE_MASK;

      let s = (y0 + y1) * drive;
      s = (s + 0.12 * s * s) / (1 + Math.abs(s));
      tone += lpK * (s - tone);
      tone2 += lpK * (tone - tone2);
      let eng = 0.45 * tone + 0.55 * tone2;
      eng += lowG * this.bpLow.run(s) + midG * this.bpMid.run(s);
      if (screamOn) eng += screamG * this.bpScream.run(s);
      if (intakeG > 0.001) eng += this.bpIntake.run(white) * intakeG * (0.5 + Math.min(1.5, p0 + p1));
      let y = eng * level;

      if (whistleG > 0.0001) {
        this.turboPh += whistleInc; if (this.turboPh >= 1) this.turboPh -= 1;
        this.turboPh2 += whistleInc * 1.012; if (this.turboPh2 >= 1) this.turboPh2 -= 1;
        y += whistleG * (Math.sin(TAU * this.turboPh) + 0.6 * Math.sin(TAU * this.turboPh2) + 0.5 * white);
      }
      if (this.bovT > 0) {
        const q = this.bovT / this.bovLen; // 1 -> 0
        this.bovPh += (16 + 22 * q) / sr; if (this.bovPh >= 1) this.bovPh -= 1;
        const chop = 1 - this.bovPh;
        y += this.bpBov.run(white) * q * chop * chop * chop * 1.5 * this.boostPeak;
        this.bovT -= 1 / sr;
      }
      if (squealG > 0.001) {
        this.sqPh += sqInc * (1 + 0.012 * white); if (this.sqPh >= 1) this.sqPh -= 1;
        const sq = this.bpSq1.run(white) * 2.6 + this.bpSq2.run(white) * 1.8 + Math.sin(TAU * this.sqPh) * 0.09;
        y += sq * squealG;
      }
      if (windG > 0.0005) {
        this.w1 += windK * (white - this.w1);
        this.w2 += windK * (this.w1 - this.w2);
        y += this.w2 * windG;
      }
      if (nosG > 0) {
        this.hp += 0.35 * (white - this.hp);
        y += ((white - this.hp) * 0.55 + this.bpNos.run(white) * 1.4) * nosG;
      }

      // DC blocker, then soft clip (|out| < 0.98)
      const dc = y - this.dcX + 0.996 * this.dcY;
      this.dcX = y; this.dcY = dc;
      const c = dc > 3 ? 3 : dc < -3 ? -3 : dc;
      out[i] = 0.98 * c * (27 + c * c) / (27 + 9 * c * c);
    }

    this.phase = phase; this.next = next; this.ev = ev;
    this.a0 = a0 < 1e-12 ? 0 : a0; this.a1 = a1 < 1e-12 ? 0 : a1;
    this.r0 = r0 < 1e-12 ? 0 : r0; this.r1 = r1 < 1e-12 ? 0 : r1;
    this.lp0 = lp0; this.lp1 = lp1; this.w = w; this.tone = tone; this.tone2 = tone2;
    this.pop = pop;
    for (let c = 1; c < outputs[0].length; c++) outputs[0][c].set(out);
    return this.alive;
  }
}

registerProcessor('neon-engine', EngineProcessor);
