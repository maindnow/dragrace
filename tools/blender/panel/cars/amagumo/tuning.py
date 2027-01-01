"""amagumo: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *
from panel.tuning import Flare


def tuning(c, nose, rear):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # front: 1 deeper jaw with a long carbon blade, 2 jaw forward, blade with upright ends, dive planes
    k = c.variant(push(c, lambda t, x: .026 * fade(t, 2.8, 4.5), down=lambda t, x: .014 * fade(t, .2, 2.6)))
    n = "part_bumperF_1"; nose(c, k, n, 1)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .42, lambda w: .072 + .020 * smooth(w, .35, .8), th=.011))
    k = c.variant(push(c, lambda t, x: .052 * fade(t, 2.8, 4.6), down=lambda t, x: .020 * fade(t, .2, 2.6)))
    n = "part_bumperF_2"; nose(c, k, n, 2)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .40, lambda w: .100 + .035 * smooth(w, .30, .75), th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .225, -2.03, -1.80, .085, .070)); G.add(n, "Carbon", canard(k, .330, -2.01, -1.80, .062, .060))
    # rear
    k = c.variant(push(c, lambda t, x: .040 * fade(t, 2.2, 4.0), down=lambda t, x: .010 * fade(t, .2, 2.6), end="rear"))
    n = "part_bumperR_1"; rear(c, k, n, True)
    G.add(n, "Carbon", strakes((.10, .25, .40, .55, .70), 1.72, 2.20, .095, .345, th=.009, sweep=.10))
    G.add(n, "Carbon", edge_blade(k, c.uR + .46, c.UB - .70, .050, th=.012, kick=lambda w: .030 * w))
    # sills
    k = c.variant(push(c, lambda t, x: .040 * fade(t, 1.0, 1.95), down=lambda t, x: .012 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL, "Gloss")
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .04))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .045 + .045 * smooth(w, .60, .97), th=.011, kick=lambda w: .085 * smooth(w, .72, 1) ** 1.5))
    # bonnets: 1 raised scoop between the outlets, 2 carbon with one wide duct that blows over the screen
    from .build import bonnet
    bonnet(c, "part_hood_1", vents=False); G.put("part_hood_1", scoop(BC, -1.620, -1.190, .300, .060, tail=.50))
    n = "part_hood_2"
    V = BC.top([(0, -1.760), (.300, -1.690, .02), (.470, -1.420, .03), (.440, -1.330, .02), (0, -1.400)], ur=(0, .85), tr=(7.9, 12.5))
    c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]]); NOSE = rect(-1, 1, -1, 7.30)
    BC.panel(n, c.HOOD.difference(NOSE), "Carbon", holes=[V], seam=c.near("lip")); BC.panel(n, c.HOOD.intersection(NOSE), "Paint", seam=c.near("lip"))
    BC.opening(n, V, (0, -.085, .05), "Gloss", "Underbody", .97)
    louvres(BC, n, 0.0, lambda z: np.interp(z, [-1.70, -1.43, -1.34], [.285, .450, .435]), -1.650, -1.350, 3, mat="Carbon", h=.022, tilt=.9)
    # spoilers
    ducktail(c, "part_spoiler_1", 1.94, lambda x: 2.120 - .115 * (x / .80) ** 2, .800, .062)
    wing(c, "part_spoiler_2", 1.860, 1.060, .900, .250, .60, attack=7, plate=(.070, .050), post="blade", sweep=-.05, droop=.03, foot_z=1.93, plate_mat="Gloss")
    wing(c, "part_spoiler_3", 1.850, 1.235, .955, .300, .38, flap=.36, attack=8, plate=(.190, .100), post="swan", foot_z=1.86)
    # wide body: smooth, no bolts
    f, r = .063, .048
    for z, a in ((S.ZF, f), (S.ZR, r)):
        Flare(c, z, a, W=.120, top=.004).build(bolts=0)
    G.full.extras["part_wide_1"] = {"trackOffset": .002, "trackOffsetRear": .026, "tireScale": 1.11}
