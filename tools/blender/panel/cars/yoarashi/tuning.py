"""yoarashi: tuning parts, square like the car"""
import numpy as np
from panel.car import *
from panel.tuning import *
from .flare import BoxFlare


def tuning(c, nose, rear_bumper):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = lower, wider slots; attack = square jaw with an open cooler, flat splitter on stays ──
    k = c.variant(push(c, lambda t, x: .030 * fade(t, 2.9, 4.6), down=lambda t, x: .026 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; nose(c, k, n, (.206, .430, .430), (.478, .745, .410))
    G.add(n, "Trim", edge_blade(k, 0, c.uF - .42, .052, th=.014, inset=.10))
    k = c.variant(push(c, lambda t, x: .058 * fade(t, 3.0, 4.8), down=lambda t, x: .032 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; nose(c, k, n, (.190, .560, .440), (.615, .765, .425), fogs=False, pitch=.080)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .40, lambda w: .092 + .010 * smooth(w, .5, .8), th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .300, -2.060, -1.830, .070, .045))
    for x in (.22, .50):
        z = float(k.zf([[x, .25]])[0]); G.add(n, "Chrome", tube([(x, .108, z - .060), (x - .01, .235, z + .012)], .0045, 7))
    # ── rear ──
    k = c.variant(push(c, lambda t, x: .032 * fade(t, 2.6, 4.6), down=lambda t, x: .020 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear_bumper(c, k, n, wide=True, r=.054)
    G.add(n, "Carbon", strakes((.075, .215, .355), 1.80, 2.225, .110, .385, th=.009, sweep=.06))
    # ── sills: square step with a flat blade ──
    k = c.variant(push(c, lambda t, x: .036 * fade(t, 1.2, 1.95), down=lambda t, x: .026 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .06)), float(c.uz(S.ZR - S.RA - .06))
    G.add(n, "Carbon", edge_blade(k, a, b, .042, th=.012))
    # ── bonnets: flat letterbox scoop; carbon with two banks of louvres ──
    BC.panel("part_hood_1", c.HOOD); G.put("part_hood_1", scoop(BC, -1.62, -1.06, .255, .052, tail=.95, lean=-.030, r=.016, ribs=3))
    V = BC.top([(.110, -1.66, .01), (.315, -1.66, .01), (.345, -1.18, .01), (.110, -1.18, .01)], ur=(0, .85), tr=(7.9, 12.5))
    NOSE = rect(0, 1, 4, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    BC.panel("part_hood_2", c.HOOD.difference(NOSE), "Carbon", holes=[V], seam=c.near("lip")); BC.panel("part_hood_2", c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    BC.opening("part_hood_2", V, (0, -.055, .02), "Underbody", "Underbody", .98)
    louvres(BC, "part_hood_2", .112, lambda z: .313 + (z + 1.66) * .0625, -1.655, -1.185, 8)
    # ── spoilers: lip, twin-post wing, GT ──
    ducktail(c, "part_spoiler_1", 1.93, lambda x: 2.120 - .060 * (x / .7) ** 2, .705, .078, over=.012, r=.05)
    wing(c, "part_spoiler_2", 1.880, 1.160, .760, .230, .50, attack=7, plate=(.060, .050), mat="Paint", stand="Paint", plate_mat="Paint", droop=0, sweep=0)
    wing(c, "part_spoiler_3", 1.870, 1.310, .840, .270, .40, flap=.38, attack=8, plate=(.150, .110), droop=0, sweep=0, foot_z=1.93)
    # ── riveted box arches over the stock ones ──
    o = (.024, .030); need = S.TYRE * .15 / 2
    for z, A, q, f, g in ((S.ZF, .040 + .046, 0, (.478, .486, .408), (.500, .508, .432)), (S.ZR, .046 + .052, 1, (.492, .480, .428), (.514, .502, .452))):
        BoxFlare(c, z, A, f, g, p=8.0, edge=.0035, rim=.006).build("part_wide_1", bolts=9)
    G.full.extras["part_wide_1"] = {"trackOffset": o[0], "trackOffsetRear": o[1], "tireScale": 1.15}
