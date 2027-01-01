"""kagero: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *


def tuning(c, nose, rear):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    k = c.variant(push(c, lambda t, x: .028 * fade(t, 2.9, 4.2), down=lambda t, x: .020 * fade(t, .2, 2.6)))
    n = "part_bumperF_1"; nose(c, k, n, 1)
    G.add(n, "Trim", edge_blade(k, 0, c.uF - .40, .046, th=.012))
    k = c.variant(push(c, lambda t, x: .058 * fade(t, 2.9, 4.4), down=lambda t, x: .030 * fade(t, .2, 2.6)))
    n = "part_bumperF_2"; nose(c, k, n, 2)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .38, lambda w: .085 + .025 * smooth(w, .4, .8), th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .225, -1.850, -1.650, .080, .060)); G.add(n, "Carbon", canard(k, .320, -1.840, -1.655, .060, .050))
    k = c.variant(push(c, lambda t, x: .036 * fade(t, 2.6, 4.5), down=lambda t, x: .014 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear(c, k, n, True)
    G.add(n, "Carbon", strakes((.07, .19, .30, .515), 1.64, 2.055, .100, .345, th=.009, sweep=.08))
    G.add(n, "Carbon", edge_blade(k, c.uR + .44, c.UB - .68, .034, th=.012, kick=lambda w: .018 * w))
    k = c.variant(push(c, lambda t, x: .040 * fade(t, 1.0, 1.95), down=lambda t, x: .020 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .04))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .028 + .040 * smooth(w, .66, .97), th=.011, kick=lambda w: .060 * smooth(w, .76, 1) ** 1.5))
    # bonnets: 1 vents beside the raised centre, 2 carbon with a shallow wide scoop that feeds a top-mounted cooler
    W = dict(ur=(0, .85), tr=(7.9, 12.5))
    V = BC.top([(.300, -1.300, .015), (.420, -1.290, .02), (.505, -1.010, .025), (.345, -1.030, .015)], **W)
    BC.panel("part_hood_1", c.HOOD, holes=[c.POP, V]); BC.opening("part_hood_1", V, (0, -.050, .03), "Gloss", "Underbody", .97)
    louvres(BC, "part_hood_1", lambda z: .304 + (z + 1.29) * .17, lambda z: .417 + (z + 1.29) * .30, -1.285, -1.035, 4, mat="Trim", h=.013)
    n = "part_hood_2"; NOSE = rect(-1, 1, -1, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    BC.panel(n, c.HOOD.difference(NOSE), "Carbon", holes=[c.POP], seam=c.near("lip")); BC.panel(n, c.HOOD.intersection(NOSE), "Paint", seam=c.near("lip"))
    q = scoop(BC, -1.480, -.900, .225, .068, tail=.80); q["Carbon"] = q.pop("Paint"); G.put(n, q)
    # spoilers
    ducktail(c, "part_spoiler_1", 1.78, lambda x: 2.035 - .180 * (x / .58) ** 2.2, .600, .060)
    wing(c, "part_spoiler_2", 1.720, 1.045, .700, .215, .44, attack=9, plate=(.035, .035), mat="Paint", stand="Gloss", plate_mat="Paint", droop=.020, sweep=-.05, th=.12, foot_z=1.80)
    wing(c, "part_spoiler_3", 1.700, 1.225, .800, .270, .36, flap=.38, attack=8, plate=(.140, .120), post="swan", foot_z=1.76)
    flares(c, front=.046, rear=.052, offset=(.026, .029), dr=-.001)
