"""Shared recipe for the implicit cars: every step is a short call so that a car file only holds its own design."""
import numpy as np
from .build import *

C = Curve


class Std(Builder):
    trim = "Trim"

    def __init__(s, fast=False):
        super().__init__(fast)
        if s.trim == "Chrome":
            s.reg["seal"] = R_("Chrome", -.003, wall="Chrome")

    def panels(s, sh, var):
        s.stock, s.nf, s.nr, s.nh = not var, var.get("bumperF", 0), var.get("bumperR", 0), var.get("hood", 0)
        s.F, s.Rr, s.H = s.stock or s.nf > 0 or s.nh > 0, s.stock or s.nr > 0, s.stock or s.nh > 0
        s.nF, s.nR, s.nH = f"part_bumperF_{s.nf}", f"part_bumperR_{s.nr}", f"part_hood_{s.nh}"
        s.design(sh)

    # openings in the front bumper
    def mouth(s, sh, o, z, depth=.09, mat="Grille", wallm="Trim", name="m", only=("paint",), **kw):
        s.recess(sh, s.fr(o, z), f"bF_{name}", mat, depth, wallm, only, node=s.nF, dir=(0, 0, 1), **kw)

    def tailhole(s, sh, o, z, depth=.05, mat="Underbody", wallm="Trim", name="t", only=("paint", "floor")):
        g = None if o is None else s.fr(o, z, False)
        if name == "plate" and depth > .015:
            depth = .030  # plate pocket
        if name == "t" and s.ex:
            slot, o_ = s.slots(z), g
            g = slot if g is None else (lambda p: smin(o_(p), slot(p), .001))
            depth = max(depth, .075)
        s.recess(sh, g, f"bR_{name}", mat, depth, wallm, only, node=s.nR, dir=(0, 0, -1))

    def glass(s, sh, ws=(.045, .035, .05), bl=(.055, .035, .05), dlo=(.055, .046, .010, .028), rear=None, frit=.028, seal=.012, pillars=(), bl_g=None):
        b = s.body
        s.glazing(sh, b.g_ws(ws[0], ws[1], .0, ws[2]), frit)
        s.glazing(sh, bl_g or b.g_bl(bl[0], bl[1], .012, bl[2]), frit)
        s.dlo = b.g_dlo(dlo[0], dlo[1], dlo[2], rear, dlo[3])
        s.glazing(sh, s.dlo, 0, seal=seal)
        for z0, k, w in pillars:
            sh.cut(lambda p: np.abs(p[:, 2] - (z0 + k * (p[:, 1] - 1))) - w, "pillar", ["glass"], lambda q: q[:, 0] > .4)

    # lamp furniture --------------------------------------------------------------
    def round_lamp(s, node, x, y, r, back=.045, kind="bowl", axis=(0, 0, -1), S=None, glass=True, ring=True):
        k, z = s.k, s.front_z(x, y, S) + back
        c = np.array([x, y, z])
        if kind == "projector":
            for q, l in projector(c, r * .72, axis).items():
                k.add(node, q, join(l))
            k.add(node, "Chrome", lamp_ring(c - [0, 0, .004], r * .95, r * 1.08, axis))
        elif kind == "signal":
            k.add(node, "SignalEmit", dome(c, r, r * .45, axis, 16, 3, .02))
        elif kind == "halo":
            k.add(node, "HeadlightEmit", lamp_ring(c - [0, 0, .006], r * .86, r * 1.0, axis, 28, .006, .003))
            for q, l in projector(c, r * .58, axis).items():
                k.add(node, q, join(l))
            k.add(node, "Gloss", revolve([(r * .86, .0), (r * .74, -.012), (r * .5, -.03)], 24, axis=axis, center=c))
        else:
            k.add(node, "Chrome", bowl(c, r, r * .62, axis))
            k.add(node, "HeadlightEmit", dome(c + [0, 0, r * .42], r * .38, r * .35, axis, 14, 3, .01))
            if ring:
                k.add(node, "Chrome", lamp_ring(c - [0, 0, .002], r * .97, r * 1.12, axis, 28, .009, .003))
        if glass and kind != "signal":
            k.add(node, "HeadlightGlass", dome(c - [0, 0, .012], r, r * .16, axis, 20, 2))

    def tail_round(s, x, y, r, back=.036, inner="TailEmit", ring="TailEmit", bez=True):
        k, z = s.k, s.rear_z(x, y)
        k.add("body", "Chrome", bowl((x, y, z - back + .002), r * .97, .030, (0, 0, 1), 26, .1))
        k.add("body", ring, revolve([(r * .86, 0), (r * .84, .010), (r * .62, .012), (r * .60, 0)], 26, axis=(0, 0, 1), center=(x, y, z - back)))
        k.add("body", inner, dome((x, y, z - back - .014), r * .36, .02, (0, 0, 1), 16, 3, .01))
        if bez:
            k.add("body", "Trim", lamp_ring((x, y, z - .008), r * .985, r * 1.045, (0, 0, 1), 30, .010, .003))

    def tail_loop(s, o, back=.034, **kw):
        s.k.put("body", loop_lamp(s.surf, o, back, **kw))

    def bar(s, node, mat, pts, h, back, front=True, S=None, bulge=.004, n=9):
        """light bar through (x,y) points, height h, following the surface at depth `back`"""
        if not front and mat in ("TailEmit", "SignalEmit") and h >= .030:  # dark housing with a slim blade of light in front of it
            s.bar(node, "Gloss", pts, h, back + .012, front, S, -.004, n)
            h, back = max(.014, h * .36), back - .004
        pts = np.asarray(pts, float)
        k = 1 if front else -1
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        q = np.linspace(0, t[-1], 121)
        P = np.stack([np.interp(q, t, pts[:, i]) for i in (0, 1)], 1)
        P = np.concatenate([P, sm(fill((S or s.surf).end(P[:, 0], P[:, 1], front)), 2.0)[:, None]], 1)
        # even spacing along the real curve and an offset square to the bodywork keep the bar inside the lens at corners
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        d2 = unit(np.gradient(P[:, :2], axis=0))
        up_ = np.stack([-d2[:, 1], d2[:, 0], 0 * q], 1)
        N = unit(np.cross(unit(np.gradient(P, axis=0)), up_))
        N *= np.where(N[:, 2:] * -k < 0, -1, 1)
        N = unit(np.stack([sm(N[:, i], 3.0) for i in range(3)], 1))
        r = np.linspace(0, L[-1], max(n, int(L[-1] / .018) + 2))
        at = lambda A: np.stack([np.interp(r, L, A[:, i]) for i in range(3)], 1)
        P, N, up_ = at(P), unit(at(N)), unit(at(up_))
        row = lambda o, e: P + up_ * o * h / 2 - N * (back + e)
        m = grid(np.stack([row(-1, .012), row(-1, .002), row(-.55, -bulge), row(.55, -bulge), row(1, .002), row(1, .012)], 1), angle=50)
        if m.n[:, 2].sum() * -k < 0:
            m = m.flip()
        s.k.add(node, mat, m)

    # parts -----------------------------------------------------------------------
    def lights(s, hl, tl, plate_y, ex, exr=(.045, .055), exl=(.16, .16), tilt_=0.0, both_ex=True, plate_in=.012, plate_nodes=("part_bumperR_0", "part_bumperR_1")):
        if s.ex:
            ex, exr, both_ex = s.ex[:2], (min(exr[0], s.ex[2]), s.ex[2]), s.ex_both
        plate_in += .010 * (plate_in > .01)
        zp = s.rear_z(0, plate_y) - plate_in
        ze = s.rear_z(ex[0], ex[1] + .05)
        s.empties(hl, tl, (0, plate_y, zp + .008), (ex[0], ex[1], ze + .03))
        for nd in plate_nodes:
            s.k.put(nd, plate((0, plate_y, zp), tilt_), sym=False)
        for n in range(2):
            s.k.put(f"part_bumperR_{n}", exhaust((ex[0], ex[1], ze + .012 + .028 * n), exr[n], exl[n]), sym=both_ex)
        s.ze = ze

    def front(s, n, B, lat=(), split=None, canards=(), rods=None, z1=-1.25, y1=.86):
        s.variant("bumperF", n, B, "bF_", (-.03, .06, s.bbox[0][2]), (s.bbox[1][0], y1, z1))
        S2, nd = s.raw_surf(B), f"part_bumperF_{n}"
        for l in lat:
            s.k.add(nd, l[0], lattice(S2, *l[1:]))
        if split:
            y, out, mat = split
            s.k.add(nd, mat, splitter(S2, y, s.zf - .25, out, amax=1.22, dy=.06), sym=False)
        for y, z0, z2, d, rise in canards:
            s.k.add(nd, "Carbon", canard(S2, y, z0, z2, d, rise))
        if rods:
            x, y0, y2, _ = rods
            y2 = max(y2, y + .10)
            zz = max(s.front_z(x, q, S2) for q in (y + .06, y + .09, y2)) - out + .016
            s.k.add(nd, "Chrome", tube([(x + .01, y0, zz), (x, y2, s.front_z(x, y2, S2) + .01)], .0045, 6))
        return S2

    def rear(s, B, y1=.95, z0=1.2):
        s.variant("bumperR", 1, B, "bR_", (-.03, .06, z0), (s.bbox[1][0], y1, s.bbox[1][2]))
        return s.raw_surf(B)

    def hood(s, n, B, z1=-.5):
        s.variant("hood", n, B, "h_", (-.03, .5, s.bbox[0][2]), (.98, 1.25, z1))

    def arches(s, of, or_, width=.12, rivets=0, ymin=.18, ends=.42):
        for z, o in ((s.zf, of), (s.zr, or_)):
            sh, bo = flare(s.surf, z, s.R, s.Ra + .004, width, o, -ends, np.pi + ends, rivets=rivets, ymin=ymin)
            s.k.add("part_wide_1", "Paint", sh)
            if rivets:
                s.k.add("part_wide_1", "Chrome", bo)

    def wipers(s, p, ang, L, mat="Trim"):
        for q, a, l in zip(p, ang, L):
            s.k.add("body", mat, wiper(s.surf, q, np.radians(a), l), sym=False)

    def doorset(s, sh, za, zb, zbw, handle_, ybot=.225, cup=(.17, .05), hmat="Paint"):
        s.door(sh, za, zb, s.dlo, zbw, ybot)
        if cup:
            s.cup(sh, handle_[0], handle_[1], *cup, mat=hmat)


def hoop(surf, z0, z1, half, h, chord=.16, mat="Paint", n=33):
    """90s hoop wing: airfoil swept over an arch that lands on the deck corners"""
    a = np.linspace(0, np.pi, n)
    c, s_ = np.cos(a), np.sin(a)
    x = half * np.sign(c) * np.abs(c) ** .55
    k = np.abs(s_) ** .55
    b0 = fill(surf.down(np.clip(x, -half, half), np.full(n, z0)))
    y = b0.min() - .02 + (h + .02) * k
    ring = airfoil(chord, .13, .03, 8)
    P = np.stack([x, y], 1)
    t = unit(np.gradient(P, axis=0))
    nr = np.stack([t[:, 1], -t[:, 0]], 1)
    S = []
    for i in range(n):
        ch = 1.0 + .25 * (1 - k[i])
        S.append(np.stack([x[i] + nr[i, 0] * ring[:, 1], y[i] + nr[i, 1] * ring[:, 1], z0 + (z1 - z0) * k[i] + ring[:, 0] * ch], 1))
    return {mat: loft(S, angle=50)}
