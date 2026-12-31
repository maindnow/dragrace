"""NEON 402 – five original, seamlessly loopable tracks. Every note and sound is generated here."""
import numpy as np

from dsp import (SR, RNG, n_of, t_of, noise, hz, lp, hp, bp, reson, peak_eq, sweep, saw, square, sine, supersaw, adsr,
                 fit, perc, sat, fold, modal, stereo, widen, reverb, pingpong, add, lufs, limit, glue)

TAIL = 4.0  # seconds rendered past the loop point and folded back to the start


class Song:
    def __init__(self, bpm, bars, swing=0.0):
        self.bpm, self.bars, self.swing = bpm, bars, swing
        self.beat = 60 / bpm
        self.L = n_of(bars * 4 * self.beat)
        self.N = self.L + n_of(TAIL)
        self.stems = {}
        self.kicks = []

    def s(self, name):
        if name not in self.stems:
            self.stems[name] = np.zeros((self.N, 2))
        return self.stems[name]

    def at(self, bar, beat=0.0):
        """sample index; offbeat 8ths / 16ths are delayed by the swing amount"""
        if self.swing and (beat * 4) % 2 == 1:
            beat += self.swing * 0.25
        return int(round((bar * 4 + beat) * self.beat * SR))

    def hit(self, stem, x, bar, beat=0.0, gain=1.0, pan=0.0, human=0.0):
        g = gain * (1 + human * RNG.uniform(-1, 1))
        add(self.s(stem), stereo(x, pan) if x.ndim == 1 else x, self.at(bar, beat), g)

    def kick(self, x, bar, beat=0.0, gain=1.0, duck=True):
        self.hit('kick', x, bar, beat, gain)
        if duck:
            self.kicks.append(self.at(bar, beat))

    def sidechain(self, depth, release):
        g = np.ones(self.N)
        n = n_of(release)
        shape = 1 - depth * np.concatenate([np.linspace(0, 1, n_of(0.006)), (1 - np.linspace(0, 1, n)) ** 1.8])
        for k in self.kicks:
            m = min(len(shape), self.N - k)
            g[k:k + m] = np.minimum(g[k:k + m], shape[:m])
        return g[:, None]

    def wrap(self, x):
        out = x[:self.L].copy()
        rest = x[self.L:]
        out[:len(rest)] += rest
        return out

    def master(self, gains, duck=None, target=-14.0, drive=1.25):
        """gains: stem -> gain; duck: stem -> (depth, release)"""
        mix = np.zeros((self.N, 2))
        for name, x in self.stems.items():
            y = x * gains.get(name, 1.0)
            if duck and name in duck:
                y = y * self.sidechain(*duck[name])
            mix += y
        mix = self.wrap(mix)
        pre = n_of(2.0)
        post = n_of(0.5)
        m = np.concatenate([mix[-pre:], mix, mix[:post]])  # circular processing, seamless loop
        m = hp(m, 28)
        side = hp((m[:, 0] - m[:, 1]) / 2, 140) * 1.15  # mono bass, slightly wider top
        mid = (m[:, 0] + m[:, 1]) / 2
        m = np.stack([mid + side, mid - side], axis=1)
        m *= 10 ** ((-16 - lufs(m)) / 20)
        # phone speakers: add harmonics of the bass so it is heard, and take out some deep sub
        low = lp(m.mean(axis=1), 110)
        m += (0.09 * hp(lp(np.tanh(low * 7), 1100), 140, 4))[:, None]
        m = peak_eq(m, 48, 0.8, -3.5)
        m = peak_eq(m, 2400, 0.6, 2.2)
        m = peak_eq(m, 320, 0.9, -1.8)   # less mud
        m = peak_eq(m, 9500, 0.7, 1.5)   # air
        m = sat(m * 0.9, drive) * 0.95
        m = glue(m, -18, 1.8)
        gain = 10 ** ((target - lufs(m)) / 20)
        for _ in range(3):
            y = limit(m * gain, -1.5, 0.003, wrap=False)
            gain *= 10 ** ((target - lufs(y[pre:pre + self.L])) / 20)
        y = limit(m * gain, -1.5, 0.003)
        return y[pre:pre + self.L]


# ═════════════ instruments ═════════════
def kick(f0=160, f1=47, tau=0.22, drive=2.2, click=0.35, sec=0.45):
    t = t_of(sec)
    f = f1 + (f0 - f1) * np.exp(-t / 0.028)
    x = sine(f) * np.exp(-t / tau) * np.minimum(1, (sec - t) / 0.01)
    x = sat(x, drive)
    x[:n_of(0.006)] += bp(noise(n_of(0.006)), 1500, 7000) * np.linspace(1, 0, n_of(0.006)) * click
    return x * np.minimum(1, t / 0.0008)


def snare(tone=190, tau=0.11, bright=9000, body=0.8):
    sec = 0.4
    x = bp(noise(sec), 1200, bright) * perc(sec, 0.001, tau)
    x += sine(tone + 90 * np.exp(-t_of(sec) / 0.012)) * perc(sec, 0.001, 0.055) * body
    x += sine(tone * 1.78, len(x)) * perc(sec, 0.001, 0.03) * body * 0.4
    return sat(x * 0.9, 1.8)


def clap(tau=0.13):
    out = np.zeros(n_of(0.45))
    for i, at in enumerate((0, 0.011, 0.022, 0.033)):
        d = 0.009 if i < 3 else tau
        add(out, bp(noise(0.4), 850, 6500) * perc(0.4, 0.0005, d), n_of(at), 0.7 if i < 3 else 1.0)
    return out


