"""Reusable details: ducts behind openings, grille meshes, ring lamps, mirrors, wheel houses, underbody."""
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString
from neon.mesh import Mesh, join, unit
from neon.prims import grid, tube, box, loft, revolve, disc_fan, extrude, airfoil
from .sheet import cdt, orient, polys, rpoly


def loop3(cut, region, depth, gap=.0035):
    """outline of an opening in space, `depth` below the skin"""
    g = max(polys(region), key=lambda q: q.area)
    L = np.array(g.exterior.coords)[:-1]
    L = cut.refine(L[np.linalg.norm(L - np.roll(L, 1, 0), axis=1) > 1e-7], .035)
    ccw = Polygon(L).exterior.is_ccw
    A, _, _ = cut.offset(L, np.where(np.abs(L[:, 0]) + np.abs(np.roll(L, -1, 0)[:, 0]) < 1e-6, 0, np.where(np.abs(L[:, 0] - cut.sh.U) + np.abs(np.roll(L, -1, 0)[:, 0] - cut.sh.U) < 1e-6, 0, -gap / 2)), ccw)
    P, _, _, N = cut.frame(A)
    P = P - N * depth
    P[np.abs(L[:, 0]) < 1e-6, 0] = 0
    P[np.abs(L[:, 0] - cut.sh.U) < 1e-6, 0] = 0
    return P, L


def fill_loop(P, n, axes=(0, 1)):
    """flat-ish cap over a closed 3D loop"""
    q = P[:, axes]
    v, f, o = cdt(q, np.stack([np.arange(len(q)), np.roll(np.arange(len(q)), -1)], 1))
    g = Polygon(q).buffer(1e-7)
    f = f[shapely.contains(g, shapely.points(v[f].mean(1)))]
    idx = np.array([k[0] if len(k) else ((q - v[i]) ** 2).sum(1).argmin() for i, k in enumerate(o)])
    return orient(Mesh(P[idx], f, np.tile(unit(np.asarray(n, float)), (len(v), 1))))


def duct(cut, region, d, start=.014, scale=1.0, skip=None, flat=None):
    """walls behind an opening and its back wall: (walls, back, back loop). d: vector; flat: z of an upright back wall (True = the point nearest to the inside)"""
    P, L = loop3(cut, region, start)
    d = np.asarray(d, float)
    c = P.mean(0); c[0] = 0 if (np.abs(P[:, 0]) < 1e-6).any() else c[0]
    Q = c + (P - c) * scale + d
    if flat is not None:
        Q[:, 2] = (Q[:, 2].max() if d[2] > 0 else Q[:, 2].min()) if flat is True else flat
    e = ~((np.abs(P[:, 0]) < 1e-6) & (np.abs(np.roll(P, -1, 0)[:, 0]) < 1e-6))
    if skip is not None:
        e &= ~skip(L, np.roll(L, -1, 0))
    i = np.flatnonzero(e); j = (i + 1) % len(P)
    m = Mesh(np.concatenate([P[i], P[j], Q[j], Q[i]]), np.concatenate([np.stack([k, k + len(i), k + 2 * len(i)], 1) for k in [np.arange(len(i))]] + [np.stack([k, k + 2 * len(i), k + 3 * len(i)], 1) for k in [np.arange(len(i))]]))
    fn = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]])
    ce = m.v[m.f].mean(1); ax = unit(d); to = (c + d * .5) - ce; to -= (to @ ax)[:, None] * ax
    b = (fn * to).sum(1) < 0
    m.f[b] = m.f[b][:, ::-1]
    m = m.normals(40)
    ax = np.abs(d).argmax()
    back = fill_loop(Q, -d, (0, 1) if ax == 2 else (2, 1) if ax == 0 else (0, 2))
    return m, back, Q


