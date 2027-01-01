"""The builder every car uses: cut lines, panels, glass, openings, lamps, running gear, export. A car's build.py only calls it with
its own numbers. Everything is built for the right half (x > 0) and mirrored, unless sym=False."""
import os, sys, time
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
from neon.mesh import Mesh, join, unit
from neon.prims import grid, tube, box, revolve, disc_fan
from neon.car import projector, bowl, dome
from neon.finish import SLOTS
from neon import interior
from .surf import Plate, smooth
from .sheet import Cutter, rpoly, dens, poly, polys, orient
from .kit import Kit, on, inset, bridge, gridfaces, rpoly_open, agree
from .details import *

rect = lambda u0, u1, t0, t1: sbox(u0, t0, u1, t1)
line = lambda f, a, b, n: (lambda q: np.stack([f(q), q], 1))(np.linspace(a, b, n))
biggest = lambda g: max(polys(g), key=lambda q: q.area)


class Skin:
    """one shell with its cutter: outlines in projections, panels, openings"""

    def __init__(s, car, shell, cut):
        s.car, s.shell, s.cut, s.U = car, shell, cut, shell.U

    # outlines [(a, b, radius)]: front/rear (x, y), side (z, y), top (x, z) -> region in (u, t)
    def region(s, kind, pts, seg=5, step=.025, **k):
        return poly(s.shell.inv(rpoly(pts, seg, step), kind, **k))

    front = lambda s, p, *a, **k: s.region("front", p, *a, **k)
    rear = lambda s, p, *a, **k: s.region("rear", p, *a, **k)
    side = lambda s, p, *a, **k: s.region("side", p, *a, **k)
    top = lambda s, p, *a, **k: s.region("top", p, *a, **k)

    def at(s, kind, q):
        """points on the skin above a projection"""
        q = np.asarray(q, float).reshape(-1, 2)
        return s.shell.raw(*s.shell.inv(q, kind).T)

    zf = lambda s, q: s.at("front", q)[:, 2]
    zr = lambda s, q: s.at("rear", q)[:, 2]

    def panel(s, node, region, mat="Paint", holes=(), open_=None, **k):
        """holes are cut out and stay open (no dark strip behind their edge); so do wheel arches and the underside"""
        c = s.car
        if holes:
            region = region.difference(unary_union(list(holes)))
        h = on(holes) if holes else (lambda a, b: np.zeros(len(a), bool))
        o = open_ or (lambda a, b: np.zeros(len(a), bool))
        if s.cut.sh.k == 8:
            region = biggest(region.difference(c.arches))
            f = lambda a, b: c.is_arch(a, b) | (a[:, 1] + b[:, 1] < 1e-6) | h(a, b) | o(a, b)
        else:
            f = lambda a, b: h(a, b) | o(a, b)
        return c.G.panel(node, s.cut, region, mat, open_=f, **k)

    def over(s, region, mat, lift=.0005, node="body", sym=True):
        """thin layer on the skin (blacked pillar, badge strip, painted line)"""
        s.car.G.over(s.cut, region, mat, lift, node, sym)

    def pad(s, node, region, mat, lift=.0025, **k):
        """raised flat piece: reflector, side marker, rubbing strip"""
        s.car.G.panel(node, s.cut, region, mat, gap=0, bevel=.0025, flange=0, skirt=0, depth=-lift, **k)

    def lens(s, node, region, mat="HeadlightGlass"):
        s.car.G.panel(node, s.cut, region, mat, gap=.0045, bevel=.0016, flange=.003, skirt=0)

    def opening(s, node, region, d, wall="Trim", back="Grille", scale=.97, start=.014, back_node=None, skip=None, sym=True, flat=None):
        """pocket behind a hole: walls and back. d: vector into the car. Returns the back loop"""
        m, bk, Q = duct(s.cut, region, d, start=start, scale=scale, skip=skip, flat=flat)
        s.car.G.add(node, wall, m, sym)
        if back:
            s.car.G.add(back_node or node, back, bk, sym)
        return Q

    def xy(s, region):
        """outline of a region in the front/rear view"""
        return poly(loop3(s.cut, region, 0)[0][:, :2])

    def ribbon(s, node, a, b, dep, mat):
        """strip between two (u, t) runs, `dep` below the skin: light signatures, reflector bars"""
        A, _, _, NA = s.cut.frame(a); C_, _, _, NC = s.cut.frame(b)
        P = np.stack([A - NA * dep, C_ - NC * dep], 1)
        s.car.G.add(node, mat, orient(Mesh(P.reshape(-1, 3), gridfaces(*P.shape[:2]), np.repeat(unit(NA + NC), 2, 0))))

    def groove(s, node, pts, w=.004, mat="Underbody", kind=None, lift=.0006):
        """drawn shut line: dark strip along a curve, for joints that need no real gap (door line on the window frame, tailgate)"""
        q = np.asarray(pts, float) if kind is None else s.shell.inv(pts, kind)
        P, _, _, N = s.cut.frame(q)
        sd = unit(np.cross(np.gradient(P, axis=0), N)) * w / 2
        V = np.stack([P - sd, P + sd], 1) + N[:, None] * lift
        s.car.G.add(node, mat, orient(Mesh(V.reshape(-1, 3), gridfaces(*V.shape[:2]), np.repeat(N, 2, 0))))


