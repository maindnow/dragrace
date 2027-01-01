"""vexhammer: tuning parts. Names in src/sim/styling.ts"""
import numpy as np
from neon.parts import Surf, blower, wheelie_bars
from panel.car import *
from panel.tuning import *


def tuning(c, nose, rear_bumper, bonnet):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = deep chin with a lip; attack = jaw pushed forward, open face without fangs, carbon blade on stays ──
    k = c.variant(push(c, lambda t, x: .040 * fade(t, 2.9, 4.7), down=lambda t, x: .034 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"
    nose(c, k, n, y0=.212, y1=.500, half=.660, wide=.775)
    G.add(n, "Gloss", edge_blade(k, 0, c.uF - .42, lambda w: .052 + .030 * smooth(w, .55, .85), th=.016, kick=lambda w: .030 * smooth(w, .70, 1)))
    k = c.variant(push(c, lambda t, x: .085 * fade(t, 3.0, 4.9), down=lambda t, x: .040 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"
    nose(c, k, n, y0=.205, y1=.508, half=.690, wide=.785, pitch=.080, marker=False, strut=False)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .40, lambda w: .115 + .020 * smooth(w, .4, .8), th=.014, inset=.10))
    for x in (.24, .62):
        z = float(k.zf([[x, .25]])[0])
        G.add(n, "Chrome", tube([(x, .118, z - .085), (x - .012, .262, z + .012)], .006, 7))
    G.add(n, "Carbon", canard(k, .330, -2.330, -2.030, .085, .075))
    # ── rear: full-width carbon field, big tips, wheelie bars ──
    k = c.variant(push(c, lambda t, x: .040 * fade(t, 2.6, 4.6), down=lambda t, x: .014 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"
    rear_bumper(c, k, n, wide=True, r=.050)
    G.add(n, "Carbon", strakes((.100, .255, .400), 2.08, 2.545, .150, .470, th=.010, sweep=.090))
    G.put(n, wheelie_bars(2.36, 3.02, .300, .100, .29), sym=False)
    # ── sills: blade with an upright fin in front of the rear wheel ──
    k = c.variant(push(c, lambda t, x: .046 * fade(t, 1.0, 1.95), down=lambda t, x: .022 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"
    k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .05))
    G.add(n, "Gloss", edge_blade(k, a, b, lambda w: .046 + .020 * smooth(w, .6, .97), th=.013))
    p = k.shell.raw(np.array([b - .10]), np.array([0.]))[0]
    G.add(n, "Gloss", end_plate(p + [.052, -.004, 0], 0, w=.210, h=.120, th=.009))
    # ── bonnets: tall ram scoop; carbon with the blower standing through it ──
    bonnet(c, "part_hood_1", scoop_=False)
    G.put("part_hood_1", scoop(BC, -1.80, -.98, .285, .120, tail=.90, r=.040, lean=.050, ribs=2))
    NOSE = rect(0, 1, 5, 7.30)
    c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    full, n = c.HOOD, "part_hood_2"
    c.HOOD = full.difference(NOSE); bonnet(c, n, "Carbon", scoop_=False); c.HOOD = full
    BC.panel(n, full.intersection(NOSE), "Gloss", seam=c.near("lip"))

    class Deck(Surf):
        def __init__(s): pass
        def down(s, x, z, top=3.0): return S.top(np.asarray(x, float), np.asarray(z, float))
    b = blower(Deck(), -1.36)
    G.put(n, {k_: m.transform(np.diag([1.12, 1, 1.08]), (0, 0, 1.36 * .08)) for k_, m in b.items()}, sym=False)
    # ── spoilers: ducktail over the whole lid; low pedestal wing; tall drag wing ──
    ducktail(c, "part_spoiler_1", 2.16, lambda x: 2.500 - .100 * (x / .76) ** 2, .775, .088, over=.040)
    wing(c, "part_spoiler_2", 2.210, 1.215, .880, .270, .600, attack=6, plate=(.045, .010), mat="Paint", stand="Gloss", droop=.0)
    wing(c, "part_spoiler_3", 2.140, 1.440, .860, .330, .440, flap=.42, attack=10, plate=(.120, .085), mat="Gloss", plate_mat="Gloss", stand="Chrome", foot_z=2.24, droop=0, sweep=0)
    # ── wide body ──
    flares(c, front=.050, rear=.058, offset=(.026, .034), W=.165, low=.60)