def hat(tau=0.022, sec=0.12, lo=6500):
    n = n_of(sec)
    metal = sum(square(f, n, start=RNG.random()) for f in (3170, 4230, 5410, 6730, 8170, 9500))
    return hp(noise(n) * 0.8 + metal * 0.18, lo) * perc(sec, 0.0006, tau) * 0.6


def crash(tau=0.7):
    return widen(hat(tau, tau * 3.5, 3500), 9, 0.6) * 1.2


def riser(sec, lo=300, hi=10000):
    n = n_of(sec)
    x = sweep(noise(n), np.geomspace(lo, hi, n), 2.2, 'bp') * np.linspace(0, 1, n) ** 2.2
    x[-n_of(0.02):] *= np.linspace(1, 0, n_of(0.02))
    return widen(x, 13, 0.7)


def impact():
    sec = 2.2
    t = t_of(sec)
    boom = sat(sine(34 + 60 * np.exp(-t / 0.12)) * perc(sec, 0.002, 0.55), 2)
    wash = lp(noise(sec), 2500) * perc(sec, 0.002, 0.3) * 0.5
    return widen(boom + wash, 15, 0.3)


def tom(f, tau=0.18):
    sec = 0.5
    t = t_of(sec)
    return sat(sine(f * (1 + 0.6 * np.exp(-t / 0.03))) * perc(sec, 0.001, tau) + 0.15 * bp(noise(sec), 400, 3000) * perc(sec, 0.001, 0.03), 1.8)


def anvil(f=410, tau=0.14):
    return modal(0.6, [(f, tau, 1), (f * 2.76, tau * 0.7, 0.7), (f * 5.4, tau * 0.45, 0.5), (f * 8.93, tau * 0.3, 0.3)])


def cowbell(midi, sec=0.32):
    """808 style: two detuned squares through a band-pass"""
    n = n_of(sec)
    f = hz(midi)
    x = square(f, n) + 0.85 * square(f * 1.4815, n)
    x = reson(x, f * 1.45, 2.5) * 1.4 + bp(x, 700, 5000) * 0.5
    env = perc(sec, 0.0008, 0.11) + 0.8 * perc(sec, 0.0005, 0.012)
    return sat(x * env * 0.8, 1.7)


def bass808(midi, sec, drive=4.0, slide_from=None, slide=0.07):
    n = n_of(sec)
    t = np.arange(n) / SR
    m = np.full(n, float(midi))
    if slide_from is not None:
        m += (slide_from - midi) * np.exp(-t / slide)
    f = 440 * 2 ** ((m - 69) / 12) * (1 + 1.2 * np.exp(-t / 0.012))
    env = np.minimum(1, t / 0.003) * np.exp(-t / (sec * 1.4)) * np.minimum(1, (sec - t) / 0.02)
    x = sine(f) * env
    return lp(sat(x, drive) + 0.25 * fold(x, drive * 1.6, 0.4) * env, 3200)


def sub(midi, sec, drive=1.6):
    n = n_of(sec)
    env = fit(adsr(n_of(max(0.01, sec - 0.03)), 0.006, 0.05, 0.9, 0.03), n)
    x = sine(hz(midi), n)
    return sat(x, drive) * env


def synth_bass(midi, sec, cutoff=900, env_amt=1800, drive=2.0, q=1.6):
    n = n_of(sec)
    t = np.arange(n) / SR
    f = hz(midi)
    x = saw(f, n) + 0.7 * square(f * 0.5, n) + 0.5 * saw(f * 1.006, n)
    x = sweep(x * 0.5, cutoff + env_amt * np.exp(-t / 0.09), q)
    x = sat(x, drive)
    return x * fit(adsr(n_of(max(0.01, sec - 0.04)), 0.004, 0.1, 0.75, 0.04), n)


def reese(midi, sec, cut_from, cut_to, drive=3.0, lfo=0.0):
    n = n_of(sec)
    t = np.arange(n) / SR
    f = hz(midi)
    x = saw(f * 0.993, n, start=0.1) + saw(f * 1.007, n, start=0.6) + 0.6 * saw(f * 2.004, n, start=0.3)
    cut = np.linspace(cut_from, cut_to, n)
    if lfo:
        cut = cut * (1 + 0.6 * np.sin(2 * np.pi * lfo * t))
    x = sweep(x * 0.4, np.maximum(80, cut), 2.2)
    x = fold(x, drive, 0.2)
    x = hp(x, 95) * fit(adsr(n_of(max(0.01, sec - 0.03)), 0.006, 0.05, 0.95, 0.03), n)
    return widen(x, 8, 0.45)


def pad(midis, sec, cutoff=1800, attack=0.5, release=0.8, detune=0.011, voices=7):
    n = n_of(sec)
    out = np.zeros((n + n_of(release), 2))
    env = adsr(n, attack, 0.3, 0.85, release)[:len(out)]
    for m in midis:
        out[:len(env)] += supersaw(hz(m), len(out), voices, detune)[:len(env)] * env[:, None]
    return lp(out, cutoff) / np.sqrt(len(midis))


def pluck(midi, sec=0.35, bright=4500, tau=0.09, q=1.3):
    n = n_of(sec)
    t = np.arange(n) / SR
    f = hz(midi)
    x = saw(f, n) + square(f * 1.003, n, pw=0.35)
    x = sweep(x * 0.5, 350 + bright * np.exp(-t / (tau * 0.7)), q)
    return x * perc(sec, 0.002, tau * 1.6)


