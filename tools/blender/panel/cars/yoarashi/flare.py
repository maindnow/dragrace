"""Box arches as their own mesh on a polar grid: flat face, one sharp edge, steep wall that dives into the skin. The edges are grid lines,
so they stay straight where a blister in the skin would be cut by crease rows (jagged edge of arches("box"))."""
import numpy as np
from neon.prims import grid
from panel.tuning import Flare
from panel.form import softmax0
from panel.details import facing
from panel.surf import smooth


def squircle(th, L0, L1, H, p):
    """radius of a box with half lengths L0 (front), L1 (rear), height H over the axle; upright below it"""
    c, s = np.cos(th), np.sin(th); a = np.where(c < 0, L0, L1)
    return ((np.abs(c) / a) ** p + (np.maximum(s, 0) / H) ** p) ** (-1 / p)


class BoxFlare(Flare):
    def __init__(s, car, zc, A, face=(.445, .445, .395), foot=(.475, .475, .425), p=5.0, crown=.010, edge=.0045, rim=0.0, sink=.014, ends=(-.40, -.40), n=121, slope=None):
        """A how far the face stands out of the (smoothed) body, face/foot: front, rear, top of the flat face and of the foot of its wall, p squareness;
        rim > 0: the foot stands off the skin by that much (bolt-on part) instead of diving into it"""
        S = car.S; s.car, s.zc, s.A = car, zc, A; s.R0 = S.RA - .004
        # finer steps round the corners of the box
        w = np.linspace(ends[1], np.pi - ends[0], 4000); k = 1 + 2.5 * np.exp(-((w - np.pi * .27) / .22) ** 2) + 2.5 * np.exp(-((w - np.pi * .73) / .22) ** 2)
        k = np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)]; th = np.interp(np.linspace(0, k[-1], n), k, w); s.th = th; sn, cs = np.sin(th), np.cos(th)
        r1 = np.maximum(squircle(th, *face, p), s.R0 + .030); r2 = np.maximum(squircle(th, *foot, p), r1 + .016); s.ro = r2
        from scipy.ndimage import gaussian_filter1d as gf
        Q = np.linspace(0, 1, 9); rr = s.R0 + (r2[:, None] - s.R0) * Q
        zy = np.stack([zc + rr * cs[:, None], S.R + rr * sn[:, None]], 2)
        x = car.body.raw(*car.body.inv(zy.reshape(-1, 2), "side", tr=(-.0, 7.9)).T)[:, 0].reshape(n, 9)
        xs = gf(gf(x, 7, axis=0, mode="nearest"), 1.0, axis=1, mode="nearest")
        g = lambda r: np.stack([np.interp(q, Q, v) for q, v in zip((r - s.R0[..., None] if np.ndim(s.R0) else r - s.R0) / (r2 - s.R0)[:, None], xs)])
        # rows: lip edge, face, edge with a small radius, wall, foot
        d = (r2 - r1)[:, None]; e = edge
        R = np.concatenate([np.stack([s.R0 + 0 * r1, s.R0 + .003 + 0 * r1, s.R0 + (r1 - s.R0) * .35, s.R0 + (r1 - s.R0) * .7, r1 - e * 1.5, r1 - e * .7, r1, r1 + e * .5], 1), r1[:, None] + e * .8 + (d - e * .8) * np.array([0, .33, .66, .90, 1.0])], 1)
        b = g(R); m = (R - s.R0) / (r1 - s.R0)[:, None]
        top = A + crown * 4 * np.clip(m, 0, 1) * (1 - np.clip(m, 0, 1)) * .25
        low = rim if rim else -sink
        q = np.clip((R - r1[:, None]) / d, 0, 1); h = top + (low - top) * q
        h[:, 0] -= .004; h[:, 5] -= e * .10; h[:, 6] = A - e * .42; h[:, 7] = A - e * 1.15
        # the face is flat in itself: it follows the skin only from top to bottom of the arch edge, not its bulge
        s.P = np.stack([b + h, S.R + R * sn[:, None], zc + R * cs[:, None]], 2)
        s.base = xs[:, -1]; s.rim = np.full(n, rim)

    def track(s):
        """x of the wheel centre that puts the tyre flush with the lip (same allowance as Form.body)"""
        S = s.car.S; a = np.degrees(s.th); k = (a >= 25) & (a <= 155); low = np.where(np.abs(a - 90) > 41, .004 + .009 + S.st["flush"], 0)
        return round(float((s.P[:, 0, 0] + low)[k].min()) - S.TYRE / 2 - .009 - S.st["flush"], 4)
