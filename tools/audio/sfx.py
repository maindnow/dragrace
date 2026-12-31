"""NEON 402 – sound effects: layered noise, modal metal and low thumps (no samples, no plain beeps)."""
import numpy as np

from dsp import (SR, RNG, n_of, t_of, noise, lp, hp, bp, reson, sweep, saw, square, sine, perc, sat, fold,
                 modal, fit, stereo, widen, reverb, pingpong, add, limit, normalize, supersaw, adsr, hz)


def buf(sec):
    return np.zeros(n_of(sec))


def mix(sec, *layers):
    """layers: (signal, start_seconds, gain)"""
    out = buf(sec)
    for x, at, g in layers:
        add(out, x, n_of(at), g)
    return out


def thump(f0, f1, tau, sec=0.3, drive=2.0):
    t = t_of(sec)
    f = f1 + (f0 - f1) * np.exp(-t / 0.025)
    return sat(sine(f) * perc(sec, 0.0015, tau), drive)


def click(sec=0.012, lo=1500, hi=9000, tau=0.002):
    return bp(noise(sec), lo, hi) * perc(sec, 0.0001, tau)


def clank(base, sec=0.25, tau=0.05, ratios=(1.0, 2.32, 3.87, 5.43, 7.11)):
    return modal(sec, [(base * r * (1 + RNG.uniform(-0.02, 0.02)), tau / (1 + 0.35 * i), 1 / (1 + 0.45 * i))
                       for i, r in enumerate(ratios)])


def hiss(sec, lo, hi, attack, tau):
    return bp(noise(sec), lo, hi) * perc(sec, attack, tau)


def ui_tap(v):
    b = 2100 + 150 * v
    return mix(0.09, (click(0.01, 2500, 11000, 0.0012), 0, 1.0), (clank(b, 0.07, 0.012), 0.001, 0.25),
               (thump(260, 140, 0.012, 0.05), 0, 0.35))


def ui_back(v):
    return mix(0.12, (click(0.01, 900, 5000, 0.002), 0, 0.9), (clank(1250, 0.08, 0.014), 0.002, 0.2),
               (thump(190, 95, 0.02, 0.08), 0, 0.55), (click(0.01, 700, 4000, 0.0016), 0.038, 0.45))


def ui_deny(v):
    buzz = lp(fold(square(92, n_of(0.11)) + 0.6 * square(97.5, n_of(0.11)), 2.0), 1800)
    buzz *= fit(adsr(n_of(0.09), 0.003, 0.02, 0.8, 0.02), n_of(0.11))
    return mix(0.32, (buzz, 0, 0.6), (thump(140, 70, 0.04, 0.12), 0, 0.7), (buzz, 0.14, 0.55),
               (thump(130, 65, 0.04, 0.12), 0.14, 0.6), (click(), 0, 0.5), (click(), 0.14, 0.4))


def register_bell(base):
    return modal(0.8, [(base, 0.22, 1.0), (base * 2.01, 0.15, 0.5), (base * 2.74, 0.12, 0.35),
                       (base * 5.4, 0.05, 0.2)])


def coin(f):
    return modal(0.22, [(f, 0.05, 1.0), (f * 1.47, 0.04, 0.7), (f * 2.09, 0.03, 0.5), (f * 2.56, 0.02, 0.35)], 0.0008)


def ratchet(n, step, base=2400):
    out = buf(n * step + 0.1)
    for i in range(n):
        add(out, click(0.014, 1800, 9000, 0.0016), n_of(i * step), 0.9)
        add(out, clank(base * RNG.uniform(0.95, 1.05), 0.05, 0.008), n_of(i * step), 0.25)
    return out


def ui_buy(v):
    drawer = hiss(0.14, 500, 3500, 0.03, 0.05)
    return mix(1.0, (ratchet(5, 0.028), 0, 0.7), (drawer, 0.12, 0.5), (thump(170, 80, 0.04), 0.17, 0.8),
               (register_bell(1568), 0.19, 0.5), (coin(3150), 0.27, 0.3), (coin(3720), 0.33, 0.22))


