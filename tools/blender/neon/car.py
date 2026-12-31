"""Parametric car body: design curves -> implicit surface -> labelled panels -> GLB nodes."""
import numpy as np
from .field import Curve, smax, smin, step, bump, ridge, Outline, ellipse, Sheet, grad
from .mesh import Mesh, unit, wall, join, simplify, weld
from .prims import grid, loft, box, extrude, tube, disc_fan, revolve, hull
from .parts import Surf, both, plate, exhaust, fill, sm, up
from .glb import Asset
from . import finish

K = lambda v: Curve([(0, v)], 0)


class Body:
    """all curves in metres; x is mirrored. z negative = front."""
    # lower body
    r_sh = K(0.06); r_nose = 0.07; r_tail = 0.06; r_rock = 0.05; r_corner = 0.12
    crown = K(0.03); rocker = K(0.17); nosebow = Curve([(0, 0), (0.5, 0.05), (0.9, 0.25)], 0.1); tailbow = Curve([(0, 0), (0.5, 0.03), (0.9, 0.15)], 0.1)
    flares = (); flat = 0.0
    r_hdr = 0.18; r_pil = 0.05; r_roof = 0.10; r_base = 0.02; r_brow = 0.10; roofcrown = 0.045
    wsconv = 0.10; blconv = 0.08; wsL = 0.75; blL = 0.6; zcut = 0.15
    cabin_on = True
    # tension: how crisp the volumes meet (1 = the soft radii as drawn) and the features every body side carries
    k_sh = .55; k_corner = .70; k_rock = .40; k_crown = .75; k_glass = .55; k_roof = .72; k_pil = .75
    sill = .075; sill_out = .012          # black lower edge: height above the floor line, how far the side skirt steps out
    valance = (.055, .115)                # the same black edge under the front and the rear bumper
    shelf = (.50, .56, .007)              # crease across the front and the rear bumper: heights, amplitude
    k_bow = .85
    ledge = None                          # rear bumper: (top edge, how far it stands out); below shelf[1] it tucks in, the valance is set back
    tuck = .20
    lip = .0055                           # rolled fender lip
    crease = (.0, .0050, .055)            # shoulder line: height above the waist, amplitude, softness
    scoop = (.40, .004, .17)              # concave lower door: height, depth, width
    bonnet = (.33, .50, .0045)            # two bonnet creases: x at the nose, x at the cowl, amplitude

    def ends(s):
        """z of the bodywork ends, for fading the lines out"""
        return s.nose(.5), s.tail(.6)

    def sill_h(s, z):
        if not s.sill:
            return 0.0 * z
        zf, zr = s.flares[0][0], s.flares[-1][0]
        return s.valance[0] + (s.sill - s.valance[0]) * step(z, zf - .1, zf + .1) + (s.valance[1] - s.sill) * step(z, zr - .1, zr + .1)

    def feature(s, y, z):
        z0, z1 = s.ends()
        w = 0.0
        if s.flares:
            (zf, _, Rf, *_), (zr, _, Rr, *_) = s.flares[0], s.flares[-1]
            mid = step(z, zf + Rf - .10, zf + Rf + .60) * (1 - step(z, zr - Rr - .60, zr - Rr + .10))
            yc, a, b = s.scoop
            w = w - a * mid * bump(y, yc, b)
            t = s.rocker(z) + s.sill_h(z)
            mid = step(z, zf + Rf, zf + Rf + .10) * (1 - step(z, zr - Rr - .10, zr - Rr))
            w = w + s.sill_out * mid * (1 - step(y, t - .004, t + .008))
            for zc, yc, R, *_ in s.flares:
                d = np.hypot(z - zc, y - yc) - R
                w = w + s.lip * (1 - step(d, .010, .020)) * step(y, yc - R * .95, yc - R * .5)
        if s.ledge:  # the step of the rear bumper runs round the corner to the wheel arch
            zr, Rr = s.flares[-1][0], s.flares[-1][2]
            w = w + .5 * s.ledge[1] * (1 - step(y, s.ledge[0] - .013, s.ledge[0] - .002)) * step(z, zr + Rr + .06, zr + Rr + .22)
        dy, a, b = s.crease
        if a:
            w = w + a * ridge(y - s.waist(z) - dy, .002, b) * step(z, z0 + .22, z0 + .75) * (1 - step(z, z1 - .30, z1 - .04))
        return w

    def feature_top(s, x, z):
        x0, x1, a = s.bonnet
        if not a:
            return 0.0
        z0, zw = s.ends()[0], s.ws[0]
        t = np.clip((z - z0) / (zw - z0), 0, 1)
        return a * ridge(x - (x0 + (x1 - x0) * t), .002, .05) * step(z, z0 + .08, z0 + .35) * (1 - step(z, zw - .20, zw - .05))

    def apron(s, y):
        """relief of the rear bumper: ledge at the top, flat face, tucked in below the crease, valance set back"""
        if not s.ledge:
            return 0.0
        yt, out = s.ledge
        v = float(s.rocker(s.tail(.5))) + s.valance[1]
        return out * (1 - step(y, yt - .013, yt - .002)) - s.tuck * np.clip(s.shelf[1] - y, 0, .16) - .012 * (1 - step(y, v - .004, v + .003))

    def extra_side(s, x, y, z):
        return 0.0

    def extra_top(s, x, y, z):
        return 0.0

    def extra_nose(s, x, y, z):
        return 0.0

    def extra_tail(s, x, y, z):
        return 0.0

    def mod(s, d, x, y, z, p):
        return d

    # ── surfaces ──
    def width(s, y, z):
        w = s.plan(z) + s.sect(y - s.waist(z)) + s.extra_side(None, y, z) + s.feature(y, z)
        for zc, yc, R, amp, L in s.flares:
            d = np.hypot(z - zc, y - yc) - R
            w = w + amp * (1 - step(d, 0.012, L)) * step(y, yc - R * 1.1, yc)
        return w

    def lower(s, p):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        fs = x - s.width(y, z)
        ft = (y - (s.top(z) - s.crown(z) * s.k_crown * (x / 0.8) ** 2 + s.extra_top(x, y, z) + s.feature_top(x, z))) / np.sqrt(1 + s.top.d(z) ** 2)
        k = np.sqrt(1 + s.nose.d(y) ** 2 + s.nosebow.d(x) ** 2)
        ff = (s.nose(y) - s.shelf[2] * ridge(y - s.shelf[0], .002, .05) + s.k_bow * s.nosebow(x) + s.extra_nose(x, y, z) - z) / k
        k = np.sqrt(1 + s.tail.d(y) ** 2 + s.tailbow.d(x) ** 2)
        fb = (z - s.tail(y) - s.shelf[2] * ridge(y - s.shelf[1], .002, .05) + s.k_bow * s.tailbow(x) - s.extra_tail(x, y, z) - s.apron(y)) / k
        fe = smax(ff, fb, 0.05)
        d = smax(fs, fe, s.r_corner * s.k_corner)
        d = smax(d, ft, s.r_sh(z) * s.k_sh)
        return smax(d, s.rocker(z) - y, s.r_rock * s.k_rock)

    def cab(s, p):
        """signed distances of windscreen, roof, backlight, side glass"""
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        z0, y0, a, bow = s.ws
        ca, sa = np.cos(np.radians(a)), np.sin(np.radians(a))
        zz = z - z0 - bow * x * x
        u = zz * ca + (y - y0) * sa
        dws = (y - y0) * ca - zz * sa + s.wsconv * s.k_glass * u * (u - s.wsL)
        z1, y1, b, bow = s.bl
        cb, sb = np.cos(np.radians(b)), np.sin(np.radians(b))
        zz = z - z1 + bow * x * x
        u = -zz * cb + (y - y1) * sb
        dbl = (y - y1) * cb + zz * sb + s.blconv * s.k_glass * u * (u - s.blL)
        dr = (y - s.roof(z) + s.roofcrown * s.k_roof * (x / 0.55) ** 2) / np.sqrt(1 + s.roof.d(z) ** 2)
        h = y - s.belt(z)
        dsd = x - (s.cabw(z) + s.tumble(h))
        return dws, dr, dbl, dsd

    def cabin(s, p):
        dws, dr, dbl, dsd = s.cab(p)
        d = smax(dws, dr, s.r_hdr)
        d = smax(d, dbl, s.r_brow)
        side = smax(dsd, d, s.k_pil * s.r_pil + s.k_pil * (s.r_roof - s.r_pil) * step(-np.maximum(dws, dbl), 0.02, 0.18))
        side = smax(side, p[:, 2] - s.bl[0] - s.zcut, 0.03)  # never reaches the tail
        return smax(side, s.belt(p[:, 2]) - 0.25 - p[:, 1], 0.02)

    def __call__(s, p):
        d = s.lower(p)
        if s.cabin_on:
            d = smin(d, s.cabin(p), s.r_base)
        return s.mod(d, np.abs(p[:, 0]), p[:, 1], p[:, 2], p)

    # ── glazing outlines derived from the surfaces ──
    def g_ws(s, side=0.055, top=0.07, bottom=0.0, r=0.05):
        def g(p):
            dws, dr, dbl, dsd = s.cab(p)
            q = smax(dsd + side, dr + top, r)
            return smax(smax(q, s.cowl(np.abs(p[:, 0])) + bottom - p[:, 1], r * 0.6), np.maximum(-dws - 0.05, dws - 0.004), 0.001)
        return g

    def g_bl(s, side=0.06, top=0.07, bottom=0.0, r=0.05):
        def g(p):
            dws, dr, dbl, dsd = s.cab(p)
            q = smax(dsd + side, dr + top, r)
            return smax(smax(q, s.deckline(np.abs(p[:, 0])) + bottom - p[:, 1], r * 0.6), np.maximum(-dbl - 0.05, dbl - 0.004), 0.001)
        return g

    def g_dlo(s, a=0.05, top=0.06, bottom=0.012, rear=None, r=0.03, back=0.06):
        """side glass: a = distance to the windscreen plane, rear = extra limiting function(z,y)"""
        def g(p):
            dws, dr, dbl, dsd = s.cab(p)
            q = smax(dws + a, dr + top, r)
            if rear is None:
                q = smax(q, dbl + back, r)
            else:
                q = smax(q, rear(p[:, 2], p[:, 1]), r)
            q = smax(q, s.belt(p[:, 2]) + bottom - p[:, 1], r * 0.6)
            return smax(q, -dsd - 0.05, 0.001)
        return g