def bars(segs, zf, w=.0028, depth=.010):
    """segments [(a, b)] in the xy plane -> three-sided bars, front face at z = zf(x, y), going back by depth (sign = direction)"""
    A, B = np.array([s[0] for s in segs]), np.array([s[1] for s in segs])
    t = unit(B - A); n = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2
    za, zb = zf(A), zf(B)
    p = lambda q, z: np.concatenate([q, z[:, None]], 1)
    s = np.sign(depth)
    V = [p(A - n, za), p(A + n, za), p(B + n, zb), p(B - n, zb), p(A - n, za + depth), p(A + n, za + depth), p(B + n, zb + depth), p(B - n, zb + depth)]
    k = len(A); i = np.arange(k)
    # one smooth U profile instead of three flat faces: a third fewer vertices, same look at this size
    N3 = np.concatenate([n / (w / 2), 0 * i[:, None]], 1); f_ = np.tile([0, 0, -s], (k, 1))
    v = np.concatenate([V[4], V[0], V[1], V[5], V[7], V[3], V[2], V[6]])
    nn = np.concatenate([-N3, unit(f_ - .45 * N3), unit(f_ + .45 * N3), N3] * 2)
    q = lambda a_, b_, c_, d_: np.concatenate([np.stack([i + a_ * k, i + b_ * k, i + c_ * k], 1), np.stack([i + a_ * k, i + c_ * k, i + d_ * k], 1)])
    return orient(Mesh(v, np.concatenate([q(0, 1, 5, 4), q(1, 2, 6, 5), q(2, 3, 7, 6)]), nn))


def hexgrid(region, pitch, flat=1.35):
    """honeycomb edges clipped to an xy region (x >= 0 half, symmetric about x = 0)"""
    x0, y0, x1, y1 = region.bounds
    R = pitch / np.sqrt(3)
    out = set()
    for r in range(-1, int((y1 - y0) / (1.5 * R / flat)) + 2):
        for c in range(-1, int(x1 / pitch) + 2):
            cx, cy = (c + (r % 2) * .5) * pitch, y0 + r * 1.5 * R / flat
            a = np.radians(90 + 60 * np.arange(7))
            p = np.round(np.stack([cx + R * np.cos(a), cy + R * np.sin(a) / flat], 1), 5)
            for i in range(6):
                out.add(tuple(sorted((tuple(p[i]), tuple(p[i + 1])))))
    segs = []
    clip = region.intersection(Polygon([(-1e-6, -9), (9, -9), (9, 9), (-1e-6, 9)]))
    for a, b in out:
        g = LineString([a, b]).intersection(clip)
        for q in ([g] if g.geom_type == "LineString" else getattr(g, "geoms", [])):
            if q.geom_type == "LineString" and q.length > .002:
                c = np.array(q.coords); segs.append((c[0], c[-1]))
    return segs


def sweep(path, prof, up, close=False, angle=40):
    """profile [(a, b)] along a path; a along `side`, b along `up` (n,3)"""
    path, up = np.asarray(path, float), np.asarray(up, float)
    t = unit((np.roll(path, -1, 0) - np.roll(path, 1, 0)) if close else np.gradient(path, axis=0))
    up = unit(up - t * (up * t).sum(1)[:, None]); side = np.cross(t, up)
    pr = np.asarray(prof, float)
    P = path[:, None] + pr[None, :, :1] * side[:, None] + pr[None, :, 1:2] * up[:, None]
    return grid(P, close_u=close, angle=angle)


def facing(m, d):
    """flip the whole mesh if it looks away from d on average"""
    return m if (m.n @ np.asarray(d, float)).sum() > 0 else m.flip()


def ring_lamp(c, half, r, zf, prof, back=False, seg=6, skew=0.0):
    """soft-square ring facing +z. zf(xy) -> surface z; prof [(inset, dz)]"""
    q = rpoly([(-half, -half, r), (half, -half, r), (half, half, r), (-half, half, r)], seg, .03)
    n = unit(q)
    rows = []
    for ins, dz in prof:
        k = (half - ins) / half
        rr = max(r - ins * .8, .004)
        p = rpoly([(-half + ins, -half + ins, rr), (half - ins, -half + ins, rr), (half - ins, half - ins, rr), (-half + ins, half - ins, rr)], seg, 1.0)
        p = p + np.stack([p[:, 1] * skew, 0 * p[:, 1]], 1) + c
        rows.append(np.concatenate([p, (zf(p) + dz)[:, None]], 1))
    m = grid(np.stack(rows), close_v=True, angle=38)
    return facing(m, (0, 0, 1)), rows


