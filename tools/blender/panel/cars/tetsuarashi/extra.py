"""helpers of group C on top of the kit: two-tone canopy, angular exhaust tips, framed openings"""
import numpy as np
from contextlib import contextmanager
from neon.mesh import Mesh, join, unit
from neon.prims import grid, loft, disc_fan
from panel.sheet import rpoly, orient
from panel.details import facing


@contextmanager
def two_tone(c, dark, mat="Gloss"):
    """while active, the painted cabin panels are split: what lies inside the (u, t) region dark becomes mat. roof: also the roof skin"""
    G, full = c.G, c.G.panel

    def panel(node, cut, region, m="Paint", **k):
        if k.get("mat"):
            return full(node, cut, region, **k)
        if m == "Paint" and cut is c.C.cut:
            a, b = region.intersection(dark), region.difference(dark)
            if not a.is_empty:
                full(node, cut, a, mat, **k)
            if b.is_empty:
                return
            return full(node, cut, b, m, **k)
        if m == "Paint" and cut is c.RF.cut:
            m = mat
        return full(node, cut, region, m, **k)
    G.panel = panel
    try:
        yield
    finally:
        del G.panel


def poly_tip(pos, pts, L=.16, wall=.005, lean=0.0, mat="Chrome", r=.010, seg=3):
    """double-walled exhaust tip of any outline pts [(x, y)] facing +z; lean: upper edge set back"""
    q = rpoly([(a, b, r) for a, b in pts], seg, 1.0); c = q.mean(0); pos = np.asarray(pos, float)

    def ring(ins, z):
        n = unit(q - c); p = q - n * ins
        return np.concatenate([p, (z - lean * p[:, 1])[:, None]], 1) + pos
    out = grid(np.stack([ring(.003, -L), ring(0, -.012), ring(0, -.003), ring(wall * .3, 0), ring(wall * .8, 0), ring(wall, -.003), ring(wall * 1.3, -.034)]), close_v=True, angle=35)
    tun = grid(np.stack([ring(wall * 1.3, -.034), ring(wall * 1.6, -.05), ring(wall * 1.8, -L * .92)]), close_v=True, angle=35)
    ce = np.array([c[0], c[1], 0]) + pos
    k = out.v[:, 2] - pos[2] < -.05
    if ((out.n * (out.v - ce))[k][:, :2]).sum() < 0:
        out = out.flip()
    if (tun.n * (tun.v - ce))[:, :2].sum() > 0:
        tun = tun.flip()
    return {mat: out, "Underbody": join([tun, facing(disc_fan(ring(wall * 1.8, -L * .92)), (0, 0, 1))])}


def stripe(a, b, n=14):
    """(u, t) run between two points"""
    w = np.linspace(0, 1, n)[:, None]
    return np.asarray(a, float) * (1 - w) + np.asarray(b, float) * w


def light_line(k, node, kind, pts, w, dep=.010, mat="HeadlightEmit", n=12):
    """glowing line of width w along a run [(x, y)] in the front / rear / side view, dep below the skin; ends are cut square"""
    p = np.asarray(pts, float); L = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=1)].cumsum(); q = np.linspace(0, L[-1], n)
    p = np.stack([np.interp(q, L, p[:, 0]), np.interp(q, L, p[:, 1])], 1)
    t = unit(np.gradient(p, axis=0)); m = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2
    k.ribbon(node, k.shell.inv(p + m, kind), k.shell.inv(p - m, kind), dep, mat)


def slats(k, node, region, n, dep=.022, h=.55, mat="Gloss", back=.030):
    """blades across an opening, in lines of constant height (t): inner = front edge, leaning"""
    u0, t0, u1, t1 = region.bounds
    from shapely.geometry import LineString
    for i in range(n):
        t = t0 + (t1 - t0) * (i + .5) / n; dt = (t1 - t0) / n * h / 2
        g = LineString([(u0 - 1, t), (u1 + 1, t)]).intersection(region)
        if g.is_empty:
            continue
        g = max(getattr(g, "geoms", [g]), key=lambda q: q.length); a, b = g.coords[0][0], g.coords[-1][0]
        u = np.linspace(a, b, 7); row = lambda v: np.stack([u, 0 * u + v], 1)
        A, _, _, N = k.cut.frame(row(t - dt)); B, _, _, M = k.cut.frame(row(t + dt))
        P = np.stack([A - N * dep, B - M * (dep + back)], 1); nn = unit(np.cross(P[1:, 1] - P[:-1, 1], P[:-1, 1] - P[:-1, 0])); nn = np.concatenate([nn, nn[-1:]])
        nn *= np.sign((nn * N).sum(1))[:, None]
        from panel.kit import gridfaces
        k.car.G.add(node, mat, orient(Mesh(P.reshape(-1, 3), gridfaces(7, 2), np.repeat(nn, 2, 0))))
        k.car.G.add(node, mat, orient(Mesh(P.reshape(-1, 3), gridfaces(7, 2), np.repeat(-nn, 2, 0))))


def clean_ao(c, low=.87, high=.985, y0=.20, y1=.80):
    """Edge vertices on the outer skin look into the gaps, bake dark and smear vertical streaks over large panels (worst on white paint).
    Outward facing paint gets at least a shade that rises in a straight line with the height (a straight line is the only course that long
    triangles reproduce without streaks); flanges, bevels and recess walls keep theirs. Call it last in build()"""
    finish = c.finish

    def run(**k):
        from neon import finish as F
        bake = F.bake_ao

        def baked(A, w):
            r = bake(A, w)
            for n, ms in A.nodes.items():
                for m in ms.get("Paint", []):
                    v, q = np.asarray(m.v), np.asarray(m.n)
                    o = ((q[:, 0] * np.sign(v[:, 0]) > .78) & (np.abs(v[:, 0]) > .55)) | ((q[:, 2] * np.sign(v[:, 2]) > .78) & (np.abs(v[:, 2]) > 1.5))
                    x = np.asarray(m.ao, float); m.ao = np.where(o, np.maximum(x, np.clip(low + (high - low) * (v[:, 1] - y0) / (y1 - y0), .80, high)), x)
            return r
        F.bake_ao = baked
        try:
            finish(**k)
        finally:
            F.bake_ao = bake
    c.finish = run
