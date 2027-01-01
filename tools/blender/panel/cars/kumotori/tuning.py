"""kumotori: tuning parts. Names in src/sim/styling.ts"""
import numpy as np
from panel.car import *
from panel.tuning import *


def tuning(c, nose, rear_bumper):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = deeper lip, wider mouth, upright ducts; attack = jaw pushed forward, open face, carbon splitter, dive planes ──
    k = c.variant(push(c, lambda t, x: .034 * fade(t, 3.0, 4.7), down=lambda t, x: .024 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"
    nose(c, k, n, *c.intakes(k, 3, .204, .452, .560, corner=(.612, .792), lean=.072), .074)
    G.add(n, "Trim", edge_blade(k, 0, c.uF - .42, .046, th=.012))
    k = c.variant(push(c, lambda t, x: .062 * fade(t, 3.1, 4.9), down=lambda t, x: .030 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"
    nose(c, k, n, *c.intakes(k, 3, .190, .466, .600, corner=(.650, .795), lean=.075), .082, side_marker=False)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .40, lambda w: .084 + .012 * smooth(w, .5, .8), th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .275, -2.120, -1.890, .080, .060)); G.add(n, "Carbon", canard(k, .385, -2.105, -1.900, .062, .055))
    for x in (.30,):                                # stays of the splitter
        z = float(k.zf([[x, .25]])[0])
        G.add(n, "Chrome", tube([(x, .116, z - .055), (x - .01, .245, z + .012)], .0045, 7))
    # ── rear: carbon diffuser field over the full width, tall strakes, bigger tips ──
    k = c.variant(push(c, lambda t, x: .036 * fade(t, 2.6, 4.6), down=lambda t, x: .016 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"
    rear_bumper(c, k, n, wide=True, r=.062)
    G.add(n, "Carbon", strakes((.075, .215, .355, .455), 1.80, 2.215, .118, .445, th=.009, sweep=.085))
    G.add(n, "Carbon", edge_blade(k, c.uR + .46, c.UB - .66, .036, th=.012, kick=lambda w: .020 * w))
    # ── sills ──
    k = c.variant(push(c, lambda t, x: .042 * fade(t, 1.0, 1.95), down=lambda t, x: .020 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"
    k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .04))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .034 + .030 * smooth(w, .72, .97), th=.011, kick=lambda w: .060 * smooth(w, .78, 1) ** 1.5))
    # ── bonnets ──
    BC.panel("part_hood_1", c.HOOD)
    G.put("part_hood_1", scoop(BC, -1.46, -.90, .235, .078))
    V = BC.top([(.150, -1.54, .02), (.375, -1.60, .02), (.440, -1.18, .02), (.150, -1.18, .02)], ur=(0, .85), tr=(7.9, 12.5))
    NOSE = rect(0, 1, 5, 7.30)                          # black lacquer on the front face: the weave of the game is projected and flickers where it turns the corner
    c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    BC.panel("part_hood_2", c.HOOD.difference(NOSE), "Carbon", holes=[V], seam=c.near("lip"))
    BC.panel("part_hood_2", c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    BC.opening("part_hood_2", V, (0, -.055, .02), "Underbody", "Underbody", .98)
    louvres(BC, "part_hood_2", .152, lambda z: .373 + (z + 1.60) * .155, -1.595, -1.185, 6)
    # ── spoilers ──
    ducktail(c, "part_spoiler_1", 1.90, lambda x: 2.166 - .125 * (x / .7) ** 2, .690, .070)
    wing(c, "part_spoiler_2", 1.870, 1.115, .745, .235, .47, attack=8, plate=(.045, .055), mat="Carbon", stand="Paint", plate_mat="Paint")
    wing(c, "part_spoiler_3", 1.870, 1.285, .850, .275, .40, flap=.38, attack=8, plate=(.140, .115), post="swan", foot_z=1.90)
    # ── wide body ──
    flares(c, front=.045, rear=.050, offset=(.025, .030))
