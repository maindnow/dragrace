"""Smooth implicit body surfaces: curves, blends, 2D outlines, meshing with exact projection and analytic normals."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, spline_filter1d, map_coordinates
from .mesh import split, unit


class Curve:
    """1D design curve: monotone interpolation of control points, then Gaussian smoothing -> curvature continuous."""

    def __init__(self, pts, s=0.06, step=0.004):
        p = np.asarray(sorted(pts), float)
        t, v = p[:, 0], p[:, 1]
        pad = 4 * s + 0.05
        self.t0, self.h = t[0] - pad, step
        T = np.arange(t[0] - pad, t[-1] + pad + step, step)
        if len(t) == 1:
            V = np.full(len(T), v[0])
        else:
            f = PchipInterpolator(t, v)
            k0, k1 = f(t[0], 1), f(t[-1], 1)
            V = np.where(T < t[0], v[0] + (T - t[0]) * k0, np.where(T > t[-1], v[-1] + (T - t[-1]) * k1, f(np.clip(T, t[0], t[-1]))))
        if s > 0:
            V = gaussian_filter1d(V, s / step, mode="nearest")
        self.lo, self.hi = V[0], V[-1]
        self.k0, self.k1 = (V[1] - V[0]) / step, (V[-1] - V[-2]) / step
        self.n, self.c = len(T), spline_filter1d(V, 3, mode="mirror")

    def __call__(self, x):
        x = np.asarray(x, float)
        u = (x - self.t0) / self.h
        r = map_coordinates(self.c, [np.clip(u, 0, self.n - 1).ravel()], order=3, mode="mirror", prefilter=False).reshape(x.shape)
        return r + np.minimum(u, 0) * self.h * self.k0 + np.maximum(u - self.n + 1, 0) * self.h * self.k1

    def d(self, x, e=0.004):
        return (self(x + e) - self(x - e)) / (2 * e)


def smax(a, b, r):
    """C2 blend of two surfaces, r ~ fillet radius"""
    k = 2.2 * r
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * h * k / 6


def smin(a, b, r):
    return -smax(-a, -b, r)


def step(x, a, b):
    """C2 smooth step"""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def bump(x, c, w):
    return np.exp(-(((x - c) / w) ** 2))


def ridge(d, r=0.004, L=0.05):
    """sharp crest with exponential shoulders, for character lines"""
    return np.exp(-(np.sqrt(d * d + r * r) - r) / L)


class Outline:
    """closed 2D outline with rounded corners; calling it gives the signed distance (negative inside)"""

    def __init__(self, pts, r=0.02, seg=0.01):
        P = [(p[0], p[1], p[2] if len(p) > 2 else r) for p in pts]
        n = len(P)
        out = []
        for i in range(n):
            p0, p1, p2 = np.array(P[i - 1][:2]), np.array(P[i][:2]), np.array(P[(i + 1) % n][:2])
            a, b = p0 - p1, p2 - p1
            la, lb = np.linalg.norm(a), np.linalg.norm(b)
            a, b = a / la, b / lb
            c = np.clip(a @ b, -1, 1)
            th = np.arccos(c)
            t = min(P[i][2] / np.tan(th / 2) if th < np.pi - 1e-3 else 0, la * 0.48, lb * 0.48)
            if t < 1e-5:
                out.append(p1)
                continue
            # quintic-ish corner via cubic bezier (curvature continuous enough)
            q0, q3 = p1 + a * t, p1 + b * t
            q1, q2 = p1 + a * t * 0.42, p1 + b * t * 0.42
            u = np.linspace(0, 1, 9)[:, None]
            out.extend((1 - u) ** 3 * q0 + 3 * (1 - u) ** 2 * u * q1 + 3 * (1 - u) * u * u * q2 + u ** 3 * q3)
        self.p = np.array(out)

    def __call__(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        s = x.shape
        x, y = x.ravel(), y.ravel()
        A = self.p
        B = np.roll(A, -1, 0)
        best = np.full(x.size, 1e9)
        ins = np.zeros(x.size, bool)
        for a, b in zip(A, B):
            e = b - a
            L = e @ e
            if L < 1e-14:
                continue
            wx, wy = x - a[0], y - a[1]
            t = np.clip((wx * e[0] + wy * e[1]) / L, 0, 1)
            best = np.minimum(best, (wx - e[0] * t) ** 2 + (wy - e[1] * t) ** 2)
            if a[1] != b[1]:
                c = (a[1] > y) != (b[1] > y)
                ins ^= c & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0])
        d = np.sqrt(best)
        return np.where(ins, -d, d).reshape(s)


def ellipse(cx, cy, rx, ry=None, n=40):
    ry = ry or rx
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    o = Outline([(0, 0), (1, 0), (0, 1)])
    o.p = np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)
    return o


def grad(f, p, h=4e-4):
    g = np.zeros_like(p)
    for k in range(3):
        e = np.zeros(3)
        e[k] = h
        g[:, k] = (f(p + e) - f(p - e)) / (2 * h)
    return g


def project(f, p, it=3):
    for _ in range(it):
        g = grad(f, p)
        p = p - np.clip(f(p) / np.maximum((g * g).sum(1), 0.05), -0.02, 0.02)[:, None] * g
    return p


def polygonise(f, lo, hi, h=0.012, B=8, lips=1.9):
    """marching cubes on a sparse block grid, vertices projected onto f = 0"""
    from skimage.measure import marching_cubes
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    nb = np.ceil((hi - lo) / (h * B)).astype(int)
    n = nb * B + 1
    c = [lo[k] + (np.arange(nb[k]) + 0.5) * h * B for k in range(3)]
    C = np.stack(np.meshgrid(*c, indexing="ij"), -1).reshape(-1, 3)
    fc = f(C)
    act = np.abs(fc) < h * B * 0.87 * lips
    vol = np.repeat(np.repeat(np.repeat(np.sign(fc).reshape(nb), B, 0), B, 1), B, 2).astype(np.float32)
    vol = np.pad(vol, ((0, 1),) * 3, mode="edge")
    known = np.zeros(n, bool)
    off = np.stack(np.meshgrid(*[np.arange(B + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
    bi = np.stack(np.unravel_index(np.flatnonzero(act), nb), 1) * B
    ids = (bi[:, None] + off[None]).reshape(-1, 3)
    known[ids[:, 0], ids[:, 1], ids[:, 2]] = True
    I = np.argwhere(known)
    vals = np.concatenate([f(lo + q * h) for q in np.array_split(I, max(1, len(I) // 400000))])
    vol[I[:, 0], I[:, 1], I[:, 2]] = vals
    v, t, _, _ = marching_cubes(vol, 0.0, allow_degenerate=False)
    v = lo + v * h
    v = project(f, v)
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    g = grad(f, v[t].mean(1))
    if np.median((fn * g).sum(1)) < 0:
        t = t[:, ::-1]
    return v, t.astype(int)


class Sheet:
    """labelled surface mesh of one implicit field"""

    def __init__(self, f, lo, hi, h=0.012, half=True):
        self.f = f
        self.v, self.t = polygonise(f, lo, hi, h)
        self.lab = np.zeros(len(self.t), int)
        self.names = ["paint"]
        if half:
            self.cut(lambda p: p[:, 0], "neg")
            self.v[np.abs(self.v[:, 0]) < 1e-6, 0] = 0
            self.keep(~self.is_("neg"))

    def id(self, name):
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)

    def is_(self, *names):
        return np.isin(self.lab, [self.names.index(n) for n in names if n in self.names])

    def keep(self, m):
        self.t, self.lab = self.t[m], self.lab[m]
        used = np.zeros(len(self.v), bool)
        used[self.t.ravel()] = True
        ix = np.cumsum(used) - 1
        self.v, self.t = self.v[used], ix[self.t]

    def _split(self, g, mask, level=0.0):
        G = g(self.v) - level
        if not mask.any():
            return G
        v2, t2, par, (a, b, t) = split(self.v, self.t, G, mask=mask, eps=2e-5)
        n0 = len(self.v)
        if len(a):
            pa, pb = self.v[a], self.v[b]
            lo, hi = np.zeros(len(a)), np.ones(len(a))
            ga, gb = G[a], G[b]
            fa, fb = ga.copy(), gb.copy()
            for _ in range(4):  # regula falsi with guard on the projected edge
                t = lo + (hi - lo) * np.clip(fa / (fa - fb), 0.05, 0.95)
                q = project(self.f, pa + (pb - pa) * t[:, None], 1)
                q[(pa[:, 0] == 0) & (pb[:, 0] == 0), 0] = 0
                gq = g(q) - level
                s = np.sign(gq) == np.sign(ga)
                lo, fa = np.where(s, t, lo), np.where(s, gq, fa)
                hi, fb = np.where(s, hi, t), np.where(s, fb, gq)
            t = lo + (hi - lo) * np.clip(fa / (fa - fb + 1e-30), 0, 1)
            q = project(self.f, pa + (pb - pa) * t[:, None], 2)
            q[(pa[:, 0] == 0) & (pb[:, 0] == 0), 0] = 0
            v2[n0:] = q
        self.v, self.t, self.lab = v2, t2, self.lab[par]
        G2 = np.concatenate([np.where(np.abs(G) < 2e-5, 0, G), np.zeros(len(v2) - n0)])
        return G2

    def cut(self, g, name, only=None, where=None):
        """label the part with g < 0. only = labels that may change, where = extra vertex predicate"""
        m = np.ones(len(self.t), bool) if only is None else self.is_(*only)
        if where is not None:
            m &= where(self.v)[self.t].all(1)
        G = self._split(g, m)
        m = np.ones(len(self.t), bool) if only is None else self.is_(*only)
        if where is not None:
            m &= where(self.v[self.t].mean(1))
        s = G[self.t]
        inside = s.sum(1) < 0
        self.lab[m & inside] = self.id(name)

    def gap(self, g, w=0.0045, only=("paint",), name="gap", where=None):
        """shut line: the band 0 < g < w becomes a groove"""
        g0 = g

        def g(p):  # distance along the surface, so the groove keeps a constant width
            G = grad(g0, p, 3e-4)
            n = unit(grad(self.f, p))
            G -= n * (G * n).sum(1, keepdims=True)
            return g0(p) / np.clip(np.linalg.norm(G, axis=1), .15, 2.0)

        sel = lambda: self.is_(*only) & (True if where is None else where(self.v[self.t].mean(1)))
        self._split(g, sel())
        G = self._split(g, sel(), w)
        s = (G + w)[self.t]
        self.lab[sel() & (s.min(1) >= -1e-4) & (s.max(1) <= w + 1e-4)] = self.id(name)

    def line(self, g, only=None):
        """insert an edge loop without changing labels (crisp character lines)"""
        self._split(g, np.ones(len(self.t), bool) if only is None else self.is_(*only))

    def normals(self):
        self.n = unit(grad(self.f, self.v))
        self.n[self.v[:, 0] == 0, 0] = 0
        self.n = unit(self.n)
        return self.n