def cash(v):
    out = buf(0.9)
    for i in range(14):  # notes flicking through a counter
        add(out, hiss(0.03, 2500, 9000, 0.003, 0.008), n_of(i * 0.028 + RNG.uniform(0, 0.004)), 0.55)
    for i in range(7):
        add(out, coin(RNG.uniform(2600, 4600)), n_of(0.36 + i * 0.047 + RNG.uniform(0, 0.012)), 0.45 * (1 - i * 0.08))
    add(out, thump(150, 90, 0.03), n_of(0.34), 0.5)
    return out


def horn(sec, f, bright=2600):
    """electric horn / relay driven tree tone: detuned reeds with mechanical rattle"""
    n = n_of(sec)
    x = saw(f, n) + 0.8 * saw(f * 1.006, n) + 0.5 * square(f * 1.498, n)
    x = fold(x * (1 + 0.25 * sine(58, n)), 1.3)
    x = reson(x, f * 2.02, 4) * 1.6 + lp(x, bright) * 0.7
    return x * fit(adsr(n_of(sec - 0.05), 0.004, 0.06, 0.75, 0.05), n)


def relay():
    return mix(0.08, (click(0.012, 1200, 7000, 0.0018), 0, 1), (clank(1650, 0.06, 0.012), 0.002, 0.3),
               (thump(220, 120, 0.012, 0.05), 0, 0.5))


def tree_amber(v):
    return mix(0.38, (relay(), 0, 0.9), (horn(0.2, 392, 2200), 0.006, 0.45), (thump(130, 65, 0.05, 0.2), 0.004, 0.5))


def tree_green(v):
    whoosh = sweep(noise(0.7), 500 + 6000 * np.linspace(0, 1, n_of(0.7)) ** 0.5, 1.2, 'bp') * perc(0.7, 0.05, 0.18)
    return mix(0.9, (relay(), 0, 1.0), (horn(0.55, 784, 4200), 0.006, 0.5), (horn(0.55, 392, 2400), 0.006, 0.3),
               (thump(120, 46, 0.16, 0.5, 2.5), 0, 0.9), (whoosh, 0.01, 0.8))


def tree_red(v):
    n = n_of(0.6)
    x = fold(square(148, n) + square(157, n) + 0.5 * saw(74, n), 2.5)
    x = lp(x * (0.75 + 0.25 * square(31, n)), 2400) * fit(adsr(n_of(0.52), 0.004, 0.05, 0.85, 0.08), n)
    return mix(0.75, (relay(), 0, 0.9), (x, 0.008, 0.55), (thump(110, 45, 0.15, 0.4), 0, 0.8))


def shift(v):
    """sequential gearbox: lever click, dog engagement clunk, driveline thud"""
    base = (640, 560, 710)[v]
    return mix(0.26, (click(0.01, 1800, 8000, 0.0015), 0, 0.55), (thump(160 - 8 * v, 62, 0.028, 0.16), 0.026, 0.9),
               (clank(base, 0.18, 0.028), 0.027, 0.45), (hiss(0.06, 300, 2200, 0.002, 0.012), 0.027, 0.8),
               (click(0.012, 900, 5000, 0.002), 0.052, 0.35))


def shift_perfect(v):
    air = sweep(noise(0.2), np.linspace(7500, 2200, n_of(0.2)), 1.4, 'bp') * perc(0.2, 0.004, 0.045)
    ring = modal(0.55, [(2380, 0.11, 1.0), (3570, 0.09, 0.6), (4760, 0.06, 0.4)], 0.0005)
    return mix(0.6, (shift(v), 0, 1.0), (click(0.008, 3000, 12000, 0.001), 0.026, 0.7), (air, 0.05, 0.85),
               (thump(105, 48, 0.07, 0.25), 0.028, 0.6), (ring, 0.03, 0.16))


