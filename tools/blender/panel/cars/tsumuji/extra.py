"""tsumuji: two-tone panels, rectangular lamps, twin pipes, plate in the tail panel"""
import numpy as np
from panel.car import *

SPLIT = 3.0                                          # ring 3, the lower crease, is the border between paint and black


def two(c, k, node, region, holes=(), low="Gloss", **q):
    """panel whose part below the lower crease is black; the border is a tight seam on the crease"""
    c.LINES["two"] = np.array([[-1, SPLIT], [99, SPLIT]]); s = c.near("two")
    for r, m in ((region.intersection(rect(-1, 99, SPLIT, 99)), "Paint"), (region.intersection(rect(-1, 99, -2, SPLIT)), low)):
        for g in polys(r):
            if g.area > 1e-4:
                k.panel(node, g, m, holes=[h for h in holes if h.intersects(g)], seam=s, **q)


def sealed(c, node, k, x0, x1, y0, y1, back):
    """rectangular lamp unit: bright bowl, light field with a dark bar across, thin frame of light on top"""
    q = k.front([(x0, y0, .008), (x1, y0 + (x1 - x0) * .02, .008), (x1, y1 + (x1 - x0) * .07, .008), (x0, y1, .008)], 4)
    c.light_bar(node, k, q, "Chrome", back=back, bevel=.010)
    for a, b in ((.10, .44), (.56, .90)):
        h = y1 - y0
        e = k.front([(x0 + .012, y0 + h * a, .004), (x1 - .012, y0 + h * a, .004), (x1 - .012, y0 + h * b, .004), (x0 + .012, y0 + h * b, .004)], 3)
        c.light_bar(node, k, e, "HeadlightEmit", back=back - .006)


def twin(c, node, xs, y, z, r, **k):
    """two straight pipes side by side on the left"""
    for x in xs:
        c.G.put(node, tip((x, y, z), r, **k), sym=False)
    for n in "LR":
        c.G.full.empty(f"exhaust_{n}", (float(np.mean(xs)), y, z + .02))


def plate_on(c, node, y, z, w=.46, h=.100):
    from neon.parts import plate
    c.G.put(node, plate((0, y, z), 0, w, h), sym=False)
    c.G.full.empty("plate_R", (0, y, z + .008))


def calm_glass(c, keep=.25):
    """side panes: normals of a nearly flat pane (the plan curve of the cabin bends light tubes into blobs). keep: share of the curvature that stays"""
    for m in c.G.half.nodes["body"]["Glass"]:
        if len(m.v) < 4 or np.abs(m.n[:, 0]).mean() < .55:
            continue
        x, y, z = m.v.T; y0, z0 = y.mean(), z.mean(); y, z = y - y0, z - z0
        q = np.linalg.lstsq(np.stack([0 * y + 1, y, z, y * y, y * z, z * z], 1), x, rcond=None)[0]
        n = unit(np.stack([0 * y + 1, -(q[1] + keep * (2 * q[3] * y + q[4] * z)), -(q[2] + keep * (2 * q[5] * z + q[4] * y))], 1))
        m.n = n * np.sign((n * m.n).sum(1).mean())
