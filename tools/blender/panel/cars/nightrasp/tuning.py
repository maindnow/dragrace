"""nightrasp: tuning parts. Names in src/sim/styling.ts"""
import numpy as np
from panel.car import *
from panel.details import hoop_wing
from panel.tuning import *


def tuning(c, nose, rear_bumper, bonnet):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = two-step chin; attack = jaw pushed out, maw open to the corners, carbon blade with upright ends ──
    k = c.variant(push(c, lambda t, x: .038 * fade(t, 2.9, 4.6), down=lambda t, x: .026 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"
    nose(c, k, n, y0=.196, half=.600, wide=.760, mid=.310, top=.625, nb=5)
    G.add(n, "Gloss", edge_blade(k, 0, c.uF - .42, lambda w: .058 + .012 * smooth(w, .6, .9), th=.012))
    G.add(n, "Gloss", canard(k, .235, -2.140, -1.880, .050, .020, th=.010))
    k = c.variant(push(c, lambda t, x: .074 * fade(t, 3.0, 4.9), down=lambda t, x: .032 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"
    nose(c, k, n, y0=.186, y1=.492, half=.700, wide=.790, mid=.290, top=.660, nb=3, curtain=False)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .40, lambda w: .100 + .030 * smooth(w, .35, .8), th=.013, inset=.10, kick=lambda w: .050 * smooth(w, .74, 1)))
    G.add(n, "Carbon", canard(k, .300, -2.190, -1.885, .085, .110)); G.add(n, "Carbon", canard(k, .225, -2.190, -1.900, .070, .100))
    # ── rear: carbon field over the full width with long fins that stick out ──
    k = c.variant(push(c, lambda t, x: .044 * fade(t, 2.6, 4.6), down=lambda t, x: .016 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"
    rear_bumper(c, k, n, wide=True, r=.086)
    G.add(n, "Carbon", strakes((.070, .200, .330, .455), 1.95, 2.390, .150, .530, th=.010, sweep=.120))
    # ── sills: blade that climbs in front of the rear wheel ──
    k = c.variant(push(c, lambda t, x: .050 * fade(t, 1.0, 1.95), down=lambda t, x: .018 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"
    k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .05))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .040 + .036 * smooth(w, .55, .95), th=.011, kick=lambda w: .110 * smooth(w, .70, 1) ** 1.4))
    # ── bonnets: cowl scoop that grows between the ribs; carbon with a wide ram intake ──
    bonnet(c, "part_hood_1")
    sc = scoop(BC, -1.52, -.86, .175, .098, tail=1.25, r=.020, lean=-.060, ribs=1)
    G.put("part_hood_1", sc)
    NOSE = rect(0, 1, 5, 7.40)
    c.LINES["lip"] = np.array([[0, 7.40], [1, 7.40]])
    full, n = c.HOOD, "part_hood_2"
    c.HOOD = full.difference(NOSE); bonnet(c, n, "Carbon"); c.HOOD = full
    BC.panel(n, full.intersection(NOSE), "Gloss", seam=c.near("lip"))
    sc = scoop(BC, -1.66, -.90, .330, .070, tail=.80, r=.022, lean=.060, ribs=3); sc["Gloss"] = join([sc["Gloss"], sc.pop("Paint")])
    G.put(n, sc)
    # ── spoilers: knife-edge ducktail; one-piece hoop; two-plane carbon wing on swan necks ──
    ducktail(c, "part_spoiler_1", 2.02, lambda x: 2.318 - .170 * (x / .72) ** 2, .725, .082, over=.055, r=.16)
    m, _ = hoop_wing(.615, 1.00, 1.205, 2.020, .230, .034, lambda x, z: S.top(x, z), r=.060, tilt=7)
    G.add("part_spoiler_2", "Paint", m if (m.n * (m.v - [.35, 1.14, 2.17]))[:, 1].sum() > 0 else m.flip())
    wing(c, "part_spoiler_3", 2.000, 1.385, .900, .290, .360, flap=.40, attack=9, plate=(.170, .100), post="swan", foot_z=2.03, sweep=.05, droop=.03)
    # ── wide body ──
    flares(c, front=.048, rear=.056, offset=(.026, .034), W=.150, low=.55)