def shift_bad(v):
    n = n_of(0.34)
    t = t_of(0.34)
    teeth = 92 + 40 * np.exp(-t / 0.1) + 8 * lp(noise(n), 60) * 6
    grind = fold(saw(teeth, n) * (0.55 + 0.45 * square(teeth * 0.5, n)) + 0.9 * noise(n), 2.6)
    grind = reson(grind, 1150, 5) + reson(grind, 2630, 7) + 0.6 * bp(grind, 300, 4000)
    grind *= fit(adsr(n_of(0.27), 0.006, 0.08, 0.7, 0.06), n)
    return mix(0.45, (grind, 0, 0.55), (thump(130, 55, 0.05, 0.2), 0.27, 0.9), (clank(480, 0.18, 0.04), 0.27, 0.45))


def flutter(sec, rate0, rate1, lo, hi):
    n = n_of(sec)
    q = np.linspace(0, 1, n)
    ph = np.cumsum(rate0 + (rate1 - rate0) * q) / SR % 1.0
    am = (1 - ph) ** 3 * (1 - q) ** 1.2
    return bp(noise(n), lo, hi) * am


def blowoff(v):
    pssh = sweep(noise(0.55), 5200 * np.exp(-t_of(0.55) / 0.35) + 900, 1.1, 'bp') * perc(0.55, 0.006, 0.13)
    return mix(0.7, (pssh, 0, 1.0), (hiss(0.3, 5000, 12000, 0.004, 0.06), 0, 0.35),
               (flutter(0.34, 34 + 3 * v, 17, 900, 4500), 0.1, 1.2), (thump(180, 90, 0.02, 0.08), 0, 0.3))


def bang(f0=150, tau=0.05):
    crack = hp(noise(0.05), 900) * perc(0.05, 0.0002, 0.006)
    body = fold(lp(noise(0.35), 1400) * perc(0.35, 0.0006, tau), 3)
    return mix(0.45, (crack, 0, 0.9), (body, 0, 0.8), (thump(f0, 48, tau * 1.4, 0.35, 3), 0, 1.0),
               (reson(noise(0.3), 420, 6) * perc(0.3, 0.001, 0.05), 0, 0.8))


def backfire(v):
    out = buf(0.75)
    add(out, bang(150 + 25 * v), 0, 1.0)
    t = 0.085 + 0.02 * v
    for i in range(3 + v):
        add(out, bang(220, 0.014), n_of(t), 0.55 * 0.8 ** i)
        t += RNG.uniform(0.038, 0.085)
    return out


def nitro_start(v):
    n = n_of(1.1)
    t = t_of(1.1)
    jet = sweep(noise(n), 600 + 4200 * (1 - np.exp(-t / 0.12)), 0.9, 'bp') * perc(1.1, 0.03, 0.34)
    rush = hp(noise(n), 4000) * perc(1.1, 0.02, 0.22)
    spool = sine(180 + 900 * (1 - np.exp(-t / 0.3))) * perc(1.1, 0.1, 0.3)
    return mix(1.2, (click(0.012, 1500, 8000, 0.002), 0, 0.8), (clank(890, 0.12, 0.02), 0, 0.3),
               (thump(95, 38, 0.2, 0.6, 2.5), 0.03, 1.0), (jet, 0.025, 1.5), (rush, 0.025, 0.45), (spool, 0.03, 0.12))


def brass(midi, sec, bright=3800):
    n = n_of(sec)
    x = supersaw(hz(midi), n, 7, 0.011).mean(axis=1) + 0.4 * square(hz(midi - 12), n)
    x = sweep(x, 500 + bright * np.exp(-t_of(sec) / (sec * 0.4)), 1.1)
    return x * fit(adsr(n_of(sec * 0.75), 0.008, sec * 0.3, 0.6, sec * 0.25), n)


def cymbal(sec, tau):
    n = n_of(sec)
    metal = sum(square(f, n) for f in (3120, 4170, 5290, 6650, 8010))
    return hp(noise(n) + 0.25 * metal, 3500) * perc(sec, 0.001, tau)


def snare():
    return mix(0.22, (hiss(0.2, 900, 9000, 0.001, 0.05), 0, 1.0), (thump(230, 170, 0.04, 0.15), 0, 0.7))


