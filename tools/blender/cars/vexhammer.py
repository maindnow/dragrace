"""vexhammer – wide modern retro muscle coupe: slab sides, dark grille band with halo lamps with twin light blades, segmented tail loop"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.std import *

ZF, ZR = -1.475, 1.475


class Shape(Body):
    plan = C([(-2.50, .885), (-2.1, .928), (-1.7, .945), (-1.475, .948), (-.7, .934), (.3, .936), (.9, .952), (1.475, .965), (2.0, .950), (2.60, .885)], .12)
    waist = C([(-2.2, .72), (-1.3, .74), (0, .75), (1.0, .79), (1.6, .82), (2.5, .84)], .15)
    sect = C([(-.64, -.100), (-.48, -.048), (-.28, -.012), (-.08, 0), (.04, 0), (.16, -.010), (.26, -.040), (.38, -.10)], .03)
    top = C([(-2.55, .850), (-2.2, .892), (-1.7, .930), (-1.3, .955), (-.9, .980), (-.6, .995), (.4, 1.00), (1.1, 1.035), (1.6, 1.075), (2.1, 1.080), (2.65, 1.055)], .09)
    crown = C([(-2.4, .020), (-1.2, .025), (0, .025), (1.8, .02), (2.6, .03)], .1)
    r_sh = C([(-2.4, .040), (-1.3, .042), (0, .042), (1.5, .048), (2.6, .040)], .1)
    nose = C([(.12, -2.28), (.20, -2.345), (.30, -2.390), (.42, -2.405), (.56, -2.402), (.66, -2.392), (.80, -2.412), (.86, -2.405), (.90, -2.375), (.98, -2.26)], .016)
    nosebow = C([(0, 0), (.4, .014), (.65, .042), (.86, .105), (.98, .20)], .05)
    tail = C([(.12, 2.42), (.22, 2.495), (.36, 2.555), (.56, 2.572), (.68, 2.552), (.78, 2.548), (.94, 2.566), (1.02, 2.575), (1.10, 2.555)], .014)
    tailbow = C([(0, 0), (.45, .012), (.75, .045), (.95, .125)], .05)
    rocker = K(.175)
    r_corner = .085; r_rock = .05
    ws = (-.74, .995, 31, .15); wsconv = .10
    bl = (1.76, 1.085, 25, .10); blconv = .08; blL = .75
    roof = C([(-.5, 1.385), (-.05, 1.452), (.35, 1.470), (.7, 1.452), (1.1, 1.385), (1.5, 1.28)], .13)
    roofcrown = .042; r_roof = .075; r_pil = .035; r_hdr = .12; r_brow = .20; r_base = .022
    belt = C([(-.9, .972), (0, .985), (.6, .998), (1.1, 1.045), (1.8, 1.075)], .10)
    cabw = C([(-1.0, .730), (-.6, .785), (0, .812), (.7, .812), (1.2, .778), (1.8, .690)], .14)
    tumble = C([(-.1, .02), (0, 0), (.2, -.064), (.44, -.180)], .06)
    flares = ((ZF, .360, .395, .028, .11), (ZR, .360, .395, .034, .12))

    def extra_top(s, x, y, z):
        k = step(z, -2.32, -1.95) * (1 - step(z, -.95, -.78))
        hump = .026 * k * (1 - step(x, .34 + .06 * (z + 1.5), .45 + .06 * (z + 1.5)))
        return hump + .024 * step(x, .55, .85) * step(z, .5, 1.1) * (1 - step(z, 1.9, 2.5))

    def extra_side(s, x, y, z):  # long scalloped door channel
        k = step(z, -1.0, -.70) * (1 - step(z, .78, 1.02))
        w = .735
        return -.013 * k * step(y, .50, .60) * (1 - step(y, w - .012, w + .004)) + .003 * k * ridge(y - w - .004, .005, .03)

    def cowl(s, x):
        return 1.008 - .04 * x * x

    def deckline(s, x):
        return 1.098


class F1(Shape):
    def extra_nose(s, x, y, z):
        return -.045 * (1 - step(y, .20, .34))


class F2(Shape):
    def extra_nose(s, x, y, z):
        return -.085 * (1 - step(y, .20, .42)) + .014 * bump(y, .46, .05)


class R1(Shape):
    def extra_tail(s, x, y, z):
        return .040 * (1 - step(y, .34, .52))


class Cowl(Shape):
    def extra_top(s, x, y, z):
        k = step(z, -2.10, -1.20) * (1 - step(z, -.895, -.870))
        return Shape.extra_top(s, x, y, z) + .075 * k * (1 - step(x, .32, .42))


class Vexhammer(Std):
    id = "vexhammer"; wb = 2.95; R = .360; Ra = .395; track = (0.815, 0.815); wide = (0.011, 0.045); tyre = .285; xin = .50
    body = Shape(); seat_z = .16; dash = (-.40, .975); rear_seat = 1.00; floor = .21
    bbox = ((-.03, .08, -2.75), (1.15, 1.55, 2.85))
    GR = Outline([(-.95, .650, .03), (.835, .655, .050), (.850, .800, .055), (-.95, .805, .03)])
    LO = [Outline([(-.7, .270, .02), (.56, .270, .03), (.60, .450, .03), (-.7, .455, .02)]),
          Outline([(-.7, .235, .02), (.58, .235, .03), (.62, .460, .03), (-.7, .465, .02)]),
          Outline([(-.7, .205, .02), (.66, .205, .03), (.66, .500, .04), (-.7, .505, .02)])]
    TB = Outline([(.060, .815, .03), (.840, .815, .045), (.850, .935, .050), (.060, .935, .03)])
    LAMPS = [(.735, .728, .062)]

    def design(s, sh):
        b, X, Y, Z = s.body, s.X, s.Y, s.Z
        if s.stock:
            rear = lambda z, y: (z - (1.14 - .70 * (y - 1.0) - .8 * np.maximum(y - 1.15, 0) ** 1.3)) * .82
            s.glass(sh, (.048, .038, .055), (.070, .018, .06), (.054, .050, .010, .032), rear, .026, .011, ((.590, -.16, .026),))
        if s.F:
            s.mouth(sh, s.GR, -2.15, .085, name="grille", wallm="Gloss")
            s.mouth(sh, s.LO[s.nf], -2.1, .09, name="low")
            if s.nf < 2:
                f = Outline([(.690, .345, .02), (.800, .350, .02), (.805, .425, .02), (.700, .425, .02)])
                s.mouth(sh, f, -2.0, .045, "Underbody", name="fog")
            s.panel(sh, lambda p: smax(Y(p) - .600 - .255 * (1 - step(Z(p), -2.25, -2.18)), Z(p) + 1.78, .02), "bF_", s.nF, floor=True)
        if s.stock:
            m = Outline([(-2.12, .640, .010), (-1.98, .644, .010), (-1.98, .674, .010), (-2.12, .670, .010)])
            s.recess(sh, s.sd(m), "marker", "SignalEmit", -.004, "Trim")
            m = Outline([(2.20, .660, .010), (2.34, .664, .010), (2.34, .694, .010), (2.20, .690, .010)])
            s.recess(sh, s.sd(m), "markerR", "TailEmit", -.004, "Trim")
        if s.H:
            if s.nh == 1:
                bk = Outline([(-.4, 1.012, .008), (.32, 1.012, .012), (.31, 1.076, .012), (-.4, 1.080, .008)])
                s.recess(sh, lambda p: smax(bk(X(p), Y(p)), smax(-.925 - Z(p), Z(p) + .845, .001), .001), "h_open", "Grille", .05, "Trim", ("h_paint",), node=s.nH, dir=(0, 0, -1))
            else:
                v = Outline([(.255, -1.56, .012), (.355, -1.53, .012), (.375, -1.27, .012), (.285, -1.28, .012)])
                s.recess(sh, s.tp(v, .7), "h_vent", "Grille", .024, "Trim", node=s.nH)
            g = lambda p: smax(smax(X(p) - .725 - .045 * step(Z(p), -2.2, -1.0), Z(p) + .850 - .17 * X(p) ** 2, .02), smax(-(Z(p) + 2.345 - 1.0 * b.nosebow(X(p))), .7 - Y(p), .001), .02)
            s.panel(sh, g, "h_", s.nH)
            if s.stock:
                s.cowl(sh, -.850, .17, .640)
        if s.Rr:
            pn = Outline([(-.4, .600, .015), (.290, .600, .015), (.290, .735, .015), (-.4, .735, .015)])
            s.tailhole(sh, pn, 2.3, .016, "Trim", "Paint", "plate", ("paint",))
            d = [Outline([(-.7, .10, .02), (.70, .10, .02), (.66, .330, .02), (-.7, .330, .02)]), Outline([(-.7, .08, .02), (.76, .08, .02), (.72, .400, .02), (-.7, .400, .02)])][s.nr]
            s.tailhole(sh, d, 2.1, .05, "Underbody" if not s.nr else "Carbon")
            s.panel(sh, lambda p: smax(Y(p) - .765, 1.80 - Z(p), .002), "bR_", s.nR, floor=True)
        if s.stock:
            tp = Outline([(-.95, .790, .02), (.865, .790, .055), (.875, .960, .060), (-.95, .960, .02)])
            s.recess(sh, s.fr(tp, 2.2, False), "tailpanel", "Gloss", .010, "Gloss", dir=(0, 0, -1))
            s.recess(sh, s.fr(s.TB, 2.2, False), "tb", "TailGlass", .002, "Trim", ("tailpanel",), dir=(0, 0, -1))
            sh.gap(lambda p: smax(smax(X(p) - .690, 1.815 - .1 * X(p) ** 2 - Z(p), .03), .975 - Y(p), .02), .0045, where=lambda q: q[:, 2] > 1.6)
            s.doorset(sh, C([(.18, -.67), (.5, -.69), (.98, -.675), (1.35, -.45)], .05), C([(.18, .60), (.4, .665), (.8, .735), (1.02, .725), (1.4, .64)], .05), lambda y: .612 - .16 * (y - 1), (.575, .845), .240, (.17, .046))
            q = ellipse(1.50, .935, .072)
            sh.gap(s.sd(q), .004)

    def lamps(s):
        k = s.k
        for n in range(3):
            nd = f"part_bumperF_{n}"
            for x, y, r in s.LAMPS:
                s.round_lamp(nd, x, y, r, .042, "halo", (.05, 0, -1))
                z = s.front_z(x, y) + .044
                k.add(nd, "Gloss", lamp_ring((x, y, z), r * 1.0, r * 1.16, (0, 0, -1), 28, .014, .003))
            for y in (.702, .754):
                s.bar(nd, "HeadlightEmit", [(.500, y), (.645, y)], .020, .034, n=6)
                s.bar(nd, "Chrome", [(.492, y), (.653, y)], .036, .040, n=6)
        for n in range(2):
            s.round_lamp(f"part_bumperF_{n}", .752, .387, .030, .025, "bowl")
        o = .026
        for i in range(5):
            x = .092 + i * .146
            s.bar("body", "TailEmit", [(x, .912), (x + .126, .912)], .024, .016, False, n=4)
        s.bar("body", "TailEmit", [(.530, .838), (.800, .838)], .024, .016, False, n=6)
        s.bar("body", "SignalEmit", [(.530, .875), (.780, .875)], .022, .018, False, n=6)
        s.bar("body", "TailEmit", [(.816, .846), (.822, .904)], .024, .016, False, n=5)
        s.lights((.640, .728), (.45, .875), .6675, (.60, .245), (.050, .062), (.17, .19))

    def extras(s):
        k, S = s.k, s.surf
        mid = Outline([(-.95, .650, .03), (.470, .655, .01), (.470, .800, .01), (-.95, .805, .03)])
        for n in range(3):
            nd = f"part_bumperF_{n}"
            k.add(nd, "Trim", lattice(S, mid, (0, .47, .650, .805), .035, "mesh", .034, .0032))
            k.add(nd, "Gloss", lattice(S, s.GR, (0, .85, .650, .805), .018, "bars", .1, .006))
        k.add("part_bumperF_0", "Trim", lattice(S, s.LO[0], (0, .60, .27, .455), .030, "mesh", .045, .003))
        s.wipers([(.58, -.79), (-.04, -.84)], (-80, -83), (.56, .50))
        k.put("body", mirror_unit((1.020, 1.055, -.40), .205, .125, .135, arm_to=(.835, 1.000, -.45), yaw=.14))
        k.add("body", "Paint", handle(S, .575, .845, .155))
        s.front(1, F1(), [("Trim", s.LO[1], (0, .62, .235, .465), .03, "mesh", .05, .0028)], (.122, .045, "Gloss"), z1=-1.55, y1=.92)
        s.front(2, F2(), [("Trim", s.LO[2], (0, .66, .205, .505), .02, "mesh", .06, .0028)], (.112, .080, "Carbon"), rods=(.42, .11, .20, 0), z1=-1.55, y1=.92)
        s.rear(R1(), .98, 1.5)
        k.put("part_bumperR_1", wheelie_bars(s.ze - .06, s.ze + .60, .23, .085, .26), sym=False)
        k.put("part_bumperR_1", chute(0, .500, s.rear_z(0, .50) + .05), sym=False)
        # stock: wide central bonnet scoop; 1 cowl; 2 supercharger through the bonnet
        k.put("part_hood_0", scoop(S, -1.70, -1.05, .235, .052, taper=.86), sym=False)
        s.hood(1, Cowl(), -.5); s.hood(2, s.body, -.5)
        k.put("part_hood_2", blower(S, -1.42), sym=False)
        k.add("part_skirt_1", "Gloss", blade(S, s.zf + s.Ra + .01, s.zr - s.Ra - .01, .132, .050, up_h=.075, flick=.03))
        k.add("part_spoiler_0", "Gloss", decklip(S, 2.37, lambda x: 2.540 - .09 * (x / .82) ** 2, .032, .80, over=.020), sym=False)
        k.add("part_spoiler_1", "Paint", decklip(S, 2.30, lambda x: 2.540 - .09 * (x / .82) ** 2, .095, .80, over=.040), sym=False)
        k.put("part_spoiler_2", gt_wing(S, 2.30, 1.29, 1.62, .25, foot_x=.62, foot_z=2.30, plate_h=.08, attack=7, mat="Gloss", stand="Gloss"), sym=False)
        k.put("part_spoiler_3", gt_wing(S, 2.24, 1.38, 1.60, .46, foot_x=.48, foot_z=2.28, plate_h=.29, attack=12, mat="Gloss", stand="Chrome"), sym=False)
        s.arches(.035, .075, .12)


if __name__ == "__main__":
    main(Vexhammer)
