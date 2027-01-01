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


def engine_deck(c, x1, z0, z1, depth=.005):
    """black deck between the tapering canopy and the painted hips, up to the engine lid"""
    S, cab = c.S, c.cab
    u = np.linspace(cab.br[2], cab.br[4], 60); p = cab.raw(u, cab.t_over(u, S.top, 0.0))
    foot = lambda z: np.interp(z, p[:, 2], p[:, 0] - .025, right=0)
    z = np.linspace(0, 1, 46); x = np.linspace(0, 1, 15)
    Z = z0 + (z1(x1) - z0) * z
    G = []
    for q in x:
        X = np.where(Z > 1.20, x1 * q, foot(Z) + (x1 - foot(Z)) * q); W = z0 + (z1(X) - z0) * z
        G.append(np.stack([X, S.top(X, W) - depth, W], 1))
    G = np.stack(G); m = grid(G, angle=60)
    c.G.add("body", "Gloss", m if m.n[:, 1].sum() > 0 else m.flip())
    for i in range(5):                              # cooling slats beside the engine window
        a = .88 + .105 * i; b = a + .075; X = np.linspace(float(foot(a)) + .070, x1 - .035, 6)
        A, B = S.top(X, 0 * X + a) - .004, S.top(X, 0 * X + b) + .016
        m = grid(np.stack([np.stack([X, A, 0 * X + a], 1), np.stack([X, B, 0 * X + b], 1), np.stack([X, B - .005, 0 * X + b + .002], 1), np.stack([X, A - .002, 0 * X + a + .03], 1)]), angle=40)
        c.G.add("body", "Trim", m if m.n[:, 1].sum() > 0 else m.flip())


def calm_glass(c, keep=.25, upright=.25, tilt=0.0):
    """side panes: normals of a nearly flat pane (the plan curve of the cabin bends light tubes into blobs). keep: share of the curvature along the car that stays, upright: across it, tilt: normals turned up (rad)"""
    for m in c.G.half.nodes["body"]["Glass"]:
        if len(m.v) < 4 or np.abs(m.n[:, 0]).mean() < .55:
            continue
        x, y, z = m.v.T; y0, z0 = y.mean(), z.mean(); y, z = y - y0, z - z0
        q = np.linalg.lstsq(np.stack([0 * y + 1, y, z, y * y, y * z, z * z], 1), x, rcond=None)[0]
        n = unit(np.stack([0 * y + 1, tilt - (q[1] + upright * 2 * q[3] * y + keep * q[4] * z), -(q[2] + keep * (2 * q[5] * z + q[4] * y))], 1))
        m.n = n * np.sign((n * m.n).sum(1).mean())