def win(v):
    out = buf(2.4)
    for m, at, ln in [(57, 0.0, 0.18), (60, 0.16, 0.18), (64, 0.32, 0.18), (69, 0.5, 1.4)]:
        add(out, brass(m, ln), n_of(at), 0.55)
        add(out, brass(m + 12, ln, 5000), n_of(at), 0.2)
    for m in (57, 61, 64):
        add(out, brass(m, 1.4, 3000), n_of(0.5), 0.3)
    add(out, thump(120, 42, 0.3, 0.8, 2.5), n_of(0.5), 1.0)
    add(out, cymbal(1.6, 0.45), n_of(0.5), 0.45)
    for i in range(3):
        add(out, snare(), n_of(0.02 + i * 0.16), 0.35)
    return out


def lose(v):
    out = buf(2.0)
    for m, at, ln in [(56, 0.0, 0.34), (53, 0.3, 0.34), (49, 0.62, 1.2)]:
        add(out, lp(brass(m, ln, 1400), 2200), n_of(at), 0.6)
        add(out, lp(brass(m - 12, ln, 900), 900), n_of(at), 0.45)
    drop = sine(32 + 90 * np.exp(-t_of(1.2) / 0.3)) * perc(1.2, 0.005, 0.45)
    add(out, sat(drop, 2), n_of(0.62), 0.9)
    add(out, thump(100, 40, 0.15, 0.4), 0, 0.8)
    add(out, cymbal(1.0, 0.2)[::-1], 0, 0.12)
    return out


def level_up(v):
    n = n_of(0.55)
    riser = sweep(noise(n), np.geomspace(400, 9000, n), 2.0, 'bp') * np.linspace(0, 1, n) ** 2
    riser[-n_of(0.01):] *= np.linspace(1, 0, n_of(0.01))
    out = buf(2.2)
    add(out, riser, 0, 1.3)
    for i, m in enumerate((64, 69, 73, 76, 81)):
        add(out, brass(m, 0.16 if i < 4 else 1.2, 6000), n_of(0.17 + i * 0.095), 0.4)
    for m in (57, 64, 69):
        add(out, brass(m, 1.3), n_of(0.55), 0.3)
    add(out, thump(130, 40, 0.3, 0.9, 3), n_of(0.55), 1.0)
    add(out, cymbal(1.5, 0.4), n_of(0.55), 0.5)
    add(out, ratchet(6, 0.04, 3000), n_of(0.0), 0.35)
    return out


def spray(v):
    n = n_of(0.85)
    env = fit(adsr(n_of(0.55), 0.02, 0.1, 0.8, 0.09), n)
    wob = 1 + 0.12 * lp(noise(n), 18) * 8
    jet = (bp(noise(n), 2800, 11000) + 0.5 * reson(noise(n), 3600, 3)) * env * wob
    out = buf(1.05)
    for i, at in enumerate((0.0, 0.085, 0.165)):  # mixing ball rattle
        add(out, clank(1900 + 130 * i, 0.07, 0.012), n_of(at), 0.45)
        add(out, click(0.008, 1500, 7000, 0.001), n_of(at), 0.6)
    add(out, click(), n_of(0.24), 0.7)
    add(out, jet, n_of(0.25), 0.8)
    return out


def wrench(v):
    out = buf(0.95)
    add(out, ratchet(7, 0.046 - 0.004 * v, 2100 + 200 * v), 0, 0.8)
    add(out, ratchet(5, 0.038, 2300), n_of(0.4), 0.7)
    add(out, clank(720 + 60 * v, 0.35, 0.1), n_of(0.66), 0.6)
    add(out, clank(1830, 0.2, 0.05), n_of(0.67), 0.3)
    add(out, thump(180, 90, 0.03), n_of(0.66), 0.6)
    return out