def mirror(kind, c, foot, w=None, h=None, d=None, yaw=.10, shell="Paint"):
    """door mirror on the right side, glass to the rear. kind: wedge (slim blade on a thin stalk), aero (90s, soft drop on a sail foot),
    bullet (classic round, use shell="Chrome"), boxy (80s block)"""
    if kind == "boxy":
        return boxy_mirror(c, w or .205, h or .112, d or .105, yaw, foot)
    W, H, D = {"wedge": (.196, .084, .150), "aero": (.190, .108, .135), "bullet": (.118, .118, .150)}[kind]
    w, h, d = w or W, h or H, d or D
    S = []
    if kind == "wedge":                             # tall and blunt inside at the glass, thin blade outside and in front
        pr = [(-w / 2, -h * .40, .016), (w * .30, -h * .50, .018), (w / 2, -h * .10, .012), (w * .47, h * .30, .014), (-w * .44, h / 2, .016)]
        st = [(-1.0, .50, .16, .018, -.10), (-.90, .66, .34, .012, -.08), (-.62, .84, .66, .006, -.03), (-.28, .96, .92, .002, 0), (0, 1, 1, 0, 0)]
    elif kind == "aero":
        pr = [(-w / 2, -h * .46, .034), (w / 2, -h * .40, .040), (w * .46, h * .44, .044), (-w * .47, h / 2, .030)]
        st = [(-1.0, .36, .30, -.014, -.05), (-.93, .58, .54, -.010, -.03), (-.68, .82, .80, -.004, -.01), (-.30, .96, .96, 0, 0), (0, 1, 1, 0, 0)]
    else:
        a = np.linspace(0, 2 * np.pi, 19)[:-1]; pr = np.stack([np.cos(a) * w / 2, np.sin(a) * h / 2], 1)
        st = [(-1.0, .06, .06, 0, 0), (-.94, .36, .36, 0, 0), (-.76, .66, .66, 0, 0), (-.46, .90, .90, 0, 0), (-.16, 1, 1, 0, 0), (0, .99, .99, 0, 0)]
    p = np.asarray(pr) if kind == "bullet" else rpoly(pr, 3, 1)
    for z, kx, ky, dx, dy in st:
        S.append(np.stack([p[:, 0] * kx + dx, p[:, 1] * ky + dy * h, np.full(len(p), z * d)], 1))
    sh = grid(np.stack(S), close_v=True, angle=40)
    if (sh.n * (sh.v - sh.v.mean(0))).sum() < 0: sh = sh.flip()
    cap = facing(disc_fan(S[0]), (0, 0, -1)); g = S[-1]; k = np.array([.94, .90, 1])
    rim = facing(grid(np.stack([g, g * k, g * k - [0, 0, .007]]), close_v=True, angle=25), (0, 0, 1)); gl = facing(disc_fan(g * k - [0, 0, .006]), (0, 0, 1))
    R = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
    out = {shell: join([sh, cap]).transform(R, c), "Trim": rim.transform(R, c)}
    out["Chrome"] = join([out["Chrome"], gl.transform(R, c)]) if shell == "Chrome" else gl.transform(R, c)
    p0, p1 = np.array(foot, float), np.array(c, float) + [-w * .30, -h * .36, -d * .42]
    a, b = {"wedge": (.020, .0045), "aero": (.034, .012), "bullet": (.0075, .0075)}[kind]; A = []
    for t in np.linspace(0, 1, 5):
        q = p0 * (1 - t) + p1 * t + [0, -.012 * np.sin(t * np.pi) * (kind == "wedge"), 0]; j = 1.5 - .6 * t
        A.append(q + rect_sec(a * j, b * j, min(a, b) * .9 * j)[:, [2, 1, 0]])
    m = loft(A, angle=40); key = "Chrome" if shell == "Chrome" else "Trim"
    out[key] = join([out[key], m])
    return out


