"""akatombo: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *


def tuning(c, nose, rear):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    k = c.variant(push(c, lambda t, x: .030 * fade(t, 3.0, 4.7), down=lambda t, x: .020 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; nose(c, k, n, 1)
    G.add(n, "Trim", edge_blade(k, 0, c.uF - .42, .050, th=.012))
    k = c.variant(push(c, lambda t, x: .064 * fade(t, 3.0, 4.8), down=lambda t, x: .034 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; nose(c, k, n, 2)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .40, lambda w: .090 + .020 * smooth(w, .4, .8), th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .250, -1.990, -1.760, .082, .065)); G.add(n, "Carbon", canard(k, .360, -1.970, -1.765, .062, .055))
    k = c.variant(push(c, lambda t, x: .040 * fade(t, 2.6, 4.5), down=lambda t, x: .016 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear(c, k, n, True)
    G.add(n, "Carbon", strakes((.08, .20, .32), 1.86, 2.275, .118, .395, th=.009, sweep=.09))
    G.add(n, "Carbon", edge_blade(k, c.uR + .46, c.UB - .70, .034, th=.012, kick=lambda w: .018 * w))
    k = c.variant(push(c, lambda t, x: .044 * fade(t, 1.0, 1.95), down=lambda t, x: .022 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .04))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .030 + .034 * smooth(w, .70, .97), th=.011, kick=lambda w: .050 * smooth(w, .78, 1) ** 1.5))
    # bonnets: 1 wide scoop, 2 carbon with two long louvred fields along the creases
    BC.panel("part_hood_1", c.HOOD); G.put("part_hood_1", scoop(BC, -1.50, -.88, .190, .070))
    n = "part_hood_2"
    V = BC.top([(.090, -1.600, .02), (.215, -1.640, .03), (.385, -1.060, .03), (.250, -1.020, .02)], ur=(0, .85), tr=(7.9, 12.5))
    NOSE = rect(-1, 1, -1, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    BC.panel(n, c.HOOD.difference(NOSE), "Carbon", holes=[V], seam=c.near("lip")); BC.panel(n, c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    BC.opening(n, V, (0, -.055, .02), "Underbody", "Underbody", .98)
    louvres(BC, n, lambda z: .094 + (z + 1.60) * .276, lambda z: .215 + (z + 1.62) * .290, -1.590, -1.065, 7)
    # spoilers
    ducktail(c, "part_spoiler_1", 1.98, lambda x: 2.262 - .270 * (x / .66) ** 2.4, .655, .066)
    wing(c, "part_spoiler_2", 1.930, 1.165, .760, .260, .50, attack=9, plate=(.030, .030), mat="Paint", stand="Paint", plate_mat="Paint", droop=.045, sweep=-.06, th=.13, foot_z=2.02)
    wing(c, "part_spoiler_3", 1.930, 1.345, .860, .300, .40, flap=.38, attack=8, plate=(.160, .130), post="swan", foot_z=1.98)
    flares(c, front=.046, rear=.051, offset=(.025, .030))
