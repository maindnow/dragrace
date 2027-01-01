"""Tuning parts. Bumpers and sills are cut from a pushed copy of the body (Skin from car.variant): the push fades to nothing at the
shut line and at the wheel arch, so every part closes against every other one. Add-ons (wings, scoop, flares) sit on the skin."""
import numpy as np
from neon.mesh import Mesh, join, unit
from neon.prims import grid, loft, extrude, airfoil, revolve, disc_fan, box
from .surf import smooth, Shell
from .sheet import poly, rpoly, orient, polys
from .kit import on, gridfaces
from .details import facing, tip
from .form import softmax0


# ── pushes ───────────────────────────────────────────────────────────────────
def push(car, profile, down=None, start=.05, ramp=.15, end="front", zone=None):
    """fn for car.variant: moves the skin outwards by profile(t, x) metres and down by down(t, x), nothing at the arches.
    end: front, rear (that half of the car) or side (between the wheels). zone(P) optional extra weight"""
    S = car.S

    def fn(P, u, t, inn):
        x, y, z = P.T
        w = np.ones(len(x))
        for zc in (S.ZF, S.ZR):
            r = np.hypot(z - zc, np.minimum(y, S.R) - S.R)
            w = w * smooth(r, S.RA + start, S.RA + start + ramp)
        w = w * {"front": z < S.ZF, "rear": z > S.ZR, "side": (z > S.ZF) & (z < S.ZR)}[end]
        if zone is not None:
            w = w * zone(P)
        d = profile(t, np.abs(x)) * w
        q = P + np.stack([-inn[:, 0] * d, 0 * d, -inn[:, 1] * d], 1)
        if down is not None:
            q[:, 1] -= down(t, np.abs(x)) * w
        return q
    return fn


fade = lambda t, a, b: 1 - smooth(t, a, b)