def boxy_mirror(c, w=.205, h=.112, d=.105, yaw=.10, foot=(.775, .925, -.52)):
    """angular door mirror, glass faces +z (right side)"""
    out = {}
    S = []
    for z, k, dx in ((-d, .62, .012), (-d * .97, .70, .010), (-d * .80, .84, .006), (-d * .35, .965, 0), (-.006, 1.0, 0), (0, .99, 0)):
        kh = .70 + .30 * (k - .62) / .38
        p = rpoly([(-w / 2, -h / 2 * .92, .022), (w / 2, -h / 2 * .80, .026), (w / 2 - .014, h / 2, .022), (-w / 2, h / 2 * .94, .018)], 5, 1)
        S.append(np.stack([p[:, 0] * k + dx, p[:, 1] * kh, np.full(len(p), z)], 1))
    sh = grid(np.stack(S), close_v=True, angle=28)
    if (sh.n * (sh.v - sh.v.mean(0))).sum() < 0: sh = sh.flip()
    cap = facing(disc_fan(S[0]), (0, 0, -1))
    rim = facing(grid(np.stack([S[-1], S[-1] * [.93, .91, 1], S[-1] * [.92, .90, 1] - [0, 0, .010]]), close_v=True, angle=25), (0, 0, 1))
    gl = facing(disc_fan(S[-1] * [.92, .90, 1] - [0, 0, .008]), (0, 0, 1))
    R = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
    out["Paint"] = join([sh, cap]).transform(R, c)
    out["Chrome"] = gl.transform(R, c)
    p0, p1 = np.array(foot, float), np.array(c, float) + [-w * .34, -h * .30, -d * .45]
    A = []
    for t in np.linspace(0, 1, 5):
        q = p0 * (1 - t) + p1 * t
        k = 1.35 - .45 * t
        A.append(q + rect_sec(.030 * k, .011 * k, .006)[:, [2, 1, 0]])
    out["Trim"] = join([rim.transform(R, c), loft(A, angle=40)])
    return out


def tip(pos, r=.052, L=.17, squash=1.0, slash=0.0, wall=.0045, mat="Chrome", segs=26):
    """double-walled exhaust tip facing +z: rolled edge, bright inside for the first centimetres, black pipe behind. slash: rim leans back upwards"""
    out = revolve([(r * .93, -L), (r * .97, -.045), (r, -.012), (r, -.004), (r - wall * .25, -.001), (r - wall * .6, 0), (r - wall, -.0015), (r - wall * 1.2, -.006), (r - wall * 1.5, -.034)], segs, axis=(0, 0, 1), angle=50)
    a = np.linspace(0, 2 * np.pi, segs + 1)
    ring = lambda q, z: np.stack([np.cos(a) * q, np.sin(a) * q, np.full(len(a), z)], 1)
    q = r - wall * 1.5
    tun = grid(np.stack([ring(q, -.034), ring(q * .93, -.05), ring(q * .90, -L * .92)]), angle=50)
    if (tun.n[:, :2] * tun.v[:, :2]).sum() > 0: tun = tun.flip()
    cap = facing(disc_fan(ring(q * .90, -L * .92)[:-1]), (0, 0, 1))
    R = np.array([[1, 0, 0], [0, squash, 0], [0, -slash, 1.0]])
    return {mat: out.transform(R, pos), "Underbody": join([tun, cap]).transform(R, pos)}


def rect_sec(a, b, r):
    """rounded rectangle in the xy plane as (n,3)"""
    p = rpoly([(-a, -b, r), (a, -b, r), (a, b, r), (-a, b, r)], 2, 1)
    return np.concatenate([p, np.zeros((len(p), 1))], 1)


