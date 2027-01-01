"""tetsuarashi: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *


def tuning(c, nose, rear_bumper):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front ──
    k = c.variant(push(c, lambda t, x: .036 * fade(t, 3.0, 4.7), down=lambda t, x: .022 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"
    nose(c, k, n, (.192, .470, .600, .550, .480), (.655, .820), pitch=.074)
    G.add(n, "Trim", edge_blade(k, 0, c.uF - .42, .050, th=.012))
    k = c.variant(push(c, lambda t, x: .066 * fade(t, 3.1, 4.9), down=lambda t, x: .030 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"
    nose(c, k, n, (.180, .500, .625, .555, .500), (.675, .825), pitch=.084, marker=False, drl=False)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .38, lambda w: .088 + .016 * smooth(w, .5, .8), th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .300, -2.235, -1.960, .085, .070)); G.add(n, "Carbon", canard(k, .425, -2.215, -1.985, .064, .055))
    z = float(k.zf([[.34, .25]])[0]); G.add(n, "Chrome", tube([(.34, .112, z - .055), (.33, .235, z + .012)], .0045, 7))
    # ── rear ──
    k = c.variant(push(c, lambda t, x: .036 * fade(t, 2.6, 4.6), down=lambda t, x: .018 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear_bumper(c, k, n, wide=True)
    G.add(n, "Carbon", strakes((.070, .190, .310, .420), 1.95, 2.385, .125, .478, th=.009, sweep=.10))
    G.add(n, "Carbon", edge_blade(k, c.uR + .46, c.UB - .66, .036, th=.012, kick=lambda w: .020 * w))
    # ── sills ──
    k = c.variant(push(c, lambda t, x: .042 * fade(t, 1.0, 1.95), down=lambda t, x: .020 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .04))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .038 + .030 * smooth(w, .72, .97), th=.011, kick=lambda w: .085 * smooth(w, .74, 1) ** 1.5))
    # ── bonnets: two ducts that follow the blades; carbon with a wide radiator outlet ──
    V = BC.top([(.150, -1.66, .03), (.385, -1.80, .03), (.425, -1.48, .03), (.215, -1.38, .03)], ur=(0, .85), tr=(7.9, 12.5))
    BC.panel("part_hood_1", c.HOOD, holes=[V])
    BC.opening("part_hood_1", V, (0, -.050, .03), "Gloss", "Underbody", .97)
    slats_top(c, "part_hood_1", lambda z: np.interp(z, [-1.66, -1.38], [.158, .215]), lambda z: np.interp(z, [-1.80, -1.48], [.385, .425]), -1.70, -1.42, 3)
    NOSE = rect(0, 1, 4, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    V2 = BC.top([(0, -1.72), (.300, -1.80, .03), (.410, -1.36, .03), (0, -1.28)], ur=(0, .85), tr=(7.9, 12.5))
    BC.panel("part_hood_2", c.HOOD.difference(NOSE), "Carbon", holes=[V2], seam=c.near("lip"))
    BC.panel("part_hood_2", c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    BC.opening("part_hood_2", V2, (0, -.055, .02), "Underbody", "Underbody", .98)
    louvres(BC, "part_hood_2", 0, lambda z: float(np.interp(z, [-1.80, -1.36], [.298, .408])), -1.74, -1.33, 6)
    # ── spoilers ──
    ducktail(c, "part_spoiler_1", 2.10, lambda x: 2.335 - .11 * (x / .75) ** 2, .735, .075)
    wing(c, "part_spoiler_2", 2.020, 1.225, .800, .250, .52, attack=8, plate=(.045, .060), mat="Carbon", stand="Paint", plate_mat="Paint")
    wing(c, "part_spoiler_3", 2.030, 1.400, .900, .285, .42, flap=.38, attack=8, plate=(.160, .110), post="swan", foot_z=2.08)
    flares(c, front=.048, rear=.056, offset=(.026, .034))


def slats_top(c, node, x0, x1, z0, z1, n):
    louvres(c.BC, node, x0, x1, z0, z1, n, mat="Gloss", h=.014)
