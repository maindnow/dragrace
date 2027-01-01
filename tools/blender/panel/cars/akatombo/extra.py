"""akatombo: oval rings, ring eyes, single cannon"""
import numpy as np
from panel.car import *
from panel.details import tip


def oval(cx, cy, a, b, tilt=0.0, n=40, e=2.5):
    """super-ellipse (x, y); tilt lifts the outer end"""
    w = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(w), np.sin(w)
    x = a * np.sign(c) * np.abs(c) ** (2 / e); y = b * np.sign(s) * np.abs(s) ** (2 / e)
    return np.stack([cx + x, cy + y + tilt * x], 1)


def eye(c, k, node, x, y, r, back, ring=True):
    """projector with a thin light ring round the bowl"""
    c.projector(node, k, x, y, r=r * .62, back=back, bezel=.95)
    if ring:
        z = float(k.zf([[x, y]])[0]) + back - .012
        m = revolve([(r * 1.42, .006), (r * 1.42, -.003), (r * 1.34, -.006), (r * 1.20, -.006), (r * 1.14, -.002), (r * 1.14, .006)], 30, axis=(0, 0, 1), center=(x, y, z), angle=50)
        c.G.add(node, "HeadlightEmit", m)


def split_panel(k, node, region, holes, holes_l, mat="Paint"):
    """panel whose two sides differ: holes on the right, holes_l on the left"""
    k.panel(node, region, mat, holes=holes, sym=False); k.panel(node, region, mat, holes=holes_l, sym=False, flip=True)


def cannon(c, node, x, y, z, r, slash=.18):
    c.G.put(node, tip((x, y, z), r, squash=.92, slash=slash, segs=32), sym=False)
    for n in "LR":
        c.G.full.empty(f"exhaust_{n}", (x, y, z + .02))


def shelf(c, front, xl, L):
    """strip between rear screen and boot lid whose ends follow the edge of the quarter panels (the one of the kit is square)"""
    BC, U = c.BC, c.UB; X = c.S.X2
    q = np.linspace(0, xl, 24); z = np.linspace(float(front(xl)), float(front(xl)) - L, 12)[1:]
    e = np.linspace(float(X(z[-1])), 0, 24)[1:]
    P = np.concatenate([np.stack([q, front(q)], 1), np.stack([X(z), z], 1), np.stack([e, z[-1] + 0 * e], 1)])
    g = BC.shell.inv(P, "top", tr=(7.9, 13.0), ur=(U - .95, U)); g[0, 0] = g[-1, 0] = U
    c.SHELF = poly(g)


def calm_glass(c, keep=.25):
    """side panes: normals of a nearly flat pane (the plan curve of the cabin bends light tubes into blobs). keep: share of the curvature that stays"""
    for m in c.G.half.nodes["body"]["Glass"]:
        if len(m.v) < 4 or np.abs(m.n[:, 0]).mean() < .55:
            continue
        x, y, z = m.v.T; y0, z0 = y.mean(), z.mean(); y, z = y - y0, z - z0
        q = np.linalg.lstsq(np.stack([0 * y + 1, y, z, y * y, y * z, z * z], 1), x, rcond=None)[0]
        n = unit(np.stack([0 * y + 1, -(q[1] + keep * (2 * q[3] * y + q[4] * z)), -(q[2] + keep * (2 * q[5] * z + q[4] * y))], 1))
        m.n = n * np.sign((n * m.n).sum(1).mean())
