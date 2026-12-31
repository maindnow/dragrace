#!/usr/bin/env python3
"""Measure ACE-Step takes, pick one per track, cut a bar-exact seamless loop, master and encode it.

usage: post.py analyze <raw_dir>            table + <raw_dir>/metrics.json
       post.py build <raw_dir> [id ...]     best take per track (or the named ids) -> public/assets/audio/music
needs numpy, scipy, ffmpeg (same as ../build.py).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import dsp  # noqa: E402

SR = dsp.SR
OUT = HERE.parents[2] / 'public' / 'assets' / 'audio'
PAD = 0.5          # periodic extension on both ends, as in ../build.py
HOP, WIN = 480, 2048
FPS = SR / HOP
TARGET_LUFS, MAX_TP, KBPS = -14.0, -1.5, 128
FILES = {'menu': ('menu', 'menu_synthwave'), 'garage': ('garage', 'garage_lofi'), 'race_dnb': ('race', 'race_dnb'),
         'race_phonk': ('race', 'race_phonk'), 'race_industrial': ('race', 'race_industrial')}
BANDS = {'sub': (20, 60), 'bass': (60, 250), 'mid': (250, 2000), 'high': (2000, 8000), 'air': (8000, 18000)}


def load(path):
    sr, x = wavfile.read(path)
    assert sr == SR and x.ndim == 2
    return x.astype(np.float64)


def spectro(x):
    f, _, z = signal.stft(x.mean(axis=1), SR, nperseg=WIN, noverlap=WIN - HOP, boundary='zeros', padded=True)
    return f, np.abs(z)


def onsets(f, mag):
    log = np.log1p(60 * mag)
    flux = np.maximum(0, np.diff(log, axis=1, prepend=log[:, :1]))
    env = flux.mean(axis=0) + flux[f < 150].mean(axis=0)
    env -= np.convolve(env, np.ones(int(FPS)) / int(FPS), 'same')
    return np.maximum(0, env)


def grid(env, bpm, lo=0.0, hi=None):
    """best (score, bpm, phase in seconds) of a beat comb over env[lo:hi]"""
    hi = len(env) / FPS if hi is None else hi
    t = np.arange(len(env)) / FPS
    best = (-1.0, bpm, 0.0)
    for b in np.arange(bpm - 4, bpm + 4.001, 0.05):
        beat = 60 / b
        for ph in np.arange(0, beat, 0.01):
            k = np.arange(np.ceil((lo - ph) / beat), (hi - ph) // beat)
            s = np.interp(ph + k * beat, t, env).mean()
            if s > best[0]:
                best = (float(s), float(b), float(ph))
    return best


def stability(env, bpm, phase):
    """per 12 s window: how far the local beat grid sits from the global one (ms)"""
    beat = 60 / bpm
    t = np.arange(len(env)) / FPS
    offs = []
    for a in np.arange(4, len(env) / FPS - 16, 6):
        k = np.arange(np.ceil((a - phase) / beat), (a + 12 - phase) // beat)
        cand = np.arange(-0.25, 0.25, 0.005) * beat * 2
        cand = cand[np.abs(cand) <= beat / 4]
        scores = [np.interp(phase + k * beat + d, t, env).mean() for d in cand]
        offs.append(cand[int(np.argmax(scores))] * 1000)
    return float(np.median(np.abs(offs))), float(np.percentile(np.abs(offs), 90))


def measure(path, bpm):
    x = load(path)
    f, mag = spectro(x)
    env = onsets(f, mag)
    score, fit, phase = grid(env, bpm)
    off, off90 = stability(env, fit, phase)
    power = (mag ** 2).sum(axis=1)
    bands = {k: 10 * np.log10(power[(f >= a) & (f < b)].sum() / power.sum() + 1e-12) for k, (a, b) in BANDS.items()}
    n = int(0.4 * SR)
    rms = np.array([20 * np.log10(np.sqrt(np.mean(x[i:i + n] ** 2)) + 1e-9) for i in range(0, len(x) - n, n // 2)])
    core = rms[int(8 / 0.2):-int(10 / 0.2)]
    high = mag[(f > 4000) & (f < 16000)] + 1e-7
    flat = float(np.median(np.exp(np.log(high).mean(axis=0)) / high.mean(axis=0)))
    mono = x.mean(axis=1)
    d2 = np.abs(np.diff(mono, 2))
    local = np.sqrt(signal.fftconvolve(d2 ** 2, np.ones(960) / 960, 'same').clip(0)) + 1e-4
    peak = np.abs(x).max()
    return dict(
        bpm=round(fit, 2), pulse=round(score / (env.mean() + 1e-9), 2), drift_ms=round(off, 1),
        drift90_ms=round(off90, 1), lufs=round(dsp.lufs(x), 1), peak=round(20 * np.log10(peak), 2),
        clipped=int((np.abs(x) > 0.999).sum()), quiet=round(float((core < np.median(core) - 15).mean()), 3),
        level_std=round(float(core.std()), 1), flatness=round(flat, 3), clicks=int((d2 / local > 14).sum()),
        width=round(float(np.std(x[:, 0] - x[:, 1]) / (np.std(x[:, 0] + x[:, 1]) + 1e-9)), 2),
        **{k: round(float(v), 1) for k, v in bands.items()})


def rank(m, target):
    """lower is better; only technical faults and grid quality – taste cannot be measured"""
    return (abs(m['bpm'] - target) * 0.5 + m['drift_ms'] / 15 + m['drift90_ms'] / 40 - m['pulse']
            + m['quiet'] * 20 + m['clipped'] / 200 + m['clicks'] / 100 + max(0, m['level_std'] - 3) * 0.4
            + max(0, -20 - m['high']) * 0.15 + max(0, -30 - m['air']) * 0.08 + m['flatness'] * 2)


def jobs():
    return {j['id']: j for j in json.loads((HERE / 'jobs.json').read_text())}


def analyze(raw):
    path = raw / 'metrics.json'
    out = json.loads(path.read_text()) if path.exists() else {}
    for i, j in jobs().items():
        if i in out or not (raw / f'{i}.wav').exists():
            continue
        out[i] = measure(raw / f'{i}.wav', j['bpm'])
        out[i]['rank'] = round(rank(out[i], j['bpm']), 2)
    path.write_text(json.dumps(out, indent=1) + '\n')
    for i in sorted(out):
        print(f'{i:22s}', ' '.join(f'{k}={v}' for k, v in out[i].items()))
    return out


# ───────────── loop ─────────────
def features(f, mag, a, b):
    """level-independent timbre + harmony of the seconds a..b, as a fixed grid of 16 slices"""
    edges = np.geomspace(40, 16000, 25)
    fb = np.stack([mag[(f >= lo) & (f < hi)].sum(axis=0) for lo, hi in zip(edges[:-1], edges[1:])])
    seg = np.log1p(10 * fb[:, int(a * FPS):int(b * FPS)])
    cut = np.linspace(0, seg.shape[1], 17).astype(int)
    v = np.stack([seg[:, i:max(j, i + 1)].mean(axis=1) for i, j in zip(cut[:-1], cut[1:])], axis=1).ravel()
    v -= v.mean()
    return v / (np.linalg.norm(v) + 1e-9)


def downbeat(f, mag, env, bpm, phase):
    """which of the four beat phases carries the bar lines: strongest low onsets and timbre changes"""
    beat = 60 / bpm
    t = np.arange(len(env)) / FPS
    dur = len(env) / FPS
    scores = []
    for k in range(4):
        s = 0.0
        for p in np.arange(phase + (k + 4) * beat, dur - 3 * beat, 4 * beat):
            change = 1 - float(features(f, mag, p - 2 * beat, p) @ features(f, mag, p, p + 2 * beat))
            s += np.interp(p, t, env) / (env.mean() + 1e-9) + 4 * change
        scores.append(s)
    return phase + int(np.argmax(scores)) * beat


def find_loop(x, bpm):
    f, mag = spectro(x)
    env = onsets(f, mag)
    _, bpm, phase = grid(env, bpm)
    bar = 240 / bpm
    first = downbeat(f, mag, env, bpm, phase) % bar
    bars = np.arange(first, len(x) / SR - bar, bar)
    level = np.array([20 * np.log10(np.sqrt(np.mean(x[int(a * SR):int((a + bar) * SR)] ** 2)) + 1e-9) for a in bars])
    ref = np.median(level)
    best = None
    for i in range(int(np.searchsorted(bars, 7.0)), len(bars)):
        for n in range(2, len(bars) - i + 1):
            length = n * bar
            if not 75 <= length <= 100 or bars[i] + length > len(x) / SR - 0.3:
                continue
            a, b = bars[i], bars[i] + length
            sim = features(f, mag, a - bar, a) @ features(f, mag, b - bar, b)
            if b + bar <= len(x) / SR:
                sim = (sim + features(f, mag, a, a + bar) @ features(f, mag, b, b + bar)) / 2
            inside = level[i:i + n]
            score = (float(sim) + (0.15 if n % 8 == 0 else 0.08 if n % 4 == 0 else 0)
                     - 0.04 * np.maximum(0, ref - 6 - inside).sum() - 0.02 * abs(level[i + n - 1] - level[i - 1])
                     + 0.001 * length)
            if best is None or score > best[0]:
                best = (score, a, n, float(sim))
    _, a, n, sim = best
    return a, n, bpm, sim


def cut_loop(x, bpm):
    a, bars, bpm, sim = find_loop(x, bpm)
    beat = 60 / bpm
    s = int(round(a * SR))
    fade = min(int(beat * SR), s)
    s = max(s - int(0.012 * SR), fade)          # cut just ahead of the transient
    length = int(round(bars * 4 * beat * SR))
    # align the end with the start by cross-correlation (±15 ms)
    mono = x.mean(axis=1)
    head = mono[s - fade:s]
    lags = np.arange(-int(0.015 * SR), int(0.015 * SR) + 1, 4)
    lags = lags[s + length + lags <= len(x)]
    corr = [float(head @ mono[s + length + d - fade:s + length + d]) for d in lags]
    length += int(lags[int(np.argmax(corr))])
    loop = x[s:s + length].copy()
    tail, lead = loop[-fade:], x[s - fade:s]
    rho = float(np.clip((tail * lead).sum() / (np.linalg.norm(tail) * np.linalg.norm(lead) + 1e-12), 0, 1))
    w = np.linspace(0, 1, fade)[:, None]
    g = np.sqrt((1 - w) ** 2 + w ** 2 + 2 * rho * w * (1 - w))   # constant power for any correlation
    loop[-fade:] = (tail * (1 - w) + lead * w) / g
    return loop, dict(start_s=round(s / SR, 3), bars=bars, bpm=round(bpm, 2), length_s=round(length / SR, 3),
                      similarity=round(sim, 3), correlation=round(rho, 2))


# ───────────── master ─────────────
def ebur128(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True, check=True).stderr
    tail = r[r.rindex('Summary:'):]
    return (float(re.search(r'I:\s+(-?[\d.]+) LUFS', tail)[1]), float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', tail)[1]))


def encode(x, path):
    """like dsp.encode, but constrained VBR: plain VBR lands near 160 kbps on this material"""
    wav = path.with_suffix('.tmp.wav')
    wavfile.write(wav, SR, x.astype(np.float32))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-c:a', 'libopus', '-b:a', f'{KBPS}k',
                    '-vbr', 'constrained', '-map_metadata', '-1', '-fflags', '+bitexact', str(path)], check=True)
    wav.unlink()


def master(loop, path):
    """circular processing, so the loop stays seamless; returns (loudness, true peak) of the decoded loop"""
    pre, post, pad = dsp.n_of(2.0), dsp.n_of(0.5), dsp.n_of(PAD)
    m = np.concatenate([loop[-pre:], loop, loop[:post]])
    m = dsp.hp(m, 28)
    m *= 10 ** ((TARGET_LUFS - dsp.lufs(m[pre:-post])) / 20)
    gain, ceiling = 1.0, -2.0
    for _ in range(6):
        y = dsp.limit(m * gain, ceiling, 0.003)[pre:pre + len(loop)]
        encode(np.concatenate([y[-pad:], y, y[:pad]]), path)
        z = dsp.decode(path)[pad:pad + len(loop)]
        with_wav = path.with_suffix('.check.wav')
        wavfile.write(with_wav, SR, z.astype(np.float32))
        lufs, tp = ebur128(with_wav)
        with_wav.unlink()
        if abs(lufs - TARGET_LUFS) <= 0.2 and tp <= MAX_TP:
            break
        gain *= 10 ** ((TARGET_LUFS - lufs) / 20)
        if tp > MAX_TP:
            ceiling -= tp - MAX_TP + 0.1
    assert tp <= MAX_TP, (path, tp)
    return lufs, tp


def seam(path, start, end):
    """sample step at the loop jump, relative to the steps around it (1 = indistinguishable)"""
    y = dsp.decode(path)
    a, b = int(round(start * SR)), int(round(end * SR))
    joined = np.concatenate([y[b - 4800:b], y[a:a + 4800]]).mean(axis=1)
    d = np.abs(np.diff(joined))
    return float(d[4798:4801].max() / (np.percentile(d, 99.5) + 1e-9))


def build(raw, ids):
    metrics = analyze(raw)
    manifest_path = OUT / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    chosen = {}
    for track in FILES:
        takes = [i for i in metrics if i.rsplit('_', 1)[0] == track]
        forced = [i for i in ids if i in takes]
        if takes:
            chosen[track] = forced[0] if forced else min(takes, key=lambda i: metrics[i]['rank'])
    report = {}
    for track, take in chosen.items():
        kind, name = FILES[track]
        f = f'music/{name}.ogg'
        loop, info = cut_loop(load(raw / f'{take}.wav'), jobs()[take]['bpm'])
        lufs, tp = master(loop, OUT / f)
        end = round(PAD + len(loop) / SR, 6)
        entry = {'file': f, 'loopStart': PAD, 'loopEnd': end}
        others = [e for e in manifest['music'].get(kind, []) if (e if isinstance(e, str) else e['file']) != f]
        manifest['music'][kind] = sorted(others + [entry], key=lambda e: e if isinstance(e, str) else e['file'])
        report[track] = dict(take=take, **info, lufs=lufs, true_peak=tp, seam=round(seam(OUT / f, PAD, end), 2),
                             bytes=(OUT / f).stat().st_size)
        print(track, report[track])
    manifest_path.write_text(json.dumps(manifest, indent=1) + '\n')
    (HERE / 'report.json').write_text(json.dumps(report, indent=1) + '\n')
    total = sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
    print(f'total audio in public {total / 1e6:.2f} MB')


if __name__ == '__main__':
    cmd, raw = sys.argv[1], Path(sys.argv[2])
    analyze(raw) if cmd == 'analyze' else build(raw, sys.argv[3:])
