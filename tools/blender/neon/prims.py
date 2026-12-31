"""Primitive builders. All return Mesh objects with sensible smoothing."""
import numpy as np
from .mesh import Mesh, unit, join


def grid(P, close_u=False, close_v=False, angle=35, flip=False):
    """P: (nu,nv,3) grid of points -> smooth mesh; normal = dP/du x dP/dv"""
    nu, nv = P.shape[:2]
    iu = np.arange(nu if close_u else nu - 1)
    iv = np.arange(nv if close_v else nv - 1)
    a, b = np.meshgrid(iu, iv, indexing="ij")
    i = lambda x, y: (x % nu) * nv + (y % nv)
    q = [i(a, b), i(a + 1, b), i(a + 1, b + 1), i(a, b + 1)]
    q = [x.ravel() for x in q]
    f = np.concatenate([np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)])
    m = Mesh(P.reshape(-1, 3), f[:, ::-1] if flip else f)
    ar = np.linalg.norm(np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]]), axis=1)
    m.f = m.f[ar > 1e-11]
    return m.normals(angle)


def revolve(prof, segs=24, axis=(1, 0, 0), center=(0, 0, 0), arc=None, angle=35):
    """prof: [(radius, axial)], spun around axis. Outside faces away from the axis when axial increases."""
    prof = np.asarray(prof, float)
    ax = unit(np.asarray(axis, float))
    u = unit(np.cross(ax, [0, 1, 0] if abs(ax[1]) < 0.9 else [0, 0, 1]))
    w = np.cross(ax, u)
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False) if arc is None else np.linspace(arc[0], arc[1], segs)
    d = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    P = prof[:, 0][None, :, None] * d[:, None] + prof[:, 1][None, :, None] * ax + np.asarray(center, float)
    return grid(P, close_u=arc is None, angle=angle)


def frames(path):
    path = np.asarray(path, float)
    t = unit(np.gradient(path, axis=0))
    up = np.array([0, 1.0, 0]) if np.abs(t[:, 1]).max() < 0.95 else np.array([0, 0, 1.0]) if np.abs(t[:, 2]).max() < 0.95 else np.array([1.0, 0, 0])
    s = unit(np.cross(t, up))
    return path, t, s, np.cross(s, t)


def tube(path, r, segs=8, cap=True, squash=1.0):
    path, t, s, u = frames(path)
    r = np.broadcast_to(np.asarray(r, float), (len(path),))
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    P = path[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s[:, None] + squash * np.sin(a)[None, :, None] * u[:, None])
    m = grid(P, close_v=True, flip=False, angle=50)
    ms = [m]
    if cap:
        ms += [disc_fan(P[0], True), disc_fan(P[-1], False)]
    return join(ms)


def disc_fan(ring, flip=False):
    n = len(ring)
    v = np.concatenate([ring, ring.mean(0)[None]])
    i = np.arange(n)
    f = np.stack([i, (i + 1) % n, np.full(n, n)], 1)
    m = Mesh(v, f[:, ::-1] if flip else f)
    return m.normals()


def loft(sections, cap=True, angle=35, flip=False):
    """sections: list of closed rings (n,3) with equal counts"""
    P = np.stack([np.asarray(s, float) for s in sections])
    ms = [grid(P, close_v=True, angle=angle, flip=flip)]
    if cap:
        ms += [disc_fan(P[0], not flip), disc_fan(P[-1], flip)]
    m = join(ms)
    # make the closed solid face outwards
    vol = np.einsum("ij,ij->i", m.v[m.f[:, 0]], np.cross(m.v[m.f[:, 1]], m.v[m.f[:, 2]])).sum()
    c = m.v.mean(0)
    q = m.v - c
    vol = np.einsum("ij,ij->i", q[m.f[:, 0]], np.cross(q[m.f[:, 1]], q[m.f[:, 2]])).sum()
    return m.flip() if vol < 0 else m


def box(c, s, bevel=0.0, R=None):
    """axis aligned (then rotated) box, optional chamfer"""
    s = np.asarray(s, float) / 2
    b = min(bevel, s.min() * 0.99)
    if b <= 0:
        v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * s
        q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        f = [t for a, b_, c_, d in q for t in ((a, b_, c_), (a, c_, d))]
        m = Mesh(v, f).normals(20)
    else:
        from scipy.spatial import ConvexHull
        pts = []
        for k in range(3):
            t = s - b
            t[k] = s[k]
            pts += [[x * t[0], y * t[1], z * t[2]] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        m = hull(np.array(pts), 60)
    return m.transform(R, c)


def hull(pts, angle=30):
    from scipy.spatial import ConvexHull
    h = ConvexHull(pts, qhull_options="QJ")
    f = h.simplices.copy()
    n = np.cross(pts[f[:, 1]] - pts[f[:, 0]], pts[f[:, 2]] - pts[f[:, 0]])
    fl = (n * h.equations[:, :3]).sum(1) < 0
    f[fl] = f[fl][:, ::-1]
    return Mesh(pts, f).normals(angle)


def extrude(poly, a, b, plane="zy", angle=30):
    """2D polygon (k,2) extruded along the remaining axis between a and b. plane names the two polygon axes."""
    import mapbox_earcut as ec
    poly = np.asarray(poly, float)
    ax = {"x": 0, "y": 1, "z": 2}
    i, j = ax[plane[0]], ax[plane[1]]
    k = 3 - i - j
    n = len(poly)
    v = np.zeros((2 * n, 3))
    v[:n, i], v[:n, j], v[:n, k] = poly[:, 0], poly[:, 1], a
    v[n:, i], v[n:, j], v[n:, k] = poly[:, 0], poly[:, 1], b
    t = ec.triangulate_float64(poly, np.array([n], np.uint32)).reshape(-1, 3).astype(int)
    q = np.arange(n)
    r = (q + 1) % n
    f = np.concatenate([t[:, ::-1], t + n, np.stack([q, r, r + n], 1), np.stack([q, r + n, q + n], 1)])
    c = v.mean(0)
    p = v - c
    if np.einsum("ij,ij->i", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])).sum() < 0:
        f = f[:, ::-1]
    return Mesh(v, f).normals(angle)


def airfoil(chord, thick, camber, n=9, flap=0.0):
    """closed ring in (c, h): c along the chord 0..chord, h up (inverted camber = down force)"""
    x = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
    t = 5 * thick * (0.2969 * np.sqrt(x) - 0.126 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1015 * x ** 4) + 0.0015 / chord
    c = -camber * 4 * x * (1 - x) + flap * np.clip(x - 0.65, 0, 1) ** 2 * 8
    up = np.stack([x, c + t], 1)
    lo = np.stack([x, c - t], 1)[::-1]
    return np.concatenate([up, lo]) * chord