def off(g, d):
    return lambda p: g(p) + d


class Region:
    """how a label is turned into geometry"""

    def __init__(self, mat, depth=0.0, dir=None, wall="Trim", node=None, drop=False, lip=None, lipmat=None, uv=False, back=None):
        self.mat, self.depth, self.dir, self.wall, self.node, self.drop, self.lip, self.lipmat, self.back = mat, depth, dir, wall, node, drop, lip, lipmat, back


def assemble(sheet, regions, node="body", only=None):
    """list of (node, material, Mesh) for the right half. `only`: labels to emit (others just shape the walls)"""
    n = sheet.normals()
    v, t, lab, names = sheet.v, sheet.t, sheet.lab, sheet.names
    out = []
    disp = {}
    for i, nm in enumerate(names):
        r = regions[nm]
        if r.drop:
            continue
        d = np.zeros_like(v) if not r.depth else (-n * r.depth if r.dir is None else np.asarray(r.dir, float)[None] * r.depth * np.ones((len(v), 1)))
        # stay on the symmetry plane
        d[v[:, 0] == 0, 0] = 0
        disp[i] = d
        if only is not None and nm not in only:
            continue
        f = t[lab == i]
        if len(f):
            out.append((r.node or node, r.mat, Mesh(v + d, f, smooth_normals(f, n) if r.mat in ("TailGlass", "HeadlightGlass") else n).compact()))
            if r.back:  # visible from inside too
                out.append((r.node or node, r.back, Mesh(v + d - n * 0.002, f, n).compact().flip()))
    # walls between different heights
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    L = np.concatenate([lab] * 3)
    N = len(v)
    key = e[:, 0].astype(np.int64) * N + e[:, 1]
    rev = e[:, 1].astype(np.int64) * N + e[:, 0]
    o = np.argsort(key)
    pos = np.searchsorted(key[o], rev)
    pos = np.clip(pos, 0, len(key) - 1)
    hit = key[o][pos] == rev
    Lo = np.where(hit, L[o][pos], -1)
    for i in np.unique(L):
        ri = regions[names[i]]
        for j in np.unique(Lo[L == i]):
            if j == i or j < 0:
                continue
            rj = regions[names[j]]
            E = e[(L == i) & (Lo == j)]
            if ri.drop:
                continue
            if rj.drop:
                if rj.lip is not None and (only is None or names[i] in only):
                    p0 = v + disp[i]
                    lp = rj.lip(v, n) if callable(rj.lip) else np.asarray(rj.lip, float)
                    w = wall(p0, p0 + lp, E, flip=True)
                    out.append((ri.node or node, rj.lipmat or ri.mat, w))
                continue
            if ri.depth < rj.depth - 1e-6:  # i is higher: wall belongs to the recess j
                if only is not None and names[i] not in only and names[j] not in only:
                    continue
                w = wall(v + disp[i], v + disp[j], E, flip=True)
                out.append((rj.node or node, rj.wall, w))
    return out


