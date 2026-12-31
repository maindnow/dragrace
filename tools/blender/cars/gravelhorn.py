"""gravelhorn – 1970 full-size fastback muscle car: full-width grille with hidden lamps, coke-bottle hips, buttress pillars"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.build import *

C = Curve
WB = 2.97


class Shape(Body):
    shelf = (.5, .5, 0); crease = (.0, .003, .05); bonnet = (.36, .50, .004); valance = (.05, .08)
    plan = C([(-2.50, .900), (-2.1, .945), (-1.48, .965), (-.7, .938), (.15, .928), (.8, .950), (1.48, .978), (2.1, .955), (2.74, .885)], .16)
    waist = K(.60)
    sect = C([(-.50, -.110), (-.36, -.050), (-.2, -.012), (0, 0), (.12, -.008), (.22, -.028), (.32, -.060), (.45, -.12)], .04)
    top = C([(-2.55, .800), (-2.2, .828), (-1.5, .858), (-.9, .880), (-.5, .895), (.4, .90), (1.2, .915), (1.8, .935), (2.3, .930), (2.8, .905)], .10)
    crown = C([(-2.3, .015), (-1.2, .02), (0, .02), (1.8, .02), (2.6, .02)], .1)
    r_sh = C([(-2.4, .030), (-1.3, .030), (0, .035), (1.5, .040), (2.6, .035)], .1)
    nose = C([(.12, -2.30), (.22, -2.38), (.32, -2.435), (.42, -2.455), (.60, -2.462), (.74, -2.455), (.80, -2.44), (.88, -2.36)], .015)
    nosebow = C([(0, 0), (.4, .008), (.7, .028), (.9, .075), (1.0, .13)], .05)
    tail = C([(.12, 2.52), (.22, 2.60), (.34, 2.655), (.42, 2.675), (.58, 2.675), (.62, 2.668), (.80, 2.705), (.88, 2.72), (.95, 2.71)], .012)
    tailbow = C([(0, 0), (.4, .010), (.8, .045), (.95, .10)], .05)
    rocker = K(.185)
    r_corner = .055; r_rock = .06; r_nose = .03
    ws = (-.66, .895, 35, .16); wsconv = .10
    bl = (1.86, .925, 17.5, .05); blconv = .05; blL = 1.5
    roof = C([(-.4, 1.300), (0, 1.342), (.35, 1.354), (.7, 1.340), (1.1, 1.29), (1.6, 1.19)], .12)
    roofcrown = .040; r_roof = .075; r_pil = .035; r_hdr = .13; r_brow = .30; r_base = .03
    belt = C([(-.9, .87), (0, .885), (.8, .90), (1.3, .945), (1.9, .95)], .12)
    cabw = C([(-1.0, .720), (-.6, .770), (0, .800), (.7, .805), (1.3, .775), (1.9, .690)], .15)
    tumble = C([(-.1, .02), (0, 0), (.2, -.070), (.42, -.185)], .06)
    flares = ((-WB / 2, .345, .388, .010, .07), (WB / 2, .345, .388, .012, .08))
    GL = (1.36, .915, 33, .10)  # inner rear screen between the buttresses

    def inner(s, p):
        z1, y1, b, bow = s.GL
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        cb, sb = np.cos(np.radians(b)), np.sin(np.radians(b))
        return (y - y1) * cb + (z - z1 + bow * x * x) * sb

    def cabin(s, p):
        d = Body.cabin(s, p)
        x = np.abs(p[:, 0])
        w = smax(-s.inner(p), x - (.555 - .10 * step(p[:, 1], 1.0, 1.3)), .02)
        return smax(d, -w, .015)

    def extra_top(s, x, y, z):
        fender = .020 * step(x, .55, .84) * (1 - step(z, -.7, -.1)) + .030 * step(x, .60, .86) * step(z, .5, 1.3) * (1 - step(z, 2.0, 2.7))
        bulge = .022 * step(z, -2.2, -1.6) * (1 - step(x, .22 + .05 * (z + 1.5), .42 + .05 * (z + 1.5)))
        return fender + bulge * (1 - step(z, -.9, -.7))

    def extra_side(s, x, y, z):
        return .004 * ridge(y - .845, .006, .035)

    def cowl(s, x):
        return .918 - .05 * x * x

    def deckline(s, x):
        return .955


class Dam(Shape):
    def extra_nose(s, x, y, z):
        return -.05 * (1 - step(y, .22, .36))


class Street(Shape):
    """bumper 2: chrome deleted, one smooth pro-street front with deep air dam"""
    def extra_nose(s, x, y, z):
        return -.085 * (1 - step(y, .20, .40)) - .012 * bump(y, .40, .03)


class Pan(Shape):
    def extra_tail(s, x, y, z):
        return .035 * (1 - step(y, .34, .52))


class CowlHood(Shape):
    def extra_top(s, x, y, z):
        k = step(z, -2.15, -1.2) * (1 - step(z, -.835, -.812))
        return Shape.extra_top(s, x, y, z) + .070 * k * (1 - step(x, .30, .40))


class Gravelhorn(Builder):
    id = "gravelhorn"; ex = (.46, .245, .050); wb = WB; R = .345; Ra = .388; track = (.820, .830); wide = (.014, .045); tyre = .255; xin = .50
    body = Shape(); seat_z = .20; dash = (-.36, .885); rear_seat = 1.02; floor = .20
    bbox = ((-.03, .08, -2.75), (1.15, 1.5, 3.0))
    GR = Outline([(-.95, .405, .03), (.868, .405, .05), (.880, .735, .05), (-.95, .735, .03)])
    TP = Outline([(-.95, .640, .02), (.840, .640, .035), (.860, .800, .035), (-.95, .800, .02)])
    TB = [Outline([(.10, .742, .01), (.80, .742, .016), (.805, .782, .016), (.10, .782, .01)]), Outline([(.10, .660, .01), (.79, .660, .016), (.795, .700, .016), (.10, .700, .01)])]
    LAMPS = [(.52, .572), (.715, .572)]

    def __init__(s, fast=False):
        super().__init__(fast)
        s.reg["seal"] = R_("Chrome", -.003, wall="Chrome")

    def panels(s, sh, var):
        b, reg = s.body, s.reg
        X, Y, Z = s.X, s.Y, s.Z
        stock = not var
        nf, nr, nh = var.get("bumperF", 0), var.get("bumperR", 0), var.get("hood", 0)
        if stock:
            s.glazing(sh, b.g_ws(.045, .035, .0, .05), .022, seal=.014)
            gi = lambda p: smax(smax(smax(X(p) - .512 + .10 * step(Y(p), 1.0, 1.3), Y(p) - 1.262, .04), b.deckline(0) - Y(p), .02), np.abs(b.inner(p)) - .02, .001)
            s.glazing(sh, gi, .02, seal=.012)
            rq = lambda z, y: (z - (.93 - .20 * (y - .9) - 1.2 * np.maximum(y - 1.02, 0) ** 1.5)) * .9
            s.dlo = b.g_dlo(.052, .050, .012, rq, .035)
            s.glazing(sh, s.dlo, 0, seal=.013)
        nF, nR = f"part_bumperF_{nf}", f"part_bumperR_{nr}"
        if stock or nf:
            s.recess(sh, s.fr(s.GR, -2.2), "bF_grille", "Grille", .115, "Trim", node=nF, dir=(0, 0, 1))
            slot = Outline([(.30, .235, .01), (.62, .240, .01), (.62, .285, .01), (.30, .285, .01)])
            air = Outline([(-.7, .215, .02), (.58, .215, .02), (.54, .345, .03), (-.7, .345, .02)])
            s.recess(sh, s.fr(slot if nf == 0 else air, -2.2), "bF_slot", "Underbody", .06, "Trim", node=nF, dir=(0, 0, 1))
            if nf == 0:
                turn = Outline([(.70, .250, .012), (.83, .250, .012), (.83, .300, .012), (.70, .300, .012)])
                s.recess(sh, s.fr(turn, -2.1), "bF_turn", "SignalEmit", .004, "Chrome", node=nF, dir=(0, 0, 1))
            if nf < 2:  # loop bumper around the grille
                band = lambda p: smax(off(s.fr(s.GR, -2.2), -.040)(p), Z(p) + 2.33, .001)
                s.recess(sh, band, "bF_loop", "Chrome" if nf == 0 else "Gloss", -.016, "Chrome" if nf == 0 else "Gloss", node=nF)
        g_bf = lambda p: smax(Y(p) - .335 - .455 * (1 - step(Z(p), -2.325, -2.275)), Z(p) + 1.62, .02)
        if stock or nf:
            s.panel(sh, g_bf, "bF_", nF, floor=True)
        g_hood = lambda p: smax(smax(X(p) - .735 - .03 * step(Z(p), -2.0, -.8), Z(p) + .800 - .19 * X(p) ** 2, .02), smax(-(Z(p) + 2.375 - b.nosebow(X(p))), .6 - Y(p), .001), .02)
        if stock or nh:
            s.panel(sh, g_hood, "h_", f"part_hood_{nh}")
            if stock:
                s.cowl(sh, -.800, .19, .64)
            if nh == 1:
                back = Outline([(-.4, .905, .008), (.30, .905, .012), (.29, .948, .012), (-.4, .948, .008)])
                s.recess(sh, lambda p: smax(back(X(p), Y(p)), smax(-.86 - Z(p), Z(p) + .79, .001), .001), "h_open", "Grille", .05, "Trim", ("h_paint",), node="part_hood_1", dir=(0, 0, -1))
        if stock or nr:
            s.recess(sh, s.fr(s.TP, 2.4, False), "tailpanel", "Gloss", .030, "Chrome", dir=(0, 0, -1))
            chrome = lambda p: smax(np.abs(Y(p) - .505) - .062, 1.95 - Z(p), .02)
            if nr == 0:
                s.recess(sh, chrome, "bR_bar", "Chrome", -.022, "Chrome", node=nR)
            pn = Outline([(-.4, .285, .015), (.275, .285, .015), (.275, .415, .015), (-.4, .415, .015)])
            s.recess(sh, s.fr(pn, 2.3, False), "bR_plate", "Trim", .015, "Paint", node=nR, dir=(0, 0, -1))
            s.recess(sh, s.slots(2.3), "bR_t", "Underbody", .08, "Trim", ("paint", "floor"), node=nR, dir=(0, 0, -1))
            s.panel(sh, lambda p: smax(Y(p) - .590, 1.60 - Z(p), .002), "bR_", nR, floor=True)
        if stock:
            for i, o in enumerate(s.TB):
                s.recess(sh, s.fr(o, 2.4, False), f"tb_{i}", "TailGlass", .018, "Trim", ("tailpanel",), dir=(0, 0, -1))
            g_tr = lambda p: smax(smax(X(p) - .70, 1.90 - Z(p), .03), .835 - Y(p), .02)
            sh.gap(g_tr, .0045, where=lambda q: q[:, 2] > 1.7)
            za = C([(.2, -.62), (.5, -.62), (.9, -.60), (1.3, -.5)], .05)
            zb = C([(.2, .60), (.45, .66), (.9, .70), (1.3, .70)], .05)
            s.door(sh, za, zb, None, None, .235)
            s.cup(sh, .55, .775, .13, .034, "Chrome", .006)
            cap = Outline([(0, 0), (1, 0), (0, 1)]); cap.p = ellipse(1.35, .86, .001).p
            sm0 = Outline([(-2.12, .600, .01), (-2.00, .600, .01), (-2.00, .632, .01), (-2.12, .632, .01)])
            s.recess(sh, s.sd(sm0), "marker", "SignalEmit", -.004, "Chrome")
            sm1 = Outline([(2.18, .640, .01), (2.30, .640, .01), (2.30, .672, .01), (2.18, .672, .01)])
            s.recess(sh, s.sd(sm1), "markerR", "TailEmit", -.004, "Chrome")

    def lamps(s):
        k = s.k
        for nf in range(3):
            nd = f"part_bumperF_{nf}"
            for x, y in s.LAMPS:
                z = s.front_z(x, y) + .055
                k.add(nd, "Chrome", bowl((x, y, z), .062, .040))
                k.add(nd, "Chrome", lamp_ring((x, y, z), .061, .072, (0, 0, -1), 28, .010, .003))
                k.add(nd, "HeadlightEmit", dome((x, y, z + .030), .024, .020, rings=3, rim=.01))
                k.add(nd, "HeadlightGlass", dome((x, y, z - .004), .062, .010))
        for o, (y0, y1) in zip(s.TB, ((.742, .782), (.660, .700))):
            for x0 in np.arange(5) * .136 + .115:  # five light blocks per row
                xs = np.linspace(x0, x0 + .118, 4)
                z = fill(s.surf.end(xs, np.full(4, (y0 + y1) / 2), front=False)) - .027
                m = grid(np.stack([np.stack([xs, np.full(4, q), z - e], 1) for q, e in ((y0 + .006, .006), ((y0 + y1) / 2, 0), (y1 - .006, .006))]))
                k.add("body", "TailEmit", m if m.n[:, 2].sum() > 0 else m.flip())
        s.zp = s.rear_z(0, .35) - .012
        s.empties((.62, .572), (.45, .76), (0, .350, s.zp + .008), (.46, .245, s.rear_z(.46, .29) + .03))

    def extras(s):
        k, S, b = s.k, s.surf, s.body
        for nf in range(3):
            nd = f"part_bumperF_{nf}"
            box_ = (0, .88, .405, .735)
            k.add(nd, "Gloss", lattice(S, s.GR, box_, .040, "mesh", .058, .0036, .02))
            xs = np.linspace(0, .84, 9)
            z = fill(S.end(xs, np.full(9, .572))) + .030
            k.add(nd, "Chrome", grid(np.stack([np.stack([xs, np.full(9, .572 + q), z + e], 1) for q, e in ((-.009, .010), (-.006, 0), (.006, 0), (.009, .010))], 1), angle=30, flip=True))
        k.add("body", "Chrome", wiper(S, (.52, -.70), np.radians(-82), .46), sym=False)
        k.add("body", "Chrome", wiper(S, (-.02, -.74), np.radians(-85), .46), sym=False)
        k.put("body", mirror_unit((.965, .955, -.36), .145, .092, .11, body="Chrome", arm_to=(.850, .880, -.40)))
        k.add("body", "Chrome", handle(S, .55, .775, .12))
        SP = s.raw_surf(Pan())
        for n in range(2):
            k.put(f"part_bumperR_{n}", plate((0, .350, s.zp if n == 0 else s.rear_z(0, .35, SP) - .012), 0), sym=False)
        ze = s.rear_z(.46, .29)
        for n in range(2):
            k.put(f"part_bumperR_{n}", exhaust((.46, .245, ze + .012 + .025 * n), .036 if n == 0 else .05, .18))
        lo, hi = (-.03, .06, -2.75), (1.15, .95, -1.35)
        for n, B in ((1, Dam()), (2, Street())):
            s.variant("bumperF", n, B, "bF_", lo, hi)
            S2 = s.raw_surf(B)
            k.add(f"part_bumperF_{n}", "Trim" if n == 1 else "Carbon", splitter(S2, .135, -1.7, .035 if n == 1 else .06, amax=1.2, dy=.07), sym=False)
            k.add(f"part_bumperF_{n}", "Trim", lattice(S2, Outline([(-.7, .215, .02), (.58, .215, .02), (.54, .345, .03), (-.7, .345, .02)]), (0, .58, .215, .345), .02, "mesh", .045, .0028))
        s.variant("bumperR", 1, Pan(), "bR_", (-.03, .06, 1.4), (1.15, .9, 2.95))
        k.put("part_bumperR_1", wheelie_bars(ze - .05, ze + .62), sym=False)
        k.put("part_bumperR_1", chute(.42, .375, s.rear_z(.42, .375, SP) + .05), sym=False)
        s.variant("hood", 1, CowlHood(), "h_", (-.03, .55, -2.6), (.95, 1.12, -.55))
        s.variant("hood", 2, b, "h_", (-.03, .55, -2.6), (.95, 1.12, -.55))
        k.put("part_hood_2", blower(S, -1.42), sym=False)
        k.add("part_skirt_1", "Gloss", blade(S, s.zf + s.Ra + .01, s.zr - s.Ra - .01, .150, .04, up_h=.07))
        k.add("part_spoiler_1", "Paint", decklip(S, 2.44, lambda x: 2.66 - .06 * (x / .85) ** 2, .070, .83, over=.03), sym=False)
        k.put("part_spoiler_2", gt_wing(S, 2.36, 1.16, 1.70, .22, foot_x=.66, foot_z=2.46, plate_h=.03, attack=7, mat="Paint", stand="Paint", sweep=.02), sym=False)
        k.put("part_spoiler_3", gt_wing(S, 2.34, 1.20, 1.62, .42, foot_x=.50, foot_z=2.42, plate_h=.26, attack=12, mat="Gloss", stand="Chrome"), sym=False)
        for z in (s.zf, s.zr):
            sh, bo = flare(S, z, s.R, s.Ra + .004, .13, .035 if z < 0 else .075, -.42, np.pi + .42, ymin=.19)
            k.add("part_wide_1", "Paint", sh)


if __name__ == "__main__":
    main(Gravelhorn)
