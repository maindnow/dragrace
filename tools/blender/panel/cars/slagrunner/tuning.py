"""slagrunner: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *
from .extra import *


def tuning(c, bumper, rear, claws):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = deep black chin and wider mouth; attack = open jaw with a carbon shelf, fences and stays ──
    k = c.variant(push(c, lambda t, x: .020 * fade(t, 2.6, 4.4), down=lambda t, x: .012 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; bumper(c, k, n, 1)
    chin(c, n, k, c.uF - .44, .050, .062)
    k = c.variant(push(c, lambda t, x: .050 * fade(t, 2.8, 4.6), down=lambda t, x: .030 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; bumper(c, k, n, 2)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .42, lambda w: .095 + .020 * smooth(w, .45, .8), th=.013, inset=.10))
    for x in (.24, .52):
        z = float(k.zf([[x, .19]])[0]); G.add(n, "Chrome", tube([(x, .108, z - .070), (x - .01, .215, z + .020)], .005, 7))
    u = c.uF - .56; p = k.shell.raw(np.array([u]), np.array([0.]))[0]; i = k.shell.inward(np.array([u]))[0]
    G.add(n, "Carbon", end_plate(p + [-i[0] * .085, -.012, -i[1] * .085 + .07], None, w=.21, h=.105))
    G.add(n, "Carbon", canard(k, .300, -2.330, -2.060, .070, .055))
    # ── rear: open carbon tunnel with tall fins, four big pipes ──
    k = c.variant(push(c, lambda t, x: .034 * fade(t, 2.6, 4.6), down=lambda t, x: .014 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear(c, k, n, True, .052)
    G.add(n, "Carbon", strakes((.06, .175, .290), 2.10, 2.520, .125, .415, th=.009, sweep=.09))
    G.add(n, "Carbon", edge_blade(k, c.uR + .46, c.UB - .76, .040, th=.012, kick=lambda w: .025 * w))
    # ── sills: blade that grows towards the rear wheel ──
    k = c.variant(push(c, lambda t, x: .030 * fade(t, 1.0, 1.95), down=lambda t, x: .022 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL, "Gloss")
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .04))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .040 + .040 * smooth(w, .55, .97), th=.012, kick=lambda w: .085 * smooth(w, .80, 1) ** 1.5))
    # ── bonnets: shaker / carbon with a tall scoop open to the windscreen ──
    n = "part_hood_1"
    V = shaker(c, n, -1.62, -1.00, .200, .105, r=.035)
    BC.panel(n, c.HOOD, holes=[V])
    n = "part_hood_2"; NOSE = rect(0, 1, 5, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    BC.panel(n, c.HOOD.difference(NOSE), "Carbon", holes=[c.VENT], seam=c.near("lip"))
    BC.panel(n, c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    BC.opening(n, c.VENT, (0, -.030, .01), "Gloss", "Grille", .95)
    G.put(n, cowl_scoop(c, -.815, -1.95, .340, .085, tail=.45, lean=.02), sym=False)
    # ── spoilers ──
    ducktail(c, "part_spoiler_1", 2.20, lambda x: 2.550 - .060 * (x / .7) ** 2, .690, .085, over=.035)
    pedestal_wing(c, "part_spoiler_2", 2.230, 1.145, .800, .250, .46, attack=7, sweep=.05, tipdrop=.05, foot_z=2.33, mat="Gloss", stand="Paint")
    drag_wing(c, "part_spoiler_3", 2.210, 1.300, .780, .330, .40, plate=(.10, .13))
    flares(c, front=.045, rear=.055, offset=(.024, .034))
