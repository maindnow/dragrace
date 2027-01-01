"""Feature-line surfaces.

A `Shell` is a closed belt of patches between feature rings: nose -> corner -> side -> corner -> tail, and over the
shoulder on to a top surface. Parameters: u runs around the car (0 = nose centre), t runs up the section:
t = k is ring k, k±.1 its crease radius, then one unit of shoulder fillet, then the top (one unit = `reach` metres inwards).
Everything is a closed-form function, so positions and normals are exact at any mesh density."""
import numpy as np
from scipy.interpolate import CubicSpline, BSpline
from scipy.spatial import cKDTree


class Line:
    """design curve from a few control points (clamped cubic B-spline, so it never overshoots). Straight outside its range."""

    def __init__(s, pts, k=3):
        p = np.asarray(pts, float)
        k = min(k, len(p) - 1)
        n = len(p)
        kn = np.r_[np.zeros(k), np.linspace(0, 1, n - k + 1), np.ones(k)]
        w = np.linspace(0, 1, 40 * n)
        q = BSpline(kn, p, k)(w)
        s.a, s.b = q[0, 0], q[-1, 0]
        keep = np.r_[True, np.diff(q[:, 0]) > 1e-9]
        s.c = CubicSpline(q[keep, 0], q[keep, 1], bc_type="natural")
        s.ya, s.yb = s.c(s.a), s.c(s.b)
        s.da, s.db = s.c(s.a, 1), s.c(s.b, 1)

    def __call__(s, x):
        x = np.asarray(x, float)
        y = s.c(np.clip(x, s.a, s.b))
        return y + np.where(x < s.a, (x - s.a) * s.da, 0) + np.where(x > s.b, (x - s.b) * s.db, 0)


K = lambda v: (lambda x: np.full(np.shape(x), float(v)))
smooth = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def section(y, Y, V, crown, h, out=None):
    """piecewise crowned section with rounded creases. y (N), knots Y (N,K), values V (N,K,D), crown (N,K-1), h (N,K) half width of the
    crease radius, out (N,D) crown direction"""
    n, k = Y.shape
    r = np.arange(n)
    out = np.ones((n, V.shape[2])) if out is None else out

    def seg(j, q, d=False):
        a, b = Y[r, j], Y[r, j + 1]
        L = np.maximum(b - a, 1e-9)
        w = (q - a) / L
        if d:
            return (V[r, j + 1] - V[r, j]) / L[:, None] + (crown[r, j] * 4 * (1 - 2 * w) / L)[:, None] * out
        return V[r, j] + (V[r, j + 1] - V[r, j]) * w[:, None] + (crown[r, j] * 4 * w * (1 - w))[:, None] * out
    j = np.clip((y[:, None] >= Y[:, 1:-1]).sum(1), 0, k - 2)
    P = seg(j, y)
    for c in range(1, k - 1):  # Hermite blend over the crease
        m = np.abs(y - Y[:, c]) < h[:, c]
        if m.any():
            a, b = Y[:, c] - h[:, c], Y[:, c] + h[:, c]
            j0, j1 = np.full(n, c - 1), np.full(n, c)
            p0, p1, d0, d1 = seg(j0, a), seg(j1, b), seg(j0, a, True), seg(j1, b, True)
            L = (2 * h[:, c])[:, None]
            w = ((y - a) / np.maximum(2 * h[:, c], 1e-9))[:, None]
            H = p0 * (1 + 2 * w) * (1 - w) ** 2 + p1 * w * w * (3 - 2 * w) + L * (d0 * w * (1 - w) ** 2 - d1 * w * w * (1 - w))
            P = np.where(m[:, None], H, P)
    return P


class Top:
    """height field y(x, z): feature lines at |x| = X_k(z) with heights Y_k(z), crowned between them"""

    def __init__(s, lines, crown, h):
        s.lines, s.crown, s.h = lines, crown, h

    def __call__(s, x, z):
        x, z = np.abs(np.asarray(x, float).ravel()), np.asarray(z, float).ravel()
        X = np.stack([f(z) for f, _ in s.lines], 1)
        V = np.stack([g(z) for _, g in s.lines], 1)[:, :, None]
        n = len(x)
        cr = np.stack([c(z) for c in s.crown], 1)
        # mirror the first segment so that the centre line is smooth
        X = np.concatenate([-X[:, 1:2], X[:, 1:]], 1)
        V0 = V[:, :1] - V[:, 1:2]
        V = np.concatenate([V[:, 1:2], V[:, 1:]], 1)
        cr = cr.copy()
        cr[:, 0] = V0[:, 0, 0]
        return section(x, X, V, cr, np.tile(s.h, (n, 1)))[:, 0]