# ── standard pieces ──────────────────────────────────────────────────────────
def wheel_well(zc, yc, Ra, x0, x1, ybot, lipx, n=26):
    """liner of one arch (right side): lipx(z,y) outer edge x"""
    a0 = np.arcsin(np.clip((ybot - yc) / Ra, -1, 1))
    a = np.linspace(a0, np.pi - a0, n)
    z, y = zc + np.cos(a) * Ra, yc + np.sin(a) * Ra
    xo = lipx(z, y)
    P = np.stack([np.stack([xo, y, z], 1), np.stack([np.full(n, (x0 + xo.min()) / 2), yc + np.sin(a) * (Ra + 0.012), zc + np.cos(a) * (Ra + 0.012)], 1),
                  np.stack([np.full(n, x0), y, z], 1)])
    m = grid(P, angle=40)
    c = np.array([x0, yc, zc])
    if ((c - m.v) * m.n)[:, 1:].sum() < 0:
        m = m.flip()
    ring = P[-1]
    d = disc_fan(ring)
    if d.n[:, 0].sum() < 0:
        d = d.flip()
    return join([m, d])


def lattice(surf, g, box_, depth, style="bars", pitch=0.03, w=0.005, th=0.012, front=True, n=60, tilt=1.0):
    """grille bars that follow the bodywork. g(x,y) < 0 inside the opening (front projected); right half x>=0"""
    x0, x1, y0, y1 = box_
    k = -1 if front else 1
    ms = []

    def strip(pts, ww, horizontal):
        """pts (n,2) in x,y -> bar with a front, two sides"""
        z = surf.end(pts[:, 0], pts[:, 1], front)
        if not np.isfinite(z).all():
            z = fill(z)
        z = sm(z, 1.0) - k * depth
        t = np.gradient(pts, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
        nx, ny = -t[:, 1], t[:, 0]
        a = np.stack([pts[:, 0] + nx * ww, pts[:, 1] + ny * ww, z - k * th], 1)
        b = np.stack([pts[:, 0] + nx * ww * .7, pts[:, 1] + ny * ww * .7, z], 1)
        c = np.stack([pts[:, 0] - nx * ww * .7, pts[:, 1] - ny * ww * .7, z], 1)
        d = np.stack([pts[:, 0] - nx * ww, pts[:, 1] - ny * ww, z - k * th], 1)
        m = grid(np.stack([a, b, c, d], 1), angle=30)
        if m.n[:, 2].sum() * k < 0:
            m = m.flip()
        return m

    def clip(P, ww, h=True):
        G = g(P[:, 0], P[:, 1])
        ins = (G < 0.002) & (P[:, 0] >= -1e-9)
        i = 0
        while i < len(P):
            if ins[i]:
                j = i
                while j + 1 < len(P) and ins[j + 1]:
                    j += 1
                if j - i >= 2:
                    m_ = max(3, min(9, (j - i) // 6 + 2)) if h else 3
                    q = np.linspace(i, j, m_)
                    ms.append(strip(np.stack([np.interp(q, np.arange(len(P)), P[:, c]) for c in (0, 1)], 1), ww, h))
                i = j + 1
            else:
                i += 1

    if style in ("bars", "egg"):
        for y in np.arange(y0 + pitch / 2, y1, pitch):
            clip(np.stack([np.linspace(0, x1, n), np.full(n, y)], 1), w)
    if style in ("vbars", "egg"):
        for x in np.arange(pitch / 2, x1, pitch * (1.0 if style == "vbars" else 1.6)):
            clip(np.stack([np.full(n, x), np.linspace(y0, y1, n)], 1), w, False)
    if style == "mesh":
        H = y1 - y0
        s = 1.0 * tilt
        for q in np.arange(-H / s - pitch, x1 + H / s + pitch, pitch):
            for sg in (1, -1):
                y = np.linspace(y0, y1, n)
                x = q + sg * (y - y0) / s
                clip(np.stack([x, y], 1), w, False)
    return join(ms)


def bowl(c, r, depth, axis=(0, 0, -1), segs=20, inner=0.25):
    """parabolic reflector, open towards axis"""
    t = np.linspace(inner, 1, 6)
    m = revolve([(r * q, -depth * (1 - q * q)) for q in t], segs, axis=axis, center=c)
    # show the inside
    ax = unit(np.asarray(axis, float))
    if (m.n @ ax).sum() < 0:
        m = m.flip()
    return m


def dome(c, r, h, axis=(0, 0, -1), segs=18, rings=4, rim=0.0):
    a = np.linspace(np.pi / 2, 0, rings + 1)
    pr = ([(r, -rim)] if rim else []) + [(r * np.sin(q), h * np.cos(q)) for q in a]
    return revolve(pr, segs, axis=axis, center=c, angle=60)


def projector(c, r, axis=(0, 0, -1), out=None, emit="HeadlightEmit"):
    """projector lens in a chrome shroud with a glowing core"""
    out = {} if out is None else out
    ax = unit(np.asarray(axis, float))
    c = np.asarray(c, float)
    ad = lambda k, m: out.setdefault(k, []).append(m)
    ad("Chrome", revolve([(r * 1.30, -r * 0.9), (r * 1.34, 0.0), (r * 1.26, r * 0.12), (r * 1.10, 0.0), (r * 1.02, -r * 0.35)], 24, axis=axis, center=c, angle=50))
    ad(emit, dome(c - ax * r * 0.35, r * 1.02, r * 0.55, axis, 20, 4))
    return out


def lamp_ring(c, r0, r1, axis, segs=28, lift=0.006, rise=0.004):
    return revolve([(r1, 0), (r1 * 0.985, lift), ((r0 + r1) / 2, lift + rise), (r0 * 1.02, lift), (r0, 0)], segs, axis=axis, center=c, angle=60)


def loop_lamp(surf, o, back=.034, ring="TailEmit", core="TailEmit", w=.26, bar=True):
    """tail lamp of our own: light loop that follows any outline, with a horizontal light blade inside"""
    P = o.p
    c = (P.max(0) + P.min(0)) / 2
    z0 = float(np.nanmedian(surf.end(P[:, 0], P[:, 1], False)))
    zz = sm(fill(surf.end(c[0] + (P[:, 0] - c[0]) * .9, c[1] + (P[:, 1] - c[1]) * .9, False)), .5) if len(P) > 4 else np.full(len(P), z0)
    row = lambda k, e: np.concatenate([c + (P - c) * k, (zz - back + e)[:, None]], 1)

    def face(m):
        return m if m.n[:, 2].sum() > 0 else m.flip()
    out = {ring: [face(grid(np.stack([row(k, e) for k, e in ((.93, 0), (.91, .010), (.91 - w, .012), (.89 - w, 0))]), close_v=True))],
           "Chrome": [face(disc_fan(row(.99, -.004)))]}
    if bar:
        h = (P[:, 1].max() - P[:, 1].min()) * .085
        x = np.linspace(-1, 1, 5) * (P[:, 0].max() - P[:, 0].min()) * (.33 - w * .2)
        z = np.interp(x, [x[0], x[-1]], [float(zz[np.argmin(P[:, 0])]), float(zz[np.argmax(P[:, 0])])]) - back
        out.setdefault(core, []).append(face(grid(np.stack([np.stack([c[0] + x, np.full(5, c[1] + q), z + e], 1) for q, e in ((-h, 0), (-h * .8, .010), (h * .8, .010), (h, 0))]))))
    return out


def smooth_normals(f, n, it=40):
    """calms reflections on lens glass: low-pass over the lens' own vertices"""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    u, idx = np.unique(e, return_inverse=True)
    idx = idx.reshape(e.shape)
    q = n[u].copy()
    deg = np.bincount(idx[:, 0], minlength=len(u))[:, None]
    for _ in range(it):
        a = np.stack([np.bincount(idx[:, 0], q[idx[:, 1], k], len(u)) for k in range(3)], 1) / deg
        q = .3 * q + .7 * a
        q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-12
    r = n.copy()
    r[u] = q
    return r


def mirror_unit(c, w=0.20, h=0.125, d=0.13, k=.90, body="Paint", arm_to=None, yaw=0.12):
    """door mirror (right side): superellipsoid housing, glass faces +z"""
    w, h, d = w * k, h * k * .94, d * k
    out = {}
    nu, nv = 20, 9
    a = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    rows = []
    tt = np.linspace(0, 1, nv)
    e = 0.50
    cx = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e
    sy = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e
    for t in tt:
        k = np.sqrt(max(0.0, 1 - (1 - t) ** 2.6))
        k = 0.08 + 0.92 * k if t > 0 else 0.0
        rows.append(np.stack([cx * w / 2 * k * (1 - 0.10 * (1 - t)), sy * h / 2 * k + 0.0 * a, np.full(nu, -d * (1 - t))], 1))
    shell = grid(np.stack(rows), close_v=True, angle=60)
    if (shell.n * (shell.v - shell.v.mean(0))).sum() < 0:
        shell = shell.flip()
    rim = np.stack([rows[-1], rows[-1] * [0.90, 0.88, 1] - [0, 0, 0.002], rows[-1] * [0.88, 0.86, 1] - [0, 0, 0.018]])
    rm = grid(rim, close_v=True, angle=30)
    if rm.n[:, 2].sum() < 0:
        rm = rm.flip()
    gl = disc_fan(rows[-1] * [0.885, 0.865, 1] - [0, 0, 0.012])
    if gl.n[:, 2].sum() < 0:
        gl = gl.flip()
    R = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
    out[body] = shell.transform(R, c)
    out["Trim"] = [rm.transform(R, c)]
    out["Chrome"] = gl.transform(R, c)
    if arm_to is not None:
        p0 = np.asarray(arm_to, float)
        p1 = np.asarray(c, float) + [-w * 0.30, -h * 0.30, -d * 0.35]
        S = []
        for t in np.linspace(0, 1, 5):
            q = p0 * (1 - t) + p1 * t + np.array([0, -0.012 * np.sin(np.pi * t), 0])
            s = 1.15 - 0.35 * t
            b = np.linspace(0, 2 * np.pi, 10, endpoint=False)
            S.append(q + np.stack([0 * b, 0.016 * s * np.sin(b), 0.042 * s * np.cos(b)], 1))
        out["Trim"].append(loft(S, angle=50))
    out["Trim"] = join(out["Trim"])
    return out


def wiper(surf, p0, ang, L, lift=0.012):
    """arm and blade on the windscreen. p0 = (x,z) pivot, ang = direction in plan"""
    t = np.linspace(0, 1, 9)
    d = np.array([np.sin(ang), np.cos(ang)])
    q = np.array(p0)[None] + d[None] * (t[:, None] * L)
    y = fill(surf.down(q[:, 0], q[:, 1]))
    blade = tube(np.stack([q[:, 0], y + lift * 0.7, q[:, 1]], 1), 0.0055, 5)
    m = np.array(p0) + d * L * 0.5
    side = np.array([d[1], -d[0]])
    a0 = np.array(p0) + side * 0.03 * np.sign(-side[1] if side[1] else 1)
    ln = a0[None] + (m - a0)[None] * np.linspace(0, 1, 5)[:, None]
    ya = fill(surf.down(ln[:, 0], ln[:, 1])) + lift + 0.012 * np.sin(np.pi * np.linspace(0.1, 1, 5))
    arm = tube(np.stack([ln[:, 0], ya, ln[:, 1]], 1), [0.009, 0.008, 0.0065, 0.005, 0.004], 5)
    piv = revolve([(0.016, -0.03), (0.016, 0.018), (0.010, 0.024), (0, 0.024)], 10, axis=(0, 1, 0), center=(a0[0], ya[0], a0[1]))
    return join([blade, arm, piv])


def handle(surf, z, y, L=0.17, style="flap", s=1):
    """door handle on the right side: grip bar with two feet; the recess is a separate region"""
    zz = np.linspace(z - L / 2, z + L / 2, 9)
    x = sm(fill(surf.side(zz, np.full(9, y))), 1.0)
    t = np.linspace(-1, 1, 9)
    o = 0.016 * (1 - np.abs(t) ** 6) + 0.002
    h = 0.0125 * (1 - 0.35 * np.abs(t) ** 4)
    b = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    S = [np.stack([x[i] + o[i] + 0.007 * np.cos(b), y + h[i] * np.sin(b), np.full(10, zz[i])], 1) for i in range(9)]
    return loft(S, angle=60)
