"""kagero: visor cabin, half-raised lamp lids, boomerang lamps"""
import numpy as np
from panel.car import *


def visor(c, **k):
    """glass house with black pillars all round under a painted roof"""
    G = c.G; put, add = G.panel, G.add
    inside = []

    def panel(node, cut, region, mat="Paint", seam=None, **q):
        black = mat == "Paint" and node == "body" and cut is c.C.cut and region.bounds[1] < 1.5
        inside.append(1); r = put(node, cut, region, "Gloss" if black else mat, seam=seam, **q); inside.pop()
        return r

    def plain(node, mat, m, sym=True):              # the pillar root is the only painted piece added outside of a panel
        add(node, "Gloss" if mat == "Paint" and not inside else mat, m, sym)
    G.panel, G.add = panel, plain
    c.glasshouse(**k)
    del G.panel, G.add


def shelf(c, front, xl, L, mat="Paint"):
    """strip between rear screen and boot lid whose ends follow the edge of the quarter panels (the one of the kit is square)"""
    BC, U = c.BC, c.UB; X = c.S.X2
    q = np.linspace(0, xl, 24); z = np.linspace(float(front(xl)), float(front(xl)) - L, 12)[1:]
    e = np.linspace(float(X(z[-1])), 0, 24)[1:]
    P = np.concatenate([np.stack([q, front(q)], 1), np.stack([X(z), z], 1), np.stack([e, z[-1] + 0 * e], 1)])
    g = BC.shell.inv(P, "top", tr=(7.9, 13.0), ur=(U - .95, U)); g[0, 0] = g[-1, 0] = U
    c.SHELF = poly(g)


LID = dict(a=(.345, -1.700), b=(.590, -1.615), c=(.605, -1.385), d=(.375, -1.415))             # front inner, front outer, rear outer, rear inner (x, z)


def lid_hole(c, grow=.005):
    q = np.array([LID[k] for k in "abcd"]); m = q.mean(0); q = m + (q - m) * (1 + grow / .11)
    return c.BC.top([(x, z, .014) for x, z in q], 4, .02, ur=(0, .85), tr=(7.9, 12.5))


def lids(c, lift=.058):
    """pop-up lamps resting half open: lid hinged at the rear, slim light field under its front edge"""
    S, A = c.S, c.G.add
    a, b, cc, d = (np.array(LID[k]) for k in "abcd")
    w, v = np.linspace(0, 1, 13), np.linspace(0, 1, 13)

    def pt(i, j):                                   # i across, j front -> rear
        f = (a + (b - a) * i) * (1 - j) + (d + (cc - d) * i) * j
        h = lift * (1 - j) ** 1.05 + .006 * np.sin(np.pi * np.clip(i, 0, 1)) * (1 - j) + .0015
        return np.stack([f[0], float(S.top(np.array([f[0]]), np.array([f[1]]))[0]) + h, f[1]])
    G = np.array([[pt(i, j) for j in v] for i in w])
    up = lambda m: m if m.n[:, 1].sum() > 0 else m.flip()
    A("body", "Paint", up(grid(G, angle=40)))
    base = lambda P, dy: np.stack([P[:, 0], S.top(P[:, 0], P[:, 2]) - dy, P[:, 2]], 1)
    for P, n in ((G[0], (-1, 0, 0)), (G[-1], (1, 0, 0)), (G[:, -1], (0, 0, 1))):
        A("body", "Paint", facing(grid(np.stack([P, base(P, .020)]), angle=40), n))
    e = G[:, 0]; n = unit(np.array([-(b - a)[1], 0, (b - a)[0]])); n = n if n[2] < 0 else -n       # front edge, direction it looks
    t = e - [0, .009, 0]
    A("body", "Paint", facing(grid(np.stack([e, t, t - n * .012]), angle=40), n))
    bk, bt = t - n * .040 - [0, .004, 0], base(e - n * .040, -.002); fl = base(e, .012)
    A("body", "Gloss", facing(grid(np.stack([t - n * .010, bk]), angle=40), (0, -1, 0)))
    A("body", "Gloss", facing(grid(np.stack([bk, bt]), angle=40), n)); A("body", "Gloss", up(grid(np.stack([bt, fl]), angle=40)))
    k = slice(1, -1); q = t[k] - n * .016
    A("body", "HeadlightEmit", facing(grid(np.stack([q - [0, .003, 0], q - [0, .012, 0]]), angle=40), n))
    for i in (.30, .68):
        P = (1 - i) * bt[0] + i * bt[-1]; y = .5 * (np.interp(i, w, bk[:, 1]) + np.interp(i, w, bt[:, 1])) - .004
        for m, l in projector(np.array([P[0], y, P[2]]) + n * .012, .0115, tuple(n)).items():
            A("body", m, join(l))
    g = np.stack([t[k] - n * .004 - [0, .001, 0], fl[k] - n * .004 + [0, .012, 0]]); A("body", "HeadlightGlass", facing(grid(g, angle=40), n))


def calm_glass(c, keep=.25):
    """side panes: normals of a nearly flat pane (the plan curve of the cabin bends light tubes into blobs). keep: share of the curvature that stays"""
    for m in c.G.half.nodes["body"]["Glass"]:
        if len(m.v) < 4 or np.abs(m.n[:, 0]).mean() < .55:
            continue
        x, y, z = m.v.T; y0, z0 = y.mean(), z.mean(); y, z = y - y0, z - z0
        q = np.linalg.lstsq(np.stack([0 * y + 1, y, z, y * y, y * z, z * z], 1), x, rcond=None)[0]
        n = unit(np.stack([0 * y + 1, -(q[1] + keep * (2 * q[3] * y + q[4] * z)), -(q[2] + keep * (2 * q[5] * z + q[4] * y))], 1))
        m.n = n * np.sign((n * m.n).sum(1).mean())