class Ring:
    """one feature line round the car. nose(x)->z, side(z)->x, tail(x)->z; hf/hr: size of the plan corners; y: height as function of u"""

    def __init__(s, nose, side, tail, hf, hr, y=None):
        s.nose, s.side, s.tail, s.h, s.y = nose, side, tail, (hf, hr), y
        s.c = []
        for f, h, sg in ((nose, hf, 1), (tail, hr, -1)):
            x = np.array([.8])
            for _ in range(60):
                x = side(f(x))
            z = f(x)
            xa, zb = x - h, z + sg * h
            A, B = np.r_[xa, f(xa)], np.r_[side(zb), zb]
            e = 1e-4
            ta = np.r_[e, f(xa + e) - f(xa)]; tb = np.r_[side(zb) - side(zb + sg * e), -sg * e]
            ta, tb = ta / np.linalg.norm(ta), tb / np.linalg.norm(tb)
            q = .70 * h * 1.0
            s.c.append((float(xa[0]), float(zb[0]), np.stack([A, A + ta * q, B + tb * q, B])))


class Shell:
    LN, LC = .62, .28
    warn = .15                          # metres; set to .001 to see every projected point that misses the skin (outlines that run off the edge are fine)
    upright = False                     # True: columns of the flank stand upright (only for rings of nearly equal length)

    def __init__(s, rings, crown, h, top, hs, zn=(-2.0, 2.1), reach=.35, deform=None, straight=None):
        """crown/h: functions of u for every segment / ring; hs(u): size of the shoulder radius"""
        s.rings, s.crown, s.h, s.top, s.hs, s.reach, s.deform = rings, crown, h, top, hs, reach, deform
        s.zn, s.straight = zn, straight
        s.LS = zn[1] - zn[0]
        s.br = np.cumsum([0, s.LN, s.LC, s.LS, s.LC, s.LN])
        s.U = s.br[-1]
        s.k = len(rings)
        s.tmax = s.k + 1
        s._inv = {}

    def uz(s, z):
        return s.br[2] + (np.asarray(z, float) - s.zn[0])

    def _phi(s, u):
        return np.pi / 2 * (smooth(u, s.br[1], s.br[2]) + smooth(u, s.br[3], s.br[4]))

    def inward(s, u):
        p = s._phi(u)
        return np.stack([-np.sin(p), np.cos(p)], 1)

    def path(s, inn, w):
        """top view of the way inwards. With `straight` the columns of the corners bend parallel to the car axis,
        so that bonnet, boot lid and roof get a square grid"""
        w = w[:, None]
        if not s.straight:
            return inn * w
        q = np.where(w < .022, w, .022 + s.straight * (1 - np.exp(-np.maximum(w - .022, 0) / s.straight)))
        ax = np.stack([0 * inn[:, 0], np.where(inn[:, 1] >= 0, 1.0, -1.0)], 1)
        return inn * q + ax * (w - q)

    def ring(s, k, u):
        """(x, z) of ring k"""
        r, b = s.rings[k], s.br
        out = np.zeros((len(u), 2))
        for i in range(5):
            m = (u >= b[i] - (1e9 if i == 0 else 0)) & (u < b[i + 1] + (1e9 if i == 4 else 0))
            if not m.any():
                continue
            w = (u[m] - b[i]) / (b[i + 1] - b[i])
            (xf, zf, bf), (xr, zr, bb) = r.c
            if i in (0, 4):
                x = (w if i == 0 else 1 - w) * (xf if i == 0 else xr)
                out[m] = np.stack([x, (r.nose if i == 0 else r.tail)(x)], 1)
            elif i == 2:
                # same z on every ring over the flank; the different corner sizes are absorbed near the ends, so columns stay upright
                a, c = s.zn
                z = zf + w * (zr - zf) if not s.upright else a + w * (c - a) + (zf - a) * (1 - smooth(w, 0, .13)) + (zr - c) * smooth(w, .87, 1)
                out[m] = np.stack([r.side(z), z], 1)
            else:
                q = bf if i == 1 else bb[::-1]
                w = w[:, None]
                out[m] = (1 - w) ** 3 * q[0] + 3 * w * (1 - w) ** 2 * q[1] + 3 * w * w * (1 - w) * q[2] + w ** 3 * q[3]
        return out

    def raw(s, u, t):
        u, t = np.broadcast_arrays(np.asarray(u, float), np.asarray(t, float))
        u, t = u.ravel(), t.ravel()
        n, k = len(u), s.k
        V = np.stack([s.ring(i, u) for i in range(k)], 1)
        ytop = s.top(V[:, -1, 0], V[:, -1, 1])
        Y = np.stack([s.rings[i].y(u) for i in range(k - 1)] + [ytop], 1)
        hs = s.hs(u)
        H = np.stack([f(u) for f in s.h] + [hs], 1)
        H[:, 0] = 0
        C = np.stack([f(u) for f in s.crown], 1)
        inn = s.inward(u)
        Hn = H.copy()
        Hn[:, -1] = 0
        # t -> y
        j = np.clip(np.floor(t).astype(int), 0, k - 2)
        w = t - j
        r = np.arange(n)
        a, b, ha, hb = Y[r, j], Y[r, j + 1], H[r, j], H[r, j + 1]
        last = j == k - 2
        y = np.where(w < .1, a + ha * w / .1, np.where(w < .9, a + ha + (b - ha * 1 - hb - a) * (w - .1) / .8, b - hb + np.where(last, 0, hb) * (w - .9) / .1))
        y = np.where((j == 0) & (w < .9), a + (b - hb - a) * w / .9, y)      # the lowest ring is a plain edge without a radius
        lastw = np.where(last, np.where(w < .1, a + ha * w / .1, a + ha + (b - hb - a - ha) * (w - .1) / .9), y)
        y = np.where(t < k - 1, lastw, b - hb)
        P = section(y, Y, V, C, Hn, -inn)
        out = np.stack([P[:, 0], y, P[:, 1]], 1)
        m = t >= k - 1
        if m.any():
            e = 1e-4
            q = lambda yy: section(yy, Y[m], V[m], C[m], Hn[m], -inn[m])
            y0 = Y[m, -1] - hs[m]
            pa, pb = q(y0 - e), q(y0)
            A = np.stack([pb[:, 0], y0, pb[:, 1]], 1)
            ta = (pb - pa) / e
            ta = np.stack([ta[:, 0], np.ones(len(ta)), ta[:, 1]], 1)
            ta /= np.linalg.norm(ta, axis=1)[:, None]

            def tp(w):
                q = V[m, -1] + s.path(inn[m], w)
                return np.stack([q[:, 0], s.top(q[:, 0], q[:, 1]), q[:, 1]], 1)
            B = tp(hs[m])
            tb = (tp(hs[m] + e) - B) / e
            tb /= np.linalg.norm(tb, axis=1)[:, None]
            f = np.clip(t[m] - (k - 1), 0, 1)[:, None]
            L = (np.linalg.norm(B - A, axis=1) * .3905 * 1.0)[:, None]
            bz = (1 - f) ** 3 * A + 3 * f * (1 - f) ** 2 * (A + ta * L) + 3 * f * f * (1 - f) * (B - tb * L) + f ** 3 * B
            w = hs[m] + np.maximum(t[m] - k, 0) * s.reach
            out[m] = np.where((t[m] <= k)[:, None], bz, tp(w))
        if s.deform:
            out = s.deform(out, u, t, inn)
        return out

    def P(s, u, t):
        return s.raw(u, t)

    def J(s, u, t, e=4e-4):
        """tangents dP/du, dP/dt and the outward unit normal"""
        u, t = np.asarray(u, float).ravel(), np.asarray(t, float).ravel()
        et = np.full(len(t), 2e-3)
        et = np.where(t > s.k, 1e-3, et)
        n = len(u)
        # the centre lines are symmetric: evaluate the mirrored side there
        q = s.raw(np.r_[u + e, np.abs(u - e), u, u], np.r_[t, t, t + et, t - et])
        a, b, c, d = q.reshape(4, n, 3)
        b = np.where((u < e)[:, None], b * [-1, 1, 1], b)
        Pu, Pt = (a - b) / (2 * e), (c - d) / (2 * et)[:, None]
        N = np.cross(Pt, Pu)
        l = np.linalg.norm(N, axis=1)[:, None]
        N = N / np.maximum(l, 1e-12)
        o = s.inward(u)
        s_ = np.sign(-(N[:, 0] * o[:, 0] + N[:, 2] * o[:, 1]) + 2 * N[:, 1] * (t > s.k - .5))
        N = N * np.where(s_ == 0, 1, s_)[:, None]
        return Pu, Pt, N

    def centre(s, straight=.06):
        """same surface with columns that run along the car on the top (for bonnet, boot lid, roof)"""
        c = Shell(s.rings, s.crown, s.h, s.top, s.hs, s.zn, s.reach, s.deform, straight)
        c.upright = s.upright
        return c

    def displaced(s, fn):
        """same rings and same (u, t), but pushed about by fn(P, u, t, inn) -> P. Where fn returns P unchanged both shells are
        identical, so a tuning part cut from the displaced shell closes without a gap against the stock panels"""
        a = s.deform or (lambda P, u, t, inn: P)
        c = Shell(s.rings, s.crown, s.h, s.top, s.hs, s.zn, s.reach, lambda P, u, t, inn: fn(a(P, u, t, inn), u, t, inn), s.straight)
        c.upright = s.upright
        return c

    def t_at_y(s, u, y):
        """t of a height on the side part (bisection)"""
        u = np.asarray(u, float).ravel(); y = np.broadcast_to(y(u) if callable(y) else y, u.shape)
        a, b = np.zeros(len(u)), np.full(len(u), float(s.k))
        for _ in range(40):
            m = (a + b) / 2
            lo = s.raw(u, m)[:, 1] < y
            a, b = np.where(lo, m, a), np.where(lo, b, m)
        return (a + b) / 2

    def t_over(s, u, top, lift):
        """t where the section stands `lift` above another top surface"""
        u = np.asarray(u, float).ravel()
        a, b = np.zeros(len(u)), np.full(len(u), float(s.k - 1))
        for _ in range(40):
            m = (a + b) / 2
            P = s.raw(u, m)
            lo = P[:, 1] < top(P[:, 0], P[:, 2]) + lift
            a, b = np.where(lo, m, a), np.where(lo, b, m)
        return (a + b) / 2

    # ── inverse maps ──
    AX = {"side": (2, 1), "front": (0, 1), "rear": (0, 1), "top": (0, 2)}

    def inv(s, pts, kind, tr=None, ur=None):
        """(u, t) of points given in a projection: side (z,y), front/rear (x,y), top (x,z)"""
        pts = np.asarray(pts, float).reshape(-1, 2)
        ax = s.AX[kind]
        tr = tr or ((s.k - .02, s.tmax + 4) if kind == "top" else (-.0, s.k - .1))
        ur = ur or {"side": (s.br[1] + .06, s.br[4] - .06), "front": (-.0, s.br[2] - .04), "rear": (s.br[3] + .04, s.U), "top": (0, s.U)}[kind]
        key = (kind, tr, ur)
        if key not in s._inv:
            U, T = np.meshgrid(np.linspace(*ur, 700), np.linspace(*tr, 260 if kind != "top" else 420), indexing="ij")
            q = s.raw(U, T)[:, ax]
            s._inv[key] = (cKDTree(q), U.ravel(), T.ravel())
        tree, U, T = s._inv[key]
        _, i = tree.query(pts)
        u, t = U[i].copy(), T[i].copy()
        for _ in range(12):
            q = s.raw(u, t)[:, ax]
            Pu, Pt, _n = s.J(u, t)
            a, b, c, d = Pu[:, ax[0]], Pt[:, ax[0]], Pu[:, ax[1]], Pt[:, ax[1]]
            D = a * d - b * c
            D = np.where(np.abs(D) < 1e-9, 1e-9, D)
            r = pts - q
            du = np.clip((d * r[:, 0] - b * r[:, 1]) / D, -.05, .05)
            dt = np.clip((a * r[:, 1] - c * r[:, 0]) / D, -.2, .2)
            u = np.clip(u + du, max(0, ur[0] - .02), min(s.U, ur[1] + .02))
            t = np.clip(t + dt, 0, tr[1])
            if np.abs(r).max() < 1e-6:
                break
        err = np.linalg.norm(pts - s.raw(u, t)[:, ax], axis=1)
        if err.max() > s.warn:
            i = err.argmax()
            print(f"  inv {kind}: worst {err.max()*1000:.1f} mm at {pts[i].round(3)} -> u {u[i]:.3f} t {t[i]:.3f}")
        return np.stack([u, t], 1)


class Plate:
    """plain (x, z) chart of a top surface, for skins that are cut in the top view (roof)"""
    U, k, tmax, br = 1e9, 0, 0, np.zeros(6)

    def __init__(s, top):
        s.top = top

    def raw(s, u, t):
        u, t = np.asarray(u, float).ravel(), np.asarray(t, float).ravel()
        return np.stack([u, s.top(u, t), t], 1)

    def J(s, u, t, e=1e-3):
        u, t = np.asarray(u, float).ravel(), np.asarray(t, float).ravel()
        fx, fz = (s.top(u + e, t) - s.top(u - e, t)) / (2 * e), (s.top(u, t + e) - s.top(u, t - e)) / (2 * e)
        o = np.ones(len(u))
        N = np.stack([-fx, o, -fz], 1)
        return np.stack([o, fx, 0 * o], 1), np.stack([0 * o, fz, o], 1), N / np.linalg.norm(N, axis=1)[:, None]
