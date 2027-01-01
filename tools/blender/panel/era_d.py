"""Bodies of the 1930s to 1960s as blended volumes: separate wings, fuselage and cabin flow into each other with real fillets.
Pod = one volume drawn by its outlines, Body = smooth union of pods, EraCar = cutting, trim, lamps, cabin and export (same GLB contract as PanelCar).
Coordinates in metres: x right, y up, z backwards (front = -z). Everything is modelled for x >= 0 and mirrored."""
import os
import numpy as np
from neon.field import Curve, smax, smin, step, bump, ridge, Outline, ellipse, Sheet, grad
from neon.mesh import Mesh, join, unit
from neon.prims import grid, revolve, tube, loft, box, disc_fan
from neon.car import Region, assemble, dome, bowl, lamp_ring, off
from .kit import Kit, agree

SLOTS = {"bumperF": 3, "bumperR": 2, "skirt": 2, "hood": 3, "spoiler": 4, "wide": 2}


def C(pts, s=.10):
    return Curve(pts if isinstance(pts, (list, tuple)) else [(0, pts)], s if isinstance(pts, (list, tuple)) else 0)


class Pod:
    """volume along z. top, bot, a (half width), cx, cy (height of the widest point) are curves over z; n = exponents of the upper and lower half (2 = ellipse);
    caps = (length, power) of the rounding at both ends, shear = the ends lean back with height"""

    def __init__(s, z0, z1, top, bot, a, cx=0.0, cy=.55, n=(2.4, 2.4), cap0=(.3, 2.0), cap1=(.3, 2.0), shear=0.0, ys=.5, sm=.10, amin=.04):
        s.amin = amin
        s.z0, s.z1, s.n, s.c0, s.c1, s.shear, s.ys = z0, z1, n, cap0, cap1, shear, ys
        s.top, s.bot, s.a, s.cx, s.cy = [C(q, sm) for q in (top, bot, a, cx, cy)]

    def ends(s, z):
        """1 in the middle, 0 at the tips, negative beyond: smooth, so that the value below behaves like a distance everywhere"""
        t0 = np.maximum((s.z0 + s.c0[0] - z) / s.c0[0], 0); t1 = np.maximum((z - s.z1 + s.c1[0]) / s.c1[0], 0)
        return 1 - t0 ** (1 + s.c0[1]) - t1 ** (1 + s.c1[1])

    def thin(s, b):
        return np.maximum(b, .02)

    def f(s, x, y, z):
        cy = s.cy(z); a = smax(s.a(z), s.amin, s.amin * .5); up = y > cy
        b = s.thin(np.where(up, s.top(z) - cy, cy - s.bot(z)))
        n = np.where(up, s.n[0], s.n[1])
        sx, sy = np.sign(x - s.cx(z)), np.where(up, 1.0, -1.0)
        u, v = np.abs(x - s.cx(z)) / a + 1e-9, np.abs(y - cy) / b + 1e-9
        q = u ** n + v ** n
        r2 = q ** (2 / n)
        g = 2 * r2 / q
        return r2, g * u ** (n - 1) / a * sx, g * v ** (n - 1) / b * sy

    def __call__(s, x, y, z):
        z = z - s.shear * (y - s.ys)
        e = 1.5e-3
        f, gx, gy = s.f(x, y, z)
        h = np.hypot(gx, gy); k = s.ends(z)
        gz = np.clip((s.f(x, y, z + e)[0] - f) / e, -1.5 * h, 1.5 * h) - (s.ends(z + e) - k) / e     # steep outlines far away must not fake nearness
        f = f - k
        gy = gy - s.shear * gz
        return f / np.sqrt(gx * gx + gy * gy + gz * gz + 1e-4)


class PodS(Pod):
    """thickness fades softly towards zero: the hard floor of Pod can print a fold on neighbouring volumes"""

    def thin(s, b):
        return smax(b, .03, .03)


class Body:
    """override field(x, y, z) -> signed distance-like value, x >= 0"""

    def __call__(s, p):
        return s.field(np.abs(p[:, 0]), p[:, 1], p[:, 2])


def ray(f, o, d, L=2.5, it=70, k=.75):
    """first hit of rays (sphere tracing + secant); misses come back as nan"""
    o, d = np.broadcast_arrays(np.asarray(o, float), np.asarray(d, float)); o = o.reshape(-1, 3); d = unit(d.reshape(-1, 3))
    t = np.zeros(len(o))
    for _ in range(it):
        t += np.clip(f(o + d * t[:, None]) * k, -.05, .25)
    p = o + d * t[:, None]
    p[(np.abs(f(p)) > 2e-3) | (t > L)] = np.nan
    return p


def fillnan(P):
    i = np.arange(len(P)); ok = np.isfinite(P[:, 0])
    return np.stack([np.interp(i, i[ok], P[ok, k]) for k in range(3)], 1) if ok.any() else np.nan_to_num(P)


