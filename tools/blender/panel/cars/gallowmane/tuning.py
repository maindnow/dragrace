"""gallowmane: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *
from panel.details import hoop_wing
from panel.cars.slagrunner.extra import *


def tuning(c, bumper, rear):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = black bib under the chin; attack = lower jaw pushed out under the shark nose, carbon shelf and dive planes ──
    k = c.variant(push(c, lambda t, x: .024 * fade(t, 2.4, 4.4), down=lambda t, x: .010 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; bumper(c, k, n, 1)
    chin(c, n, k, c.uF - .40, .060, .070, mat="Paint")
    k = c.variant(push(c, lambda t, x: .085 * fade(t, 2.6, 4.7), down=lambda t, x: .030 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; bumper(c, k, n, 2)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .38, lambda w: .080 + .030 * smooth(w, .5, .85), th=.013, inset=.10))
    for x in (.34,):
        z = float(k.zf([[x, .20]])[0]); G.add(n, "Chrome", tube([(x, .108, z - .055), (x - .01, .330, z + .030)], .005, 7))
    G.add(n, "Carbon", canard(k, .250, -2.080, -1.830, .080, .060)); G.add(n, "Carbon", canard(k, .350, -2.060, -1.850, .060, .050))
    # ── rear: carbon floor with a few deep fins; bigger trumpets ──
    k = c.variant(push(c, lambda t, x: .030 * fade(t, 2.6, 4.6), down=lambda t, x: .018 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear(c, k, n, True)
    G.add(n, "Carbon", strakes((.10, .235, .370), 1.96, 2.400, .112, .405, th=.010, sweep=.11))
    G.add(n, "Carbon", edge_blade(k, c.uR + .44, c.UB - .72, .050, th=.012, kick=lambda w: .035 * w))
    # ── sills: long side pipes under a slotted shield ──
    n = "part_skirt_1"; B.panel(n, c.SILL, "Gloss")
    z1 = S.ZR - S.RA - .020; x = float(c.body.raw(c.uz(np.array([.3])), np.array([1.5]))[0, 0])
    side_pipes(c, n, S.ZF + S.RA + .11, z1, x + .030, .205, .042)
    # ── bonnets: wide twin snout / carbon with eight open trumpets ──
    n = "part_hood_1"; BC.panel(n, c.HOOD); G.put(n, scoop(BC, -1.78, -.92, .255, .070, tail=.95, ribs=1, r=.030), sym=False)
    n = "part_hood_2"; NOSE = rect(0, 1, 5, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    V = stacks(c, n, -1.22, h=.120)
    BC.panel(n, c.HOOD.difference(NOSE), "Carbon", holes=[V], seam=c.near("lip")); BC.panel(n, c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    # ── spoilers: taller kick / hoop that rises from the haunches / strut wing of the strip ──
    ducktail(c, "part_spoiler_1", 2.06, lambda x: 2.400 - .075 * (x / .65) ** 2, .655, .105, over=.045)
    m, _ = hoop_wing(.640, .9, 1.155, 2.110, .235, .032, S.top, r=.09, tilt=8)
    G.add("part_spoiler_2", "Paint", m if (m.n * (m.v - [0, 1.0, 2.25])).sum() > 0 else m.flip())
    drag_wing(c, "part_spoiler_3", 2.030, 1.400, .700, .360, .36, plate=(.07, .10), attack=12)
    flares(c, front=.045, rear=.055, offset=(.024, .034))
