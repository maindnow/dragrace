"""Cut panels out of a Shell: outline in (u, t) -> shut gap, bevelled edge, return flange, quad-aligned skin with exact normals."""
import numpy as np
import bpy  # noqa: F401  (mathutils comes with bpy)
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import unary_union
import shapely
from neon.mesh import Mesh, join, weld, unit


def rpoly(pts, seg=5, step=.02):
    """closed outline with rounded corners [(x, y, r)], straight runs subdivided"""
    p = [np.array(q[:2], float) for q in pts]
    r = [q[2] if len(q) > 2 else 0 for q in pts]
    n, out = len(p), []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        if r[i] <= 0:
            out.append(b)
            continue
        d1, d2 = unit(a - b), unit(c - b)
        ang = np.arccos(np.clip(d1 @ d2, -1, 1))
        l = min(r[i] / np.tan(ang / 2), .49 * np.linalg.norm(a - b), .49 * np.linalg.norm(c - b))
        w = np.linspace(0, 1, seg + 1)[:, None]
        A, B = b + d1 * l, b + d2 * l
        k = 4 / 3 * np.tan((np.pi - ang) / 4) * np.tan(ang / 2)
        C, D = A + (b - A) * min(k, 1), B + (b - B) * min(k, 1)
        out += list((1 - w) ** 3 * A + 3 * w * (1 - w) ** 2 * C + 3 * w * w * (1 - w) * D + w ** 3 * B)
    return dens(np.array(out), step)


def dens(p, step, closed=True):
    q = np.concatenate([p, p[:1]]) if closed else p
    out = []
    for a, b in zip(q[:-1], q[1:]):
        L = np.linalg.norm(b - a)
        if L < 1e-9:
            continue
        m = max(1, int(np.ceil(L / step)))
        out.append(a + (b - a) * np.arange(m)[:, None] / m)
    out = np.concatenate(out)
    return out if closed else np.concatenate([out, p[-1:]])


def poly(p):
    q = Polygon(p)
    return q if q.is_valid else q.buffer(0)


def polys(g):
    if g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    return [q for q in g.geoms if isinstance(q, Polygon) and q.area > 1e-7]


def cdt(pts, edges):
    v, e, f, *_ = delaunay_2d_cdt([Vector((float(a), float(b))) for a, b in pts], [tuple(map(int, q)) for q in edges], [], 0, 1e-7, True)
    return np.array([tuple(q) for q in v], float).reshape(-1, 2), np.array([q for q in f if len(q) == 3], int).reshape(-1, 3), _[-3]


class Flat:
    """metric chart (arc lengths) of a shell, only used for triangulation and distances"""

    def __init__(s, sh, nu=360, tmax=None):
        from scipy.interpolate import RegularGridInterpolator
        s.sh = sh
        tm = tmax or sh.tmax + 4.5
        s.u = np.unique(np.r_[np.linspace(0, sh.U, nu), sh.br])
        s.t = np.unique(np.r_[np.arange(0, sh.k + .001, .05), np.arange(sh.k, tm + .01, .1)])
        U, T = np.meshgrid(s.u, s.t, indexing="ij")
        P = sh.raw(U, T).reshape(len(s.u), len(s.t), 3)
        dt = np.r_["1", np.zeros((len(s.u), 1)), np.linalg.norm(np.diff(P, axis=1), axis=2)].cumsum(1)
        j = np.searchsorted(s.t, sh.k - 2)
        du = np.r_[0, np.linalg.norm(np.diff(P[:, j], axis=0), axis=1)].cumsum()
        s.du = du
        s.T = RegularGridInterpolator((s.u, s.t), dt - dt[:, j:j + 1], bounds_error=False, fill_value=None)

    def __call__(s, ut):
        return np.stack([np.interp(ut[:, 0], s.u, s.du), s.T(ut)], 1)


class Square:
    """chart of a Plate: the plane itself"""
    T = staticmethod(lambda ut: ut[:, 1])

    def __call__(s, ut):
        return np.array(ut, float)


