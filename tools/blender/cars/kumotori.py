"""kumotori – boxy late-90s Japanese coupe with four leaning soft-square light loops"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.build import *

C = Curve
squ = lambda x, y, r: Outline([(x - r * 1.02, y - r * .84), (x + r * .90, y - r * .84), (x + r * 1.02, y + r * .84), (x - r * .90, y + r * .84)], r * .5)  # leaning soft square


class Shape(Body):
    ledge = (.608, .022); shelf = (.500, .415, .007); valance = (.05, .20)
    plan = C([(-2.25, .800), (-1.95, .850), (-1.33, .880), (-0.6, .866), (0.3, .866), (0.9, .876), (1.33, .888), (1.9, .872), (2.36, .825)], .12)
    waist = C([(-2.2, .72), (-1.3, .78), (0, .82), (1.4, .86), (2.3, .87)], .15)
    sect = C([(-.72, -.080), (-.52, -.030), (-.28, -.008), (-.05, 0), (.04, -.004), (.14, -.035), (.30, -.12)], .03)
    top = C([(-2.35, .700), (-2.1, .735), (-1.7, .785), (-1.33, .828), (-0.9, .890), (-0.6, .925), (0, .93), (1.2, .965), (1.6, .995), (2.0, 1.005), (2.4, 1.0)], .08)
    crown = C([(-2.3, .02), (-1.2, .035), (0, .03), (1.6, .015), (2.3, .015)], .1)
    r_sh = C([(-2.2, .035), (-1.3, .036), (0, .035), (1.6, .035), (2.3, .03)], .1)
    nose = C([(.10, -2.12), (.18, -2.185), (.27, -2.225), (.42, -2.235), (.55, -2.222), (.64, -2.198), (.72, -2.155), (.82, -2.05)], .022)
    nosebow = C([(0, 0), (.35, .018), (.6, .062), (.8, .15), (.92, .27)], .05)
    tail = C([(.10, 2.20), (.2, 2.27), (.33, 2.335), (.52, 2.345), (.60, 2.325), (.64, 2.312), (.82, 2.315), (.95, 2.30), (1.05, 2.27)], .015)
    tailbow = C([(0, 0), (.4, .012), (.7, .05), (.88, .12)], .05)
    rocker = K(.165)
    r_corner = .13; r_nose = .05; r_rock = .05
    ws = (-.80, .925, 31, .13); wsconv = .10
    bl = (1.62, .985, 34, .09); blconv = .08
    roof = C([(-.5, 1.300), (-.1, 1.342), (.3, 1.358), (.7, 1.348), (1.0, 1.322), (1.5, 1.25)], .10)
    roofcrown = .032; r_roof = .06; r_pil = .035; r_hdr = .09; r_brow = .08; r_base = .015
    belt = C([(-.9, .895), (0, .915), (.9, .945), (1.7, .985)], .1)
    cabw = C([(-1.0, .700), (-.6, .745), (0, .772), (.7, .768), (1.2, .742), (1.7, .690)], .12)
    tumble = C([(-.1, .02), (0, 0), (.2, -.058), (.42, -.150)], .05)
    flares = ((-1.3325, .335, .372, .024, .15), (1.3325, .335, .372, .028, .17))

    def extra_top(s, x, y, z):  # two soft creases on the bonnet
        k = step(z, -2.1, -1.7) * (1 - step(z, -1.0, -.75))
        return .012 * k * (1 - step(x, .30 + .05 * (z + 1.4), .46 + .05 * (z + 1.4)))

    def extra_side(s, x, y, z):  # side sill step and one light-catching crease
        yc = .345 + .02 * z
        k = step(z, -1.0, -.8) * (1 - step(z, .8, 1.0))
        return .010 * k * (1 - step(y, yc - .02, yc + .035)) + .0055 * ridge(y - s.waist(z) + .015, .006, .05)

    def cowl(s, x):
        return .940 - .02 * x * x

    def deckline(s, x):
        return 1.012


class Lip(Shape):
    """bumper 1: deeper chin with splitter shelf"""
    def extra_nose(s, x, y, z):
        return -.045 * (1 - step(y, .25, .40)) + .02 * bump(y, .33, .05)


class Show(Shape):
    """bumper 2: JDM show front, big mouth and flared corners"""
    def extra_nose(s, x, y, z):
        return -.075 * (1 - step(y, .22, .46)) - .02 * step(x, .5, .75) * (1 - step(y, .3, .5))

    def extra_side(s, x, y, z):
        w = Shape.extra_side(s, x, y, z)
        return w + .03 * (1 - step(y, .25, .5)) * (1 - step(z, -1.95, -1.75))


class RearShow(Shape):
    def extra_tail(s, x, y, z):
        return .045 * (1 - step(y, .30, .50))

    def extra_side(s, x, y, z):
        return Shape.extra_side(s, x, y, z) + .022 * (1 - step(y, .25, .5)) * step(z, 1.78, 1.98)


class Kumotori(Builder):
    id = "kumotori"; ex = (.565, .280, .052); ex_both = False; plate_f = 0.508; wb = 2.665; R = .335; Ra = .372; track = (0.762, 0.762); wide = (0.034, 0.044); tyre = .245
    body = Shape(); seat_z = .16; dash = (-.42, .905); rear_seat = .92
    HL = Outline([(.445, .696, .012), (1.0, .734, .02), (1.0, .650, .02), (.480, .622, .015)])
    TL = [(.655, .800, .088), (.435, .800, .078)]

    def panels(s, sh, var):
        b, reg = s.body, s.reg
        X = lambda p: np.abs(p[:, 0]); Y = lambda p: p[:, 1]; Z = lambda p: p[:, 2]
        stock = not var
        nf, nr, nh = var.get("bumperF", 0), var.get("bumperR", 0), var.get("hood", 0)
        front, rear = stock or nf, stock or nr
        # glass
        if stock:
            s.glazing(sh, b.g_ws(.045, .035, .0, .05), .028)
            s.glazing(sh, b.g_bl(.055, .035, .012, .05), .028)
            rq = lambda z, y: (z - (1.115 - (y - .95) * .95)) * .74
            dlo = b.g_dlo(.055, .046, .010, rq, .028)
            sh.cut(off(dlo, -.012), "seal", ["paint"])
            sh.cut(dlo, "glass", ["seal"])
            sh.cut(lambda p: np.abs(Z(p) - (.455 - .16 * (Y(p) - 1))) - .030, "pillar", ["glass"], lambda q: q[:, 0] > .4)
        # front lamps, grille
        g_hl = lambda p: smax(s.HL(X(p), Y(p)), Z(p) + 1.90 - .5 * (Y(p) - .65), .02)
        if stock or nh:
            s.recess(sh, g_hl, "lens", "HeadlightGlass", .002, "Trim")
            s.recess(sh, lambda p: smax(Outline([(-.4, .60), (.415, .60), (.390, .690), (-.4, .696)], .012)(X(p) * np.sign(p[:, 0] + 1e-9), Y(p)), Z(p) + 1.9, .001), "grille", "Grille", .05, "Gloss", dir=(0, 0, 1))
        # bumper front
        g_bf = lambda p: smax(Y(p) - .580 - .012 * step(Z(p), -2.0, -1.8), Z(p) + 1.45, .002)
        if front:
            mouth = [Outline([(-.6, .235, .03), (.60, .235, .03), (.555, .435, .035), (-.6, .435, .03)]),
                     Outline([(-.6, .220, .03), (.52, .220, .03), (.50, .450, .04), (-.6, .450, .03)]),
                     Outline([(-.6, .205, .03), (.60, .205, .05), (.50, .490, .05), (-.6, .490, .03)])][nf]
            s.mouth = getattr(s, "mouth", {}); s.mouth[nf] = mouth
            s.recess(sh, lambda p: smax(mouth(X(p), Y(p)), Z(p) + 1.9, .001), f"bF_mouth", "Grille", .09, "Trim", node=f"part_bumperF_{nf}", dir=(0, 0, 1))
            duct = [Outline([(.665, .27, .02), (.80, .28, .02), (.80, .40, .02), (.64, .415, .02)]),
                    Outline([(.58, .23, .02), (.82, .24, .03), (.80, .41, .03), (.565, .42, .02)]),
                    Outline([(.665, .22, .03), (.86, .25, .03), (.86, .46, .03), (.60, .48, .03)])][nf]
            s.recess(sh, lambda p: smax(duct(X(p), Y(p)), Z(p) + 1.8, .001), "bF_duct", "Underbody", .06, "Trim" if nf < 2 else "Carbon", node=f"part_bumperF_{nf}", dir=(0, 0, 1))
        if stock or nf:
            sh.gap(g_bf, .0045, name="bF_gap"); sh.cut(g_bf, "bF_paint", ["paint"])
            reg["bF_gap"] = R_("Underbody", .010, wall="Underbody", node=f"part_bumperF_{nf}")
            reg["bF_paint"] = R_("Paint", node=f"part_bumperF_{nf}")
            sh.cut(lambda p: smax(g_bf(p), Y(p) - b.rocker(Z(p)) - .014, .001), "bF_floor", ["floor"])
            reg["bF_floor"] = R_("Underbody", node=f"part_bumperF_{nf}")
            sh.cut(g_bf, "bF_sill", ["sill"])
            reg["bF_sill"] = R_("Trim", node=f"part_bumperF_{nf}")
        # bonnet
        g_hood = lambda p: smax(smax(X(p) - (.640 + .055 * step(Z(p), -2.0, -.8)), Z(p) + .845 - .16 * X(p) ** 2, .03), smax(-(Z(p) + 2.115 - .9 * b.nosebow(X(p))), .60 - Y(p), .002), .03)
        if stock or nh:
            if nh == 2:
                for i in range(3):
                    v = Outline([(.16, -1.50 + i * .10, .012), (.40, -1.47 + i * .10, .012), (.40, -1.43 + i * .10, .012), (.16, -1.46 + i * .10, .012)])
                    s.recess(sh, lambda p, v=v: smax(v(X(p), Z(p)), .7 - Y(p), .001), "h_vent", "Grille", .03, "Carbon", node=f"part_hood_{nh}")
            sh.gap(g_hood, .0045, name="h_gap"); sh.cut(g_hood, "h_paint", ["paint"])
            reg["h_gap"] = R_("Underbody", .012, wall="Underbody", node=f"part_hood_{nh}")
            reg["h_paint"] = R_("Paint" if nh < 2 else "Carbon", node=f"part_hood_{nh}")
        # tail
        g_br = lambda p: smax(Y(p) - .615 - .02 * step(-Z(p), -2.2, -1.9), 1.50 - Z(p), .002)
        if stock:
            for i, (x, y, r) in enumerate(s.TL):
                s.recess(sh, lambda p, x=x, y=y, r=r: smax(squ(x, y, r)(X(p), Y(p)), 1.9 - Z(p), .001), f"tl_{i}", "TailGlass", .006, "Trim", dir=(0, 0, -1))
        if rear:
            pr = Outline([(-.4, .425), (.275, .425), (.275, .558), (-.4, .558)], .02)
            s.recess(sh, lambda p: smax(pr(X(p), Y(p)), 1.9 - Z(p), .001), "bR_plate", "Trim", .030, "Paint", node=f"part_bumperR_{nr}", dir=(0, 0, -1))
            dif = [Outline([(-.6, .10), (.46, .10), (.42, .265), (-.6, .265)], .02), Outline([(-.6, .08), (.66, .08), (.58, .33), (-.6, .33)], .03)][nr]
            slot = s.slots(1.9) if not nr else (lambda p: smax(Outline([(-.12, .05), (.095, .05), (.095, .345), (-.12, .345)], .05)(X(p), Y(p)), 1.9 - Z(p), .001))
            s.reflectors(sh, f"part_bumperR_{nr}")
            s.recess(sh, lambda p: smin(smax(dif(X(p), Y(p)), 1.9 - Z(p), .001), slot(p), .001), "bR_dif", "Underbody" if not nr else "Carbon", .075, "Trim", ("paint", "floor"), node=f"part_bumperR_{nr}", dir=(0, 0, -1))
            sh.gap(g_br, .0045, name="bR_gap"); sh.cut(g_br, "bR_paint", ["paint"])
            reg["bR_gap"] = R_("Underbody", .010, wall="Underbody", node=f"part_bumperR_{nr}")
            reg["bR_paint"] = R_("Paint", node=f"part_bumperR_{nr}")
            sh.cut(lambda p: smax(g_br(p), Y(p) - b.rocker(Z(p)) - .014, .001), "bR_floor", ["floor"])
            reg["bR_floor"] = R_("Underbody", node=f"part_bumperR_{nr}")
            sh.cut(g_br, "bR_sill", ["sill"])
            reg["bR_sill"] = R_("Trim", node=f"part_bumperR_{nr}")
        if stock:
            g_tr = lambda p: smin(smax(smax(X(p) - .665, 1.655 - .10 * X(p) ** 2 - Z(p), .03), .925 - Y(p), .01), smax(smax(X(p) - .325, .655 - Y(p), .02), 1.8 - Z(p), .001), .01)
            sh.gap(g_tr, .0045)
            za = C([(.15, -.60), (.4, -.635), (.7, -.665), (.95, -.60), (1.3, -.3)], .05)
            zb = C([(.15, .43), (.35, .50), (.6, .565), (.95, .555), (1.3, .50)], .05)
            g_door = lambda p: smin(smax(smax(za(Y(p)) - Z(p), Z(p) - zb(Y(p)), .03), smax(.225 - Y(p), Y(p) - b.belt(Z(p)) - .02, .002), .03), smax(off(dlo, -.030)(p), Z(p) - .50 + .16 * (Y(p) - 1), .01), .004)
            sh.gap(g_door, .0045, ("paint",), where=lambda q: q[:, 0] > .45)
            hz, hy = .40, .755
            s.recess(sh, lambda p: smax(Outline([(hz - .10, hy - .026), (hz + .085, hy - .022), (hz + .085, hy + .026), (hz - .10, hy + .022)], .022)(Z(p), Y(p)), .5 - X(p), .001), "cup", "Paint", .014, "Paint")
            sh.gap(lambda p: smax(Outline([(1.50, .74), (1.63, .74), (1.63, .87), (1.50, .87)], .03)(Z(p), Y(p)), .5 - p[:, 0], .001), .003)
            sm_ = Outline([(-1.80, .475), (-1.71, .475), (-1.71, .505), (-1.80, .505)], .012)
            s.recess(sh, lambda p: smax(sm_(Z(p), Y(p)), .5 - X(p), .001), "bF_marker", "SignalEmit", -.004, "SignalEmit", ("bF_paint",), node="part_bumperF_0")
        elif nf:
            pass

    def lamps(s):
        k, S = s.k, s.surf
        g2 = lambda x, y: s.HL(x, y)
        # bucket floor behind the lens
        lens = s.sh.is_("lens")
        n = s.sh.n
        m = Mesh(s.sh.v + [0, 0, .085], s.sh.t[lens], n).compact()
        m.v[:, 2] = np.maximum(m.v[:, 2], S.end(np.clip(m.v[:, 0], 0, .80), m.v[:, 1]) + .06)
        k.add("body", "Gloss", simplify(m.normals(), error=.002))
        from neon.mesh import boundary_edges
        e = boundary_edges(s.sh.t[lens])
        k.add("body", "Gloss", wall(s.sh.v, s.sh.v + [0, 0, .09], e))
        axis = (.10, 0, -1)
        for x, y, r, kind in ((.555, .660, .027, "p"), (.665, .670, .027, "p")):
            z = float(S.end([x], [y])[0])
            c = np.array([x, y, z + .045 + (.035 if x > .75 else 0)])
            if kind == "p":
                for q, l in projector(c, r * .95, axis).items():
                    k.add("body", q, join(l))
            elif kind == "b":
                k.add("body", "Chrome", bowl(c - [0, 0, .01], r, .05, axis))
                k.add("body", "HeadlightEmit", dome(c + [0, 0, .028], r * .42, r * .5, axis, 14, 3, .01))
                k.add("body", "Chrome", lamp_ring(c - [0, 0, .008], r * .97, r * 1.10, axis))
            else:
                k.add("body", "SignalEmit", dome(c, r, .014, axis, 16, 3, .02))
        for x, y, r in s.TL:
            k.put("body", loop_lamp(S, squ(x, y, r), ring="TailEmit" if r > .08 else "SignalEmit", core="TailEmit"))
        for sx, nme in ((-1, "L"), (1, "R")):
            k.full.empty(f"headlight_{nme}", (sx * .64, .65, float(S.end([.64], [.65])[0]) - .01))
            k.full.empty(f"taillight_{nme}", (sx * .55, .80, float(S.end([.55], [.80], front=False)[0]) + .01))

    def extras(s):
        k, S, b = s.k, s.surf, s.body
        # grilles
        k.add("body", "Gloss", lattice(S, lambda x, y: Outline([(-.4, .60), (.415, .60), (.390, .690), (-.4, .696)], .012)(x, y), (0, .42, .60, .700), .022, "bars", .021, .0035))
        k.add("part_bumperF_0", "Trim", lattice(S, s.mouth[0], (0, .60, .235, .435), .035, "egg", .034, .0035))
        # wipers, mirrors, handles
        k.add("body", "Trim", wiper(S, (.62, -.80), np.radians(-80), .56), sym=False)
        k.add("body", "Trim", wiper(S, (.02, -.86), np.radians(-83), .52), sym=False)
        k.put("body", mirror_unit((.955, .985, -.42), .20, .125, .13, arm_to=(.775, .955, -.47)))
        k.add("body", "Paint", handle(S, .392, .757, .165))
        zp = float(S.end([0.], [.49], front=False)[0])
        for n in range(2):
            k.put(f"part_bumperR_{n}", plate((0, .4915, zp - .022), 0), sym=False)
        k.full.empty("plate_R", (0, .4915, zp - .014))
        ze = float(S.end([.52], [.30], front=False)[0])
        k.put("part_bumperR_0", exhaust((.565, .280, ze + .012), .052, .16), sym=False)
        k.add("body", "Trim", box((.565, .275, ze - .24), (.20, .13, .30), .04), sym=False)
        k.full.empty("exhaust_R", (.565, .280, ze + .03)); k.full.empty("exhaust_L", (.50, .280, ze + .03))
        k.add("part_bumperR_0", "Trim", fins(S, (-.33, -.11, .11, .33), .15, .27, ze - .10, ze - .015), sym=False)
        # ── swap parts ──
        lo, hi = (-.03, .06, -2.55), (1.1, .80, -1.2)
        for n, B in ((1, Lip()), (2, Show())):
            s.variant("bumperF", n, B, "bF_", lo, hi)
            S2 = s.raw_surf(B)
            nd = f"part_bumperF_{n}"
            m = s.mouth[n]
            k.add(nd, "Trim" if n == 1 else "Gloss", lattice(S2, m, (0, .62, .20, .49), .03, "mesh", .045 if n == 1 else .05, .0028))
            sp = splitter(S2, .125 if n == 1 else .115, -1.55, .045 if n == 1 else .075, amax=1.25, th=.010, dy=.07)
            k.add(nd, "Trim" if n == 1 else "Carbon", sp, sym=False)
            if n == 2:
                k.add(nd, "Carbon", canard(S2, .30, -2.03, -1.78, .07, .07)); k.add(nd, "Carbon", canard(S2, .42, -2.02, -1.78, .055, .06))
                k.add(nd, "Chrome", tube([(.40, .125, -2.33), (.385, .30, -2.265)], .0045, 6))
        B = RearShow()
        s.variant("bumperR", 1, B, "bR_", (-.03, .06, 1.2), (1.1, .85, 2.6))
        S3 = s.raw_surf(B)
        k.add("part_bumperR_1", "Carbon", fins(S3, (-.48, -.32, -.16, .16, .32, .48), .10, .33, ze - .16, ze + .045), sym=False)
        k.put("part_bumperR_1", exhaust((.0, .265, ze + .05), .062, .16), sym=False)
        for n in (1, 2):
            s.variant("hood", n, HOODS[n](), "h_", (-.03, .55, -2.4), (.8, 1.05, -.6))
        SK = s.surf
        k.add("part_skirt_1", "Carbon", blade(SK, s.zf + s.Ra + .01, s.zr - s.Ra - .01, .125, .065, th=.010, up_h=.075, flick=.03))
        # spoilers: factory two-post wing, ducktail, street wing, drag/GT wing
        dk = 1.0
        k.put("part_spoiler_0", gt_wing(SK, 2.02, 1.155, 1.46, .20, foot_x=.60, foot_z=2.10, plate_h=.05, sweep=.03, tip_drop=.03, attack=4, mat="Paint", stand="Paint"), sym=False)
        k.add("part_spoiler_1", "Paint", decklip(SK, 2.06, lambda x: 2.275 - .10 * (x / .8) ** 2, .075, .76, over=.035), sym=False)
        k.put("part_spoiler_2", gt_wing(SK, 2.00, 1.24, 1.52, .25, foot_x=.50, foot_z=2.08, plate_h=.14, attack=8, mat="Carbon"), sym=False)
        k.put("part_spoiler_3", gt_wing(SK, 2.02, 1.42, 1.74, .30, foot_x=.42, foot_z=2.06, two=True, plate_h=.24, swan=True, attack=9), sym=False)
        for z, a0, a1 in ((s.zf, -.42, np.pi + .42), (s.zr, -.42, np.pi + .42)):
            sh, bo = flare(SK, z, s.R, s.Ra + .004, .115, .055, a0, a1, rivets=11, ymin=.17)
            k.add("part_wide_1", "Paint", sh); k.add("part_wide_1", "Chrome", bo)


class Cowl(Shape):
    """raised centre with rear-facing outlet"""
    def extra_top(s, x, y, z):
        k = step(z, -1.75, -1.25) * (1 - step(z, -.99, -.96))
        return Shape.extra_top(s, x, y, z) + .040 * k * (1 - step(x, .22, .36))


class Vent(Shape):
    pass


HOODS = {1: Cowl, 2: Vent}

if __name__ == "__main__":
    main(Kumotori)