def lead(midi, sec, vib=5.2, glide_from=None, cutoff=4200):
    n = n_of(sec)
    t = np.arange(n) / SR
    m = midi + 0.14 * np.sin(2 * np.pi * vib * t) * np.clip((t - 0.18) / 0.25, 0, 1)
    if glide_from is not None:
        m = m + (glide_from - midi) * np.exp(-t / 0.035)
    f = 440 * 2 ** ((m - 69) / 12)
    x = saw(f) + 0.8 * saw(f * 1.008) + 0.5 * square(f * 0.5, pw=0.4)
    x = lp(x * 0.45, cutoff)
    return widen(x * fit(adsr(n_of(max(0.02, sec - 0.09)), 0.012, 0.15, 0.75, 0.09), n), 14, 0.5)


def epiano(midi, sec):
    n = n_of(sec)
    t = np.arange(n) / SR
    f = hz(midi)
    idx = 1.6 * np.exp(-t / 0.35) + 0.25
    x = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    x += 0.3 * np.sin(2 * np.pi * f * 1.004 * t + 0.6 * np.exp(-t / 0.08) * np.sin(2 * np.pi * f * 14 * t))
    env = np.minimum(1, t / 0.006) * np.exp(-t / 1.3) * np.minimum(1, (sec - t) / 0.12)
    return x * env * (1 + 0.12 * np.sin(2 * np.pi * 4.3 * t))


def choir(midis, sec, vowel=(520, 990, 2600)):
    n = n_of(sec)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for m in midis:
        for det in (-0.006, 0.005):
            f = hz(m) * (1 + det) * (1 + 0.004 * np.sin(2 * np.pi * 5 * t + RNG.random() * 6))
            out += saw(f) + 0.3 * noise(n)
    y = reson(out, vowel[0], 7) + 0.6 * reson(out, vowel[1], 9) + 0.25 * reson(out, vowel[2], 10)
    return widen(y / len(midis) * fit(adsr(n_of(max(0.02, sec - 0.25)), 0.15, 0.2, 0.8, 0.25), n), 17, 0.6)


