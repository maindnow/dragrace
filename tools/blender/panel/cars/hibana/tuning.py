"""hibana: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *
from .roofwing import on_roof, roof_blade


def tuning(c, nose, rear_bumper):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front ──
    k = c.variant(push(c, lambda t, x: .030 * fade(t, 3.0, 4.7), down=lambda t, x: .022 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; nose(c, k, n, (.184, .690, .438, .360), (.560, .268, .042), pitch=.070)
    G.add(n, "Trim", edge_blade(k, 0, c.uF - .40, .046, th=.012))
    k = c.variant(push(c, lambda t, x: .056 * fade(t, 3.1, 4.9), down=lambda t, x: .028 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; nose(c, k, n, (.172, .715, .440, .470), None, pitch=.080)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .36, lambda w: .078 + .020 * smooth(w, .5, .8), th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .310, -1.985, -1.755, .070, .060)); G.add(n, "Carbon", canard(k, .405, -1.960, -1.765, .052, .045))
    z = float(k.zf([[.26, .23]])[0]); G.add(n, "Chrome", tube([(.26, .106, z - .052), (.25, .222, z + .012)], .0045, 7))
    # ── rear ──
    k = c.variant(push(c, lambda t, x: .032 * fade(t, 2.6, 4.6), down=lambda t, x: .016 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear_bumper(c, k, n, wide=True, r=.060)
    G.add(n, "Carbon", strakes((.135, .255, .375), 1.66, 2.015, .112, .375, th=.009, sweep=.07))
    # ── sills ──
    k = c.variant(push(c, lambda t, x: .036 * fade(t, 1.0, 1.95), down=lambda t, x: .020 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .04))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .032 + .026 * smooth(w, .72, .97), th=.011, kick=lambda w: .070 * smooth(w, .76, 1) ** 1.5))
    # ── bonnets: small offset-free snorkel; carbon with two slanted gills ──
    BC.panel("part_hood_1", c.HOOD); G.put("part_hood_1", scoop(BC, -1.50, -1.02, .165, .062, tail=.60, lean=.030, r=.030, ribs=0))
    V = BC.top([(.120, -1.400, .012), (.350, -1.520, .012), (.390, -1.300, .012), (.160, -1.180, .012)], ur=(0, .85), tr=(7.9, 12.5))
    NOSE = rect(0, 1, 4, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    BC.panel("part_hood_2", c.HOOD.difference(NOSE), "Carbon", holes=[V], seam=c.near("lip")); BC.panel("part_hood_2", c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    BC.opening("part_hood_2", V, (0, -.050, .02), "Underbody", "Underbody", .98)
    louvres(BC, "part_hood_2", lambda z: .124 + max(0, z + 1.40) * .19 if z > -1.40 else .124 + (-1.40 - z) * 1.75, lambda z: .352 + (z + 1.52) * .18 if z < -1.30 else .392 - (z + 1.30) * 1.85, -1.49, -1.20, 4)
    # ── spoilers on the roof edge ──
    R = on_roof(c)
    roof_blade(c, "part_spoiler_1", 1.190, 1.600, .545, .070, 1.345, sweep=.07)
    wing(R, "part_spoiler_2", 1.270, 1.400, .600, .215, .36, attack=6, plate=(.050, .045), mat="Carbon", stand="Paint", plate_mat="Paint", foot_z=1.260)
    wing(R, "part_spoiler_3", 1.250, 1.490, .700, .250, .34, flap=.36, attack=8, plate=(.130, .100), post="swan", foot_z=1.245)
    flares(c, front=.045, rear=.048, offset=(.025, .028), W=.125)
