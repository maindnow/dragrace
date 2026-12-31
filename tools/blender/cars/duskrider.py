"""duskrider – modern American pony-car fastback: long bonnet, trapezoid grille, hook-shaped light graphics"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.std import *

ZF, ZR = -1.36, 1.36


class Shape(Body):
    ledge = (0.64, .022); shelf = (.395, 0.405, .007); valance = (.05, .20)
    plan = C([(-2.38, .830), (-2.0, .890), (-1.6, .925), (-1.36, .932), (-.6, .902), (.2, .902), (.8, .930), (1.36, .955), (1.9, .932), (2.52, .840)], .13)
    waist = C([(-2.2, .72), (-1.3, .78), (0, .80), (.9, .83), (1.6, .88), (2.4, .90)], .15)
    sect = C([(-.70, -.115), (-.52, -.060), (-.30, -.018), (-.08, 0), (.03, -.003), (.12, -.026), (.24, -.085)], .03)
    top = C([(-2.45, .765), (-2.15, .815), (-1.7, .868), (-1.3, .905), (-.9, .935), (-.6, .950), (.4, .958), (1.2, .995), (1.7, 1.028), (2.2, 1.035), (2.55, 1.015)], .09)
    crown = C([(-2.3, .035), (-1.2, .035), (0, .03), (1.8, .025), (2.5, .035)], .1)
    r_sh = C([(-2.3, .045), (-1.3, .048), (0, .045), (1.5, .055), (2.5, .035)], .1)
    nose = C([(.12, -2.17), (.20, -2.235), (.30, -2.275), (.42, -2.285), (.54, -2.292), (.68, -2.302), (.76, -2.290), (.81, -2.245), (.88, -2.12)], .018)
    nosebow = C([(0, 0), (.35, .018), (.6, .066), (.80, .170), (.94, .33)], .06)
    tail = C([(.12, 2.33), (.22, 2.405), (.36, 2.465), (.54, 2.480), (.62, 2.462), (.68, 2.440), (.86, 2.462), (.98, 2.490), (1.06, 2.47)], .014)
    tailbow = C([(0, 0), (.45, .016), (.72, .060), (.92, .165)], .05)
    rocker = K(.170)
    r_corner = .11; r_rock = .05
    ws = (-.70, .950, 29.5, .15); wsconv = .10
    bl = (1.84, 1.035, 20.5, .10); blconv = .09; blL = .85
    roof = C([(-.5, 1.330), (-.05, 1.395), (.35, 1.412), (.7, 1.398), (1.1, 1.345), (1.6, 1.25)], .13)
    roofcrown = .045; r_roof = .080; r_pil = .035; r_hdr = .12; r_brow = .20; r_base = .025
    belt = C([(-.9, .925), (0, .945), (.7, .962), (1.2, 1.000), (1.9, 1.030)], .12)
    cabw = C([(-1.0, .710), (-.6, .765), (0, .795), (.7, .790), (1.2, .745), (1.8, .640)], .14)
    tumble = C([(-.1, .02), (0, 0), (.2, -.068), (.42, -.185)], .06)
    flares = ((ZF, .345, .378, .018, .10), (ZR, .345, .378, .024, .11))

    def extra_top(s, x, y, z):
        k = step(z, -2.25, -1.85) * (1 - step(z, -.9, -.75))
        hump = .022 * k * (1 - step(x, .30 + .08 * (z + 1.5), .42 + .08 * (z + 1.5)))
        return hump + .020 * step(x, .5, .8) * step(z, .5, 1.2) * (1 - step(z, 1.8, 2.4))

    def extra_side(s, x, y, z):  # rising lower door crease, hollow above it
        k = step(z, -.95, -.6) * (1 - step(z, .62, .95))
        return -.006 * k * bump(y, .50 + .06 * z, .16) + .004 * ridge(y - s.waist(z) - .01, .006, .05)

    def cowl(s, x):
        return .964 - .04 * x * x

    def deckline(s, x):
        return 1.050


class F1(Shape):
    def extra_nose(s, x, y, z):
        return -.045 * (1 - step(y, .20, .34))


class F2(Shape):
    def extra_nose(s, x, y, z):
        return -.080 * (1 - step(y, .20, .40)) + .012 * bump(y, .42, .04)


class R1(Shape):
    def extra_tail(s, x, y, z):
        return .040 * (1 - step(y, .32, .50))


class Cowl(Shape):
    def extra_top(s, x, y, z):
        k = step(z, -2.05, -1.15) * (1 - step(z, -.855, -.830))
        return Shape.extra_top(s, x, y, z) + .070 * k * (1 - step(x, .30, .40))


class Duskrider(Std):
    id = "duskrider"; ex = (0.6, 0.275, 0.05); plate_f = 0.404; wb = 2.72; R = .345; Ra = .378; track = (0.791, 0.800); wide = (0.010, 0.045); tyre = .265; xin = .50
    body = Shape(); seat_z = .14; dash = (-.38, .935); rear_seat = .98; floor = .20
    HL = Outline([(.545, .672, .015), (.70, .668, .02), (1.1, .690, .02), (1.1, .775, .02), (.70, .762, .02), (.560, .738, .015)])
    GR = Outline([(-.7, .462, .02), (.445, .462, .035), (.520, .575, .03), (.500, .712, .03), (-.7, .718, .02)])
    LO = [Outline([(-.7, .225, .02), (.50, .225, .03), (.54, .345, .03), (-.7, .350, .02)]),
          Outline([(-.7, .205, .02), (.55, .205, .03), (.57, .360, .03), (-.7, .365, .02)]),
          Outline([(-.7, .190, .02), (.62, .190, .03), (.60, .395, .03), (-.7, .400, .02)])]
    FO = [Outline([(.640, .420, .02), (.800, .440, .02), (.810, .560, .02), (.660, .560, .02)]),
          Outline([(.625, .400, .02), (.815, .425, .02), (.820, .575, .02), (.650, .575, .02)]),
          Outline([(.625, .395, .02), (.830, .420, .02), (.830, .590, .02), (.650, .590, .02)])]
    TB = Outline([(.435, .724, .02), (.785, .724, .03), (.800, .872, .03), (.420, .872, .02)])

    def design(s, sh):
        b, X, Y, Z = s.body, s.X, s.Y, s.Z
        if s.stock:
            rear = lambda z, y: (z - (1.305 - 1.10 * (y - .97))) * .68
            s.glass(sh, (.050, .040, .055), (.070, .016, .06), (.055, .050, .010, .035), rear, .026, .011, ((.560, -.45, .030),))
        if s.F:
            s.recess(sh, lambda p: smax(s.HL(X(p), Y(p)), Z(p) + 1.93 - .4 * (Y(p) - .72), .015), "lens", "HeadlightGlass", .002)
            s.mouth(sh, s.GR, -2.0, .10, name="grille", wallm="Gloss")
            s.mouth(sh, s.LO[s.nf], -2.0, .08, name="low")
            s.mouth(sh, s.FO[s.nf], -1.85, .055, "Underbody", name="fog")
            s.panel(sh, lambda p: smax(Y(p) - .640 - .105 * (1 - step(X(p), .500, .555)) * (1 - step(Z(p), -1.95, -1.9)), Z(p) + 1.66, .01), "bF_", s.nF, floor=True)
            if s.nf == 0:
                m = Outline([(-1.96, .520, .010), (-1.83, .528, .010), (-1.83, .556, .010), (-1.96, .548, .010)])
                s.recess(sh, s.sd(m), "bF_mk", "SignalEmit", -.004, "SignalEmit", ("bF_paint",), node=s.nF)
        if s.H:
            if s.nh == 0:
                v = Outline([(.22, -1.52, .012), (.34, -1.48, .012), (.36, -1.26, .012), (.25, -1.28, .012)])
                s.recess(sh, s.tp(v, .7), "h_vent", "Grille", .024, "Trim", node=s.nH)
            if s.nh == 1:
                bk = Outline([(-.4, .965, .008), (.30, .965, .012), (.29, 1.025, .012), (-.4, 1.030, .008)])
                s.recess(sh, lambda p: smax(bk(X(p), Y(p)), smax(-.885 - Z(p), Z(p) + .805, .001), .001), "h_open", "Grille", .05, "Trim", ("h_paint",), node=s.nH, dir=(0, 0, -1))
            g = lambda p: smax(smax(X(p) - .660 - .065 * step(Z(p), -2.1, -1.0), Z(p) + .810 - .17 * X(p) ** 2, .02), smax(-(Z(p) + 2.215 - 1.0 * b.nosebow(X(p))), .6 - Y(p), .001), .02)
            s.panel(sh, g, "h_", s.nH)
            if s.stock:
                s.cowl(sh, -.810, .17, .620)
        if s.Rr:
            pn = Outline([(-.4, .425, .015), (.290, .425, .015), (.290, .560, .015), (-.4, .560, .015)])
            s.tailhole(sh, pn, 2.2, .016, "Trim", "Paint", "plate", ("paint",))
            d = [Outline([(-.7, .10, .02), (.62, .10, .02), (.58, .330, .02), (-.7, .330, .02)]), Outline([(-.7, .08, .02), (.70, .08, .02), (.66, .385, .02), (-.7, .385, .02)])][s.nr]
            s.tailhole(sh, d, 2.0, .05, "Underbody" if not s.nr else "Carbon")
            s.panel(sh, lambda p: smax(Y(p) - .640, 1.67 - Z(p), .002), "bR_", s.nR, floor=True)
        if s.stock:
            tp = Outline([(-.95, .700, .02), (.795, .700, .025), (.815, .895, .025), (-.95, .895, .02)])
            s.recess(sh, s.fr(tp, 2.1, False), "tailpanel", "Gloss", .012, "Gloss", dir=(0, 0, -1))
            s.recess(sh, s.fr(s.TB, 2.1, False), "tb", "TailGlass", .002, "Gloss", ("tailpanel",), dir=(0, 0, -1))
            sh.gap(lambda p: smax(smax(X(p) - .660, 1.885 - .1 * X(p) ** 2 - Z(p), .03), .915 - Y(p), .02), .0045, where=lambda q: q[:, 2] > 1.7)
            s.doorset(sh, C([(.18, -.63), (.5, -.655), (.95, -.64), (1.3, -.45)], .05), C([(.18, .56), (.4, .635), (.8, .72), (1.0, .71), (1.4, .60)], .05), lambda y: .590 - .45 * (y - 1), (.565, .800), .235, (.17, .046))
            q = Outline([(1.02, .52, .01), (1.05, .52, .01), (1.05, .60, .01), (1.02, .60, .01)])
            sh.gap(s.sd(Outline([(1.70, .80, .06), (1.83, .80, .06), (1.83, .93, .06), (1.70, .93, .06)])), .003)

    def lamps(s):
        k = s.k
        s.bucket("lens", .075, rim="Gloss")
        s.round_lamp("body", .655, .714, .027, .044, "projector", (.12, 0, -1), glass=False)
        s.round_lamp("body", .745, .722, .027, .048, "projector", (.2, 0, -1), glass=False)
        s.bar("body", "HeadlightEmit", [(.572, .684), (.700, .681), (.800, .690)], .009, .026, n=8)  # light brow under the lamps
        for n in range(3):
            s.round_lamp(f"part_bumperF_{n}", .728, .492, .038, .030, "bowl", (.15, 0, -1))
        # two nested light hooks and a turn signal in the core
        s.bar("body", "TailEmit", [(.440, .852), (.778, .852)], .022, .016, False, n=8)
        s.bar("body", "TailEmit", [(.763, .742), (.770, .838)], .022, .016, False, n=4)
        s.bar("body", "TailEmit", [(.440, .812), (.735, .812)], .022, .016, False, n=8)
        s.bar("body", "TailEmit", [(.722, .742), (.727, .798)], .022, .016, False, n=4)
        s.bar("body", "SignalEmit", [(.450, .762), (.690, .762)], .040, .018, False, n=6)
        s.lights((.70, .716), (.62, .80), .4925, (.60, .235), (.046, .056), (.16, .18), plate_nodes=("part_bumperR_0", "part_bumperR_1"))

    def extras(s):
        k, S = s.k, s.surf
        for n in range(3):
            nd = f"part_bumperF_{n}"
            k.add(nd, "Trim", lattice(S, s.GR, (0, .53, .462, .718), .030, "mesh", .042, .0035))
            k.add(nd, "Gloss", lattice(S, s.GR, (0, .53, .462, .718), .018, "bars", .128, .008))
        k.add("part_bumperF_0", "Trim", lattice(S, s.LO[0], (0, .54, .225, .35), .030, "bars", .040, .0045))
        s.wipers([(.56, -.75), (-.04, -.80)], (-80, -83), (.56, .50))
        k.put("body", mirror_unit((.985, 1.015, -.36), .200, .122, .135, arm_to=(.815, .960, -.41), yaw=.15))
        k.add("body", "Paint", handle(S, .565, .800, .155))
        s.front(1, F1(), [("Trim", s.LO[1], (0, .57, .205, .365), .03, "mesh", .05, .0028)], (.115, .045, "Gloss"), z1=-1.45)
        s.front(2, F2(), [("Trim", s.LO[2], (0, .62, .19, .40), .02, "mesh", .06, .0028)], (.105, .080, "Carbon"), [(.30, -2.06, -1.82, .055, .05)], (.40, .105, .19, -2.42), z1=-1.45)
        S1 = s.rear(R1(), .98, 1.4)
        k.put("part_bumperR_1", wheelie_bars(s.ze - .06, s.ze + .60, .22, .085, .26), sym=False)
        k.put("part_bumperR_1", chute(0, .335, s.rear_z(0, .335, S1) + .05), sym=False)
        s.hood(1, Cowl(), -.5); s.hood(2, s.body, -.5)
        k.put("part_hood_2", scoop(S, -1.72, -1.02, .27, .105, taper=.8), sym=False)
        k.add("part_skirt_1", "Gloss", blade(S, s.zf + s.Ra + .01, s.zr - s.Ra - .01, .128, .050, up_h=.075, flick=.03))
        k.add("part_spoiler_0", "Paint", decklip(S, 2.30, lambda x: 2.450 - .11 * (x / .78) ** 2, .028, .76, over=.020), sym=False)
        k.add("part_spoiler_1", "Paint", decklip(S, 2.24, lambda x: 2.450 - .11 * (x / .78) ** 2, .090, .76, over=.040), sym=False)
        k.put("part_spoiler_2", gt_wing(S, 2.22, 1.24, 1.56, .25, foot_x=.60, foot_z=2.22, plate_h=.08, attack=7, mat="Gloss", stand="Gloss"), sym=False)
        k.put("part_spoiler_3", gt_wing(S, 2.16, 1.33, 1.56, .44, foot_x=.46, foot_z=2.20, plate_h=.28, attack=12, mat="Gloss", stand="Chrome"), sym=False)
        s.arches(.035, .080, .12)


if __name__ == "__main__":
    main(Duskrider)
