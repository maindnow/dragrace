"""yamori: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *
from panel.cars.yoarashi.flare import BoxFlare


def tuning(c, nose, rear_bumper):
    from .build import WIDE, P_
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front ──
    k = c.variant(push(c, lambda t, x: .032 * fade(t, 3.0, 4.7), down=lambda t, x: .024 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; nose(c, k, n, (.198, .430, .515, .330), (.535, .785, .455), pitch=.064)
    G.add(n, "Trim", edge_blade(k, 0, c.uF - .44, .050, th=.012))
    k = c.variant(push(c, lambda t, x: .060 * fade(t, 3.1, 4.9), down=lambda t, x: .030 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; nose(c, k, n, (.184, .535, .520, .345), (.635, .800, .480), pitch=.078, marker=False)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .42, lambda w: .088 + .014 * smooth(w, .5, .8), th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .310, -2.120, -1.900, .080, .060)); G.add(n, "Carbon", canard(k, .420, -2.100, -1.905, .060, .050))
    z = float(k.zf([[.30, .25]])[0]); G.add(n, "Chrome", tube([(.30, .110, z - .055), (.29, .238, z + .012)], .0045, 7))
    # ── rear ──
    k = c.variant(push(c, lambda t, x: .034 * fade(t, 2.6, 4.6), down=lambda t, x: .018 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear_bumper(c, k, n, wide=True, r=.068)
    G.add(n, "Carbon", strakes((.080, .220, .360), 1.92, 2.315, .125, .430, th=.009, sweep=.08))
    G.add(n, "Carbon", edge_blade(k, c.uR + .52, c.UB - .70, .034, th=.012, kick=lambda w: .020 * w))
    # ── sills ──
    k = c.variant(push(c, lambda t, x: .038 * fade(t, 1.0, 1.95), down=lambda t, x: .020 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .08)), float(c.uz(S.ZR - S.RA - .10))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .034 + .026 * smooth(w, .72, .97), th=.011, kick=lambda w: .070 * smooth(w, .76, 1) ** 1.5))
    # ── bonnets: tall scoop; carbon with low scoop and gills beside it ──
    BC.panel("part_hood_1", c.HOOD); G.put("part_hood_1", scoop(BC, -1.560, -.980, .265, .088, tail=.74, lean=-.045, r=.024, ribs=1))
    V = BC.top([(.325, -1.640, .012), (.520, -1.560, .012), (.560, -1.230, .012), (.400, -1.300, .012)], ur=(0, .85), tr=(7.9, 12.5))
    NOSE = rect(0, 1, 4, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    BC.panel("part_hood_2", c.HOOD.difference(NOSE), "Carbon", holes=[V], seam=c.near("lip")); BC.panel("part_hood_2", c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    BC.opening("part_hood_2", V, (0, -.050, .02), "Underbody", "Underbody", .98)
    louvres(BC, "part_hood_2", lambda z: .330 + (z + 1.64) * .22, lambda z: .515 + (z + 1.56) * .12, -1.575, -1.300, 4)
    q = scoop(BC, -1.500, -1.000, .215, .056, tail=.80, lean=.035, r=.022, ribs=2); q["Gloss"] = [q.pop("Paint"), q["Gloss"]]; G.put("part_hood_2", q)
    # ── spoilers ──
    ducktail(c, "part_spoiler_1", 2.020, lambda x: 2.232 - .09 * (x / .7) ** 2, .690, .070)
    wing(c, "part_spoiler_2", 1.980, 1.330, .770, .245, .46, attack=8, plate=(.090, .070), mat="Carbon", stand="Paint", plate_mat="Paint", foot_z=2.06)
    wing(c, "part_spoiler_3", 1.960, 1.470, .860, .280, .40, flap=.38, attack=8, plate=(.160, .110), post="swan", foot_z=2.02)
    # ── riveted arches over the stock ones ──
    o = (.026, .032)
    for z, A, f, g in ((S.ZF, .094, (.446, .456, .414), WIDE[0][1]), (S.ZR, .110, (.470, .452, .436), WIDE[1][1])):
        BoxFlare(c, z, A, f, g, p=P_, edge=.006, rim=.006).build("part_wide_1", bolts=9)
    G.full.extras["part_wide_1"] = {"trackOffset": o[0], "trackOffsetRear": o[1], "tireScale": 1.15}
