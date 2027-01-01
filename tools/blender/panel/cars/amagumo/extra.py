"""amagumo: black canopy, engine slats, plate, hexagonal tips"""
import numpy as np
from panel.car import *
from panel.details import disc_fan


def canopy(c, split, **k):
    """glass house whose roof, headers and front pillars are black; the rear pillar behind `split` (z at the belt) stays painted"""
    put = c.G.panel; us = float(c.cz(split))

    def panel(node, cut, region, mat="Paint", seam=None, **q):
        if mat != "Paint" or node != "body":
            return put(node, cut, region, mat, seam=seam, **q)
        if cut is c.C.cut and region.bounds[0] > c.UA - .2 and region.bounds[1] < 1.5:       # pillars
            s2 = lambda a, b: seam(a, b) | (np.abs(a[:, 0] - us) + np.abs(b[:, 0] - us) < 1e-6)
            put(node, cut, biggest(region.intersection(rect(-1, us, -1, 9))), "Gloss", seam=s2, **q)
            return put(node, cut, biggest(region.intersection(rect(us, 99, -1, 9))), "Paint", seam=s2, **q)
        return put(node, cut, region, "Gloss", seam=seam, **q)
    c.G.panel = panel
    c.glasshouse(**k)
    del c.G.panel


def glass_y(c, x, z):
    t = np.linspace(.1, 2.6, 80); p = c.cab.raw(np.full(80, c.cab.U - max(x, .001)), t)
    return float(np.interp(-z, -p[:, 2], p[:, 1]))


def engine_slats(c, z0, z1, n, x0, x1):
    """broad blades over the engine window, each one standing off the glass at its rear edge"""
    p = (z1 - z0) / n
    for i in range(n):
        z = z0 + p * i; h = x0 + (x1 - x0) * i / max(1, n - 1); x = np.linspace(0, h, 9)
        a, b = (np.array([glass_y(c, q, z + d) for q in x]) for d in (0, p * .86)); P = lambda y, d: np.stack([x, y, z + d + .05 * x ** 2], 1)
        m = grid(np.stack([P(a + .003, 0), P(a + .012, .004), P(b + .024, p * .86), P(b + .017, p * .90), P(a + .002, .006)]), angle=30)
        c.G.add("body", "Gloss", m if m.n[np.abs(m.v[:, 1] - m.v[:, 1].max()) < .02, 1].sum() > 0 else m.flip())


def plate_on(c, node, y, z, w=.46, h=.100):
    from neon.parts import plate
    c.G.put(node, plate((0, y, z), 0, w, h), sym=False)
    c.G.full.empty("plate_R", (0, y, z + .008))
