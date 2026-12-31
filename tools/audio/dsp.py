"""NEON 402 – small numpy/scipy synthesis and mixing toolkit (all own work, deterministic)."""
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d

SR = 48000
RNG = np.random.default_rng(402)


def n_of(sec):
    return int(round(sec * SR))


def t_of(sec):
    return np.arange(n_of(sec)) / SR


def noise(sec_or_n):
    n = sec_or_n if isinstance(sec_or_n, (int, np.integer)) else n_of(sec_or_n)
    return RNG.uniform(-1, 1, n)


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


# ---------------------------------------------------------------- filters
def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, min(f, SR * 0.45), 'low', fs=SR, output='sos'), x, axis=0)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, 'high', fs=SR, output='sos'), x, axis=0)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, min(hi, SR * 0.45)], 'band', fs=SR, output='sos'), x, axis=0)


def reson(x, f, q):
    b, a = signal.iirpeak(min(f, SR * 0.45), q, fs=SR)
    return signal.lfilter(b, a, x, axis=0)


def _rbj(kind, f, q, gain_db=0.0):
    w = 2 * np.pi * min(max(f, 10), SR * 0.45) / SR
    c, al = np.cos(w), np.sin(w) / (2 * q)
    a = 10 ** (gain_db / 40)
    if kind == 'lp':
        b, den = [(1 - c) / 2, 1 - c, (1 - c) / 2], [1 + al, -2 * c, 1 - al]
    elif kind == 'peak':
        b, den = [1 + al * a, -2 * c, 1 - al * a], [1 + al / a, -2 * c, 1 - al / a]
    elif kind == 'bp':
        b, den = [al, 0, -al], [1 + al, -2 * c, 1 - al]
    else:
        raise ValueError(kind)
    b, den = np.array(b), np.array(den)
    return b / den[0], den / den[0]


def peak_eq(x, f, q, gain_db):
    b, a = _rbj('peak', f, q, gain_db)
    return signal.lfilter(b, a, x, axis=0)


def sweep(x, freqs, q=0.8, kind='lp', block=64):
    """time-varying resonant filter; freqs is an array as long as x"""
    y = np.empty_like(x)
    zi = np.zeros(2) if x.ndim == 1 else np.zeros((2, x.shape[1]))
    for i in range(0, len(x), block):
        b, a = _rbj(kind, float(freqs[i]), q)
        y[i:i + block], zi = signal.lfilter(b, a, x[i:i + block], axis=0, zi=zi)
    return y


# ---------------------------------------------------------------- oscillators
def phase_of(freq, n=None, start=0.0):
    f = np.full(n, float(freq)) if np.isscalar(freq) else freq
    return (start + np.cumsum(f) / SR) % 1.0, f / SR


def _blep(p, dt):
    out = np.zeros_like(p)
    m = p < dt
    x = p[m] / dt[m]
    out[m] = x + x - x * x - 1
    m = p > 1 - dt
    x = (p[m] - 1) / dt[m]
    out[m] = x * x + x + x + 1
    return out


def saw(freq, n=None, start=0.0):
    p, dt = phase_of(freq, n, start)
    return 2 * p - 1 - _blep(p, dt)


def square(freq, n=None, pw=0.5, start=0.0):
    p, dt = phase_of(freq, n, start)
    return np.where(p < pw, 1.0, -1.0) + _blep(p, dt) - _blep((p - pw) % 1.0, dt)


def sine(freq, n=None, start=0.0):
    p, _ = phase_of(freq, n, start)
    return np.sin(2 * np.pi * p)


def supersaw(freq, n, voices=7, detune=0.012, width=1.0):
    """stereo detuned saw stack"""
    out = np.zeros((n, 2))
    for i in range(voices):
        k = 0 if voices == 1 else i / (voices - 1) * 2 - 1
        f = freq * (1 + detune * k)
        pan = 0.5 + 0.5 * width * (k if i % 2 else -k)
        v = saw(f, n, RNG.random())
        out[:, 0] += v * np.cos(pan * np.pi / 2)
        out[:, 1] += v * np.sin(pan * np.pi / 2)
    return out / np.sqrt(voices)


# ---------------------------------------------------------------- envelopes and shaping
def adsr(n, a, d, s, r):
    """n = gate length in samples; returns n + release samples"""
    na, nd, nr = max(1, n_of(a)), max(1, n_of(d)), max(1, n_of(r))
    env = np.full(n, float(s))
    head = np.concatenate([np.linspace(0, 1, na, endpoint=False), s + (1 - s) * np.exp(-4 * np.arange(nd) / nd)])
    env[:min(n, len(head))] = head[:n]
    rel = env[-1] * np.exp(-5 * np.arange(nr) / nr) * np.linspace(1, 0, nr)
    return np.concatenate([env, rel])


def perc(sec, attack, tau):
    t = t_of(sec)
    return np.minimum(1, t / max(attack, 1e-5)) * np.exp(-t / tau) * np.minimum(1, (sec - t) / 0.004)


def sat(x, drive):
    return np.tanh(x * drive) / np.tanh(drive)


def fold(x, drive, asym=0.15):
    return np.tanh(drive * (x + asym * x * x))