# ═════════════ tracks ═════════════
def menu():
    """moody synthwave, A minor, 100 BPM, 32 bars: intro 4 / build 8 / drop 12 / variation 8"""
    s = Song(100, 32)
    chords = [(45, [57, 60, 64, 71]), (41, [57, 60, 65, 69]), (48, [55, 60, 64, 67]), (43, [55, 59, 62, 69])]
    alt = [(38, [57, 62, 65, 69]), (45, [57, 60, 64, 69]), (41, [57, 60, 65, 72]), (40, [56, 59, 64, 68])]
    k, sn, ch, oh = kick(140, 46, 0.2, 2.0), snare(185, 0.17, 7500), hat(0.02), hat(0.14, 0.4)
    for bar in range(32):
        prog = alt if 24 <= bar < 28 else chords
        root, notes = prog[(bar // 2) % 4] if bar < 24 else prog[bar % 4]
        sec = 'intro' if bar < 4 else 'build' if bar < 12 else 'drop' if bar < 24 else 'var'
        if bar < 24 and bar % 2 == 0 or bar >= 24:
            ln = s.beat * (8 if bar < 24 else 4)
            s.hit('pad', pad(notes, ln, 900 if sec == 'intro' else 2100 if sec == 'drop' else 1500), bar, 0, 0.5)
        # 16th arpeggio with opening filter
        order = [0, 1, 2, 3, 2, 1, 2, 3]
        bright = 700 + 350 * bar if bar < 12 else 4200 if sec == 'drop' else 2200
        for i in range(16):
            m = notes[order[i % 8]] + (12 if i % 8 >= 4 else 0)
            vel = 0.55 + 0.45 * (i % 4 == 0)
            s.hit('arp', pluck(m, 0.3, bright, 0.07), bar, i / 4, vel * 0.5, pan=0.45 * (1 if i % 2 else -1), human=0.08)
        if sec != 'intro':
            for i in range(8):  # driving 8th bass with octave jumps
                m = root - 12 + (12 if i in (3, 7) else 0)
                s.hit('bass', synth_bass(m, s.beat * 0.46, 420, 1500 if sec == 'drop' else 800, 1.9), bar, i / 2, 0.8)
        full = sec == 'drop' or (sec == 'var' and bar >= 28)
        if sec == 'build' and bar >= 6 or full:
            for b in range(4):
                s.kick(k, bar, b)
        elif sec == 'build':
            s.kick(k, bar, 0)
            s.kick(k, bar, 2)
        if sec == 'build' and bar >= 6 or full:
            s.hit('snare', sn, bar, 1, 0.9)
            s.hit('snare', sn, bar, 3, 0.9)
        if sec == 'var' and bar < 28:
            s.hit('snare', sn, bar, 2, 0.8)
            s.kick(k, bar, 0)
        if sec != 'intro':
            for i in range(8 if not full else 16):
                st = 0.5 if not full else 0.25
                s.hit('hats', ch, bar, i * st, 0.5 if i % 2 else 0.3, pan=0.25, human=0.15)
        if full:
            for b in range(4):
                s.hit('hats', oh, bar, b + 0.5, 0.28, pan=-0.3)
        if bar in (11, 23):  # tom fill
            for i, f in enumerate((180, 180, 140, 140, 110, 110, 85, 85)):
                s.hit('snare', tom(f), bar, 2 + i / 4, 0.55 + i * 0.05, pan=0.6 - i * 0.17)
    # hook melody (drop), answered an octave down in the variation
    hook = [(0, 76, 1.5), (1.5, 74, 0.5), (2, 72, 1), (3, 71, 1), (4, 72, 2.5), (6.5, 69, 1.5),
            (8, 79, 1.5), (9.5, 76, 0.5), (10, 74, 1), (11, 72, 1), (12, 74, 2), (14, 71, 1), (15, 74, 1)]
    for start in (12, 16, 20):
        prev = None
        for beat, m, ln in hook:
            if start == 20 and beat >= 8:
                m += 2 if m in (74,) else 0
            s.hit('lead', lead(m, ln * s.beat, glide_from=prev), start + int(beat // 4), beat % 4, 0.42)
            prev = m
    for beat, m, ln in [(0, 65, 3), (4, 64, 3), (8, 69, 2), (10, 72, 2), (12, 71, 4)]:
        s.hit('lead', lead(m, ln * s.beat, cutoff=2400), 24 + int(beat // 4), beat % 4, 0.4)
    s.hit('fx', riser(s.beat * 8), 10, 0, 0.35)
    s.hit('fx', riser(s.beat * 4), 31, 0, 0.3)
    for b in (0, 12, 24):
        s.hit('fx', crash(), b, 0, 0.3)
    s.hit('fx', impact(), 12, 0, 0.6)
    s.stems['lead'] += reverb(s.s('lead'), 2.2, 0.03, 6000) * 0.5 + pingpong(s.s('lead'), s.beat * 0.75, 0.45, 5)
    s.stems['arp'] += pingpong(s.s('arp'), s.beat * 0.75, 0.4, 4) * 0.7 + reverb(s.s('arp'), 1.8) * 0.25
    s.stems['pad'] += reverb(s.s('pad'), 3.0, 0.02, 5000) * 0.45
    s.stems['snare'] += reverb(s.s('snare'), 1.7, 0.01, 7000, 300) * 0.55  # gated 80s room
    return s.master({'kick': 0.82, 'snare': 0.55, 'hats': 0.42, 'bass': 0.36, 'pad': 0.45, 'arp': 0.7, 'lead': 0.68, 'fx': 0.5},
                    {'bass': (0.6, 0.22), 'pad': (0.65, 0.3), 'arp': (0.35, 0.2), 'lead': (0.2, 0.2)})


def garage():
    """lo-fi / chill trap, D minor, 76 BPM, 24 bars: intro 4 / groove 8 / lift 8 / break 4"""
    s = Song(76, 24, swing=0.28)
    chords = [(38, [53, 57, 60, 64]), (34, [53, 57, 58, 62]), (31, [53, 55, 58, 62]), (33, [52, 55, 57, 61])]
    k, sn, cl, ch = kick(120, 44, 0.3, 1.7, 0.2), snare(175, 0.12, 6000), clap(0.1), hat(0.018, 0.1, 7000)
    for bar in range(24):
        root, notes = chords[bar % 4]
        sec = 'intro' if bar < 4 else 'groove' if bar < 12 else 'lift' if bar < 20 else 'break'
        for i, m in enumerate(notes):  # rolled chords
            s.hit('keys', epiano(m, s.beat * 3.6), bar, 0 + i * 0.035, 0.32, pan=-0.4 + i * 0.27, human=0.1)
            if sec != 'intro':
                s.hit('keys', epiano(m, s.beat * 1.2), bar, 2.5 + i * 0.02, 0.16, pan=-0.4 + i * 0.27)
        if bar % 4 == 0 or sec == 'break':
            s.hit('pad', pad([n + 12 for n in notes[1:]], s.beat * (16 if sec != 'break' else 4), 1100, 1.5, 1.5), bar, 0, 0.25)
        if sec in ('groove', 'lift'):
            for beat in (0, 1.75, 2.5) if bar % 2 == 0 else (0, 0.75, 2.5, 3.5):
                s.kick(k, bar, beat, 0.9 if beat == 0 else 0.7)
            s.hit('snare', sn, bar, 2, 0.75)
            s.hit('snare', cl, bar, 2, 0.4)
            s.hit('bass', bass808(root, s.beat * 1.7, 2.2), bar, 0, 0.8)
            s.hit('bass', bass808(root, s.beat * 0.9, 2.2, root + 5), bar, 2.5, 0.65)
            if bar % 4 == 3:
                s.hit('bass', bass808(root + 7, s.beat * 0.45, 2.2), bar, 3.5, 0.55)
        if sec != 'intro' or bar >= 2:
            beats = [i / 2 for i in range(8)]
            if sec == 'lift':
                beats = [i / 4 for i in range(16)]
            if bar % 4 == 1:
                beats += [3 + i / 6 for i in range(6)]  # trap roll
            if bar % 4 == 3:
                beats += [1.5 + i / 8 for i in range(4)]
            for i, b in enumerate(sorted(set(beats))):
                s.hit('hats', ch, bar, b, 0.45 if b % 1 == 0 else 0.26, pan=0.3 * np.sin(i), human=0.2)
    # pentatonic pluck motif
    motif = [(0.5, 74), (1.0, 77), (1.75, 72), (2.5, 69), (3.25, 72)]
    answer = [(0.0, 77), (0.75, 79), (1.5, 81), (2.5, 77), (3.0, 74)]
    for bar in range(8, 22):
        if bar % 4 == 3:
            continue
        for beat, m in (motif if bar % 2 == 0 else answer):
            s.hit('bell', pluck(m, 0.9, 2600, 0.22, 0.9), bar, beat, 0.3 if bar >= 12 else 0.2, pan=0.2, human=0.12)
    for bar in (0, 1, 2, 3, 20, 21, 22, 23):
        for beat, m in [(1.5, 69), (3.0, 74)]:
            s.hit('bell', epiano(m + 12, s.beat * 1.4), bar, beat, 0.14, pan=-0.3)
    s.hit('fx', riser(s.beat * 4, 500, 6000), 11, 0, 0.14)
    s.hit('fx', crash(0.6), 12, 0, 0.16)
    s.hit('fx', riser(s.beat * 4, 6000, 400), 20, 0, 0.1)
    # vinyl: crackle and hiss
    n = s.L
    vinyl = bp(noise(n), 800, 7000) * 0.006
    idx = RNG.integers(0, n - 200, int(n / SR * 14))
    for i in idx:
        add(vinyl, bp(noise(120), 1500, 9000) * np.exp(-np.arange(120) / 18), int(i), RNG.uniform(0.02, 0.12) ** 1.0)
    s.s('vinyl')[:n] += widen(vinyl, 7, 0.7)
    s.stems['keys'] = lp(s.stems['keys'], 5200)
    s.stems['keys'] += reverb(s.stems['keys'], 1.8, 0.02, 4500) * 0.35
    s.stems['bell'] += pingpong(s.stems['bell'], s.beat * 0.75, 0.45, 5, 3000) + reverb(s.stems['bell'], 2.4) * 0.45
    s.stems['snare'] += reverb(s.stems['snare'], 1.1) * 0.25
    return s.master({'kick': 0.7, 'snare': 0.58, 'hats': 0.46, 'bass': 0.34, 'keys': 0.95, 'pad': 0.5, 'bell': 0.95, 'fx': 0.8, 'vinyl': 1.0},
                    {'bass': (0.5, 0.2), 'keys': (0.4, 0.35), 'pad': (0.5, 0.35)}, drive=1.15)


def race_dnb():
    """aggressive drum & bass, F minor, 174 BPM, 56 bars: intro 8 / build 8 / drop 16 / break 8 / drop two 16"""
    s = Song(174, 56)
    k, sn, ch, oh, ride = kick(190, 52, 0.11, 2.8, 0.5, 0.3), snare(200, 0.13, 11000, 1.0), hat(0.012, 0.07), hat(0.07, 0.25), hat(0.2, 0.6, 5000)
    ghost = snare(230, 0.035, 8000, 0.4)
    roots = [29, 29, 32, 27]  # F F Ab Eb (sub register)
    for bar in range(56):
        sec = 'intro' if bar < 8 else 'build' if bar < 16 else 'drop' if bar < 32 else 'break' if bar < 40 else 'drop2'
        root = roots[(bar // 2) % 4]
        drop = sec in ('drop', 'drop2')
        if drop:
            fill = bar % 8 == 7
            for beat in (0, 2.5) if bar % 4 != 3 else (0, 0.75, 2.5):
                s.kick(k, bar, beat, 1.0)
            for beat in (1, 3):
                s.hit('snare', sn, bar, beat, 1.0)
            for beat in (1.75, 2.25, 3.75):
                s.hit('snare', ghost, bar, beat, 0.32, human=0.3)
            for i in range(16):
                s.hit('hats', ch, bar, i / 4, (0.55, 0.22, 0.4, 0.25)[i % 4], pan=0.3, human=0.2)
            if sec == 'drop2':
                for b in range(4):
                    s.hit('hats', ride, bar, b, 0.22, pan=-0.35)
            s.hit('hats', oh, bar, 2, 0.3, pan=-0.3)
            if fill:
                for i in range(8):
                    s.hit('snare', sn, bar, 3 + i / 8, 0.3 + i * 0.07)
        elif sec == 'intro':
            for i in range(8):
                s.hit('hats', ch, bar, i / 2, 0.45 if i % 2 else 0.25, pan=0.3, human=0.2)
            if bar >= 4:
                s.kick(k, bar, 0, 0.7)
                s.hit('snare', ghost, bar, 2, 0.7)
        elif sec == 'build':
            s.kick(k, bar, 0, 0.85)
            s.kick(k, bar, 2.5, 0.7)
            if bar < 14:
                s.hit('snare', sn, bar, 2, 0.6)
                for i in range(8):
                    s.hit('hats', ch, bar, i / 2, 0.35, pan=0.3)
            else:  # snare roll into the drop
                steps = 8 if bar == 14 else 16
                for i in range(steps if bar == 14 else 14):
                    s.hit('snare', sn, bar, i * 4 / steps, 0.3 + 0.6 * (i / steps + bar - 14) / 2)
        else:  # break
            if bar >= 36:
                s.kick(k, bar, 0, 0.8)
                s.hit('snare', sn, bar, 2, 0.5)
            if bar >= 38:
                for i in range(16):
                    s.hit('hats', ch, bar, i / 4, 0.12 + 0.3 * ((bar - 38) * 16 + i) / 32, pan=0.3)
        # bass
        if drop:
            if bar % 2 == 0:
                s.hit('sub', sub(root, s.beat * 2.4), bar, 0, 0.9)
                s.hit('sub', sub(root, s.beat * 1.4), bar, 2.5, 0.9)
                s.hit('reese', reese(root + 12, s.beat * 2.4, 2600, 500, 3.2), bar, 0, 0.6)
                s.hit('reese', reese(root + 12, s.beat * 1.4, 600, 3000, 3.4, 5.8), bar, 2.5, 0.6)
            else:
                s.hit('sub', sub(root, s.beat * 1.4), bar, 0, 0.9)
                s.hit('sub', sub(root + 3, s.beat * 0.9), bar, 2, 0.8)
                s.hit('sub', sub(root - 2, s.beat * 0.9), bar, 3, 0.8)
                s.hit('reese', reese(root + 12, s.beat * 1.4, 1800, 900, 3.4, 11.6 if sec == 'drop2' else 5.8), bar, 0, 0.6)
                s.hit('reese', reese(root + 15, s.beat * 0.9, 3200, 700, 3.2), bar, 2, 0.55)
                s.hit('reese', reese(root + 10, s.beat * 0.9, 800, 3600, 3.6), bar, 3, 0.55)
        elif sec == 'build' and bar % 2 == 0:
            s.hit('reese', reese(root + 12, s.beat * 8, 180 + 60 * (bar - 8), 420 + 150 * (bar - 8), 2.2), bar, 0, 0.45)
        elif sec == 'break' and bar % 2 == 0:
            s.hit('sub', sub(root, s.beat * 7.5), bar, 0, 0.45)
        # pads and stabs
        if sec in ('intro', 'break') and bar % 4 == 0:
            notes = [53, 56, 60, 63] if (bar // 4) % 2 == 0 else [49, 53, 56, 60]
            s.hit('pad', pad(notes, s.beat * 16, 1500, 1.0, 1.0), bar, 0, 0.55)
        if drop and bar % 4 in (1, 3):
            notes = [65, 68, 72] if bar % 4 == 1 else [63, 67, 70]
            for beat in (1.5, 2.0) if bar % 4 == 1 else (3.5,):
                for m in notes:
                    s.hit('stab', pluck(m, 0.3, 6000, 0.09, 2.0), bar, beat, 0.28, pan=(m - 67) * 0.12)
        if sec in ('intro', 'build') or sec == 'break' and bar >= 34 or sec == 'drop2':
            seq = [65, 72, 68, 72, 65, 75, 68, 72]
            for i in range(8):
                br = 900 + 200 * bar if bar < 16 else 3000
                s.hit('arp', pluck(seq[i] - (12 if sec == 'drop2' else 0), 0.2, br, 0.05), bar, i / 2, 0.22 if sec == 'drop2' else 0.3, pan=0.5 * (-1) ** i)
    for beat, m, ln in [(0, 77, 3), (4, 75, 3), (8, 72, 2), (10, 68, 2), (12, 70, 4), (16, 72, 3), (20, 75, 3), (24, 77, 4), (28, 80, 4)]:
        s.hit('lead', lead(m, ln * s.beat, cutoff=3000), 32 + int(beat // 4), beat % 4, 0.34)
    for bar in (14, 38):
        s.hit('fx', riser(s.beat * 8), bar, 0, 0.5)
    for bar in (16, 24, 40, 48):
        s.hit('fx', crash(), bar, 0, 0.35)
    for bar in (16, 40):
        s.hit('fx', impact(), bar, 0, 0.7)
    s.hit('fx', riser(s.beat * 8), 54, 0, 0.3)
    s.stems['pad'] += reverb(s.stems['pad'], 2.8) * 0.5
    s.stems['arp'] += pingpong(s.stems['arp'], s.beat * 0.75, 0.45, 5)
    s.stems['stab'] += pingpong(s.stems['stab'], s.beat * 0.75, 0.45, 4) + reverb(s.stems['stab'], 1.4) * 0.4
    s.stems['lead'] += reverb(s.stems['lead'], 2.5) * 0.5 + pingpong(s.stems['lead'], s.beat * 1.5, 0.4, 3)
    s.stems['snare'] += reverb(s.stems['snare'], 0.9, 0.008, 8000, 350) * 0.3
    return s.master({'kick': 0.85, 'snare': 0.72, 'hats': 0.36, 'sub': 0.32, 'reese': 0.55, 'pad': 0.45, 'stab': 0.6, 'arp': 0.55, 'lead': 0.55, 'fx': 0.5},
                    {'sub': (0.85, 0.12), 'reese': (0.55, 0.12), 'pad': (0.4, 0.15)}, drive=1.45)


def race_phonk():
    """drift phonk, C# minor, 130 BPM, 40 bars: intro 4 / drop 12 / break 8 / drop two 16"""
    s = Song(130, 40, swing=0.1)
    k, cl, ch, oh = kick(170, 50, 0.16, 4.0, 0.5, 0.35), clap(0.14), hat(0.014, 0.08), hat(0.1, 0.3)
    sn = snare(210, 0.1, 9000)
    # cowbell hook (C# minor, phrygian colour)
    a = [(0, 73), (0.75, 73), (1.5, 76), (2.0, 73), (2.75, 71), (3.5, 68)]
    b = [(0, 73), (0.75, 73), (1.5, 76), (2.0, 78), (2.75, 76), (3.25, 74), (3.5, 73)]
    c = [(0, 80), (0.75, 78), (1.5, 76), (2.0, 76), (2.5, 74), (3.0, 73), (3.5, 71)]
    roots = [25, 25, 21, 23]  # C# C# A B
    bells = {m: cowbell(m) for m in range(64, 90)}
    for bar in range(40):
        sec = 'intro' if bar < 4 else 'drop' if bar < 16 else 'break' if bar < 24 else 'drop2'
        drop = sec in ('drop', 'drop2')
        phrase = [a, b, a, c][bar % 4]
        for beat, m in phrase:
            x = bells[m]
            if sec == 'intro':
                x = lp(x, 900 + 700 * bar)
            if sec == 'break' and bar < 20:
                x = bp(x, 500, 1800)
            s.hit('bell', x, bar, beat, 0.6, pan=0.12 if beat % 1 else -0.12, human=0.08)
            if sec == 'drop2' and bar >= 32:
                s.hit('bell', bells[m + 7], bar, beat, 0.18, pan=0.45)
        root = roots[bar % 4]
        if drop:
            hits = [(0, 1.4, root, None), (1.5, 0.4, root, None), (2.25, 0.9, root + 12, root)] if bar % 2 == 0 else \
                   [(0, 0.7, root, None), (0.75, 0.7, root, None), (2.0, 0.9, root, root + 12), (3.0, 0.9, root + 3 if bar % 4 == 1 else root - 2, root)]
            for beat, ln, m, sl in hits:
                s.hit('bass', bass808(m + 12, ln * s.beat, 6.0, None if sl is None else sl + 12), bar, beat, 0.75)
                s.kick(k, bar, beat, 0.9)
            for beat in (1, 3):
                s.hit('clap', cl, bar, beat, 0.85)
                s.hit('clap', sn, bar, beat, 0.35)
            for i in range(8):
                s.hit('hats', ch, bar, i / 2, 0.5 if i % 2 else 0.32, pan=0.25, human=0.15)
            if bar % 2 == 1:
                for i in range(6):
                    s.hit('hats', ch, bar, 3 + i / 6, 0.2 + i * 0.06, pan=-0.25 + i * 0.1)
            if sec == 'drop2':
                for beat in (0.5, 1.5, 2.5, 3.5):
                    s.hit('hats', oh, bar, beat, 0.3, pan=-0.3)
        elif sec == 'intro':
            for i in range(8):
                s.hit('hats', ch, bar, i / 2, 0.25, pan=0.25)
            if bar >= 2:
                s.hit('clap', cl, bar, 1, 0.4)
                s.hit('clap', cl, bar, 3, 0.4)
            if bar == 3:
                for i in range(8):
                    s.hit('clap', sn, bar, 2 + i / 4, 0.2 + i * 0.08)
        else:  # break: half time, low choir
            s.hit('clap', cl, bar, 2, 0.6)
            s.kick(k, bar, 0, 0.7)
            s.hit('bass', bass808(root + 12, s.beat * 3.5, 3.0), bar, 0, 0.45)
            if bar >= 22:
                for i in range(16 if bar == 23 else 8):
                    s.hit('clap', sn, bar, i * (0.25 if bar == 23 else 0.5), 0.2 + 0.03 * i)
        if bar % 2 == 0 and (sec in ('intro', 'break') or sec == 'drop2'):
            notes = {25: [49, 56, 61], 21: [49, 52, 57], 23: [51, 54, 59]}[roots[bar % 4] if bar % 4 != 0 else 25]
            if sec == 'break' and bar % 4 == 2:
                notes = [49, 52, 57]
            s.hit('choir', choir(notes, s.beat * 8, (420, 800, 2500) if bar % 4 == 0 else (600, 1050, 2400)), bar, 0,
                  0.3 if sec == 'drop2' else 0.55)
    for bar in (3, 23, 39):
        s.hit('fx', riser(s.beat * 4), bar, 0, 0.4)
    for bar in (4, 24):
        s.hit('fx', impact(), bar, 0, 0.6)
        s.hit('fx', crash(), bar, 0, 0.3)
    hissy = bp(noise(s.L), 1200, 9000) * 0.012  # tape hiss
    s.s('tape')[:s.L] += widen(hissy, 6, 0.8)
    s.stems['bell'] += reverb(s.stems['bell'], 1.6, 0.02, 5000, 500) * 0.4 + pingpong(s.stems['bell'], s.beat * 0.75, 0.35, 3, 3000) * 0.6
    s.stems['choir'] += reverb(s.stems['choir'], 3.0, 0.03, 4000) * 0.7
    s.stems['clap'] += reverb(s.stems['clap'], 1.2, 0.01, 6000, 400) * 0.4
    return s.master({'kick': 0.72, 'bass': 0.4, 'clap': 0.65, 'hats': 0.33, 'bell': 0.72, 'choir': 0.22, 'fx': 0.45, 'tape': 0.8},
                    {'bass': (0.45, 0.1), 'bell': (0.3, 0.18), 'choir': (0.6, 0.25)}, drive=1.7)


def race_industrial():
    """electro-industrial, E phrygian, 138 BPM, 44 bars: intro 4 / build 8 / drop 16 / break 4 / drop two 12"""
    s = Song(138, 44)
    k = sat(kick(210, 49, 0.17, 3.5, 0.6, 0.4) * 1.4, 2.0)
    sn = sat(snare(180, 0.12, 8000) * 1.3, 2.5)
    cl, ch, oh = clap(0.1), hat(0.012, 0.07), hat(0.09, 0.3)
    pipes = [anvil(410), anvil(287, 0.2), anvil(653, 0.07), anvil(196, 0.25)]
    base = 28  # E1
    seq_a = [0, 0, 12, 0, 1, 0, 12, 7, 0, 0, 13, 0, 1, 12, 3, 1]
    seq_b = [0, 12, 0, 0, 5, 0, 1, 0, 0, 12, 0, 8, 7, 0, 1, 13]
    for bar in range(44):
        sec = 'intro' if bar < 4 else 'build' if bar < 12 else 'drop' if bar < 28 else 'break' if bar < 32 else 'drop2'
        drop = sec in ('drop', 'drop2')
        if drop or sec == 'build' and bar >= 6:
            for b in range(4):
                if not (bar % 8 == 7 and b == 3):
                    s.kick(k, bar, b, 0.95)
        elif sec == 'build' or sec == 'intro' and bar >= 2:
            s.kick(k, bar, 0, 0.8)
            s.kick(k, bar, 2.5, 0.6)
        if drop:
            for beat in (1, 3):
                s.hit('snare', sn, bar, beat, 0.75)
                s.hit('snare', cl, bar, beat, 0.5)
            for b in range(4):
                s.hit('hats', oh, bar, b + 0.5, 0.45, pan=-0.2)
            for i in range(16):
                if i % 4 != 2:
                    s.hit('hats', ch, bar, i / 4, 0.3, pan=0.6 if i % 2 else -0.45, human=0.2)
            if bar % 8 == 7:
                for i in range(6):
                    s.hit('snare', sn, bar, 3 + i / 6, 0.35 + i * 0.1)
        elif sec != 'break':
            for i in range(8):
                s.hit('hats', ch, bar, i / 2, 0.3 if i % 2 else 0.18, pan=0.35)
        # machine-shop percussion
        pattern = [(0.75, 0), (1.5, 2), (2.75, 1), (3.5, 2)] if bar % 2 == 0 else [(0.5, 2), (1.75, 0), (2.25, 2), (3.0, 3), (3.75, 2)]
        for beat, i in pattern:
            g = 0.5 if drop else 0.35
            s.hit('metal', pipes[i], bar, beat, g, pan=(-0.6, 0.55, 0.75, -0.3)[i], human=0.2)
        # sequenced acid bass
        if sec != 'intro':
            seq = seq_b if (drop and bar % 4 >= 2) else seq_a
            if sec == 'build':
                cut = 160 + 70 * (bar - 4)
                env = 300 + 180 * (bar - 4)
            elif drop:
                cut = 420 + 260 * (1 + np.sin(bar * np.pi / 4))
                env = 2400
            else:
                cut, env = 200, 500
            for i in range(16):
                m = base + 12 + seq[i]
                s.hit('acid', synth_bass(m, s.beat * 0.23, cut, env * (1.4 if i % 4 == 2 else 1), 3.5, 3.5 if drop else 2.5),
                      bar, i / 4, 0.6 if i % 4 else 0.45)
            if drop:
                for b in range(4):
                    s.hit('sub', sub(base + (1 if bar % 8 >= 6 else 0), s.beat * 0.46, 2.5), bar, b + 0.5, 0.8)
        # stabs: distorted brass-like chord on the phrygian second
        if drop and bar % 2 == 1:
            notes = [52, 59, 64] if bar % 8 != 7 else [53, 60, 65]
            for beat in (1.5, 2.25, 3.5):
                x = pad(notes, s.beat * 0.3, 4500, 0.004, 0.08, 0.016, 5)
                s.hit('stab', stereo(fold(x * 1.4, 2.0, 0.1), 0.0) * np.array([1.0, 0.75]) if beat < 2 else fold(x * 1.4, 2.0, 0.1) * np.array([0.75, 1.0]), bar, beat, 0.4)
        if sec in ('intro', 'break'):
            if bar % 4 == 0:
                s.hit('pad', pad([40, 52, 53, 59], s.beat * 16, 900, 1.2, 1.0, 0.02), bar, 0, 0.6)
            s.hit('metal', anvil(98, 0.5), bar, 0, 0.6)
    theme = [(0, 76, 1.5), (1.5, 77, 0.5), (2, 76, 2), (4, 71, 1.5), (5.5, 72, 0.5), (6, 71, 2),
             (8, 76, 1.5), (9.5, 77, 0.5), (10, 79, 2), (12, 77, 2), (14, 76, 1), (15, 74, 1)]
    for start in (20, 32, 36):
        for beat, m, ln in theme:
            x = lead(m - 12, ln * s.beat, vib=6.5, cutoff=3800)
            s.hit('lead', fold(x * 1.5, 2.2, 0.15), start + int(beat // 4), beat % 4, 0.24)
    s.hit('fx', riser(s.beat * 8), 10, 0, 0.45)
    s.hit('fx', riser(s.beat * 8), 30, 0, 0.45)
    s.hit('fx', riser(s.beat * 4), 43, 0, 0.3)
    for bar in (12, 20, 32):
        s.hit('fx', crash(), bar, 0, 0.3)
    for bar in (12, 32):
        s.hit('fx', impact(), bar, 0, 0.7)
    s.stems['metal'] += reverb(s.stems['metal'], 1.9, 0.02, 8000, 300) * 0.45 + pingpong(s.stems['metal'], s.beat * 0.75, 0.3, 3, 5000) * 0.4
    s.stems['pad'] += reverb(s.stems['pad'], 3.0) * 0.6
    s.stems['acid'] += widen(s.stems['acid'].mean(axis=1), 12, 0.35) * 0.5
    s.stems['stab'] += reverb(s.stems['stab'], 1.3) * 0.55
    s.stems['lead'] += reverb(s.stems['lead'], 2.0) * 0.4 + pingpong(s.stems['lead'], s.beat * 0.75, 0.35, 4)
    s.stems['snare'] += reverb(s.stems['snare'], 0.8, 0.005, 7000, 350) * 0.45
    return s.master({'kick': 0.7, 'snare': 0.66, 'hats': 0.48, 'metal': 0.85, 'acid': 0.46, 'sub': 0.24, 'stab': 0.75, 'pad': 0.5, 'lead': 0.95, 'fx': 0.5},
                    {'acid': (0.6, 0.18), 'sub': (0.7, 0.15), 'stab': (0.4, 0.2), 'pad': (0.5, 0.25)}, drive=1.6)


# file name -> (kind, builder)
TRACKS = {
    'menu_synthwave': ('menu', menu),
    'garage_lofi': ('garage', garage),
    'race_dnb': ('race', race_dnb),
    'race_phonk': ('race', race_phonk),
    'race_industrial': ('race', race_industrial),
}