def wheel_house(zc, yc, R, xi, xo, a0=-.42, n=30, grow=0.0):
    """dark half tunnel from the inner wall xi to the arch; xo(z, y) = outer x. grow: the tunnel gets wider behind the arch lip,
    so that a lowered car does not push the tyre through it"""
    a = np.linspace(a0, np.pi - a0, n)
    z, y = zc + R * np.cos(a), yc + R * np.sin(a)
    X = xo(z, y)
    P = np.stack([np.stack([X * (1 - t) + xi * t, y + g * np.maximum(np.sin(a), 0), z + 0 * a], 1) for t, g in ((0, 0), (.12, 0), (.14, grow), (1, grow))], 1)
    m = grid(P, angle=180)
    c = np.array([0, yc, zc]); v = m.v - c; v[:, 0] = 0
    if (m.n * v).sum() > 0: m = m.flip()
    ring = np.concatenate([P[:, -1], [[xi, y[-1], z[-1]]]])
    w = facing(disc_fan(P[:, -1]), (1, 0, 0))
    return join([m, w])


def wiper(P0, P1, piv, n0, lift=.010):
    """blade from P0 to P1 (points on the glass, function of t) and an arm from the pivot; n0 = glass normal"""
    t = np.linspace(0, 1, 9)
    B = np.array([P0(x) for x in t]) + n0 * lift * .6
    blade = sweep(B, [(-.003, -.006), (-.004, .002), (-.0015, .006), (.0015, .006), (.004, .002), (.003, -.006)], np.tile(n0, (9, 1)), angle=50)
    mid = B[4] + n0 * .008
    piv = np.asarray(piv, float)
    A = np.array([piv, piv + n0 * .020 + (mid - piv) * .12, piv + n0 * .022 + (mid - piv) * .5, mid + n0 * .004])
    arm = sweep(A, [(-.007, 0), (-.006, .005), (.006, .005), (.007, 0)], np.tile(n0, (4, 1)), angle=50)
    hub = revolve([(.011, -.02), (.011, .014), (.008, .018), (0, .019)], 10, axis=tuple(n0), center=tuple(piv))
    if (blade.n @ n0).sum() < 0: blade = blade.flip()
    if (arm.n @ n0).sum() < 0: arm = arm.flip()
    return join([blade, arm, hub])


def hoop_wing(half, y0, y1, z0, chord, th, deck, r=.05, camber=.004, tilt=4, n=9):
    """one-piece hoop spoiler: legs rise from the deck and turn into the blade. deck(x, z) -> y"""
    from .kit import bez
    yb = float(deck(np.array([half + .02]), np.array([z0 + chord / 2]))[0]) - .02
    p = np.concatenate([[[half + .030, yb]], bez([half + .012, y1 - r * 1.1], [half + .004, y1 - r * .35], [half - r * .4, y1], [half - r * 1.2, y1 + .001], 7), np.stack([np.linspace(half - r * 1.2, 0, 8)[1:], y1 + .006 * (1 - np.linspace(1, 0, 8)[1:] ** 2)], 1)])
    t = unit(np.gradient(p, axis=0)); nr = np.stack([-t[:, 1], t[:, 0]], 1); nr *= np.sign(nr[:, 1:] + 1e-9 + (nr[:, :1] > 0) * 1e-3)
    nr[0] = nr[1] = [1, .1]; nr = unit(nr)
    ring = airfoil(chord, th / chord, camber / chord, n)
    a = np.radians(tilt)
    S = []
    for q, m in zip(p, nr):
        k = np.clip((q[1] - yb) / (y1 - yb), 0, 1)
        c = ring[:, 0] * (1 + .25 * (1 - k)) ; h = ring[:, 1]
        S.append(np.stack([q[0] + m[0] * h, q[1] + m[1] * h + c * np.sin(a) * k, z0 - .02 * (1 - k) + c], 1))
    m = loft(S, cap=False, angle=35)
    c = m.v.mean(0)
    cen = np.repeat(np.array([s.mean(0) for s in S]), len(ring), 0)
    return m, S