def crowd(v):
    sec = 3.2
    n = n_of(sec)
    t = t_of(sec)
    swell = np.minimum(1, t / 0.5) * np.minimum(1, (sec - t) / 1.3)
    out = np.zeros((n, 2))
    for i in range(46):  # individual voices: formant filtered sawtooth shouts
        start, ln = RNG.uniform(0, 2.2), RNG.uniform(0.3, 0.9)
        m = n_of(ln)
        f0 = RNG.uniform(130, 420) * (1 + 0.18 * np.sin(np.linspace(0, np.pi, m))) * (1 + 0.01 * lp(noise(m), 30) * 5)
        x = saw(f0, m) + 0.6 * noise(m)
        x = reson(x, RNG.uniform(600, 900), 4) + 0.7 * reson(x, RNG.uniform(1100, 1700), 6)
        x *= np.sin(np.linspace(0, np.pi, m)) ** 0.7
        add(out, stereo(x, RNG.uniform(-0.9, 0.9)), n_of(start), 0.16)
    for c in range(2):
        bed = bp(noise(n), 350, 2800) * (0.8 + 0.2 * lp(noise(n), 6) * 14)
        out[:, c] += bed * 0.5
    for _ in range(3):  # whistles
        m = n_of(RNG.uniform(0.25, 0.5))
        f = RNG.uniform(2100, 2900) * (1 + 0.14 * np.sin(np.linspace(0, np.pi * 1.6, m)))
        x = (sine(f) + 0.3 * bp(noise(m), 2000, 3500)) * np.sin(np.linspace(0, np.pi, m))
        add(out, stereo(x, RNG.uniform(-0.8, 0.8)), n_of(RNG.uniform(0.4, 2.0)), 0.09)
    for i in range(110):  # claps
        add(out, stereo(hiss(0.03, 900, 5000, 0.0005, 0.006), RNG.uniform(-1, 1)), n_of(RNG.uniform(0, 2.7)), 0.22)
    out *= swell[:, None]
    return out + 0.25 * reverb(out, 1.1)


# name: (builder, variants, peak dBFS, room send)
SFX = {
    'uiTap': (ui_tap, 2, -9, 0.0), 'uiBack': (ui_back, 1, -9, 0.0), 'uiBuy': (ui_buy, 1, -4, 0.12),
    'uiDeny': (ui_deny, 1, -7, 0.05), 'treeAmber': (tree_amber, 1, -5, 0.15), 'treeGreen': (tree_green, 1, -2, 0.18),
    'treeRed': (tree_red, 1, -4, 0.15), 'shift': (shift, 3, -5, 0.05), 'shiftPerfect': (shift_perfect, 2, -3, 0.1),
    'shiftBad': (shift_bad, 1, -4, 0.05), 'blowoff': (blowoff, 2, -5, 0.08), 'backfire': (backfire, 3, -2, 0.14),
    'nitroStart': (nitro_start, 1, -3, 0.1), 'win': (win, 1, -2, 0.22), 'lose': (lose, 1, -4, 0.25),
    'cash': (cash, 1, -5, 0.08), 'levelUp': (level_up, 1, -2, 0.22), 'spray': (spray, 1, -7, 0.08),
    'wrench': (wrench, 2, -5, 0.14), 'crowd': (crowd, 1, -6, 0.0),
}


def render(name, v):
    fn, _, peak, room = SFX[name]
    x = fn(v)
    if x.ndim == 1:
        wet = room > 0
        if wet:
            x = np.concatenate([x, np.zeros(n_of(0.35))])
            x = stereo(x) + reverb(x, 0.55, 0.006, 7000, 300) * room * 1.6
        else:
            x = x[:, None]
    x = hp(x, 35)
    x = normalize(x, peak + 3)
    x = limit(x if x.shape[1] == 2 else x[:, 0], peak, 0.0015)
    if x.ndim == 1:
        x = x[:, None]
    # trim silence at the end, short fades
    live = np.nonzero(np.max(np.abs(x), axis=1) > 10 ** (-55 / 20))[0]
    end = min(len(x), (live[-1] if len(live) else 0) + n_of(0.02))
    x = x[:end].copy()
    f = min(len(x), n_of(0.01))
    x[-f:] *= np.linspace(1, 0, f)[:, None]
    return x
