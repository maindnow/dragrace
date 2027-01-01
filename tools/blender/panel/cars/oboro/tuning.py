"""oboro: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *
from panel.cars.hibana.roofwing import on_roof, roof_blade


def tuning(c, nose, rear_bumper):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front ──
    k = c.variant(push(c, lambda t, x: .030 * fade(t, 3.0, 4.7), down=lambda t, x: .022 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; nose(c, k, n, (.196, .360, .530, .500), (.500, .812, .545), pitch=.068)
    G.add(n, "Gloss", edge_blade(k, 0, c.uF - .40, lambda w: .044 + .020 * smooth(w, .55, .85), th=.012, kick=lambda w: .035 * smooth(w, .7, 1)))
    k = c.variant(push(c, lambda t, x: .056 * fade(t, 3.1, 4.9), down=lambda t, x: .030 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; nose(c, k, n, (.182, .420, .545, .545), (.560, .826, .552), pitch=.080)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .36, lambda w: .082 + .020 * smooth(w, .5, .8), th=.012, inset=.10))
    G.add(n, "Carbon", canard(k, .290, -2.080, -1.800, .078, .070)); G.add(n, "Carbon", canard(k, .580, -2.020, -1.800, .050, .050))
    z = float(k.zf([[.30, .24]])[0]); G.add(n, "Chrome", tube([(.30, .104, z - .055), (.29, .232, z + .012)], .0045, 7))
    # ── rear ──
    k = c.variant(push(c, lambda t, x: .032 * fade(t, 2.6, 4.6), down=lambda t, x: .018 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear_bumper(c, k, n, wide=True, r=.047)
    G.add(n, "Carbon", strakes((.065, .185, .305), 1.74, 2.150, .115, .405, th=.009, sweep=.08))
    # ── sills ──
    k = c.variant(push(c, lambda t, x: .036 * fade(t, 1.0, 1.95), down=lambda t, x: .020 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .04))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .034 + .028 * smooth(w, .70, .97), th=.011, kick=lambda w: .085 * smooth(w, .74, 1) ** 1.5))
    # ── bonnets: two long slots beside the ridge; carbon with a wide outlet ──
    for i, (pts, x0, x1, z0, z1, m) in enumerate((
            ([(.290, -1.560, .012), (.420, -1.600, .012), (.560, -1.200, .012), (.470, -1.160, .012)], lambda z: .300 + (z + 1.56) * .42, lambda z: .412 + (z + 1.60) * .36, -1.535, -1.225, 5),
            ([(0, -1.560), (.300, -1.500, .015), (.390, -1.240, .015), (0, -1.310)], lambda z: 0 * z, lambda z: .290 + (z + 1.50) * .33, -1.500, -1.300, 3)), 1):
        n = f"part_hood_{i}"; V = BC.top(pts, ur=(0, .9), tr=(7.9, 12.9))
        if i == 1:
            BC.panel(n, c.HOOD, holes=[V])
        else:
            NOSE = rect(0, 1, 4, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
            BC.panel(n, c.HOOD.difference(NOSE), "Carbon", holes=[V], seam=c.near("lip")); BC.panel(n, c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
        BC.opening(n, V, (0, -.050, .02), "Underbody", "Underbody", .98)
        louvres(BC, n, x0, x1, z0, z1, m, mat="Gloss" if i == 1 else "Carbon")
    # ── spoilers on the roof edge ──
    R = on_roof(c)
    roof_blade(c, "part_spoiler_1", 1.380, 1.870, .595, .062, 1.590, sweep=.05)
    wing(R, "part_spoiler_2", 1.640, 1.470, .640, .225, .46, attack=6, plate=(.060, .090), mat="Carbon", stand="Gloss", foot_z=1.480)
    wing(R, "part_spoiler_3", 1.560, 1.600, .740, .270, .36, flap=.38, attack=8, plate=(.150, .110), post="swan", foot_z=1.470)
    flares(c, front=.056, rear=.056, offset=(.020, .030), W=.125)
