"""tsumuji: tuning parts, all of them square"""
import numpy as np
from panel.car import *
from panel.tuning import *


def tuning(c, nose, rear):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    k = c.variant(push(c, lambda t, x: .030 * fade(t, 2.9, 4.0), down=lambda t, x: .022 * fade(t, .2, 2.6)))
    n = "part_bumperF_1"; nose(c, k, n, 1)
    G.add(n, "Trim", edge_blade(k, 0, c.uF - .36, .050, th=.014))
    k = c.variant(push(c, lambda t, x: .060 * fade(t, 2.9, 4.2), down=lambda t, x: .034 * fade(t, .2, 2.6)))
    n = "part_bumperF_2"; nose(c, k, n, 2)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .34, .098, th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .255, -1.930, -1.690, .078, .050)); G.add(n, "Carbon", canard(k, .360, -1.930, -1.690, .062, .045))
    k = c.variant(push(c, lambda t, x: .038 * fade(t, 2.6, 4.0), down=lambda t, x: .016 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear(c, k, n, True)
    G.add(n, "Carbon", strakes((.06, .18, .30, .600), 1.70, 2.100, .102, .385, th=.009, sweep=.05))
    G.add(n, "Carbon", edge_blade(k, c.uR + .40, c.UB - .66, .034, th=.012))
    k = c.variant(push(c, lambda t, x: .044 * fade(t, 1.0, 1.95), down=lambda t, x: .022 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL, "Gloss")
    a, b = float(c.uz(S.ZF + S.RA + .06)), float(c.uz(S.ZR - S.RA - .05))
    G.add(n, "Carbon", edge_blade(k, a, b, .040, th=.012))
    # bonnets: 1 flat letterbox scoop, 2 carbon with two square louvred windows
    BC.panel("part_hood_1", c.HOOD); G.put("part_hood_1", scoop(BC, -1.560, -1.100, .250, .058, tail=.95, lean=.010, r=.014))
    n = "part_hood_2"
    V = BC.top([(.130, -1.560, .010), (.320, -1.560, .010), (.345, -1.130, .010), (.130, -1.130, .010)], ur=(0, .85), tr=(7.9, 12.5))
    NOSE = rect(-1, 1, -1, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    BC.panel(n, c.HOOD.difference(NOSE), "Carbon", holes=[V], seam=c.near("lip")); BC.panel(n, c.HOOD.intersection(NOSE), "Paint", seam=c.near("lip"))
    BC.opening(n, V, (0, -.055, .02), "Underbody", "Underbody", .98)
    louvres(BC, n, .134, lambda z: .315 + (z + 1.56) * .058, -1.555, -1.135, 6)
    # spoilers: 1 upright lip, 2 low box wing on short legs, 3 tall race wing with square plates
    ducktail(c, "part_spoiler_1", 1.93, lambda x: 2.045 - .05 * (x / .66) ** 4, .665, .062, r=.03)
    wing(c, "part_spoiler_2", 1.800, 1.085, .760, .220, .56, attack=6, plate=(.070, .020), mat="Paint", stand="Gloss", plate_mat="Paint", droop=0, sweep=0, th=.10, foot_z=1.86)
    wing(c, "part_spoiler_3", 1.740, 1.330, .840, .280, .40, flap=.40, attack=9, plate=(.170, .110), post="blade", droop=0, sweep=0, foot_z=1.84)
    flares(c, front=.048, rear=.056, offset=(.030, .038))