def calm_ao(A, it=4):
    """low-pass over neighbouring vertices of the painted panels"""
    for ms in A.nodes.values():
        for m in ms.get("Paint", []):
            _, w = np.unique(np.round(m.v * 1e4).astype(np.int64), axis=0, return_inverse=True); w = w.ravel(); n = w.max() + 1
            a = np.bincount(w, m.ao, n) / np.bincount(w, minlength=n); f = w[m.f]
            e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
            L = np.maximum(np.bincount(e[:, 0], minlength=n), 1)
            for _ in range(it):
                a = .4 * a + .6 * np.bincount(e[:, 0], a[e[:, 1]], n) / L
            m.ao = a[w]


class EraCar:
    id = ""; R = .34; TYRE = .19; ZF = -1.4; ZR = 1.4; TRACK = (.70, .70); H = .012
    lo = (-.02, .10, -2.5); hi = (1.0, 1.5, 2.7)

    def __init__(s, body):
        s.f, s.G, s.regions, s.far = body, Kit(), {}, []
        s.log = lambda *a: print("  ", *a)

    def sheet(s, h=None):
        s.sh = Sheet(s.f, s.lo, s.hi, h or s.H)
        s.regions = {"paint": Region("Paint"), "gap": Region("Trim", .012, wall="Trim"), "void": Region("Paint", drop=True), "neg": Region("Paint", drop=True)}
        return s.sh

    def region(s, name, mat, depth=0.0, wall="Trim", node="body", dir=None, **k):
        s.regions[name] = Region(mat, depth, dir, wall, node, **k)

    def add(s, mat, m, node="body", sym=True):
        s.G.add(node, mat, m, sym)

    def thin(s, mat, m, far, sym=True):
        """slender trim of the body: the free reduction of the LOD would crumple it into shards, there the coarse piece `far` stands in"""
        s.add(mat, m, sym=sym); s.far.append((mat, m, far, sym))

    def lod(s, A, base, limit=11900):
        from scipy.spatial import cKDTree
        from neon.glb import Asset
        from .kit import lod
        if not s.far:
            return lod(A, base)
        both = lambda m, sym: [m, m.mirror()] if sym else [m]
        dz = [0, 0, -(s.ZF + s.ZR) / 2] if A.empties["wheel_FL"][0][2] != s.ZF else [0, 0, 0]
        B = Asset(); B.empties, B.extras, B.nodes = A.empties, A.extras, {n: dict(ms) for n, ms in A.nodes.items()}; new = {}
        for mat in {q[0] for q in s.far}:
            m = join(A.nodes["body"][mat]); T = cKDTree(np.concatenate([p.v for k, a, _, y in s.far if k == mat for p in both(a, y)]) + dz)
            out = (T.query(m.v)[0] > 3e-4)[m.f].any(1); B.nodes["body"][mat] = [m.faces(out)]; near = cKDTree(m.v); new[mat] = []
            for k, _, b, y in s.far:
                if k == mat:
                    for p in both(b, y):
                        p = p.copy(); p.v = p.v + dz; p.ao = np.asarray(m.ao)[near.query(p.v)[1]]; new[mat].append(p)
        n = sum(p.tris for l in new.values() for p in l); L = lod(B, base, limit - n); print(f"  {n} tris of thin trim kept in the LOD")
        for mat, l in new.items():
            L.nodes["body"][mat] = L.nodes["body"].get(mat, []) + l
        return L

    # curves on the body ------------------------------------------------------------
    def side(s, z, y, x0=1.3, f=None):
        z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float))
        return fillnan(ray(f or s.f, np.stack([np.full(z.size, x0), y.ravel(), z.ravel()], 1), (-1, 0, 0)))

    def front(s, x, y, back=False):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        return fillnan(ray(s.f, np.stack([x.ravel(), y.ravel(), np.full(x.size, 3.2 if back else -3.2)], 1), (0, 0, -1 if back else 1), 6, 110))

    def above(s, x, z, y0=1.9):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        return fillnan(ray(s.f, np.stack([x.ravel(), np.full(x.size, y0), z.ravel()], 1), (0, -1, 0)))

    def normal(s, p):
        return unit(grad(s.f, p))

    def strip(s, P, w=.006, h=.005, mat="Chrome", node="body", sym=True, closed=False, sink=.002, n=7, taper=None, far=0):
        """half-round moulding along points on the body: w half width, h height; far = stations of the coarse piece in the LOD (see thin)"""
        N = s.normal(P)
        T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))
        B = unit(np.cross(T, N)); a = np.linspace(-np.pi / 2, np.pi / 2, n)
        k = np.ones(len(P)) if taper is None else taper
        Q = P[:, None] - N[:, None] * sink + B[:, None] * (np.sin(a) * w)[None, :, None] * k[:, None, None] + N[:, None] * (np.cos(a) * (h + sink))[None, :, None] * (.25 + .75 * k[:, None, None])
        m = grid(Q, close_u=closed, angle=70)
        if (m.n * np.repeat(N[:1], len(m.n), 0)).sum() < 0 and (m.n * s.normal(m.v)).sum() < 0 or (m.n * s.normal(m.v)).sum() < 0:
            m = m.flip()
        if far:
            i = np.round(np.linspace(0, len(P) - 1, far)).astype(int); b = grid(Q[i][:, [0, n // 2, -1]], angle=70); s.thin(mat, m, b if (b.n * s.normal(b.v)).sum() > 0 else b.flip(), sym)
        else:
            s.add(mat, m, node, sym)
        return m

    # wheels --------------------------------------------------------------------------
    def well(s, z, Ra, xin, xo, a0=-.42, node="body"):
        """closed inner wheel house"""
        a = np.linspace(a0, np.pi - a0, 26)
        y, zz = s.R + np.sin(a) * Ra, z + np.cos(a) * Ra
        xo = np.broadcast_to(xo(zz, y) if callable(xo) else xo, a.shape)
        rows = [np.stack([xo, y, zz], 1), np.stack([np.full(26, xin), y, zz], 1)]
        m = grid(np.stack(rows), angle=60)
        if (m.n[:, 1:] * (np.array([s.R, z]) - m.v[:, 1:])).sum() < 0:
            m = m.flip()
        d = disc_fan(rows[1]); d = d if d.n[:, 0].sum() > 0 else d.flip()
        s.add("Underbody", join([m, d]), node)

    # finish ----------------------------------------------------------------------------
    def build(s, n=None):
        # lining of the cabin: 12 mm under the skin, only its rim follows it. At 2 mm (Region back=…) it comes through the paint after the reduction
        sh, B = s.sh, {n: r.back for n, r in s.regions.items() if r.back}
        for n in B:
            s.regions[n].back = None
        for nd, mat, m in assemble(s.sh, s.regions):
            s.add(mat, m, nd)
        for nm, mat in B.items():
            r = s.regions[nm]; r.back = mat
            if nm in sh.names:
                on = sh.lab == sh.names.index(nm); f = sh.t[on]; rim = np.zeros(len(sh.v), bool); rim[np.intersect1d(f, sh.t[~on])] = True
                s.add(mat, Mesh(sh.v - sh.n * (np.where(rim, .003, .012) + r.depth)[:, None], f, sh.n).compact().flip(), r.node or "body")

    def empties(s, head, tail, plate, ex, driver):
        e = s.G.full.empty
        for k, x in (("L", -1), ("R", 1)):
            e("headlight_" + k, (x * head[0], head[1], head[2])); e("taillight_" + k, (x * tail[0], tail[1], tail[2])); e("exhaust_" + k, (x * ex[0], ex[1], ex[2]))
        e("plate_R", plate); e("driver_head", driver)

    def finish(s, raw=False, limit=78500, ao_floor=()):
        from neon import finish
        if not raw:
            s.G.reduce(limit)
        A = s.G.asset()
        for slot, n in SLOTS.items():
            for i in range(n):
                A.nodes.setdefault(f"part_{slot}_{i}", {})
        for w, sx, z, x in (("FL", -1, s.ZF, 0), ("FR", 1, s.ZF, 0), ("RL", -1, s.ZR, 1), ("RR", 1, s.ZR, 1)):
            A.empty("wheel_" + w, (sx * s.TRACK[x], s.R, z), {"radius": s.R, "width": s.TYRE})
        A.extras.setdefault("part_wide_1", {"trackOffset": 0, "trackOffsetRear": 0, "tireScale": 1.0})
        print({n: A.tris(n) for n in A.nodes if A.tris(n)}, A.tris())
        A.nq, A.grid = 32, 2.0 ** -13; agree(A)
        if raw:
            if os.environ.get("AO"):                                   # draft for the game page with baked occlusion
                finish.bake_ao(A, finish.wheel_proxies(A), 40); calm_ao(A)
                for n, k, lo in ao_floor:
                    for m in A.nodes[n].get(k, []):
                        m.ao = lo + (1 - lo) * np.asarray(m.ao)
            A.write(f"{os.environ['NEON_SCRATCH']}/raw/{s.id}.glb")
        else:
            finish.bake_ao(A, finish.wheel_proxies(A), 256); calm_ao(A)     # the fixed ray pattern prints ghost images of pipes and bumpers on plain panels
            for n, k, lo in ao_floor:
                for m in A.nodes[n].get(k, []):
                    m.ao = lo + (1 - lo) * np.asarray(m.ao)
            base = finish.lod; finish.lod = lambda A_: s.lod(A_, base)
            finish.export(A, s.id, {"copyright": "NEON 402 original design", "extras": {"carId": s.id, "builder": "panel"}}); finish.lod = base


# ── shared furniture ────────────────────────────────────────────────────────────────
def out(m, c=None):
    """closed piece faces outwards"""
    q = m.v - (m.v.mean(0) if c is None else c)
    return m if (m.n * q).sum() >= 0 else m.flip()


def sweep(path, prof, up=(0, 1, 0), close=True, k=None):
    """profile (a: sideways = up x tangent, b: along up) along a path, k = scale per station"""
    path = np.asarray(path, float); T = unit(np.gradient(path, axis=0)); U = np.broadcast_to(np.asarray(up, float), path.shape)
    A = unit(np.cross(U, T)); U = np.cross(T, A); k = np.ones(len(path)) if k is None else np.asarray(k, float); pr = np.asarray(prof, float)
    R = path[:, None] + A[:, None] * pr[None, :, :1] * k[:, None, None] + U[:, None] * pr[None, :, 1:] * k[:, None, None]
    return loft(list(R), angle=50) if close else grid(R, angle=50)


def blade_profile(h=.075, d=.026, rib=.0, n=9):
    """bumper section: crowned face towards +a, hollow back"""
    y = np.linspace(-1, 1, n); f = d * (1 - np.abs(y) ** 2.6) + rib * np.exp(-(y / .22) ** 2)
    return [(a, b * h / 2) for a, b in zip(f, y)] + [(-.004, h / 2 * .92), (-.004, -h / 2 * .92)]


def blade(c, pts, h=.075, d=.026, y=None, node="part_bumperF_0", mat="Chrome", rib=0.0, front=True, tip=.10, n=41, full=True):
    """chrome bumper blade through plan points (x, z) at height y (number or y(x)); ends taper"""
    p = np.asarray(pts, float); t = np.linspace(0, 1, n); from scipy.interpolate import PchipInterpolator as PI
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s /= s[-1]
    x, z = PI(s, p[:, 0])(t), PI(s, p[:, 1])(t); L = np.hypot(*(p[-1] - p[0]))
    if full:
        x = np.r_[-x[::-1], x[1:]]; z = np.r_[z[::-1], z[1:]]; u = np.abs(np.linspace(-1, 1, len(x)))
    else:
        u = t
    e = np.clip((1 - u) * L / tip, 0, 1); k = np.sqrt(1 - (1 - e) ** 2) * .9 + .1
    if not full:
        e = np.clip(u * L / tip, 0, 1); k = k * (np.sqrt(1 - (1 - e) ** 2) * .9 + .1)
    Y = y(np.abs(x)) if callable(y) else np.full(len(x), y)
    P = np.stack([x, Y, z], 1)
    if front:
        P = P[::-1]
    c.add(mat, sweep(P, blade_profile(h, d, rib), k=k), node, sym=not full)


def spoon(w, h, d, n=14, m=9, pw=2.6, back=False):
    """rounded cushion, centred, front = -z"""
    a = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False); b = np.linspace(-np.pi / 2, np.pi / 2, m)
    f = lambda q, p: np.sign(q) * np.abs(q) ** (2 / p)
    P = np.stack([np.stack([w / 2 * f(np.cos(a), pw + 1.5) * f(np.cos(t) * np.ones_like(a), pw + 1), np.full_like(a, h / 2 * f(np.sin(t), pw)), d / 2 * f(np.sin(a), pw + 1.5) * f(np.cos(t) * np.ones_like(a), pw + 1)], 1) for t in b])
    return out(grid(P, close_v=True, angle=80))


def rx(a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def seat(c, x, z, floor, w=.50, hb=.56, rake=14, mat="InteriorAccent", ribs=5):
    """low period seat: leather cushion and rounded back with pipes"""
    for m, R, t in ((spoon(w, .15, .50), rx(5), (x, floor + .17, z)), (spoon(w * .98, .13, hb), rx(90 + rake), (x, floor + .22 + hb / 2, z + .27))):
        c.add(mat, m.transform(R, t), sym=False)
    for i in range(ribs):
        q = (i - (ribs - 1) / 2) * w * .17
        c.add("Interior", tube([(x + q, floor + .248, z - .20), (x + q, floor + .250, z + .16)], .0035, 5), sym=False)
        h0, a = np.array([x + q, floor + .30, z + .215]), np.radians(rake)
        c.add("Interior", tube([h0, h0 + (hb - .16) * np.array([0, np.cos(a), np.sin(a)])], .0035, 5), sym=False)


def steering(c, x, y, z, r=.20, tilt=24, spokes=3, rim="InteriorAccent", dash=.30):
    """thin large wheel, tilt = from vertical; column runs forward"""
    R = rx(-tilt); a = np.linspace(0, 2 * np.pi, 41); ad = lambda k, m: c.add(k, m.transform(R, (x, y, z)), sym=False)
    ad(rim, tube(np.stack([r * np.cos(a), r * np.sin(a), 0 * a], 1), .0105, 8, cap=False))
    for i in range(spokes):
        t = np.pi / 2 + np.pi + i * 2 * np.pi / spokes
        for o in (-.010, 0, .010) if spokes == 3 else (0,):
            d, e = np.array([np.cos(t), np.sin(t), 0]), np.array([-np.sin(t), np.cos(t), 0]) * o
            ad("Chrome", tube([d * .02 + e + [0, 0, -.03], d * r * .98 + e], .0032, 5))
    ad("Chrome", dome((0, 0, -.03), .034, .018, (0, 0, 1), 20, 3, .012))
    ad("Interior", tube([(0, 0, -.03), (0, 0, -dash)], .022, 8))


def gauges(c, pts, z, tilt=0):
    """round chrome-rimmed instruments: (x, y, r)"""
    for x, y, r in pts:
        zz = z(x) if callable(z) else z
        c.add("Gloss", revolve([(0, .002), (r, .002)], 22, axis=(0, 0, 1), center=(x, y, zz)), sym=False)
        c.add("Chrome", lamp_ring((x, y, zz), r * .92, r * 1.10, (0, 0, 1), 26, .006, .003), sym=False)
        c.add("InteriorAccent", revolve([(0, .004), (r * .12, .004)], 8, axis=(0, 0, 1), center=(x, y, zz)), sym=False)


def dashboard(c, half, y, z, bow=.08, h=.17, mat="Paint", top="Interior", deep=.22, nar=.85, clean=False):
    """painted sheet-metal dash: rounded top, plain face towards the driver"""
    xs = np.linspace(-half, half, 21)
    S = [[(x * (1 - (1 - nar) * min(1, -b / deep)) if b < 0 else x, y + a, z + b - bow * (x / half) ** 2) for a, b in ((-.03, -deep), (-.006, -.6 * deep), (.004, -.06), (-.006, -.012), (-.028, .004), (-h * .6, .010), (-h, -.012), (-h, -.07))] for x in xs]
    m0 = loft(S, angle=40); m = inside(c, m0); f = m.v[m.f].mean(1)
    face = f[:, 2] > z - .03 - bow * (f[:, 0] / half) ** 2
    if clean:                                                          # whole strips, no saw teeth between the two materials
        q = m0.v[m0.f]; face = (q[:, :, 2] + bow * (q[:, :, 0] / half) ** 2).min(1) > z - .03
    c.add(mat, m.faces(face), sym=False); c.add(top, m.faces(~face), sym=False)


def inside(c, m, gap=.02, it=3, down=False):
    """pushes a piece of the cabin back under the skin where it would stick out; down = never upwards (into the rear deck)"""
    v = m.v.copy()
    for _ in range(it):
        d = c.f(v); k = d > -gap
        if not k.any():
            break
        g = grad(c.f, v[k])
        if down:
            g[:, 1] = np.maximum(g[:, 1], 0)
        v[k] -= g * (d[k] + gap)[:, None]
    return Mesh(v, m.f, m.n, m.uv, m.ao)


def tub(c, half, y0, y1, z0, z1, mat="Interior", gap=.030, xin=None):
    """carpet and side trims that follow the inside of the body and with xin (inner wall of the rear wheel houses) give way to them"""
    kw = {} if xin is None else dict(down=True, it=12); z = np.linspace(z0, z1, 15); y = np.linspace(y0, y1, 7); Z, Y = np.meshgrid(z, y, indexing="ij")
    hw = np.minimum(c.side(Z, np.maximum(Y, .30))[:, 0].reshape(Z.shape) - gap, half if xin is None else half - (half - xin + .012) * step(Z, c.ZR - c.R - .14, c.ZR - c.R - .05))
    m = grid(np.stack([hw, Y, Z], 2)); m = m if m.n[:, 0].sum() < 0 else m.flip(); c.add(mat, inside(c, m, **kw))
    c.add(mat, inside(c, up(grid(np.stack([np.stack([-hw[:, 0], np.full(15, y0), z], 1), np.stack([hw[:, 0], np.full(15, y0), z], 1)])))), sym=False)
    for i, k in ((0, 1), (-1, -1)):
        q = grid(np.stack([np.stack([s * hw[i], y, np.full(7, z[i])], 1) for s in (-1, 1)])); c.add(mat, inside(c, q if q.n[:, 2].sum() * k > 0 else q.flip(), **kw), sym=False)


def up(m):
    return m if m.n[:, 1].sum() > 0 else m.flip()


def mirror_round(c, foot, pos, r=.052, mat="Chrome", sym=True, L=.07):
    """small round chrome mirror on a thin stalk, glass faces +z"""
    p = np.asarray(pos, float); q = np.linspace(0, 1, 7)
    c.add(mat, out(revolve([(r * np.sqrt(max(0, 1 - (1 - t) ** 2.0)) if t > 0 else .0005, -L * (1 - t) ** 1.0) for t in q] + [(r * .93, .003), (r * .90, -.002)], 26, axis=(0, 0, 1), center=p)), sym=sym)
    g = revolve([(0, .0), (r * .91, .0)], 26, axis=(0, 0, 1), center=p); c.add("Chrome", g if g.n[:, 2].sum() > 0 else g.flip(), sym=sym)
    f = np.asarray(foot, float); a = p + [0, -r * .75, -L * .35]
    c.add(mat, tube([f, f * .45 + a * .55 + [0, .004, 0], a], [.009, .0062, .0062], 8), sym=sym)


def mirror_low(c, x, z, r=.036, h=.050, lean=.018, mat="Chrome"):
    """racing mirror that sits on the wing: short flared foot, small bullet"""
    a = c.above([x], [z])[0]; p = a + [lean, h, .012]; f = a + [0, -.006, 0]
    mirror_round(c, f, p, r, mat, L=r * 1.9)
    c.add(mat, tube([f, f * .6 + p * .4, p - [0, r * .5, r * .5]], [.019, .0105, .0095], 12, squash=1.0))


def handle(c, z, y, L=.13, mat="Chrome", drop=.0):
    """slim lever handle with a round boss"""
    P = c.side(np.linspace(z, z + L, 7), np.linspace(y, y - drop, 7)); N = c.normal(P); k = np.linspace(0, 1, 7)
    c.add(mat, tube(P + N * (.020 + .006 * np.sin(np.pi * k))[:, None], .0078 * np.sqrt(np.clip(1.02 - k ** 6, .1, 1)), 8, squash=1.3))
    c.add(mat, revolve([(.017, -.004), (.016, .005), (.009, .010), (.0075, .022)], 16, axis=tuple(N[0]), center=P[0]))


def teardrop_lamp(c, p, r=.034, L=.16, node="body", lens="TailEmit", mat="Chrome"):
    """chrome pod pointing forwards with a red lens at the rear end"""
    q = np.linspace(0, 1, 9)
    c.add(mat, out(revolve([(max(.0005, r * np.sqrt(1 - (1 - t) ** 2)), -L * (1 - t) ** 1.25) for t in q] + [(r * 1.06, .003), (r * 1.0, .008), (r * .9, .006)], 22, axis=(0, 0, 1), center=p)), node)
    c.add(lens, dome(np.asarray(p) + [0, 0, .004], r * .92, r * .42, (0, 0, 1), 22, 4, .006), node)


def wipers(c, feet, ends, mat="Chrome"):
    """feet / ends as (x, z) on the cowl and the screen"""
    for (x, z), (x1, y1) in zip(feet, ends):
        a = c.above([x], [z])[0]; n = c.normal(a[None])[0]
        c.add(mat, revolve([(.012, -.004), (.011, .010), (.005, .016), (0, .016)], 12, axis=tuple(n), center=a), sym=False)
        b = c.front([abs(x1)], [y1])[0]; b[0] = x1; nb = c.normal(np.array([[abs(b[0]), b[1], b[2]]]))[0] * [np.sign(x1) or 1, 1, 1]; h = a + n * .016
        c.add(mat, tube([h, (h + b) / 2 + nb * .016, b + nb * .012], [.0042, .0034, .0026], 6), sym=False)
        v = unit((b - a)[None])[0]; t = np.linspace(-.13, .10, 7)
        Q = b + v * t[:, None]; c.add("Trim", tube(Q + nb * .005, .0038, 5), sym=False)


def fin(c, z0, z1, h, w0=.016, w1=.005, flare=.022, n=60, x=0.0, lead=.0, mat="Paint", node="body", sym=False):
    """upright blade that grows out of the centre line; h(z) = height above the body"""
    z = np.linspace(z0, z1, n); B = c.above(np.full(n, x), z); H = h(z); N = c.normal(B)
    q = np.array([0, .06, .14, .28, .55, .8, .95, 1.0]); wd = np.array([1 * flare + w0, .45 * flare + w0, .12 * flare + w0, w0, (w0 + w1) / 2, w1, w1 * .7, 0])
    k = np.clip(H / .03, 0, 1)
    L = np.stack([np.stack([x - wd * (.15 + .85 * kk), b[1] - .003 * (1 - q) + q * hh, np.full(len(q), b[2]) + lead * q * hh], 1) for b, hh, kk in zip(B, H, k)])
    R = L[:, ::-1].copy(); R[:, :, 0] = 2 * x - R[:, :, 0]
    P = np.concatenate([L, R[:, 1:]], 1)
    m = grid(P, angle=40); cc = m.v.mean(0)
    s_ = np.sign(((m.v[:, 0] - x) * m.n[:, 0]).sum()); c.add(mat, m if s_ > 0 else m.flip(), node, sym)
    e = Mesh(P[-1], [[0, i, i + 1] for i in range(1, P.shape[1] - 1)]).normals(); c.add(mat, e if e.n[:, 2].sum() > 0 else e.flip(), node, sym)


# ── recipe steps ────────────────────────────────────────────────────────────────────
def soft(o, s=.025, step=.007):
    """outline without corners: dense points, Gaussian along the length, so that shut lines run in one sweep"""
    from scipy.ndimage import gaussian_filter1d
    L = np.linalg.norm(np.roll(o.p, -1, 0) - o.p, axis=1).sum(); n = int(L / step); q = resample(o, n); g = gaussian_filter1d(q, s / (L / n), axis=0, mode="wrap")
    r = Outline([(0, 0), (1, 0), (0, 1)]); r.p = g[::2]
    return r


def calm_glass(c, keep=.25, upright=1.0, tilt=0.0):
    """side panes: normals of a nearly flat pane (the plan curve of the cabin bends light tubes into blobs). keep: share of the curvature that stays"""
    for m in c.G.half.nodes["body"].get("Glass", []):
        if len(m.v) < 4 or np.abs(m.n[:, 0]).mean() < .55:
            continue
        x, y, z = m.v.T; y0, z0 = y.mean(), z.mean(); y, z = y - y0, z - z0
        q = np.linalg.lstsq(np.stack([0 * y + 1, y, z, y * y, y * z, z * z], 1), x, rcond=None)[0]
        n = unit(np.stack([0 * y + 1, -(q[1] * upright + keep * (2 * q[3] * y + q[4] * z)) + tilt, -(q[2] + keep * (2 * q[5] * z + q[4] * y))], 1))
        m.n = n * np.sign((n * m.n).sum(1).mean())


def resample(o, n):
    """closed outline -> n evenly spaced points"""
    P = np.concatenate([o.p, o.p[:1]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, L[-1], n, endpoint=False)
    return np.stack([np.interp(q, L, P[:, i]) for i in (0, 1)], 1)


def ring(c, o, view, w=.0075, h=.006, n=90, **k):
    """chrome frame along an outline drawn in side (z, y), front / back (x, y) or top (x, z) view"""
    P = resample(o, n); cl = True
    if view != "side" and P[:, 0].min() < 0:                          # runs over the centre line: open strip on the right half
        q = P[:, 0] >= -.004; i = int(np.flatnonzero(q & ~np.roll(q, 1))[0]); P = np.roll(P, -i, 0)[:q.sum()]; P[:, 0] = np.maximum(P[:, 0], 0); cl = False
    Q = {"side": lambda: c.side(P[:, 0], P[:, 1]), "front": lambda: c.front(P[:, 0], P[:, 1]), "back": lambda: c.front(P[:, 0], P[:, 1], True), "top": lambda: c.above(P[:, 0], P[:, 1])}[view]()
    return c.strip(Q, w, h, closed=cl, **k)


def line(c, pts, view="side", w=.007, h=.006, n=60, ends=(.2, .2), s=.0, **k):
    """chrome moulding along an open run of points, tapered ends; s smooths the run"""
    from scipy.interpolate import PchipInterpolator as PI
    p = np.asarray(pts, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.linspace(0, L[-1], n)
    a, b = PI(L, p[:, 0])(q), PI(L, p[:, 1])(q)
    P = {"side": lambda: c.side(a, b), "front": lambda: c.front(a, b), "back": lambda: c.front(a, b, True), "top": lambda: c.above(a, b)}[view]()
    tp = np.ones(n)
    if ends[0]: tp = np.minimum(tp, q / ends[0] + .15)
    if ends[1]: tp = np.minimum(tp, (L[-1] - q) / ends[1] + .15)
    return c.strip(P, w, h, taper=np.clip(tp, .12, 1), **k)


def xyz(p):
    return np.abs(p[:, 0]), p[:, 1], p[:, 2]


def zy(o):
    return lambda p: o(p[:, 2], p[:, 1])


def xy(o):
    return lambda p: o(p[:, 0], p[:, 1])


def xz(o):
    return lambda p: o(p[:, 0], p[:, 2])


def headlamp(c, x, y, r, back=.045, ax=(.06, .02, -1), node="body"):
    """deep chrome bowl with a bulb and a ribbed inner ring"""
    z = float(c.front([x], [y])[0, 2])
    c.add("Chrome", bowl((x, y, z + back), r, r * .62, ax, 32, .10), node); c.add("HeadlightEmit", dome((x, y, z + back + r * .22), r * .30, r * .34, ax, 18, 4, .01), node)
    c.add("Chrome", lamp_ring((x, y, z + back + r * .06), r * .40, r * .52, ax, 26, .010, .003), node)
    return z


def tail_round(c, x, y, r, z=None, mat="TailEmit", node="body", nrm=(0, 0, 1)):
    """round tail lamp on the skin: chrome cup, domed lens"""
    p = c.front([x], [y], True)[0]; n = nrm if nrm is not None else tuple(c.normal(p[None])[0])
    c.add("Chrome", revolve([(r * 1.22, -.010), (r * 1.20, .008), (r * 1.10, .016), (r * 1.0, .012), (r * .98, .002)], 30, axis=n, center=p, angle=50), node)
    c.add(mat, dome(p + np.asarray(n) * .004, r * .99, r * .42, n, 26, 5, .004), node)
    return p


def plate_front(c, y, z, w=.36, h=.079, node="part_bumperF_0"):
    from neon.parts import plate
    for k, v in plate((0, 0, 0), 0, w, h).items():
        c.add(k, v.transform(np.diag([-1.0, 1, -1]), (0, y, z)), node, sym=False)


def plate_rear(c, y, z, w=.40, h=.088, tilt=0, node="part_bumperR_0"):
    from neon.parts import plate
    for k, v in plate((0, y, z), np.radians(tilt), w, h).items():
        c.add(k, v, node, sym=False)


def pipe(c, x, y, z, r=.024, L=.3, node="part_bumperR_0"):
    from neon.parts import exhaust
    for k, v in exhaust((x, y, z), r, L).items():
        c.add(k, v, node)


def wrap(c, y, a0, a1, cx, cz, off=.05, n=24, front=True):
    """points round a corner of the body at height y: angle from straight ahead (or back) to the side, seen from (cx, cz); off = gap to the skin"""
    a = np.radians(np.linspace(a0, a1, n)); d = np.stack([np.sin(a), 0 * a, (-1 if front else 1) * np.cos(a)], 1); ct = np.array([cx, y, cz])
    P = fillnan(ray(c.f, ct + d * 1.6, -d)); N = c.normal(P); N[:, 1] = 0; return P + unit(N) * off


def corner_blade(c, y, a0, a1, cx, cz, off=.045, h=.062, d=.024, front=True, node="part_bumperF_0", **k):
    P = wrap(c, y, a0, a1, cx, cz, off, 24, front)
    blade(c, P[:, [0, 2]], h, d, y, node, front=front, full=False, **k)
    for i in (5, 14):
        q = P[i]; v = q - np.array([cx, y, cz]); v /= np.linalg.norm(v); c.add("Trim", tube([q - v * .006, q - v * (off + .05)], .010, 6), node)


def doors(c, low, dlo, z_rear, belt, zr, off_=.022, labels=("paint", "upper"), w=.0052):
    """shut line of the door: low = outline below the belt (open at the top), above it the line follows the side glass and ends at the rear pillar"""
    low = soft(low); s = lambda q: (q[:, 0] > .25) & (q[:, 2] > zr[0]) & (q[:, 2] < zr[1])
    c.sh.gap(zy(low), w, only=labels, where=lambda q: s(q) & (q[:, 1] < belt))
    def g(p):
        return np.maximum(np.maximum(dlo(p[:, 2], p[:, 1]) - off_, p[:, 2] - z_rear), belt - .05 - p[:, 1])
    c.sh.gap(g, w, only=labels, where=lambda q: s(q) & (q[:, 1] > belt))


def arches(c, gap=.034, x=.42, drop=.006):
    """round wheel openings with closed houses"""
    for z in (c.ZF, c.ZR):
        c.sh.cut(lambda p: np.hypot(p[:, 2] - z, p[:, 1] - c.R + drop) - c.R - gap, "void", ["paint"], lambda q: q[:, 0] > x)


def houses(c, gap=.034, xin=.47, ymin=.20):
    for z in (c.ZF, c.ZR):
        c.well(z, c.R + gap - .002, xin, lambda a, y: c.side(a, np.maximum(y, ymin))[:, 0] - .004)


def lip(c, gap=.034, w=.006, h=.004, mat="Chrome", drop=.006, ymin=.21):
    """thin moulding along the arch edge"""
    for z in (c.ZF, c.ZR):
        r = c.R + gap + .007; a0 = np.arcsin((ymin - c.R) / r); a = np.linspace(a0, np.pi - a0, 50)
        c.strip(c.side(z + np.cos(a) * r, c.R - drop + np.sin(a) * r), w, h, mat)


def screens(c, ws, dlo, bl, bl_where, top=.95):
    """wind screen (function), side glass (z, y) and rear window (x, z): real glass, paint above `top` gets a lining"""
    sh = c.sh; sh.cut(lambda p: top - p[:, 1], "upper", ["paint"]); c.region("upper", "Paint", back="Interior")
    for g, nm, w in ((ws, "ws", lambda q: q[:, 2] < .45), (zy(dlo), "dlo", lambda q: q[:, 0] > .25), (xz(bl), "bl", bl_where)):
        sh.cut(g, nm, ["paint", "upper"], w); c.region(nm, "Glass", .004, wall="Trim")


def floor(c, y=.19, rise=(1.5, 2.2, .1), rise_f=(1.6, 2.1, .06)):
    c.sh.cut(lambda p: p[:, 1] - (y + rise[2] * step(p[:, 2], rise[0], rise[1]) + rise_f[2] * step(-p[:, 2], rise_f[0], rise_f[1])), "floor", ["paint"]); c.region("floor", "Underbody")