class PanelCar:
    ROWS = [3.4, 3.6, 3.8, 5.2, 5.4, 5.6, 5.8, 6.2, 6.4, 6.6, 6.8, 2.2, 2.4, 2.6, 2.8]

    def __init__(s, id, S, gap=.0045, flank=96, front=15, corner=21):
        s.id, s.S, s.G, s.T0 = id, S, Kit(), time.time()
        s.body, s.bodyC, s.cab = S.shell, S.shellC, S.cab
        s.UB = s.body.U
        s.uz, s.cz = s.body.uz, s.cab.uz
        cols = lambda q, a, b, c: np.unique(np.round(np.r_[np.linspace(0, q.br[1], a), np.linspace(q.br[1], q.br[2], b), np.linspace(q.br[2], q.br[3], c), np.linspace(q.br[3], q.br[4], b), np.linspace(q.br[4], q.br[5], a)], 6))
        r = [0]
        for i in range(8):
            r += [i, i + .05, i + .1, i + .3, i + .5, i + .7, i + .9, i + .95]
        r += [7 + q for q in (0, .12, .25, .38, .5, .62, .75, .88, 1)]
        s.rows = np.unique(np.round(np.r_[r, np.arange(8, 9.45, .1), s.ROWS], 6))
        s.B = Skin(s, s.body, Cutter(s.body, s.rows, cols(s.body, front, corner, flank), gap=gap))
        s.BC = Skin(s, s.bodyC, Cutter(s.bodyC, np.unique(np.r_[s.rows[s.rows <= 8], np.arange(8, 12.4, .12)]), cols(s.body, 17, 13, 3), gap=gap))
        cr = np.unique(np.r_[0, np.linspace(.05, 2, 16), 2, 2 + np.linspace(0, 1, 9), 3.05, 3.1, np.arange(3.2, 6, .15)])
        a, b, c = s.cab.br[1:4]
        s.C = Skin(s, s.cab, Cutter(s.cab, cr, np.unique(np.r_[cols(s.cab, 13, 25, 40), np.linspace(b, b + .25, 12), np.linspace(c - .3, c, 13)]), gap=gap))
        z = [q for q in (s.cab.rings[-1].c[0][1], s.cab.rings[-1].c[1][1])]
        s.RF = Skin(s, Plate(S.roof), Cutter(Plate(S.roof), np.linspace(z[0] - .5, z[1] + .5, 33), np.linspace(0, .64, 16), gap=gap))
        s.LINES = {}
        s._arches(); s._feats()

    log = lambda s, m: print(f"  {m} {time.time()-s.T0:.1f}s")

    def near(s, *names):
        return lambda a, b: np.any([shapely.distance(LineString(s.LINES[n]), shapely.points((a + b) / 2)) < 1e-6 for n in names], 0)

    # ── wheel openings, mesh lines ──────────────────────────────────────────
    def _arches(s):
        S = s.S

        def arch(zc):
            a = np.linspace(-.56, np.pi + .56, 75)
            q = s.body.inv(np.stack([zc + S.RA * np.cos(a), S.R + S.RA * np.sin(a)], 1), "side")
            return np.concatenate([q, [[q[-1, 0], -1], [q[0, 0], -1]]])
        s.ARCH = [poly(arch(z)) for z in (S.ZF, S.ZR)]
        s.arches = unary_union(s.ARCH)
        s.is_arch = lambda a, b: shapely.distance(s.arches.boundary, shapely.points((a + b) / 2)) < 1e-6
        s.uF, s.uR = float(s.uz(S.ZF)), float(s.uz(S.ZR))

    def _feats(s):
        """blister edges and bonnet creases as mesh lines"""
        S = s.S
        a = np.linspace(-.35, np.pi + .35, 781)
        c, s_ = np.cos(a), np.sin(a)
        for zc, _a, r1, r2, pw in S.blisters:
            k = (np.abs(c) ** pw + np.abs(np.where(s_ > 0, s_, s_ * .75)) ** pw) ** (-1 / pw)
            w = r2 - r1
            rs = [r1 - .005, r1, r1 + .005]
            for f in (.135, .28, .44, .64, .95):
                if r1 + f * w - rs[-1] > .006:
                    rs.append(r1 + f * w)
            for r in rs:
                p = np.stack([zc + r * k * c, S.R + r * k * s_], 1)
                q = s.body.inv(p[p[:, 1] > .25], "side")
                q = q[(q[:, 1] < 6.95) & ((np.arange(len(q)) % 3 == 0) | ((q[:, 1] > 3.7) & (q[:, 1] < 5.25)))]
                # the waist cuts the arc into two legs; crease rows run through undisturbed: the arc stops on both sides of them
                br = np.flatnonzero(np.linalg.norm(np.diff(s.body.raw(q[:, 0], q[:, 1]), axis=0), axis=1) > .03)
                for part in np.split(q, br + 1):
                    z_ = np.min(np.abs(part[:, 1][:, None] - [1, 2, 3, 4, 5, 6, 7]), 1) < .13
                    z_ |= (part[:, 1] > 4) & (part[:, 1] < 5)
                    for q_ in np.split(np.arange(len(part)), np.flatnonzero(np.diff(z_.astype(int))) + 1):
                        if len(q_) > 3 and not z_[q_[0]]:
                            s.B.cut.feats.append(part[q_])
        for f, h, z0, z1 in S.creases:
            z = np.linspace(z0, z1, 30)
            for d in (-h, 0, h):
                s.BC.cut.feats.append(s.bodyC.inv(np.stack([f(z) + d, z], 1), "top", ur=(0, .85) if z1 < 0 else (s.UB - .85, s.UB)))

    # ── cut lines of the body ───────────────────────────────────────────────
    def cut_lines(s, hood, lid, foot=None):
        # hood["low"]: lower edge of the bonnet at the nose as [(u, t)] from the centre outwards, instead of the level t: lets it dip between lamps and grille
        """hood: dict(z0, rear(x), t, x=X2, xr, cowl)   z0 front end of the side line, rear(x) -> z of the rear edge, t lower edge at the nose
        lid:  dict(front(x), z1, t, x=X2, xr, drop=(x, y), shelf)   drop: the lid runs down between the lamps to t = 5 at that x
        foot: dict(ua, dlo_r, root)   u of the windscreen edge, z where the pillar root starts, root radius
        -> the inner line of all side panels, HOOD, LID, cowl and shelf"""
        S, cab, body = s.S, s.cab, s.body
        f = dict(ua=.72, dlo_r=1.075, root=.027); f.update(foot or {})
        s.UA, s.UBL = f["ua"], f.get("ubl", cab.br[4] - .10)
        uc = np.unique(np.r_[np.linspace(s.UA - .06, cab.br[2], 14), np.linspace(cab.br[2], cab.br[3], 60), np.linspace(cab.br[3], s.UBL + .05, 14), s.UBL])
        s.DLO_R = float(s.cz(f["dlo_r"]))
        rb = lambda u: .003 + (f["root"] - .003) * smooth(u, s.DLO_R - .05, s.DLO_R + .02) * (1 - smooth(u, s.UBL - .03, s.UBL + .02))
        root = lambda u: smooth(u, s.DLO_R - .07, s.DLO_R - .045)
        tf = cab.t_over(uc, S.top, 0.0)
        ft = cab.raw(uc, tf)
        fo = ft[:, [0, 2]] - cab.inward(uc) * (rb(uc) + .003)[:, None]
        s.foot_up = np.stack([uc, cab.t_over(uc, S.top, np.where(root(uc) > 0, rb(uc) - .003, -.010))], 1)
        s.uc, s.foot_out, s.root = uc, fo, root
        XH, XL = hood.get("x", S.X2), lid.get("x", S.X2)
        ZH, ZB = hood["rear"], lid["front"]
        xr, xl = hood.get("xr", float(XH(ZH(.73)))), lid.get("xr", float(XL(ZB(.70))))
        s.T_, s.TL_ = hood.get("t", 6.82), lid.get("t", 6.55)
        # above the shoulder the side line may end on the bonnet: (x, z) runs of bonnet edge, cabin foot, boot edge
        zf_ = np.linspace(hood["z0"], ZH(xr), 40); zr_ = np.linspace(ZB(xl), lid["z1"], 26)
        i0 = np.argmax(fo[:, 1] > ZH(xr) + .09); i1 = len(fo) - 1
        while fo[i1, 0] < XL(fo[i1, 1]):
            i1 -= 1
        fr = body.inv(np.stack([XH(zf_), zf_], 1), "top", tr=(7.9, 9.5), ur=(.63, s.UB - .7))
        mid = body.inv(fo[i0:i1 + 1], "top", tr=(7.9, 9.5), ur=(.9, s.UB - .65))
        re = body.inv(np.stack([XL(zr_), zr_], 1), "top", tr=(7.9, 9.5), ur=(2.0, s.UB - .62))
        s.uh = float(fr[0, 0]) - hood.get("corner", .012); s.ul = float(re[-1, 0]) + lid.get("corner", .012)
        inner = np.concatenate([[[s.uh, s.T_], [s.uh, 7.5]], fr, mid, re, [[s.ul, 7.5], [s.ul, s.TL_]]])
        s.LINES["inner"] = inner
        s.outer = poly(np.concatenate([inner, [[s.ul, -1], [s.uh, -1]]]))
        # bonnet, boot lid (columns along the car)
        Bc, U = s.bodyC, s.UB
        W = dict(tr=(7.9, 12.5), ur=(0, .85)); V = dict(tr=(7.9, 12.5), ur=(U - .85, U))
        hs_ = Bc.inv(np.stack([XH(zf_), zf_], 1), "top", **W)
        xh = np.linspace(xr, 0, 24)
        hr = Bc.inv(np.stack([xh, ZH(xh)], 1), "top", **W); hr[-1, 0] = 0
        s.HOOD = poly(np.concatenate([hood.get("low", [[0, s.T_]]), [[s.uh, s.T_], [s.uh, 7.5]], hs_, hr[1:]]))
        cw = np.concatenate([hr[::-1], Bc.inv(np.stack([xh, ZH(xh) + hood.get("cowl", .19)], 1), "top", tr=(7.9, 12.6), ur=(0, .85))]); cw[0, 0] = cw[-1, 0] = 0
        s.COWL = poly(cw)
        ls_ = Bc.inv(np.stack([XL(zr_), zr_], 1), "top", **V)
        xq = np.linspace(0, xl, 24)
        lr = Bc.inv(np.stack([xq, ZB(xq)], 1), "top", **V); lr[0, 0] = U
        low = [[s.ul, 7.5], [s.ul, s.TL_]]
        s.LIDN = Polygon()
        if lid.get("drop"):
            s.ULID = float(body.inv([lid["drop"]], "rear")[0, 0])
            s.LIDN = rect(s.ULID, U, 5.0, s.TL_ + .5)
            low += [[s.ULID, s.TL_], [s.ULID, 5.0], [U, 5.0]]
        else:
            low += [[U, s.TL_]]
        s.LID = poly(np.concatenate([lr[:-1], ls_, low]))
        q = np.linspace(xl, 0, 24)
        sh_ = np.concatenate([lr, Bc.inv(np.stack([q, ZB(q) - lid.get("shelf", .20)], 1), "top", tr=(7.9, 12.6), ur=(U - .85, U))]); sh_[0, 0] = sh_[-1, 0] = U
        s.SHELF = poly(sh_)
        s.HOOD_AT = lambda x, z: s.S.top(x, z)
        s.log("cut lines")

    def _door_edge(s, f):
        S = s.S
        zc = float(f(.7)); ys = np.linspace(.20, float(S.YSH(zc)) - .035, 24)
        q = s.body.inv(np.stack([f(ys), ys], 1), "side")
        x0 = float(S.XP(zc)) - .035
        r = s.body.inv(np.stack([np.linspace(x0, x0 - .10, 8), np.full(8, float(f(ys[-1] + .025)))], 1), "top", tr=(7.6, 9.5), ur=(1.8, 4.4))
        return np.concatenate([q, r])

    def doors(s, *lines, low=2.0, corner=.05):
        """lines: z(y) of the shut lines from front to rear, 2 for a coupe, 3 for a four-door. -> s.DOORS"""
        E = [s._door_edge(f) for f in lines]
        s.EDGES, s.door_lines = E, lines
        s.DOORS = []
        w = np.linspace(0, 1, 9)[:, None]
        def edge(d, rnd, sg):
            """shut line from the sill up; where two doors meet it stays square, two round corners would leave a hole above the sill"""
            k, l = (.9 if rnd else 0), np.interp(low, d[:, 1], d[:, 0]); p = d[d[:, 1] > low + k + 1e-3]
            return np.concatenate([((1 - w) ** 2 * p[0] + 2 * w * (1 - w) * np.array([l, low]) + w * w * np.array([l + sg * corner, low]))[:0:-1] if rnd else [[l, low]], p])
        for i, (dF, dR) in enumerate(zip(E[:-1], E[1:])):
            a, b = edge(dF, i == 0, 1), edge(dR, i == len(E) - 2, -1)
            s.DOORS.append(poly(np.concatenate([b, a[::-1]])).intersection(s.outer).difference(s.arches))
        s.DOORS = [biggest(d) for d in s.DOORS]

    def side_panels(s, front=(), rear=(), sill=2.0):
        """front/rear: regions that belong to other parts (bumper, lamps, grille). -> s.WING, s.QUART"""
        dl = unary_union(s.DOORS)
        mid = lambda d: d.centroid.x
        s.WING = biggest(s.outer.intersection(rect(s.uh, mid(s.DOORS[0]), 0, 10)).difference(unary_union([s.arches, *front, rect(s.uF, 9, -1, sill), dl])))
        q = s.outer.intersection(rect(mid(s.DOORS[-1]), s.UB, 0, 10)).difference(unary_union([s.arches, *rear, rect(0, s.uR, -1, sill), dl]))
        if not s.LIDN.is_empty:
            q = q.union(rect(s.ul - .001, s.ULID, 5.0, s.TL_)).difference(s.LIDN)
        elif s.TL_ < 8:
            q = q.union(rect(s.ul - .001, s.UB, 5.0, s.TL_)).difference(unary_union(list(rear)) if rear else Polygon())
        s.QUART = biggest(q.buffer(0))
        s.SILL = rect(s.uF, s.uR, 0, sill).difference(s.arches)

    def cowl(s, mat="Trim", shelf="Paint"):
        s.G.panel("body", s.BC.cut, s.COWL, mat, depth=.010, flange=0, bevel=0)
        if shelf:
            s.G.panel("body", s.BC.cut, s.SHELF, shelf, flange=.012)

    # ── glass house ─────────────────────────────────────────────────────────
    def glasshouse(s, dlo, ws_top=1.90, bl_top=1.90, frit=.022, pillars=(), belt="Trim", ua=None, side_glass=True):
        """dlo: rear end of the side window from the belt up [(z, t, r)], front and lower edge follow windscreen and belt;
        pillars: [(z at the belt, width, lean, mat)] blacked pillars on the side glass"""
        G, cab, S, C = s.G, s.cab, s.S, s.C.cut
        U = cab.U; UA, UBL = s.UA, s.UBL
        u0 = np.linspace(0, UA, 20)
        WS = poly(np.concatenate([np.stack([u0, cab.t_over(u0, S.top, -.03)], 1), rpoly_open([(UA, .3), (UA, ws_top, .05), (0, ws_top)])]))
        ub = np.linspace(UBL, U, 20)
        BL = poly(np.concatenate([np.stack([ub, cab.t_over(ub, S.top, .012)], 1), rpoly_open([(U, bl_top), (UBL, bl_top, .05), (UBL, .3)])]))
        uA = ua or UA + .125
        dl = np.linspace(uA + .02, s.DLO_R - .015, 40)
        low = np.stack([dl, cab.t_over(dl, S.top, .014)], 1); e = float(low[-1, 1])
        tt = dlo[-1][1]
        up = [(s.DLO_R, e + .04), (s.DLO_R + .008, e + .10, .01)] + [(float(s.cz(z)), t, r) for z, t, r in dlo]
        DLO = poly(np.concatenate([low, rpoly_open(up + [(uA + .01, tt, .03), (uA, float(low[0, 1]) + .05, .0)])]))
        gut = dens(np.array([[UA, ws_top - .10], [UA, 3.05], [UBL, 3.05], [UBL, bl_top - .10]]), .03, closed=False)
        s.LINES["footup"] = s.foot_up
        sel = (s.uc > UA - .03) & (s.uc <= UBL + 1e-9)
        FR = poly(np.concatenate([s.foot_up[sel], [[UBL, 1.0]], gut[::-1], [[UA, 1.0]]])).difference(unary_union([DLO, WS, BL]))
        FR = biggest(FR)
        bl = FR.intersection(rect(uA - .02, s.DLO_R + .005, 0, 1.0)).intersection(poly(np.concatenate([low, [[dl[-1], -1], [dl[0], -1]]])))
        bl = biggest(bl); FR = biggest(FR.difference(bl))
        G.panel("body", C, FR, seam=s.near("footup"))
        G.panel("body", C, bl, mat=belt, flange=.006, skirt=0)
        # pillar root: tangent patch between quarter panel and cabin
        k = (s.root(s.uc) > 0) & (s.uc <= UBL + 1e-9)
        bo = s.body.inv(s.foot_out[k], "top", tr=(7.9, 9.5), ur=(.9, s.UB - .65))
        G.add("body", "Paint", bridge(s.body, bo, cab, s.foot_up[k]))
        # roof: header strips on the cabin shell, the middle cut in the top view; the joints between them are hidden seams
        TG = 3.05
        s.LINES["roof"] = np.array([[0, TG], [U, TG]])
        s.HEAD = [rect(0, UA, ws_top, TG), rect(UBL, U, bl_top, TG)]
        for h in s.HEAD:
            G.panel("body", C, h, seam=s.near("roof"), gap=.005)
        ur = np.unique(np.r_[np.linspace(0, UA, 16), np.linspace(UA, UBL, 60), np.linspace(UBL, U, 16)])
        rr = cab.raw(ur, np.full(len(ur), TG))[:, [0, 2]]; rr[0, 0] = rr[-1, 0] = 0
        s.ROOF = poly(rr)
        s.LINES["r0"], s.LINES["r1"] = rr[ur <= UA + 1e-9], rr[ur >= UBL - 1e-9]
        G.panel("body", s.RF.cut, s.ROOF, seam=s.near("r0", "r1"), gap=.005)
        s.glaze(s.C, WS, frit); s.glaze(s.C, BL, frit)
        if side_glass:
            s.glaze(s.C, DLO, 0)
        s.WS, s.BL, s.DLO, s.FRAME = WS, BL, DLO, FR
        for z, w, lean, mat in pillars:
            a = float(s.cz(z))
            s.C.over(DLO.intersection(poly([(a, 0), (a + w, 0), (a + w - lean * 2, 2), (a - lean * 2, 2)])), mat)
        s.log("glass house")

    def glaze(s, skin, region, frit=.022, seal=.009, node="body", mat="Glass", rim="Trim"):
        """rubber, black printed edge (Gloss: GlassDark would be turned into see-through glass by the renderer), pane"""
        a, b = skin.cut.inset(region, seal), None
        s.G.panel(node, skin.cut, region.difference(a), rim, gap=0, bevel=.0015, flange=.010, skirt=0, depth=-.0005, open_=True)
        if frit:
            b = skin.cut.inset(a, frit)
            s.G.panel(node, skin.cut, a.difference(b), "Gloss", gap=0, bevel=0, flange=0, depth=.003)
        s.G.panel(node, skin.cut, b or a, mat, gap=0, bevel=0, flange=0, depth=.003)

    # ── openings ────────────────────────────────────────────────────────────
    def honeycomb(s, node, skin, region, pitch=.070, w=.0040, back=.030, depth=.012, mat="Gloss", grow=0.0):
        s.G.add(node, mat, bars(hexgrid(skin.xy(region).buffer(grow), pitch), lambda q: skin.zf(q) + back, w, depth))

    def blades(s, node, skin, u1, t0, t1, at=(.22, .50, .78), back=.016, mat="Gloss", h=.007, depth=.030):
        """horizontal grille bars between t0 and t1 from the centre to u1"""
        u = np.linspace(0, u1 - .006, 9)
        lo, hi = skin.shell.raw(u, np.full(9, t0)), skin.shell.raw(u, np.full(9, t1))
        for k in at:
            p = lo * (1 - k) + hi * k; p[0, 0] = 0; p[:, 2] += back
            s.G.add(node, mat, facing(sweep(p, [(depth, h * .57), (.004, h), (0, h * .43), (0, -h * .43), (.004, -h), (depth, -h * .57)], np.tile([0, 1., 0], (9, 1)), angle=50), (0, 0, -1)))

    def intercooler(s, x=.43, y0=.250, y1=.430, z=-2.055, n=7):
        for y in np.linspace(y0, y1, n):
            s.G.add("body", "Chrome", box((x / 2, y, z), (x, .0095, .030), 0))
        s.G.add("body", "Grille", box((x / 2, (y0 + y1) / 2, z + .015), (x, y1 - y0 + .02, .030), 0))
        s.G.add("body", "Chrome", box((x + .022, (y0 + y1) / 2, z + .005), (.046, y1 - y0 + .025, .055), .010))

    def splitter(s, node, skin, out=None, u1=None, mat="Trim", **k):
        """blade under the nose (stock: size from the stance)"""
        from .tuning import edge_blade
        s.G.add(node, mat, edge_blade(skin, 0, u1 or s.uF - .42, out or s.S.st["splitter"], **k))

    # ── lamps ───────────────────────────────────────────────────────────────
    def brow(s, node, skin, u0, u1, t_top, inner=None, outer=.35, mat="Gloss", t_len=.082):
        """dark band over the lamps that gets thicker towards the grille: gives any lamp the scowl. u0, u1 ends, t_top(u) upper edge,
        inner: thickness there in metres (stance), outer: share left at the outer end; t_len: metres per unit of t at the nose"""
        u = np.linspace(u0, u1, 24); w = np.linspace(0, 1, 24)
        th = (inner or s.S.st["brow"]) / t_len * (outer + (1 - outer) * (1 - w) ** 1.3)
        t = np.array([t_top(q) for q in u]) if callable(t_top) else np.full(24, float(t_top))
        skin.ribbon(node, np.stack([u, t], 1), np.stack([u, t - th], 1), .0035, mat)

    def projector(s, node, skin, x, y, r=.022, back=.040, bezel=1.0):
        c = np.array([x, y, float(skin.zf([[x, y]])[0]) + back])
        for k, l in projector(c, r, (.06, 0, -1)).items():
            s.G.add(node, k, join(l))
        if bezel:
            s.G.add(node, "Chrome", bowl(c + [0, 0, .006], r * 2.03 * bezel, .034, (.06, 0, -1), 22, .8))

    def round_lamp(s, node, skin, x, y, r, back=.03, emit="HeadlightEmit", glass="HeadlightGlass"):
        """classic round lamp: chrome bowl, bulb, domed lens and ring"""
        c = np.array([x, y, float(skin.zf([[x, y]])[0]) + back])
        A = s.G.add
        A(node, "Chrome", bowl(c, r, r * .62, (0, 0, -1), 24, .2))
        A(node, emit, dome(c + [0, 0, r * .45], r * .34, r * .30, (0, 0, -1), 14, 3, .01))
        A(node, "Chrome", revolve([(r * 1.10, .012), (r * 1.10, -.004), (r * 1.04, -.008), (r * .98, -.003), (r * .97, .004)], 28, axis=(0, 0, 1), center=c))
        A(node, glass, dome(c, r * .98, r * .16, (0, 0, -1), 20, 3, .0))

    def square_tail(s, node, skin, x, y, h, core="TailEmit", r=.024):
        """nested soft-square light ring with a chrome funnel and a lit core"""
        c = np.array([x, y]); z = skin.zr; A = s.G.add
        q, _ = ring_lamp(c, h, r, z, [(0, -.055), (0, -.013), (.002, -.010), (.0135, -.010), (.0155, -.013), (.0155, -.030)]); A(node, "TailEmit", q)
        q, _ = ring_lamp(c, h + .006, r + .004, z, [(0, -.055), (0, -.019), (.002, -.017), (.005, -.017), (.006, -.020)]); A(node, "Chrome", q)
        q, _ = ring_lamp(c, h - .0155, r / 2, z, [(0, -.016), (.004, -.018), (.024, -.044)]); A(node, "Chrome", q)
        k = h * .38
        q, w = ring_lamp(c, k, k * .34, z, [(0, -.050), (0, -.034), (.003, -.031), (k * .5, -.029)]); A(node, core, join([q, facing(disc_fan(w[-1]), (0, 0, 1))]))

    def light_bar(s, node, skin, region, mat="TailEmit", back=.012, bevel=.004):
        """flat lit plate below the lens, any outline (bar lamps, amber segments)"""
        s.G.panel(node, skin.cut, region, mat, gap=0, bevel=bevel, flange=.014, skirt=0, depth=back, open_=True)

    def lights(s, head, tail):
        """empties for light cones and flares: (x, y) on the skin"""
        for sx, n in ((-1, "L"), (1, "R")):
            s.G.full.empty(f"headlight_{n}", (sx * head[0], head[1], float(s.B.zf([head])[0]) - .01))
            s.G.full.empty(f"taillight_{n}", (sx * tail[0], tail[1], float(s.B.zr([tail])[0]) + .01))

    # ── furniture ───────────────────────────────────────────────────────────
    def handle(s, z0, z1, y, h=.026, skin=None):
        """flush flap in a pocket. -> region to cut out of the door"""
        k = skin or s.B
        s.CUP = k.side([(z0, y - h, .016), (z1, y - h + .002, .016), (z1, y + h, .016), (z0, y + h - .002, .016)], 5, .02)
        k.opening("body", s.CUP, (-.012, 0, 0), "Paint", "Paint", start=.010)
        q = k.shell.inv(np.stack([np.linspace(z0 + .007, z1 - .007, 9), np.full(9, y)], 1), "side"); p, _, _, n = k.cut.frame(q)
        w = np.linspace(-1, 1, 9); sec = rect_sec(h * .48, .005, .003)
        s.G.add("body", "Paint", loft([p[i] + n[i] * (-.004 - .008 * abs(w[i]) ** 8) + sec[:, :1] * np.array([0, 1., 0]) * (1 - .25 * abs(w[i]) ** 6) + sec[:, 1:2] * n[i] for i in range(9)], angle=40))
        return s.CUP

    def door_handle(s, kind, z0, z1, y, **k):
        """flush: flap in a pocket, flap: paddle level with the door over a dark finger slot, pull: bar standing off the door, none
        -> region to cut out of the door (empty for pull and none)"""
        if kind == "flush":
            return s.handle(z0, z1, y, **k)
        if kind == "flap":
            h = k.get("h", .019); sk = k.get("skin") or s.B
            R_ = sk.side([(z0, y - h, .006), (z1, y - h, .006), (z1, y + h, .006), (z0, y + h, .006)], 3, .03)
            sl = sk.side([(z0 + .006, y - h - .016, .005), (z1 - .035, y - h - .016, .005), (z1 - .022, y - h - .004, .003), (z0 + .006, y - h - .004, .003)], 3, .03)
            sk.panel("body", R_); sk.over(sl, "Gloss")
            return R_
        if kind == "pull":
            s.pull_handle(z0, z1, y, **k)
        return Polygon()

    def intakes(s, skin, n, y0=.214, y1=.436, half=.535, corner=(.585, .790), lean=.065):
        """front openings -> (mouth or None, [corner ducts]). n: 0 closed nose, 1 one mouth, 2 two corner ducts only, 3 mouth and corner ducts"""
        M = skin.front([(0, y0), (half, y0, .025), (half - lean, y1, .03), (0, y1)]) if n in (1, 3) else None
        a, b = corner
        return M, [skin.front([(a + .022, y0 + .012, .015), (b, y0 + .024, .02), (b, y1 + .030, .03), (a - lean, y1 + .034, .015)])] if n >= 2 else []

    def pull_handle(s, z0, z1, y, mat="Chrome", h=.011):
        """bar handle standing off the door"""
        q = s.body.inv(np.stack([np.linspace(z0, z1, 11), np.full(11, y)], 1), "side"); p, _, _, n = s.B.cut.frame(q)
        w = np.abs(np.linspace(-1, 1, 11)); lift = .026 * (1 - w ** 6) - .004; sec = rect_sec(h, .005, .004)
        s.G.add("body", mat, loft([p[i] + n[i] * lift[i] + sec[:, :1] * np.array([0, 1., 0]) + sec[:, 1:2] * n[i] for i in range(11)], angle=40))

    def on_ws(s, x, dy):
        """point on the windscreen at x, dy above the cowl"""
        r = float(s.cab.raw(np.array([.62]), np.array([.4]))[0, 0])
        u = np.array([min(abs(x) / r * .62, .70)])
        p = s.cab.raw(u, s.cab.t_over(u, s.S.top, dy))[0]; p[0] = x
        return p

    def wipers(s, runs=((-.60, -.06, -.02), (-.02, .52, .56)), y=(.020, .050), mat="Trim"):
        """runs (x0, x1, x of the pivot)"""
        n = s.cab.J(np.array([.2]), np.array([.6]))[2][0]; n[0] = 0; n = unit(n)
        for x0, x1, xp in runs:
            f = lambda t, a=x0, b=x1: s.on_ws(a + (b - a) * t, y[0] + (y[1] - y[0]) * t)
            piv = s.on_ws(xp, -.004) + n * .004; piv[2] -= .035; piv[1] += .012
            s.G.add("body", mat, wiper(f, None, piv, n), sym=False)

    def mirrors(s, c, foot, kind="wedge", **k):
        s.G.put("body", mirror(kind, c, foot, **k))

    def plate_front(s, node, skin, y=.508, w=.34, h=.072):
        from neon.parts import plate
        z = min(skin.zf([[x, y + d] for x in (0, w / 2) for d in (-h / 2 + .003, h / 2 - .003)])) - .004
        for k, m in plate((0, 0, 0), 0, w, h).items():
            s.G.add(node, k, m.transform(np.diag([-1., 1, -1]), (0, y, z)), sym=False)

    def plate_rear(s, node, skin, region, y, w=.50, h=.108, back=.012, mat="Paint"):
        from neon.parts import plate
        Q = skin.opening(node, region, (0, 0, -back), mat, mat, flat=True)
        z = float(Q[:, 2].min())
        s.G.put(node, plate((0, y, z + .008), 0, w, h), sym=False)
        s.G.full.empty("plate_R", (0, y, z + .016))

    def exhausts(s, node, x, y, z, r=.052, empties=True, **k):
        s.G.put(node, tip((x, y, z), r, **k))
        if empties:
            for sx, n in ((-1, "L"), (1, "R")):
                s.G.full.empty(f"exhaust_{n}", (sx * x, y, z + .02))

    # ── below and inside ────────────────────────────────────────────────────
    def wheelhouses(s, xi=.50, grow=.045):
        def xo(z, y):
            q = s.body.inv(np.stack([z, np.maximum(y, .165)], 1), "side")
            return s.body.raw(q[:, 0], q[:, 1])[:, 0] - .013
        for zc in (s.S.ZF, s.S.ZR):
            s.G.add("body", "Underbody", wheel_house(zc, s.S.R, s.S.RA + .001, xi, xo, a0=-.50, grow=grow))

    def floor(s, y=.150, front=None, rear=None, up=.22, x=.80):
        S = s.S; r = S.RA + .02
        zf, zr = front or S.rings[0].c[0][1] - .05, rear or S.rings[0].c[1][1] + .02
        n0, n1 = float(S.rings[0].nose(0)) + .07, float(S.rings[0].tail(0)) - .075
        f = [(0, n0), (x - .14, n0 + .03), (x - .04, zf), (x - .04, S.ZF - r), (.50, S.ZF - r), (.50, S.ZF + r), (x, S.ZF + r), (x, S.ZR - r), (.50, S.ZR - r), (.50, S.ZR + r), (x - .02, S.ZR + r), (x - .10, n1 - .04), (0, n1)]
        f = np.array([[a, y + max(0, b - 1.7) * up, b] for a, b in dens(np.array(f, float), .4)])
        s.G.add("body", "Underbody", fill_loop(f, (0, -1, 0), (0, 2)))
        s.G.add("body", "Trim", tube([(.0, y + .025, -.6), (.0, y + .025, .9), (.25, y + .05, 1.3), (.40, y + .11, 1.75)], .035, 8), sym=False)

    def cabin(s, dash=(-.40, .850), half=.690, seat=.20, floor=.17, rear=.93, scale=.92, head=None):
        """dash (z, y) rear edge of the dash top, seat z, rear z of the rear bench or None"""
        name = lambda k: "Gloss" if k == "GlassDark" else k
        interior.cabin(lambda k, m: s.G.add("body", name(k), m, sym=False), dash[0], dash[1], half, seat, floor, rear=rear, scale=scale)
        s.G.full.empty("driver_head", head or (-.36 * scale - .02, floor + .905, seat + .16))

    def lining(s, cut, region, dep, us, rw):
        for g in polys(region):
            L_ = cut.refine(np.array(g.exterior.coords)[:-1], .12)
            H = [cut.refine(np.array(r.coords)[:-1], .12) for r in g.interiors]
            s.G.add("body", "Interior", cut.skin([L_, *H], us, rw, depth=dep, feats=False).flip())

    def linings(s, z0=-.75, z1=1.0):
        """paint and glass are one-sided: everything that can be seen through a window needs a skin behind it"""
        s.lining(s.C.cut, s.FRAME, .022, np.linspace(.7, s.cab.U, 24), np.r_[0, .5, 1, 1.5, 2, 2.3, 2.6, 3])
        card = unary_union([*s.DOORS, s.QUART.difference(s.arches), s.WING]).intersection(rect(s.uz(z0), s.uz(z1), 2.9, 9)).difference(s.arches)
        s.lining(s.B.cut, card, .035, np.linspace(1, 5, 14), np.r_[3, 4.5, 5.9, 6.5, 7, 7.5, 8, 8.3, 8.6, 8.9])
        b = s.ROOF.bounds
        s.lining(s.RF.cut, s.ROOF, .020, np.linspace(0, .6, 5), np.linspace(b[1], b[3], 7))
        for h in s.HEAD:
            s.lining(s.C.cut, h, .020, np.linspace(0, s.cab.U, 24), np.r_[2, 2.5, 3])

    # ── variants ────────────────────────────────────────────────────────────
    def variant(s, fn, centre=False):
        """Skin of the body pushed about by fn(P, u, t, inn) -> P; must leave the shut lines of its part where they are"""
        base = s.BC if centre else s.B
        sh = base.shell.displaced(fn)
        c = Cutter.__new__(Cutter); c.__dict__.update(base.cut.__dict__); c.sh, c.feats = sh, list(base.cut.feats)
        return Skin(s, sh, c)

    # ── export ──────────────────────────────────────────────────────────────
    def finish(s, raw=False, limit=78500, ao_floor=()):
        """raw: unreduced file for the previews. limit: triangles incl. all parts before the wheels"""
        from neon import finish
        from .kit import lod
        from . import panel_built
        S, G = s.S, s.G
        if not raw and s.id not in panel_built():
            sys.exit(f"{s.id} is not released: set INSTALLED = True in panel/cars/{s.id}/build.py to replace the car in public/assets/cars")
        if not raw:
            G.reduce(limit)
        A = G.asset()
        for slot, n in SLOTS.items():
            for i in range(n):
                A.nodes.setdefault(f"part_{slot}_{i}", {})
        for w, sx, z, x in (("FL", -1, S.ZF, 0), ("FR", 1, S.ZF, 0), ("RL", -1, S.ZR, 1), ("RR", 1, S.ZR, 1)):
            A.empty("wheel_" + w, (sx * S.TRACK[x], S.R, z), {"radius": S.R, "width": S.TYRE})
        A.extras.setdefault("part_wide_1", {"trackOffset": 0, "trackOffsetRear": 0, "tireScale": 1.0})
        print({n: A.tris(n) for n in A.nodes if A.tris(n)}, A.tris())
        A.nq, A.grid = 32, 2.0 ** -13; agree(A)
        if raw:
            A.write(f"{os.environ['NEON_SCRATCH']}/raw/{s.id}.glb")
        else:
            finish.bake_ao(A, finish.wheel_proxies(A))
            # light bounces into the openings: the baked occlusion alone makes mesh and intercooler vanish
            for n, k, lo in ao_floor:
                for m in A.nodes[n].get(k, []):
                    m.ao = lo + (1 - lo) * np.asarray(m.ao)
            base = finish.lod
            finish.lod = lambda A_: lod(A_, base)
            finish.export(A, s.id, {"copyright": "NEON 402 original design; seat and steering wheel adapted from 'Car Concept' (Eric Chadwick / DGG, Khronos, CC-BY 4.0)", "extras": {"carId": s.id, "builder": "panel"}})
            finish.lod = base
        s.log("done")