def modal(sec, partials, strike=0.002):
    """struck metal: [(freq, decay_seconds, amp)]"""
    t = t_of(sec)
    out = np.zeros_like(t)
    for f, tau, amp in partials:
        out += amp * np.sin(2 * np.pi * f * t + RNG.random() * 6.28) * np.exp(-t / tau)
    ex = n_of(strike)
    out[:ex] += noise(ex) * np.linspace(1, 0, ex) * 0.6
    return out * np.minimum(1, t / 0.0004) * np.minimum(1, (sec - t) / 0.004)


# ---------------------------------------------------------------- stereo and space
def stereo(x, pan=0.0, gain=1.0):
    if x.ndim == 2:
        return x * gain
    a = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=1) * gain * np.sqrt(2) * 0.707


def widen(x, ms=11.0, amount=0.5):
    """mono to stereo by complementary short delay (mono compatible)"""
    d = n_of(ms / 1000)
    y = np.concatenate([np.zeros(d), x[:-d]]) * amount
    y = hp(y, 220)
    return np.stack([x + y, x - y], axis=1)


def reverb_ir(rt, pre=0.012, damp=6000, low=250):
    n = n_of(rt)
    ir = np.stack([noise(n), noise(n)], axis=1)
    ir *= np.exp(-6.9 * np.arange(n) / n)[:, None]
    ir = hp(lp(ir, damp), low)
    ir = np.concatenate([np.zeros((n_of(pre), 2)), ir])
    return ir / np.sqrt(np.sum(ir ** 2, axis=0, keepdims=True))


def reverb(x, rt=1.6, pre=0.015, damp=6000, low=250):
    x = stereo(x) if x.ndim == 1 else x
    ir = reverb_ir(rt, pre, damp, low)
    return np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], axis=1)


def pingpong(x, time, fb=0.4, taps=5, damp=4000):
    x = stereo(x) if x.ndim == 1 else x
    out = np.zeros_like(x)
    cur = x.mean(axis=1)
    d = n_of(time)
    for k in range(1, taps + 1):
        cur = lp(cur, damp) * fb
        off = d * k
        if off >= len(x):
            break
        out[off:, k % 2] += cur[:len(x) - off]
    return out


def add(buf, x, at, gain=1.0):
    """mix x into buf at sample index; anything past the end is dropped"""
    if at >= len(buf):
        return
    if at < 0:
        x, at = x[-at:], 0
    m = min(len(x), len(buf) - at)
    if buf.ndim == 2 and x.ndim == 1:
        buf[at:at + m] += (x[:m] * gain)[:, None]
    else:
        buf[at:at + m] += x[:m] * gain


# ---------------------------------------------------------------- loudness, limiting, files
def lufs(x):
    """ITU-R BS.1770 integrated loudness (48 kHz)"""
    x = x if x.ndim == 2 else x[:, None]
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285],
                       [1.0, -1.69065929318241, 0.73248077421585], x, axis=0)
    y = signal.lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], y, axis=0)
    block, hop = n_of(0.4), n_of(0.1)
    if len(y) < block:
        block = len(y)
    p = np.array([np.sum(np.mean(y[i:i + block] ** 2, axis=0)) for i in range(0, len(y) - block + 1, hop)])
    l = -0.691 + 10 * np.log10(p + 1e-20)
    p = p[l > -70]
    if not len(p):
        return -120.0
    gate = -0.691 + 10 * np.log10(p.mean()) - 10
    p = p[-0.691 + 10 * np.log10(p) > gate]
    return float(-0.691 + 10 * np.log10(p.mean()))


def limit(x, ceiling_db=-1.5, look=0.004, wrap=False):
    ceil = 10 ** (ceiling_db / 20)
    peak = np.max(np.abs(x), axis=1) if x.ndim == 2 else np.abs(x)
    w = n_of(look) * 2 + 1
    mode = 'wrap' if wrap else 'nearest'
    env = maximum_filter1d(peak, size=w * 3, mode=mode)
    g = np.minimum(1, ceil / np.maximum(env, 1e-9))
    g = uniform_filter1d(g, size=w, mode=mode)
    y = x * (g[:, None] if x.ndim == 2 else g)
    return np.clip(y, -ceil, ceil)


def glue(x, thresh_db=-16, ratio=2.0, win=0.03):
    """gentle RMS bus compressor, circular so loops stay seamless"""
    mono = x.mean(axis=1) if x.ndim == 2 else x
    rms = np.sqrt(uniform_filter1d(mono ** 2, size=n_of(win), mode='wrap') + 1e-12)
    over = np.maximum(0, 20 * np.log10(rms) - thresh_db)
    g = 10 ** (-over * (1 - 1 / ratio) / 20)
    g = uniform_filter1d(g, size=n_of(0.08), mode='wrap')
    return x * (g[:, None] if x.ndim == 2 else g)


def normalize(x, peak_db=-1.0):
    m = np.max(np.abs(x))
    return x * (10 ** (peak_db / 20) / m) if m > 0 else x


def encode(x, path, kbps):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix='.wav') as f:
        wavfile.write(f.name, SR, x.astype(np.float32))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f.name, '-c:a', 'libopus',
                        '-b:a', f'{kbps}k', '-vbr', 'on', '-map_metadata', '-1', '-fflags', '+bitexact', str(path)], check=True)
    return path.stat().st_size


def decode(path):
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', str(path), '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'],
                       check=True, capture_output=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)


def fit(x, n):
    """crop or zero-pad to n samples"""
    return x[:n] if len(x) >= n else np.concatenate([x, np.zeros((n - len(x),) + x.shape[1:])])
