"""collects panels of the right half and mirrors them"""
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
import shapely
from neon.glb import Asset
from neon.mesh import Mesh, join, unit, simplify
from .sheet import dens, polys, poly, orient, Cutter, rpoly


def on(regions):
    b = unary_union([r.boundary for r in regions])
    return lambda p, q: shapely.distance(b, shapely.points((p + q) / 2)) < 1e-6


def bez(a, b, c, d, n=12):
    w = np.linspace(0, 1, n)[:, None]
    a, b, c, d = map(np.asarray, (a, b, c, d))
    return (1 - w) ** 3 * a + 3 * w * (1 - w) ** 2 * b + 3 * w * w * (1 - w) * c + w ** 3 * d


def rpoly_open(pts, seg=6):
    """like rpoly for an open run; radii are per axis so that they work in (u, t): r is the fraction of the shorter leg"""
    p = [np.array(q[:2], float) for q in pts]
    out = [p[0]]
    for i in range(1, len(p) - 1):
        r = pts[i][2] if len(pts[i]) > 2 else 0
        if not r:
            out.append(p[i]); continue
        a, c = p[i - 1] - p[i], p[i + 1] - p[i]
        la, lc = np.linalg.norm(a * [1, .1]), np.linalg.norm(c * [1, .1])
        A, B = p[i] + a * min(.49, r / la), p[i] + c * min(.49, r / lc)
        out += list(bez(A, A + (p[i] - A) * .56, B + (p[i] - B) * .56, B, seg + 1))
    out.append(p[-1])
    return np.array(out)


def inset(cut, region, d):
    """region shrunk by d metres on the surface"""
    R = max(polys(region), key=lambda q: q.area)
    L = np.array(R.exterior.coords)[:-1]
    keep = np.linalg.norm(L - np.roll(L, 1, 0), axis=1) > 1e-7
    L = cut.refine(L[keep], .03)
    ccw = Polygon(L).exterior.is_ccw
    nx = np.roll(L, -1, 0)
    sm = (np.abs(L[:, 0]) + np.abs(nx[:, 0]) < 1e-6) | (np.abs(L[:, 0] - cut.sh.U) + np.abs(nx[:, 0] - cut.sh.U) < 1e-6)
    q = cut.offset(L, np.where(sm, 0, d), ccw)[0]
    g = Polygon(q)
    if not g.is_valid:
        g = g.buffer(0)
    return max(polys(g), key=lambda q: q.area)


Cutter.inset = inset


def gridfaces(n, m):
    i = np.arange(n * m).reshape(n, m)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    return np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])


def bridge(sa, a, sb, b, n=7):
    """tangent patch between two curves on two shells"""
    PA, PB = sa.raw(a[:, 0], a[:, 1]), sb.raw(b[:, 0], b[:, 1])
    NA, NB = sa.J(a[:, 0], a[:, 1])[2], sb.J(b[:, 0], b[:, 1])[2]
    D = PB - PA
    ta, tb = D - NA * (D * NA).sum(1)[:, None], D - NB * (D * NB).sum(1)[:, None]
    L = np.linalg.norm(D, axis=1)[:, None]
    ta, tb = unit(ta) * L * .39, unit(tb) * L * .39
    w = np.linspace(0, 1, n)
    P = np.stack([(1 - x) ** 3 * PA + 3 * x * (1 - x) ** 2 * (PA + ta) + 3 * x * x * (1 - x) * (PB - tb) + x ** 3 * PB for x in w], 1)
    # exact normals on both seams, interpolated in between
    N = np.gradient(P, axis=0); M = np.gradient(P, axis=1)
    n_ = unit(np.cross(N, M).reshape(-1, 3)).reshape(P.shape)
    n_ *= np.sign((n_ * (NA + NB)[:, None]).sum(2, keepdims=True))
    n_[:, 0], n_[:, -1] = NA, NB
    m = Mesh(P.reshape(-1, 3), gridfaces(*P.shape[:2]), n_.reshape(-1, 3))
    return orient(m)


