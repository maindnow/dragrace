"""Bolt-on parts fitted to a finished body by ray casting, so they follow the surface without gaps."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from .mesh import Mesh, unit, join
from .prims import grid, loft, box, extrude, airfoil, tube, disc_fan, hull, revolve
from .finish import make_scene

sm = lambda a, s: gaussian_filter1d(a, s, axis=0, mode="nearest")


class Surf:
    """ray queries against a set of meshes"""

    def __init__(self, meshes):
        self.m = join([m.copy() for m in meshes])
        self.s = make_scene([self.m])

    def cast(self, o, d, miss=np.nan):
        o, d = np.broadcast_arrays(np.asarray(o, float), np.asarray(d, float))
        r = self.s.run(o.astype(np.float32).copy(), unit(d).astype(np.float32).copy(), query="DISTANCE").astype(float)
        r[r > 1e6] = miss
        return r

    def down(self, x, z, top=3.0):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        o = np.stack([x.ravel(), np.full(x.size, top), z.ravel()], 1)
        return (top - self.cast(o, [[0, -1, 0]])).reshape(x.shape)

    def side(self, z, y, s=1):
        z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float))
        o = np.stack([np.full(z.size, 3.0 * s), y.ravel(), z.ravel()], 1)
        return (s * (3.0 - self.cast(o, [[-s, 0, 0]]))).reshape(z.shape)

    def end(self, x, y, front=True):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        k = -1 if front else 1
        o = np.stack([x.ravel(), y.ravel(), np.full(x.size, 5.0 * k)], 1)
        return (k * (5.0 - self.cast(o, [[0, 0, -k]]))).reshape(x.shape)

    def contour(self, y, z0, ang, s=1):
        """plan-view outline at height y seen from (0,y,z0); ang 0 = straight ahead of s*(-z)"""
        d = np.stack([np.sin(ang), 0 * ang, -np.cos(ang) * s], 1)
        c = np.array([0, y, z0])
        r = 4.0 - self.cast(c + d * 4.0, -d)
        ok = np.isfinite(r)
        r = np.interp(ang, ang[ok], r[ok])
        return c + d * r[:, None]


def both(m):
    return join([m, m.mirror()])


# ── wings ────────────────────────────────────────────────────────────────────
def gt_wing(surf, z, y, span, chord=0.27, foot_x=0.42, foot_z=None, two=False, plate_h=0.17, swan=False, sweep=0.0, tip_drop=0.0, attack=9, mat="Carbon", stand="Gloss"):
    """returns {mat: Mesh}; z = leading edge, y = height of the leading edge"""
    out = {}
    xs = np.linspace(-span / 2, span / 2, 13)
    def element(ch, th, cam, dz, dy, att, flap=0.0):
        ring = airfoil(ch, th, cam, 9, flap)
        a = np.radians(att)
        c, h = ring[:, 0], ring[:, 1]
        zc, yh = c * np.cos(a) - h * np.sin(a), c * np.sin(a) + h * np.cos(a)
        S = []
        for x in xs:
            k = (abs(x) / (span / 2)) ** 2
            S.append(np.stack([np.full(len(c), x), y + dy + yh - tip_drop * k, z + dz + zc + sweep * k], 1))
        return loft(S, angle=40)
    main = [element(chord, 0.11, 0.05, 0, 0, attack)]
    if two:
        main.append(element(chord * 0.36, 0.13, 0.08, chord * 0.93, chord * 0.21, attack + 24))
    out[mat] = [join(main)]
    # end plates
    zl, zr = z - 0.03, z + chord * (1.28 if two else 1.06)
    pl = np.array([[zl + 0.02, y - plate_h * 0.55], [zl, y + plate_h * 0.05], [zl + 0.05, y + plate_h * 0.38], [zr - 0.03, y + plate_h * 0.62], [zr + 0.01, y + plate_h * 0.58], [zr, y - plate_h * 0.35], [zr - 0.05, y - plate_h * 0.55]])
    for s in (-1, 1):
        out[mat].append(extrude(pl + [sweep, -tip_drop], s * (span / 2), s * (span / 2 + 0.007), "zy"))
    # stands: cut out blades between deck and wing
    fz = z + chord * 0.35 if foot_z is None else foot_z
    st = []
    for s in (-1, 1):
        x = s * foot_x
        zz = np.linspace(fz - 0.10, fz + 0.12, 7)
        b = surf.down(np.full(7, x), zz)
        b = np.where(np.isfinite(b), b, np.nanmin(b)) - 0.004
        if swan:
            t = np.array([[z + chord * 0.10, y + chord * 0.10 + 0.02], [z + chord * 0.42, y + chord * 0.14 + 0.03], [z + chord * 0.5, y + 0.055]])
            top = [[z + chord * 0.42, y + 0.062], [z + chord * 0.45, y + 0.10], [z + chord * 0.2, y + 0.115], [z - 0.06, y + 0.07], [z - 0.10, y]]
            poly = np.array([[zz[i], b[i]] for i in range(7)][::-1] + [[z - 0.10, y - 0.03]] + top[::-1] + [[z + chord * 0.36, y + 0.036], [z + chord * 0.16, y + 0.045], [z - 0.02, y + 0.03], [z - 0.045, y - 0.01], [fz + 0.0, b[3] + 0.09]])
            st.append(hullish(poly, x))
        else:
            yt0, yt1 = y + 0.005 + chord * .12 * np.tan(np.radians(attack)), y + chord * .7 * np.tan(np.radians(attack))
            poly = np.array([[a_, b_] for a_, b_ in zip(zz[::-1], b[::-1])] + [[z + chord * 0.10, yt0], [z + chord * 0.72, yt1]])
            st.append(extrude(poly, x - 0.005, x + 0.005, "zy"))
        # foot plate
        P = np.stack([np.stack([np.full(7, x + dx), b + dy, zz], 1) for dx, dy in ((-0.028, 0.001), (-0.026, 0.009), (0.026, 0.009), (0.028, 0.001))], 1)
        st.append(up(grid(P, angle=30)))
    out.setdefault(stand, []).extend(st)
    return {k: join(v) for k, v in out.items()}


def hullish(poly, x):
    return extrude(poly, x - 0.005, x + 0.005, "zy")


def up(m):
    """orient an open sheet so that most of it faces up"""
    return m.flip() if (m.n[:, 1].sum() < 0) else m


def outward(m):
    return m.flip() if (m.n[:, 0] * np.sign(m.v[:, 0])).sum() < 0 else m


def decklip(surf, z0, z1, h, half, fall=0.08, over=0.015, n=25, tip=0.35, curve=1.6):
    """ducktail / lip: rises from the deck at z0 (may be f(x)) to a sharp edge at z1, closed at the back."""
    x = np.linspace(-half, half, n)
    k = np.abs(x) / half
    f0 = z0(np.abs(x)) if callable(z0) else np.full(n, float(z0))
    f1 = z1(np.abs(x)) if callable(z1) else np.full(n, float(z1))
    hh = h * (1 - (1 - tip) * k ** 4)
    hh = hh * np.sqrt(np.clip((1 - k) / fall, 0, 1))
    rows = []
    N = 9
    base = sm(np.stack([fill(surf.down(x, f0 + (f1 - f0) * t)) for t in np.linspace(0, 1, N)], 1), 1.0)
    # extrapolate the deck slope at the trailing edge so the lip never sinks
    for i, t in enumerate(np.linspace(0, 1, N)):
        yy = base[:, i] - 0.003 + (hh + 0.003) * t ** curve
        rows.append(np.stack([x, yy, f0 + (f1 - f0) * t + over * t ** 3], 1))
    top = rows[-1].copy()
    e = top + [0, -0.010, 0.002]
    u = e.copy(); u[:, 2] = f1 - 0.004; u[:, 1] = base[:, -1] - 0.02
    m = grid(np.stack(rows + [top + [0, -0.003, 0.003], e, u], 1), angle=40)
    return up(m) if True else m


def fill(a):
    a = np.array(a, float)
    ok = np.isfinite(a)
    return np.interp(np.arange(len(a)), np.flatnonzero(ok), a[ok]) if ok.any() else np.zeros(len(a))


# ── splitters, skirts, diffusers ─────────────────────────────────────────────
def splitter(surf, y, z0, out, amax=1.35, th=0.010, inset=0.10, n=41, s=1, side_out=None, y_edge=0.0, dy=0.045):
    a = np.linspace(-amax, amax, n)
    while True:  # climb until the ring lies on the bumper and not under it
        try:
            c = surf.contour(y + dy, z0, a, s)
            if np.ptp(c[:, 0]) > 0.8:
                break
        except ValueError:
            pass
        dy += 0.015
        if dy > 0.25:
            raise RuntimeError("splitter finds no body")
    c = np.stack([sm(c[:, 0], 1.0), c[:, 1], sm(c[:, 2], 1.0)], 1)
    c[:, 0] = (c[:, 0] - c[::-1, 0]) / 2; c[:, 2] = (c[:, 2] + c[::-1, 2]) / 2
    t = np.gradient(c, axis=0)
    nr = unit(np.stack([-t[:, 2], 0 * a, t[:, 0]], 1)) * -1
    nr *= np.sign((nr * (c - [0, 0, z0])).sum(1))[:, None]
    k = np.abs(a) / amax
    o = out * (1 - k ** 6) + (side_out or 0) * k ** 2
    o = np.maximum(o, 0.004)
    q = lambda d, yy: np.stack([c[:, 0] + nr[:, 0] * d, np.full(n, 0.0) + yy, c[:, 2] + nr[:, 2] * d], 1)
    ye = y + y_edge * (1 - k)
    ring = [q(-inset, y + th), q(o - 0.004, ye + th), q(o, ye + th * 0.6), q(o - 0.002, ye), q(-inset, y)]
    m = loft(list(np.stack(ring, 1)), angle=40)
    return m


def blade(surf, z0, z1, y, out=0.04, h=0.05, th=0.008, n=25, inset=0.05, up_h=0.045, flick=0.0):
    """side skirt: horizontal blade with an upstand against the rocker (one side, mirror it)"""
    z = np.linspace(z0, z1, n)
    x = sm(fill(surf.side(z, np.full(n, y + 0.045))), 2.0)
    k = np.clip(np.minimum((z - z0), (z1 - z)) / 0.10, 0, 1) ** 0.5
    o = np.maximum(out * k, 0.003)
    fl = flick * np.clip((z - z1 + 0.35) / 0.35, 0, 1) ** 2
    q = lambda dx, yy: np.stack([x + dx, yy + 0 * z, z], 1)
    ring = [q(-inset, y), q(o - 0.002, y + fl), q(o, y + fl + th * 0.5), q(o - 0.004, y + fl + th), q(0.012, y + th + 0.006), q(0.006, y + up_h), q(-inset, y + up_h)]
    return loft(list(np.stack(ring, 1)), angle=40)


def fins(surf, xs, y0, y1, z0, z1, th=0.006):
    """vertical diffuser strakes"""
    ms = []
    for x in xs:
        ms.append(extrude([[z0, y1 - 0.01], [z1 - 0.02, y1], [z1, y1 - 0.02], [z1 - 0.01, y0 + 0.02], [z1 - 0.05, y0], [z0, y0 + 0.03]], x - th / 2, x + th / 2, "zy"))
    return join(ms)


def canard(surf, y, z0, z1, depth=0.09, rise=0.06, th=0.005, n=9, s=1):
    """dive plane on a bumper corner (right side)"""
    z = np.linspace(z0, z1, n)
    t = np.linspace(0, 1, n)
    yy = y + rise * t ** 1.4
    x = sm(fill(surf.side(z, yy)), 1.0)
    d = depth * np.sin(np.pi * np.clip(t * 0.86 + 0.12, 0, 1)) ** 0.8
    q = lambda dx, dy: np.stack([x + dx, yy + dy, z], 1)
    return loft(list(np.stack([q(-0.03, 0), q(d, 0.008), q(d, 0.008 + th), q(-0.03, th)], 1)), angle=40)


# ── over-fenders ─────────────────────────────────────────────────────────────
def flare(surf, zc, yc, R, width=0.10, out=0.045, a0=-0.35, a1=np.pi + 0.35, n=41, lip=0.022, rivets=0, ymin=0.16, edge=0.012, grow=0.0):
    """bolt-on arch (right side). angle 0 = rearwards, pi/2 = up. Returns (shell, bolts)"""
    # keep the ends above ymin
    a = np.linspace(a0, a1, n)
    ts = np.array([0, 0.03, 0.12, 0.28, 0.46, 0.64, 0.80, 0.92, 1.0])
    rows = []
    for t in ts:
        r = R - 0.004 + (width * (1 + grow * np.sin(np.clip(a, 0, np.pi)) ** 2)) * t
        z, y = zc + np.cos(a) * r, np.maximum(yc + np.sin(a) * r, ymin)
        x = fill(surf.side(z, y))
        rows.append(np.stack([x, y, z], 1))
    P = np.stack(rows, 1)
    # bridge the wheel opening: rows that fell into the arch take the outer value
    base = P[:, :, 0].copy()
    ref = base
    for j in range(len(ts) - 2, -1, -1):
        bad = ref[:, j] < ref[:, j + 1] - 0.05
        ref[bad, j] = ref[bad, j + 1]
    for j in range(1, len(ts)):  # where the outline runs over the fender crest keep the last point on the flank
        bad = ref[:, j] < ref[:, j - 1] - 0.045 * max(1, width * (ts[j] - ts[j - 1]) / 0.02)
        ref[bad, j] = ref[bad, j - 1] - 0.004
        P[bad, j, 1:] = P[bad, j - 1, 1:] * 0.8 + P[bad, j, 1:] * 0.2
        P[bad, j, 1] = np.minimum(P[bad, j, 1], P[bad, j - 1, 1] + 0.004)
    ref = sm(ref, 1.2)
    prof = np.array([1.0, 1.0, 0.97, 0.86, 0.68, 0.46, 0.26, 0.12, 0.06])
    ends = np.clip(np.minimum(a - a0, a1 - a) / 0.35, 0, 1)
    ends = 0.35 + 0.65 * ends * ends * (3 - 2 * ends)
    P[:, :, 0] = ref + edge * 0.35 + out * prof * ends[:, None]
    inner = P[:, 0].copy(); inner[:, 0] -= lip + out * ends * 0.6
    foot = P[:, -1].copy(); foot[:, 0] = ref[:, -1] - 0.004
    G = np.concatenate([inner[:, None], P, foot[:, None]], 1)
    m = outward(grid(G, angle=42))
    # closing caps at both ends
    caps = []
    for i in (0, -1):
        ring = np.concatenate([G[i], (G[i] - [0.0, 0, 0])[::-1] * 1.0])
        ring[len(G[i]):, 0] = (ref[i].max() - 0.03)
        caps.append(disc_fan(ring, False)); caps.append(disc_fan(ring, True))
    bolts = []
    if rivets:
        for t in np.linspace(0.06, 0.94, rivets):
            i = t * (n - 1); k = int(i); w = i - k
            p = G[k, 7] * (1 - w) + G[min(k + 1, n - 1), 7] * w
            bolts.append(revolve([(0.0065, 0), (0.0055, 0.003), (0.0, 0.0038)], 6, center=p - [0.001, 0, 0]))
    return join([m] + caps), join(bolts)


def scoop(surf, z0, z1, half, h, taper=0.75, open_front=True, n=17, m_=13, wall_=0.012, power=4.0, nose=0.0):
    """bonnet scoop: z0 = mouth, z1 = tail. returns {Paint, Grille}"""
    z = np.linspace(z0, z1, n)
    t = (z - z0) / (z1 - z0)
    a = np.linspace(-1, 1, m_)
    hh = h * (np.cos(np.pi * np.clip((t - 0.25) / 0.75, 0, 1)) + 1) / 2 * (0.86 + 0.14 * np.clip(t / 0.25, 0, 1))
    w = half * (1 - (1 - taper) * t)
    rows = []
    for i in range(n):
        x = np.sign(a) * w[i] * np.abs(a) ** 0.8
        prof = (1 - np.abs(a) ** power) ** (1 / 2.2)
        zz = np.full(m_, z[i]) - nose * (1 - np.abs(a) ** 2) * (1 - t[i])
        b = fill(surf.down(x, zz))
        rows.append(np.stack([x, b - 0.004 + (hh[i] + 0.004) * prof, zz], 1))
    G = np.stack(rows)
    sh = up(grid(G, angle=45))
    out = {"Paint": [sh]}
    # mouth: rolled lip and dark duct going back
    lip = G[0]
    inner = lip.copy(); c = np.array([0, lip[:, 1].min(), 0])
    inner[:, 0] *= 1 - wall_ / half
    base = fill(surf.down(inner[:, 0], inner[:, 2]))
    inner[:, 1] = np.maximum(base + 0.002, inner[:, 1] - wall_)
    fr = grid(np.stack([lip, (lip + inner) / 2 - [0, 0, 0.005], inner]), angle=60)
    if fr.n[:, 2].sum() > 0:
        fr = fr.flip()
    out["Paint"].append(fr)
    back = inner + [0, 0, 0.10]
    back[:, 1] = np.maximum(fill(surf.down(back[:, 0], back[:, 2])) + 0.002, back[:, 1] - 0.01)
    duct = grid(np.stack([inner, back]), angle=60)
    if duct.n[m_ // 2, 1] > 0:
        duct = duct.flip()
    fl = back.copy(); fl[:, 1] = fill(surf.down(back[:, 0], back[:, 2])) + 0.001
    wallb = grid(np.stack([back, fl]), angle=60)
    if wallb.n[:, 2].sum() > 0:
        wallb = wallb.flip()
    out["Grille"] = [duct, wallb]
    return {k: join(v) for k, v in out.items()}


def louvres(surf, x0, x1, z0, z1, n=5, h=0.014, skew=0.0):
    """row of raised louvre blades on a horizontal panel with a dark bed (right side)"""
    ms, bed = [], []
    d = (z1 - z0) / n
    xs = np.linspace(x0, x1, 7)
    for i in range(n):
        za = z0 + d * i
        S = []
        zz = za + skew * (xs - x0)
        k = np.sin(np.pi * np.linspace(0.12, 0.88, 7)) ** 0.5
        b0, b1 = surf.down(xs, zz), surf.down(xs, zz + d * 0.82)
        top = np.stack([xs, b1 + h * k, zz + d * 0.82], 1)
        P = np.stack([np.stack([xs, b0 + 0.0005, zz], 1), np.stack([xs, (b0 + b1) / 2 + h * k * 0.62, zz + d * 0.42], 1), top, top + [0, -0.003, 0.001]])
        ms.append(up(grid(P, angle=50)))
        bed.append(up(grid(np.stack([np.stack([xs, b1 + 0.001, zz + d * 0.3], 1), np.stack([xs, surf.down(xs, zz + d) + 0.0012, zz + d], 1)]))))
    return join(ms), join(bed)


# ── number plate, exhaust ────────────────────────────────────────────────────
def plate(pos, tilt=0.0, w=0.50, h=0.11):
    """Swiss long plate facing +z. returns {Plate, Trim}"""
    R = np.array([[1, 0, 0], [0, np.cos(tilt), -np.sin(tilt)], [0, np.sin(tilt), np.cos(tilt)]])
    x, y = w / 2, h / 2
    r = 0.008
    v, uv = [], []
    for cx, cy, a in ((x - r, y - r, 0), (-x + r, y - r, 90), (-x + r, -y + r, 180), (x - r, -y + r, 270)):
        for d in (0, 45, 90):
            t = np.radians(a + d)
            v.append([cx + r * np.cos(t), cy + r * np.sin(t), 0.006])
    v = np.array(v)
    uv = np.stack([v[:, 0] / w + 0.5, 0.5 - v[:, 1] / h], 1)
    n = len(v)
    f = [[0, i, i + 1] for i in range(1, n - 1)]
    p = Mesh(v, f, [[0, 0, 1.0]] * n, uv)
    fr = box((0, 0, 0.0), (w + 0.018, h + 0.018, 0.011), 0.004)
    return {"Plate": p.transform(R, pos), "Trim": fr.transform(R, pos)}


def exhaust(pos, r=0.04, length=0.14, squash=1.0, tilt=0.0, d=(0, 0, 1)):
    """rolled tip with a dark inside, facing +z"""
    prof = [(r * 0.93, -length), (r * 0.97, -0.02), (r, -0.006), (r * 0.99, 0.0), (r * 0.92, 0.0), (r * 0.88, -0.008), (r * 0.87, -length * 0.7)]
    m = revolve(prof, 20, axis=d)
    R = np.diag([1, squash, 1.0])
    core = disc_fan(np.stack([np.cos(np.linspace(0, 2 * np.pi, 12, endpoint=False)) * r * 0.88, np.sin(np.linspace(0, 2 * np.pi, 12, endpoint=False)) * r * 0.88, np.full(12, -length * 0.7)], 1))
    return {"Chrome": m.transform(R, pos), "Underbody": core.transform(R, pos)}


# ── pro-street hardware ──────────────────────────────────────────────────────
def blower(surf, z, hat=True, belt=True):
    """roots supercharger with injector hat through the bonnet, front at z-0.3"""
    y = float(surf.down([0.0], [z])[0])
    out = {"Chrome": [], "Trim": [], "Gloss": [], "Grille": []}
    # case: ribbed barrel
    zz = np.linspace(z - 0.21, z + 0.21, 22)
    S = []
    for i, q in enumerate(zz):
        r = 1.0 if i % 2 else 0.955
        a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        c, s_ = np.cos(a), np.sin(a)
        S.append(np.stack([0.125 * r * np.sign(c) * np.abs(c) ** 0.6, y + 0.055 + 0.075 * r * np.sign(s_) * np.abs(s_) ** 0.6, np.full(16, q)], 1))
    out["Chrome"].append(loft(S, angle=28))
    out["Trim"].append(box((0, y - 0.01, z), (0.30, 0.05, 0.50), 0.012))
    top = y + 0.13
    if hat:
        out["Chrome"].append(box((0, top + 0.012, z + 0.02), (0.20, 0.03, 0.34), 0.008))
        # injector hat: rounded scoop, mouth forward
        S, a = [], np.linspace(0, 2 * np.pi, 20, endpoint=False)
        c, s_ = np.cos(a), np.sin(a)
        for t in np.linspace(0, 1, 9):
            w, h = 0.165 - 0.02 * t, 0.062 * (1 - 0.55 * t ** 2.5) + 0.004
            S.append(np.stack([w * np.sign(c) * np.abs(c) ** 0.45, top + 0.03 + h + h * np.sign(s_) * np.abs(s_) ** 0.5, np.full(20, z - 0.21 + 0.42 * t)], 1))
        out["Gloss"].append(loft(S, angle=40))
        ring = S[0]
        cen = ring.mean(0)
        lip = [ring, cen + (ring - cen) * 1.035 + [0, 0, -0.012], cen + (ring - cen) * 0.93 + [0, 0, -0.014], cen + (ring - cen) * 0.90 + [0, 0, -0.004]]
        l = grid(np.stack(lip), close_v=True, angle=50)
        if l.n[:, 2].sum() > 0:
            l = l.flip()
        out["Chrome"].append(l)
        d = disc_fan(cen + (ring - cen) * 0.92 + [0, 0, -0.006])
        out["Grille"].append(d if d.n[0, 2] < 0 else d.flip())
        for x in (-0.10, 0, 0.10):  # butterflies
            out["Chrome"].append(revolve([(0.046, 0), (0.044, 0.006), (0.0, 0.007)], 18, axis=(0, 0, -1), center=(x, cen[1], z - 0.219)))
    if belt:
        for yy, r in ((y + 0.055, 0.062), (y - 0.13, 0.085)):
            out["Chrome"].append(revolve([(r, -0.03), (r, 0.03), (r * 0.8, 0.032), (r * 0.75, 0.018), (0, 0.018)], 22, axis=(0, 0, -1), center=(0, yy, z - 0.265)))
        out["Trim"].append(loft([np.array([[s * 0.068, y + 0.055 + 0.0, q], [s * 0.074, y + 0.055, q], [s * 0.094, y - 0.13, q], [s * 0.088, y - 0.13, q]]) for s in (1,) for q in (z - 0.292, z - 0.238)]))
        out["Trim"].append(loft([np.array([[s * 0.068, y + 0.055 + 0.0, q], [s * 0.074, y + 0.055, q], [s * 0.094, y - 0.13, q], [s * 0.088, y - 0.13, q]]) for s in (-1,) for q in (z - 0.292, z - 0.238)]))
    return {k: join(v) for k, v in out.items() if v}


def wheelie_bars(z0, z1, y0=0.24, y1=0.085, half=0.30):
    """tubular frame with two small wheels behind the car"""
    out = {"Chrome": [], "Trim": []}
    for s in (-1, 1):
        a, b, c = np.array([s * half * 0.75, y0, z0]), np.array([s * half, y1, z1]), np.array([s * half * 0.75, y0 - 0.10, z0])
        out["Chrome"] += [tube([a, b], 0.011, 7), tube([c, b], 0.011, 7)]
        for t in (0.35, 0.68):
            out["Chrome"].append(tube([a + (b - a) * t, c + (b - c) * t], 0.007, 5))
        out["Trim"].append(revolve([(0.0, -0.02), (0.03, -0.02), (0.05, -0.016), (0.05, 0.016), (0.03, 0.02), (0, 0.02)], 16, center=b))
    for t in (0.3, 0.98):
        q = lambda s: np.array([s * half * (0.75 + 0.25 * t), y0 + (y1 - y0) * t, z0 + (z1 - z0) * t])
        out["Chrome"].append(tube([q(-1), q(1)], 0.009, 7))
    return {k: join(v) for k, v in out.items()}


def chute(x, y, z):
    """parachute pack on a short bracket"""
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    c, s_ = np.cos(a), np.sin(a)
    S = [np.stack([x + 0.085 * k * np.sign(c) * np.abs(c) ** 0.6, y + 0.085 * k * np.sign(s_) * np.abs(s_) ** 0.6, np.full(16, z + q)], 1) for q, k in ((0, 0.9), (0.02, 1), (0.19, 1.0), (0.215, 0.85))]
    out = {"InteriorAccent": loft(S, angle=40), "Trim": join([box((x, y, z + 0.10), (0.18, 0.02, 0.205), 0.003), box((x, y, z - 0.05), (0.05, 0.05, 0.14), 0.005)])}
    out["Chrome"] = tube([(x, y + 0.03, z + 0.21), (x, y + 0.06, z + 0.25), (x + 0.03, y + 0.03, z + 0.26)], 0.004, 5)
    return out