# ── blades along the lower edge ──────────────────────────────────────────────
def edge_blade(skin, u0, u1, out, n=41, th=.010, inset=.14, y=0.0, drop=.004, kick=None, t=0.0, taper=.10):
    """splitter, rear lip or sill blade: follows ring 0 of the skin from u0 to u1, sticks out by out (number or f(0..1)).
    kick(w) lifts the outer edge. Closed all round"""
    u = np.linspace(u0, u1, n); w = np.linspace(0, 1, n)
    p = skin.shell.raw(u, np.full(n, t)); i = skin.shell.inward(u)
    o = np.stack([-i[:, 0], 0 * u, -i[:, 1]], 1)
    e = np.maximum((out(w) if callable(out) else np.full(n, out)), .003)
    if taper:
        L = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=1)].cumsum()
        k = np.minimum((L[-1] - L) / taper, 1.0)
        if u0 > 1e-6:
            k = np.minimum(k, L / taper)
        e = np.maximum(e * np.sqrt(np.clip(k, 0, 1)), .003)
    e = e[:, None]
    up = np.array([0, 1.0, 0])
    k = (kick(w) if kick else 0 * w)[:, None] * up
    b = p - up * (drop - y)
    rows = [b - o * inset, b - o * .004 + up * .002, b + o * (e - .006) + k, b + o * (e - .001) + k - up * th * .25, b + o * e + k - up * th * .5, b + o * (e - .003) + k - up * th * .9, b + o * (e - .012) + k - up * th, b - o * inset - up * th]
    P = np.stack(rows, 1)
    if u0 < 1e-6:
        P[0, :, 0] = 0
    if abs(u1 - skin.U) < 1e-6:
        P[-1, :, 0] = 0
    m = grid(P, angle=35)
    if m.n[np.abs(m.v[:, 1] - (P[n // 2, 1, 1])) < .02][:, 1].sum() < 0 and (m.n * (m.v - P.reshape(-1, 3).mean(0)))[:, 1].sum() < 0:
        m = m.flip()
    # orientation from the top row
    c = np.cross(P[1:, 1] - P[:-1, 1], P[:-1, 2] - P[:-1, 1])[:, 1].mean()
    top = m.v[:, 1] > np.percentile(m.v[:, 1], 80)
    if (m.n[top, 1]).mean() < 0:
        m = m.flip()
    caps = [m]
    for j, s in ((0, -1), (-1, 1)):
        if (j == 0 and u0 < 1e-6) or (j == -1 and abs(u1 - skin.U) < 1e-6):
            continue
        d = unit(p[j] - p[1 if j == 0 else -2])
        caps.append(facing(disc_fan(P[j]), d))
    return join(caps)


def end_plate(p, d, w=.12, h=.10, th=.007, lean=.0, cut=.35):
    """upright fin at the end of a splitter or on a sill: p = lower rear corner, runs forward by w"""
    q = np.array([[0, 0], [-w, 0], [-w * 1.02, h * cut], [-w * .55, h], [-w * .06, h * .96], [0, h * .55]])
    m = extrude(q + [p[2], p[1]], p[0] - th / 2, p[0] + th / 2, "zy")
    return m


def canard(skin, y, z0, z1, depth=.075, rise=.055, th=.006, n=11):
    """dive plane on the bumper corner between z0 and z1 (side view)"""
    w = np.linspace(0, 1, n)
    q = np.stack([z0 + (z1 - z0) * w, y + rise * w ** 1.5], 1)
    ut = skin.shell.inv(q, "side", ur=(.45, skin.shell.br[4]))
    p = skin.shell.raw(ut[:, 0], ut[:, 1]); N = skin.shell.J(ut[:, 0], ut[:, 1])[2]
    N[:, 1] = 0; N = unit(N)
    d = (depth * np.sin(np.pi * np.clip(w * .90 + .08, 0, 1)) ** .7)[:, None]
    up = np.array([0, 1.0, 0])
    S = np.stack([p - N * .02, p + N * d + up * .010, p + N * (d + .002) + up * (.010 + th / 2), p + N * d + up * (.010 + th), p - N * .02 + up * th], 1)
    return loft(list(S), angle=35)


def strakes(xs, z0, z1, y0, y1, th=.007, rake=.05, sweep=.03):
    """diffuser fins: tall at the rear, running out to the front"""
    ms = []
    for x in xs:
        q = [[z0, y1(z0) if callable(y1) else y1], [z1 - .012, (y1(z1) if callable(y1) else y1) + .004], [z1, (y1(z1) if callable(y1) else y1) - .010], [z1 - sweep, y0 + .012], [z1 - sweep - .015, y0], [z0 + .06, y0 + rake]]
        ms.append(extrude(np.array(q), x - th / 2, x + th / 2, "zy"))
    return join(ms)


# ── bonnet ───────────────────────────────────────────────────────────────────
def scoop(skin, z0, z1, half, h, tail=.72, lean=.035, r=.030, wall=.010, n=26, m=31, ribs=1):
    """raised intake on the bonnet: z0 mouth, z1 where it has run out, h height at the mouth. Flat top, tight radii, dark duct"""
    y = lambda x, z: skin.car.S.top(x, z)
    w = np.linspace(0, 1, n); z = z0 + (z1 - z0) * w
    W = half * (1 - (1 - tail) * smooth(w, 0, 1) * .9)
    H = h * (1 - smooth(w, .22, 1.0) ** 1.15)
    a = np.linspace(-1, 1, m)

    def pt(i, a_, dz=0.0, sc=1.0, dh=0.0):
        # section: straight flanks leaning inwards, radius, flat top: superellipse in (x, height)
        k = np.abs(a_); f = np.where(k < .5, k / .5 * (1 - r / half), 0)
        x = np.where(k < .5, k / .5 * (.80), .80 + .20 * np.sin((k - .5) / .5 * np.pi / 2)) * W[i] * np.sign(a_) * sc
        g = np.where(k < .5, 1.0, np.cos((k - .5) / .5 * np.pi / 2) ** .75)
        zz = np.full(len(a_), z[i]) + lean * g * (1 if i == 0 else max(0, 1 - w[i] * 6)) * 1.0 + dz
        b = y(x, zz)
        return np.stack([x, b - .002 + (H[i] + .002) * g + dh * g, zz], 1)
    G = np.stack([pt(i, a) for i in range(n)])
    sh = grid(G, angle=50)
    if sh.n[:, 1].sum() < 0:
        sh = sh.flip()
    lip = G[0]
    c = np.array([1 - wall / half, 1, 1])
    inn = lip * c; inn[:, 1] = np.maximum(y(inn[:, 0], inn[:, 2]) + .001, lip[:, 1] - wall)
    fr = grid(np.stack([lip, (lip + inn) / 2 - [0, 0, .003], inn]), angle=60)
    fr = facing(fr, (0, 0, -1))
    dp = .16
    bk = inn + [0, 0, dp]; bk[:, 1] = np.maximum(y(bk[:, 0], bk[:, 2]) + .001, inn[:, 1] - .012 + (y(bk[:, 0], bk[:, 2]) - y(inn[:, 0], inn[:, 2])))
    du = grid(np.stack([inn, bk]), angle=50)
    j = np.argmin(np.abs(du.v[:, 0]) + (du.v[:, 1] < np.median(inn[:, 1])) * 9)
    if du.n[j, 1] > 0:
        du = du.flip()
    fl = bk.copy(); fl[:, 1] = y(bk[:, 0], bk[:, 2])
    wl = facing(grid(np.stack([bk, fl]), angle=60), (0, 0, -1))
    bed0 = inn.copy(); bed0[:, 1] = y(inn[:, 0], inn[:, 2]) + .0015; bed1 = bk.copy(); bed1[:, 1] = y(bk[:, 0], bk[:, 2]) + .0015
    bed = grid(np.stack([bed0, bed1]), angle=60)
    if bed.n[:, 1].sum() < 0:
        bed = bed.flip()
    out = {"Paint": join([sh, fr]), "Grille": join([du, wl, bed])}
    if ribs:
        xs = np.linspace(-half, half, ribs + 2)[1:-1]
        zz = z0 + lean + .012; top = float(y(np.array([0.]), np.array([zz]))[0]) + H[0] - wall * .6
        out["Gloss"] = join([box((x, (top + float(y(np.array([x]), np.array([zz]))[0])) / 2, zz + .045), (.007, top - float(y(np.array([x]), np.array([zz]))[0]), .09), .002) for x in xs])
    return out


def louvres(skin, node, x0, x1, z0, z1, n, mat="Carbon", h=.012, tilt=.55):
    """slats in an opening of the bonnet between x0(z) and x1(z) (functions or numbers), blades from z0 to z1, open to the rear"""
    X = [f if callable(f) else (lambda z, f=f: f) for f in (x0, x1)]
    y = lambda x, z: skin.car.S.top(x, z)
    ms = []
    p = (z1 - z0) / n
    for i in range(n):
        za = z0 + p * i + p * .10; zb = za + p * .95; x = np.linspace(X[0](za), X[1](za), 7)
        A = np.stack([x, y(x, 0 * x + za) - h * .9, 0 * x + za], 1); B = np.stack([x, y(x, 0 * x + zb) + h * tilt, 0 * x + zb], 1)
        T = grid(np.stack([A, (A + B) / 2 + [0, h * .30, 0], B, B - [0, .004, .001], (A + B) / 2 + [0, h * .30 - .005, 0]]), angle=50)
        up = T.n[:, 1].mean()
        ms.append(T if up > 0 or abs(up) < .05 else T.flip())
    skin.car.G.add(node, mat, join(ms))


# ── wings ────────────────────────────────────────────────────────────────────
def ducktail(car, node, z0, z1, half, h, over=.020, n=41, mat="Paint", r=.10, side=.35):
    """lip that grows out of the boot lid: slope with a sharp edge and a hollow back. z1 may be f(x)"""
    y = car.S.top
    x = np.linspace(0, half, n)
    ze = z1(x) if callable(z1) else np.full(n, float(z1))
    k = np.clip((half - x) / r, 0, 1); e = np.sqrt(1 - (1 - k) ** 2)
    H = h * (side + (1 - side) * e) * np.where(k <= 0, 0, 1) ; H = h * np.maximum(e, 0) ** .8
    zm = float(ze.max()); rows = []
    for w in (0, .15, .32, .5, .68, .84, .95, 1.0):
        z = z0 + (ze - z0) * w
        b = y(x, np.minimum(z, zm))
        rows.append(np.stack([x, b - .0015 + (H + .0015) * w ** 1.7, z + over * w ** 3 * e], 1))
    top = rows[-1]
    b = y(x, ze - .010)
    rows += [top + [0, -.004, .0035], top + [0, -.009, .002], np.stack([x, np.maximum(b, 0) - .002 + (top[:, 1] - .009 - b) * .35, ze - .004 + over * .3 * e], 1), np.stack([x, b - .004, ze - .012], 1)]
    m = grid(np.stack(rows, 1), angle=40)
    if m.n[:, 1].sum() < 0:
        m = m.flip()
    car.G.add(node, mat, m)


def wing(car, node, z, y, half, chord, foot, flap=0.0, attack=7, plate=(.10, .16), post="blade", mat="Carbon", stand="Gloss", plate_mat=None, sweep=.02, droop=.012, th=.105, camber=.055, n=9, foot_z=None):
    """rear wing. z leading edge, y height, half span, chord, foot = x of the posts, flap = second element (share of the chord),
    plate (below, above) heights of the end plates, post: 'blade' from below or 'swan' hanging from above"""
    A = car.G.add
    x = np.r_[np.linspace(0, half * .7, 5), np.linspace(half * .7, half, 5)[1:]]

    def element(c, t, cam, dz, dy, att):
        q = airfoil(c, t, cam, n)
        a = np.radians(att)
        zz, yy = q[:, 0] * np.cos(a) - q[:, 1] * np.sin(a), q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)
        S = [np.stack([np.full(len(q), v), y + dy + yy - droop * (v / half) ** 2, z + dz + zz + sweep * (v / half) ** 2], 1) for v in x]
        m = loft(S, cap=False, angle=40)
        c0 = m.v.mean(0); c0 = np.array([0, c0[1], c0[2]])
        return m if (m.n * (m.v - c0) * [0, 1, 1]).sum() > 0 else m.flip()
    ms = [element(chord, th, camber, 0, 0, attack)]
    tail = chord
    if flap:
        ms.append(element(chord * flap, .13, .08, chord * .95, chord * .15, attack + 25)); tail = chord * (.95 + flap * .85)
    A(node, mat, join(ms))
    lo, hi = plate
    p = rpoly([(z - .030, y - lo * .55, .015), (z + chord * .30, y - lo, .02), (z + tail + .010, y - lo, .02), (z + tail + .025, y + hi, .02), (z + tail * .62, y + hi, .02), (z - .020, y + .030, .02)], 3, 1.0) + [sweep, -droop]
    ep = extrude(p, half - .002, half + .006, "zy")
    A(node, plate_mat or mat, ep)
    # posts
    f = foot_z if foot_z is not None else z + chord * .42
    fz = np.linspace(f - .085, f + .085, 5)
    b = car.S.top(np.full(5, foot), fz) - .003
    ye = y + chord * .28 * np.tan(np.radians(attack))
    if post == "swan":
        g = z + chord * .20
        q = np.concatenate([np.stack([fz[::-1], b[::-1]], 1), [[f - .10, y - .06], [z - .060, y + .020], [z - .030, y + .085], [z + chord * .18, y + .110], [z + chord * .46, y + chord * .46 * np.tan(np.radians(attack)) + .070], [z + chord * .46, y + chord * .46 * np.tan(np.radians(attack)) + .018], [g, y + .062], [z + .0, y + .050], [z - .020, y + .010], [f - .02, y - .075]]])
        A(node, stand, extrude(q, foot - .005, foot + .005, "zy"))
    else:
        q = np.concatenate([np.stack([fz[::-1], b[::-1]], 1), [[z + chord * .10, ye - .006], [z + chord * .74, y + chord * .74 * np.tan(np.radians(attack)) - .002]]])
        A(node, stand, extrude(q, foot - .006, foot + .006, "zy"))
    P = np.stack([np.stack([np.full(5, foot + dx), b + .003 + dy, fz], 1) for dx, dy in ((-.030, 0), (-.027, .009), (.027, .009), (.030, 0))], 1)
    m = grid(P, angle=30)
    A(node, stand, m if m.n[:, 1].sum() > 0 else m.flip())


# ── flared arches ────────────────────────────────────────────────────────────
class Flare:
    """bolt-on arch on its own polar grid: flat band standing out by A at the opening, sharp edge, slope down to a step at the rim.
    The skin below is only used smoothed, so door line, shelf and shut gaps run under the arch and do not print through"""

    def __init__(s, car, zc, A, W=.150, low=.55, top=.008, band=.36, e=.006, r=.05, dr=-.004, ends=(-.32, -.32), n=97):
        """W width of the arch above, low: share of it near the ground, top: distance of the rim below the shoulder line,
        ends: where it stops at the front and at the rear (radians, negative = below the axle)"""
        S = car.S; s.car, s.zc, s.A = car, zc, A
        s.R0 = S.RA + dr
        th = np.linspace(ends[1], np.pi - ends[0], n); s.th = th; sn = np.sin(th)
        w = W * (low + (1 - low) * smooth(sn, -.15, .55))
        cap = np.where(sn > .02, (S.YSH(zc + (S.RA + W) * np.cos(th)) - top - S.R) / np.maximum(sn, .02), 9)
        k = .03
        s.ro = np.maximum(-k * np.log(np.exp(-(S.RA + w) / k) + np.exp(-np.minimum(cap, 3) / k)), s.R0 + .035)
        s.q = np.array([0, .012, band - r * 1.6, band - r, band - r * .4, band + r * .4, band + r, band + r * 1.8, .60, .74, .88, .985, 1.0])
        # the band must cover the tyre of a lowered car (body 75 mm down): near the top it takes a larger share of the arch
        bt = np.clip((S.R + .079 * np.clip(sn, 0, 1) + .004 - s.R0) / (s.ro - s.R0) + r, band, .70)[:, None]
        wq = np.where(s.q < band, s.q / band * bt, bt + (s.q - band) / (1 - band) * (1 - bt))
        from scipy.ndimage import gaussian_filter1d as gf, maximum_filter1d as mf
        Q = np.linspace(0, 1, 9)
        rr = s.R0 + (s.ro[:, None] - s.R0) * Q
        zy = np.stack([zc + rr * np.cos(th)[:, None], S.R + rr * np.sin(th)[:, None]], 2)
        x = car.body.raw(*car.body.inv(zy.reshape(-1, 2), "side", tr=(-.0, 7.9)).T)[:, 0].reshape(n, 9)
        xs = gf(gf(x, 5, axis=0, mode="nearest"), .7, axis=1, mode="nearest")
        res = gf(mf(np.maximum(x - xs, 0).max(1), 9), 3)
        g = lambda f: np.stack([np.interp(q_, Q, v) for q_, v in zip(wq, f)])
        am = 1 - softmax0(s.q - band, r) / (1 - band) - .10 * np.minimum(s.q, band)
        s.rim = e + res
        X = g(xs) + s.rim[:, None] + (A - e) * am
        r_ = s.R0 + (s.ro[:, None] - s.R0) * wq
        s.P = np.stack([X, S.R + r_ * np.sin(th)[:, None], zc + r_ * np.cos(th)[:, None]], 2)
        s.base = xs[:, -1]

    def build(s, node="part_wide_1", mat="Paint", bolts=7, lip=.055, edge="Trim"):
        G = s.car.G; P = s.P; n = len(P); dx = np.array([1.0, 0, 0])
        k = np.linspace(-1, 1, n); st = (1 - .15 * np.abs(k) ** 8)[:, None, None]        # ends drawn in a little
        m = grid(P, angle=25)
        m = facing(m, (1, 0, 0))
        G.add(node, mat, m)
        c = np.array([0, s.car.S.R, s.zc])
        # rim wall down to the skin, painted
        rim = P[:, -1]
        w = grid(np.stack([rim, rim + (rim - c) * [0, .004, .004] - dx * .0015, np.stack([s.base - .012, rim[:, 1], rim[:, 2]], 1)], 1), angle=60)
        v = w.v - c; v[:, 0] = 0
        G.add(node, mat, w if (w.n * v).sum() > 0 else w.flip())
        # return at the opening back behind the fender lip
        o = P[:, 0]
        w = grid(np.stack([o - dx * d for d in (0, .010, s.A * .6 + .02, s.A + lip)], 1), angle=60)
        v = w.v - c; v[:, 0] = 0
        G.add(node, edge, w if (w.n * v).sum() < 0 else w.flip())
        for i, j in ((0, 1), (-1, -2)):          # caps
            sec = np.concatenate([P[i], [P[i][-1] * [0, 1, 1] + dx * (s.base[i] - .012), P[i][0] * [0, 1, 1] + dx * (P[i][0][0] - s.A - lip)]])
            v = Mesh(np.concatenate([sec, [sec.mean(0)]]), np.array([[a, (a + 1) % len(sec), len(sec)] for a in range(len(sec))]), np.tile(unit(P[i][3] - P[j][3]), (len(sec) + 1, 1)))
            G.add(node, mat, orient(v))
        if bolts:
            i = np.linspace(7, n - 8, bolts).round().astype(int)
            t = unit(np.cross(P[i + 1, 10] - P[i - 1, 10], P[i, 11] - P[i, 9])); t *= np.sign(t[:, :1])
            G.add(node, "Chrome", join([revolve([(.0085, -.004), (.0085, .0015), (.0060, .0035), (0, .0042)], 7, axis=tuple(b_), center=tuple(a_), angle=180) for a_, b_ in zip(P[i, 10], t)]))
        return s


def flares(car, front=.050, rear=.058, offset=(.028, .036), tyre=1.15, **k):
    """front/rear: how far the arches stand out; offset: how far the renderer moves the wheels; tyre: factor on the tyre width.
    rule: arch >= offset + tyre width * (tyre - 1) / 2"""
    S = car.S
    for a, o in ((front, offset[0]), (rear, offset[1])):
        need = o + S.TYRE * (tyre - 1) / 2
        if a < need - 1e-6:
            print(f"  flare {a*1000:.0f} mm is narrower than the wheel needs ({need*1000:.0f} mm)")
    f = [Flare(car, S.ZF, front, **k).build(), Flare(car, S.ZR, rear, **k).build()]
    car.G.full.extras["part_wide_1"] = {"trackOffset": offset[0], "trackOffsetRear": offset[1], "tireScale": tyre}
    return f