class Cutter:
    """meshes regions of one shell. rows: t values of the quad rows, us: u values of the columns, feats: extra crease lines [(n,2) in u,t]"""

    def __init__(s, shell, rows, us, feats=(), gap=.0035, bevel=.0013, flange=.014):
        s.sh, s.rows, s.us, s.feats = shell, np.asarray(rows, float), np.asarray(us, float), list(feats)
        s.flat = Flat(shell) if shell.k else Square()
        s.gap, s.bevel, s.flange = gap, bevel, flange
        s.drop = None                     # optional mask(u, t): grid points that are not needed there

    # ── boundary helpers ──
    def refine(s, loop, step=.03):
        """adds points where the outline crosses a quad row and where the 3D edges get long"""
        out = []
        n = len(loop)
        P = s.sh.raw(loop[:, 0], loop[:, 1])
        for i in range(n):
            a, b = loop[i], loop[(i + 1) % n]
            w = [0.]
            L = np.linalg.norm(P[(i + 1) % n] - P[i])
            m = int(np.ceil(L / step))
            if m > 1:
                w += list(np.arange(1, m) / m)
            if abs(a[1] - b[1]) > 1e-6:
                lo, hi = sorted((a[1], b[1]))
                r = s.rows[(s.rows > lo + 1e-6) & (s.rows < hi - 1e-6)]
                w += list((r - a[1]) / (b[1] - a[1]))
            w = np.unique(np.round(w, 7))
            keep = [w[0]]
            for x in w[1:]:
                if (x - keep[-1]) * L > .0008 and (1 - x) * L > .0008:
                    keep.append(x)
            out.append(a + (b - a) * np.array(keep)[:, None])
        return np.concatenate(out)

    def frame(s, loop):
        """per vertex: position, normal, inverse Jacobian"""
        Pu, Pt, N = s.sh.J(loop[:, 0], loop[:, 1])
        return s.sh.raw(loop[:, 0], loop[:, 1]), Pu, Pt, N

    def offset(s, loop, d, ccw):
        """moves an outline inwards (into the panel) by the distances d per edge i -> i+1, measured on the surface"""
        P, Pu, Pt, N = s.frame(loop)
        n = len(loop)
        E = np.roll(P, -1, 0) - P
        en = unit(E)
        # inward side: decided in the (u,t) plane, where the panel lies left of a ccw loop
        eN = unit(N + np.roll(N, -1, 0))
        side = np.cross(eN, en)
        # orientation of (u,t) -> surface
        o = np.sign((np.cross(Pu, Pt) * N).sum(1))[:, None]
        side = side * o * (1 if ccw else -1)
        n1, n2 = np.roll(side, 1, 0), side
        d2 = np.broadcast_to(np.asarray(d, float), (n,)).copy()
        d1 = np.roll(d2, 1)
        b = (n1 * n2).sum(1)
        c = np.clip(b, -.9999, .9999)
        # solve x·n1 = d1, x·n2 = d2 in span(n1, n2); fall back to the mean for straight runs
        D = 1 - c * c
        a1, a2 = (d1 - c * d2) / D, (d2 - c * d1) / D
        x = n1 * a1[:, None] + n2 * a2[:, None]
        st = (c > .995)[:, None]
        x = np.where(st, unit(n1 + n2) * np.where(np.abs(d1 - d2) < 1e-9, d1, np.minimum(d1, d2))[:, None], x)
        lim = 4 * np.maximum(np.abs(d1), np.abs(d2))[:, None] + 1e-9
        l = np.linalg.norm(x, axis=1)[:, None]
        x = x * np.minimum(1, lim / np.maximum(l, 1e-12))
        dq = s.solve(Pu, Pt, x)
        # a step that lands far beyond its length (thin notch, folded parameters) is pulled back instead of shooting a spike into space
        for _ in range(4):
            r = np.linalg.norm(s.sh.raw(*(loop + dq).T) - P, axis=1); far = r > 2 * lim[:, 0] + .002
            if not far.any():
                break
            dq[far] *= (.5 * lim[far, 0] / r[far])[:, None]
        out = loop + dq
        # near a corner short edges can turn round: fold those vertices on to the corner
        hard = c < .75
        Q = s.sh.raw(out[:, 0], out[:, 1])
        for _ in range(12):
            nx = np.roll(np.arange(n), -1)
            e = np.roll(Q, -1, 0) - Q
            bad = np.flatnonzero(((e * E).sum(1) < 0) & (np.linalg.norm(e, axis=1) > 1e-7))
            if not len(bad):
                break
            for i in bad:
                j = nx[i]
                if hard[i] and not hard[j]:
                    out[j], Q[j], hard[j] = out[i], Q[i], True
                elif hard[j]:
                    out[i], Q[i], hard[i] = out[j], Q[j], True
                else:
                    out[i] = out[j] = (out[i] + out[j]) / 2; Q[i] = Q[j] = (Q[i] + Q[j]) / 2
        return out, side, x

    @staticmethod
    def solve(Pu, Pt, x):
        a, b, c = (Pu * Pu).sum(1), (Pu * Pt).sum(1), (Pt * Pt).sum(1)
        p, q = (Pu * x).sum(1), (Pt * x).sum(1)
        D = np.maximum(a * c - b * b, 1e-14)
        return np.stack([(c * p - b * q) / D, (a * q - b * p) / D], 1)

    def skin(s, loops, us=None, rows=None, margin=.35, depth=0.0, feats=True):
        """triangulated surface bounded by loops [(n,2)]; first is the outside"""
        us = s.us if us is None else np.asarray(us, float)
        rows = s.rows if rows is None else np.asarray(rows, float)
        loops = [l[np.linalg.norm(l - np.roll(l, 1, 0), axis=1) > 1e-9] for l in loops]
        F = [s.flat(l) for l in loops]
        dom = Polygon(F[0], F[1:])
        if not dom.is_valid:
            dom = dom.buffer(0)
        lo, hi = loops[0].min(0), loops[0].max(0)
        us = us[(us > lo[0] - 1e-9) & (us < hi[0] + 1e-9)]
        rows = rows[(rows > lo[1] - 1e-9) & (rows < hi[1] + 1e-9)]
        pts, uts, edges, k = [], [], [], 0
        for f, l in zip(F, loops):
            n = len(l)
            pts.append(f); uts.append(l)
            i = np.arange(n) + k
            edges.append(np.stack([i, np.roll(i, -1)], 1))
            k += n
        bound = dom.boundary
        keepout = []
        if feats:
            for q in s.feats:
                ls = LineString(q)
                g = LineString(s.flat(q)).intersection(dom.buffer(-.002))
                for part in ([g] if g.geom_type == "LineString" else [h for h in getattr(g, "geoms", []) if h.geom_type == "LineString"]):
                    if part.length < .01:
                        continue
                    f = np.array(part.coords)
                    # recover u,t along the original line
                    fl = s.flat(q)
                    from scipy.spatial import cKDTree
                    al = LineString(fl)
                    cum = np.r_[0, np.linalg.norm(np.diff(fl, axis=0), axis=1)].cumsum()
                    w = np.array([al.project(Point(p)) for p in f])
                    ut = np.stack([np.interp(w, cum, q[:, 0]), np.interp(w, cum, q[:, 1])], 1)
                    f = s.flat(ut); part = LineString(f)
                    pts.append(f); uts.append(ut)
                    i = np.arange(len(f)) + k
                    edges.append(np.stack([i[:-1], i[1:]], 1))
                    k += len(f)
                    keepout.append(part)
        if len(us) and len(rows):
            U, T = np.meshgrid(us, rows, indexing="ij")
            g = np.stack([U.ravel(), T.ravel()], 1)
            f = s.flat(g)
            pt = shapely.points(f)
            ok = shapely.contains(dom, pt)
            # row spacing decides how close a grid point may sit to the outline
            dr = np.gradient(s.flat.T(np.stack([np.full(len(rows), us[len(us) // 2]), rows], 1))) if len(rows) > 1 else np.array([.03])
            du = np.gradient(us) if len(us) > 1 else np.array([.03])
            m = np.minimum(np.abs(dr)[None], np.abs(du)[:, None]).ravel() * margin
            ok &= shapely.distance(bound, pt) > np.clip(m, .0006, .006)
            if s.drop is not None:
                ok &= ~s.drop(g[:, 0], g[:, 1])
            for q in keepout:
                ok &= shapely.distance(q, pt) > .004
            idx = np.full(len(g), -1)
            idx[ok] = np.arange(ok.sum()) + k
            idx = idx.reshape(U.shape)
            pts.append(f[ok]); uts.append(g[ok])
            # rows as constraints keep the crease loops straight
            a, b = idx[:-1].ravel(), idx[1:].ravel()
            sel = (a >= 0) & (b >= 0)
            if sel.any():
                e = np.stack([a[sel], b[sel]], 1)
                q = np.concatenate(pts)
                seg = shapely.linestrings(np.stack([q[e[:, 0]], q[e[:, 1]]], 1))
                good = ~shapely.intersects(seg, bound)
                for r in keepout:
                    good &= ~shapely.intersects(seg, r)
                edges.append(e[good])
            # tie the end of every row to the outline vertex on the same row, so that no sliver bridges a crease
            q = np.concatenate(pts); LO = np.concatenate(loops); nl = len(LO); FL = q[:nl]
            ext = []
            for j in range(idx.shape[1]):
                near_ = np.flatnonzero(np.abs(LO[:, 1] - rows[j]) < .035)
                if not len(near_):
                    continue
                r = idx[:, j]; ii = np.flatnonzero(r >= 0)
                for i in ii:
                    for d in (-1, 1):
                        if 0 <= i + d < len(us) and r[i + d] >= 0:
                            continue
                        w = q[r[i]]
                        c = near_[(FL[near_, 0] - w[0]) * d > 0]
                        if not len(c):
                            continue
                        dd = np.abs(FL[c] - w) @ [1, 4]
                        c = c[dd.argmin()]
                        if dd.min() < .07 and abs(FL[c, 1] - w[1]) < .004:
                            ext.append((r[i], c))
            if ext:
                e = np.unique(np.array(ext), axis=0)
                a_, b_ = q[e[:, 0]], q[e[:, 1]]
                seg = shapely.linestrings(np.stack([a_, b_ + (a_ - b_) * .02], 1))
                good = ~shapely.intersects(seg, bound)
                for r in keepout:
                    good &= ~shapely.intersects(seg, r)
                edges.append(e[good])
        pts, uts, edges = np.concatenate(pts), np.concatenate(uts), np.concatenate(edges)
        v, f, orig = cdt(pts, edges)
        # map output vertices back to inputs
        ut = np.zeros((len(v), 2))
        for i, o in enumerate(orig):
            if len(o):
                ut[i] = uts[o[0]]
            else:
                j = np.argsort(((pts - v[i]) ** 2).sum(1))[:3]
                w = 1 / (1e-9 + np.linalg.norm(pts[j] - v[i], axis=1))
                ut[i] = (uts[j] * w[:, None]).sum(0) / w.sum()
        c = v[f].mean(1)
        f = f[shapely.contains(dom, shapely.points(c))]
        P = s.sh.raw(ut[:, 0], ut[:, 1])
        N = s.sh.J(ut[:, 0], ut[:, 1])[2]
        P[ut[:, 0] <= 1e-9, 0] = 0
        cr = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
        fl = (cr * N[f].sum(1)).sum(1) < 0
        f[fl] = f[fl][:, ::-1]
        return Mesh(P - N * depth, f, N).compact()

    def panel(s, region, gap=None, bevel=None, flange=None, open_=None, seam=None, skirt=.005, holes=None, depth=0.0, us=None, rows=None, step=.03):
        """region: shapely (multi)polygon in (u,t). Returns {part: [Mesh]} with part = skin | wall | dark.
        seam(p, q) -> True for edges that join another panel without a gap (mirror line, hidden seams)
        open_(p, q) -> True for free edges: no dark strip behind them"""
        gap = s.gap if gap is None else gap
        bevel = s.bevel if bevel is None else bevel
        flange = s.flange if flange is None else flange
        out = {"skin": [], "wall": [], "dark": []}
        for pg in polys(region):
            loops = []
            for ri, ring in enumerate([pg.exterior, *pg.interiors]):
                L = np.array(ring.coords)[:-1]
                keep = np.linalg.norm(L - np.roll(L, 1, 0), axis=1) > 1e-7
                L = s.refine(L[keep], step)
                ccw = Polygon(L).exterior.is_ccw == (ri == 0)  # True: panel lies on the left
                nx = np.roll(L, -1, 0)
                sm = np.abs(L[:, 0]) + np.abs(nx[:, 0]) < 1e-6
                sm |= np.abs(L[:, 0] - s.sh.U) + np.abs(nx[:, 0] - s.sh.U) < 1e-6
                if seam:
                    sm |= seam(L, nx)
                op = np.zeros(len(L), bool) if open_ is None else open_(L, nx)
                z = np.where(sm, 0, 1.0)
                A, side, _ = s.offset(L, z * gap / 2, ccw)
                B, _, _ = s.offset(L, z * (gap / 2 + bevel), ccw)
                loops.append(B)
                PA, _, _, NA = s.frame(A)
                PB, _, _, NB = s.frame(B)
                n = len(L)
                i, j = np.arange(n), np.roll(np.arange(n), -1)
                e = ~sm
                outv = unit(-(np.roll(side, 1, 0) * np.roll(z, 1)[:, None] + side * z[:, None]))
                sharp = (np.roll(side, 1, 0) * side).sum(1) < .75
                PB_, A1, A2 = PB - NB * depth, PA - NA * (bevel + depth), PA - NA * (flange + depth)
                # bevel + flange with split vertices at sharp corners
                va, vb = [], []
                oa = np.where(sharp[:, None], -side, outv)
                ob = np.where(sharp[j][:, None], -side, outv[j])
                q = lambda *a: np.concatenate(a)
                if bevel > 0:
                    m = Mesh(q(PB_[i][e], PB_[j][e], A1[j][e], A1[i][e]), quads(e.sum()), q(NB[i][e], NB[j][e], unit(ob[e] + .35 * NA[j][e]), unit(oa[e] + .35 * NA[i][e])))
                    out["skin"].append(orient(m))
                if flange > bevel:
                    for key, w_ in (("wall", e & op), ("dark", e & ~op)):       # shut gaps are dark down their sides, or they vanish at a distance
                        if w_.any():
                            na, nb = unit(oa[w_]), unit(ob[w_])
                            m = Mesh(q(A1[i][w_], A1[j][w_], A2[j][w_], A2[i][w_]), quads(w_.sum()), q(na, nb, nb, na))
                            out[key].append(orient(m))
                    if skirt:
                        g = e & ~op
                        if g.any():
                            O1, O2 = A2 - unit(np.roll(side, 1, 0) + side) * skirt, A2
                            m = Mesh(q(O2[i][g], O2[j][g], O1[j][g], O1[i][g]), quads(g.sum()), q(NA[i][g], NA[j][g], NA[j][g], NA[i][g]))
                            out["dark"].append(orient(m))
            out["skin"].insert(0, s.skin(loops, us, rows, depth=depth))
        return {k: join(v) for k, v in out.items() if v}


def quads(m):
    i = np.arange(m)
    return np.concatenate([np.stack([i, i + m, i + 2 * m], 1), np.stack([i, i + 2 * m, i + 3 * m], 1)])


def orient(m):
    """turn faces so that they agree with the given normals; drop empty ones"""
    c = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]])
    d = (c * m.n[m.f].sum(1)).sum(1) < 0
    m.f[d] = m.f[d][:, ::-1]
    m.f = m.f[np.linalg.norm(c, axis=1) > 1e-11]
    return m.compact()