class Kit:
    def __init__(s):
        s.half, s.full = Asset(), Asset()

    def add(s, node, mat, m, sym=True):
        (s.half if sym else s.full).add(node, mat, m)

    def put(s, node, d, sym=True):
        for k, m in d.items():
            for q in (m if isinstance(m, list) else [m]):
                s.add(node, k, q, sym)

    def panel(s, node, cut, region, mat="Paint", open_=None, holes_open=(), sym=True, flip=False, **k):
        """sym: both sides; sym=False: right side only, with flip=True left side only"""
        if open_ is True:
            open_ = lambda a, b: np.ones(len(a), bool)
        if holes_open:
            o, h = open_ or (lambda a, b: np.zeros(len(a), bool)), on(holes_open)
            open_ = lambda a, b: o(a, b) | h(a, b)
        r = cut.panel(region, open_=open_, **k)
        if flip:
            r = {k_: [m.mirror() for m in v] if isinstance(v, list) else v.mirror() for k_, v in r.items()}
        s.add(node, mat, r.get("skin"), sym)
        if "wall" in r:
            s.add(node, mat, r["wall"], sym)
        if "dark" in r:
            s.add(node, "Underbody", r["dark"], sym)
        return r

    def over(s, cut, region, mat, lift=0.0, node="body", sym=True):
        for g in polys(region):
            L = cut.refine(np.array(g.exterior.coords)[:-1], .03)
            s.add(node, mat, cut.skin([L], depth=-lift), sym)

    ERR = {"Paint": (1.0, .45), "Glass": (.35, .6), "GlassDark": (1.2, .15), "Gloss": (1.3, .15), "HeadlightGlass": (1.5, .12), "TailGlass": (1.5, .1), "Chrome": (1.2, .08), "TailEmit": (1.2, .1),
           "Interior": (4.0, .02), "InteriorAccent": (4.0, .02), "Underbody": (3.0, .02), "Grille": (2.0, .03), "Trim": (1.6, .06), "Carbon": (1.3, .15)}

    def reduce(s, limit, e=.00008, tuned=1.7):
        """quadric reduction with the exact normals as attributes until half + mirror fit the budget"""
        s.half.merged(); s.full.merged()
        src = [(A, k, {n: {q: l[0] for q, l in ms.items() if l} for n, ms in A.nodes.items()}) for A, k in ((s.half, 2), (s.full, 1))]
        while True:
            tot = 0
            for A, k, nodes in src:
                for n, ms in nodes.items():
                    for q, m in ms.items():
                        w, nw = s.ERR.get(q, (1.2, .08))
                        if n.startswith("part_") and not n.endswith("_0"):
                            w *= tuned
                        r = simplify(m, error=e * w, nweight=nw)
                        A.nodes[n][q] = [r]; tot += r.tris * k
            if tot <= limit:
                break
            e *= 1.04 if tot < limit * 1.08 else 1.12 if tot < limit * 1.25 else 1.3
        print(f"  reduced to {tot} tris, error {e*1000:.2f} mm")

    def asset(s):
        A = Asset()
        s.half.merged(); s.full.merged()
        for n, ms in s.half.nodes.items():
            A.nodes.setdefault(n, {})
            for k, l in ms.items():
                for m in l:
                    A.add(n, k, m); A.add(n, k, m.mirror())
        for n, ms in s.full.nodes.items():
            A.nodes.setdefault(n, {})
            for k, l in ms.items():
                for m in l:
                    A.add(n, k, m)
        A.empties, A.extras = s.full.empties, s.full.extras
        return A.merged()


def agree(A):
    """winding follows the exact vertex normals (thin folded strips can turn round in the reduction)"""
    for ms in A.nodes.values():
        for l in ms.values():
            for m in l:
                m.v = np.round(m.v / A.grid) * A.grid       # same grid as the export: slivers can turn round there
                x = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]])
                b = (x * m.n[m.f].sum(1)).sum(1) < 0
                m.f[b] = m.f[b][:, ::-1]


def lod(A, base, limit=11900, share=.30):
    """LOD: tuning parts together get `share` of the budget, the stock car the rest. base = neon.finish.lod"""
    tune = [n for n in A.nodes if n.startswith("part_") and not n.endswith("_0")]
    S = Asset(); S.empties, S.extras = A.empties, A.extras
    S.nodes = {n: ms for n, ms in A.nodes.items() if n not in tune}
    P = Asset(); P.nodes = {n: A.nodes[n] for n in tune if A.nodes[n]}
    P = base(P, int(limit * share)) if P.nodes else P
    L = base(S, limit - P.tris()); L.nq, L.grid = 64, 2.0 ** -12
    for n in tune:
        L.nodes[n] = P.nodes.get(n, {})
    return L
