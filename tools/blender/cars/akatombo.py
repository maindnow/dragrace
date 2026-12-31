"""akatombo – round 90s Japanese grand tourer with a long bonnet"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.std import *

ZF, ZR = -1.275, 1.275


class Shape(Body):
    ledge = (0.64, .022); shelf = (.480, 0.455, .006); bonnet = (.30, .44, .003); valance = (.05, .20)
    plan = C([(-2.22, .745), (-1.85, .840), (-1.45, .888), (-1.2, .895), (-.5, .862), (.2, .862), (.8, .888), (1.28, .905), (1.8, .872), (2.34, .745)], .15)
    waist = C([(-2.1, .60), (-1.2, .65), (0, .67), (1.3, .74), (2.3, .78)], .18)
    sect = C([(-.55, -.090), (-.42, -.048), (-.25, -.014), (-.08, 0), (.05, -.002), (.14, -.018), (.24, -.055), (.36, -.12)], .04)
    top = C([(-2.3, .610), (-2.05, .660), (-1.65, .725), (-1.27, .768), (-.9, .808), (-.6, .848), (.3, .86), (1.1, .892), (1.6, .930), (2.0, .938), (2.4, .910)], .12)
    crown = C([(-2.1, .055), (-1.2, .045), (0, .03), (1.6, .040), (2.3, .055)], .15)
    r_sh = C([(-2.1, .080), (-1.2, .080), (0, .065), (1.5, .080), (2.3, .055)], .1)
    nose = C([(.10, -2.04), (.17, -2.115), (.26, -2.172), (.37, -2.195), (.47, -2.188), (.56, -2.150), (.64, -2.080), (.72, -1.96)], .03)
    nosebow = C([(0, 0), (.3, .024), (.55, .078), (.74, .170), (.88, .31)], .07)
    tail = C([(.10, 2.15), (.2, 2.235), (.33, 2.300), (.48, 2.318), (.60, 2.302), (.68, 2.290), (.82, 2.292), (.93, 2.285), (1.02, 2.24)], .022)
    tailbow = C([(0, 0), (.3, .016), (.55, .058), (.75, .14), (.9, .27)], .07)
    rocker = K(.155)
    r_corner = .16; r_rock = .06
    ws = (-.74, .845, 29, .19); wsconv = .10; wsL = .80
    bl = (1.76, .925, 20.5, .13); blconv = .10; blL = .85
    roof = C([(-.4, 1.175), (0, 1.248), (.35, 1.275), (.7, 1.264), (1.1, 1.210), (1.5, 1.13)], .14)
    roofcrown = .055; r_roof = .10; r_pil = .045; r_hdr = .15; r_brow = .20; r_base = .03
    belt = C([(-.9, .805), (0, .835), (.7, .860), (1.2, .900), (1.8, .928)], .14)
    cabw = C([(-1.0, .660), (-.5, .725), (0, .752), (.6, .742), (1.1, .690), (1.8, .540)], .15)
    tumble = C([(-.1, .02), (0, 0), (.2, -.072), (.42, -.200)], .06)
    flares = ((ZF, .325, .354, .012, .13), (ZR, .325, .354, .020, .16))

    def extra_top(s, x, y, z):
        f = .030 * step(x, .42, .70) * step(z, -1.95, -1.35) * (1 - step(z, -.9, -.4))
        r = .024 * step(x, .48, .76) * step(z, .6, 1.2) * (1 - step(z, 1.7, 2.2))
        return f + r

    def extra_side(s, x, y, z):  # air outlet hollow in front of the rear wheel
        k = step(z, -.40, .50) * (1 - step(z, .55, .98))
        return -.006 * k * bump(y, .46, .16)

    def cowl(s, x):
        return .866 - .03 * x * x

    def deckline(s, x):
        return .948 + .01 * x * x


class F1(Shape):
    def extra_nose(s, x, y, z):
        return -.045 * (1 - step(y, .19, .34))


class F2(Shape):
    def extra_nose(s, x, y, z):
        return -.080 * (1 - step(y, .20, .42)) - .015 * step(x, .42, .68) * (1 - step(y, .30, .46))

    def extra_side(s, x, y, z):
        return Shape.extra_side(s, x, y, z) + .030 * (1 - step(y, .24, .44)) * (1 - step(z, -1.90, -1.70))


class R1(Shape):
    def extra_tail(s, x, y, z):
        return .050 * (1 - step(y, .28, .48))


class H1(Shape):
    def extra_top(s, x, y, z):
        k = step(z, -1.65, -1.2) * (1 - step(z, -.955, -.932))
        return Shape.extra_top(s, x, y, z) + .038 * k * (1 - step(x, .22, .35))


class Akatombo(Std):
    id = "akatombo"; ex = (0.46, 0.265, 0.056); ex_both = False; plate_f = 0.478; wb = 2.55; R = .325; Ra = .354; track = (0.739, 0.766); wide = (0.028, 0.042); tyre = .255; xin = .48
    body = Shape(); seat_z = .20; dash = (-.36, .838); rear_seat = .95; floor = .18
    HL = Outline([(.405, .570, .02), (.60, .552, .03), (1.0, .600, .03), (1.0, .680, .03), (.60, .652, .04), (.425, .622, .02)])
    LO = [Outline([(-.6, .225, .04), (.430, .225, .06), (.470, .330, .07), (.400, .420, .06), (-.6, .425, .04)]),
          Outline([(-.6, .205, .04), (.440, .205, .06), (.480, .330, .07), (.400, .430, .06), (-.6, .435, .04)]),
          Outline([(-.6, .190, .04), (.480, .190, .05), (.510, .340, .07), (.420, .465, .06), (-.6, .470, .04)])]
    FO = [Outline([(.560, .270, .035), (.725, .285, .035), (.715, .375, .035), (.565, .375, .035)]),
          Outline([(.560, .225, .02), (.755, .250, .03), (.745, .395, .03), (.555, .410, .03)]),
          Outline([(.580, .205, .02), (.795, .235, .03), (.785, .435, .04), (.555, .450, .03)])]
    TL = [Outline([(.350, .690, .02), (.485, .690, .02), (.525, .812, .025), (.375, .812, .035)]), Outline([(.510, .690, .02), (.680, .690, .045), (.710, .812, .045), (.550, .812, .025)])]

    def design(s, sh):
        b, X, Y, Z = s.body, s.X, s.Y, s.Z
        if s.stock:
            s.glass(sh, (.055, .045, .07), (.070, .014, .07), (.062, .055, .010, .045), lambda z, y: (z - (1.09 - .85 * (y - .88))) * .76, .026, .011, ((.455, -.20, .028),))
            vent = Outline([(.70, .40, .02), (.775, .42, .025), (.765, .53, .03), (.725, .52, .02)])
            s.recess(sh, s.sd(vent), "sidevent", "Trim", .030, "Trim")
        if s.F:
            s.recess(sh, lambda p: smax(s.HL(X(p), Y(p)), Z(p) + 1.70 - .5 * (Y(p) - .6), .03), "lens", "HeadlightGlass", .002)
            s.mouth(sh, s.LO[s.nf], -1.75, .10, name="low")
            s.mouth(sh, s.FO[s.nf], -1.6, .055, "Underbody", name="fog")
            s.panel(sh, lambda p: smax(Y(p) - .505 - .065 * (1 - step(X(p), .37, .45)) * (1 - step(Z(p), -1.75, -1.7)), Z(p) + 1.39, .01), "bF_", s.nF, floor=True)
            if s.nf == 0:
                m = Outline([(-1.80, .425, .014), (-1.69, .430, .014), (-1.69, .460, .014), (-1.80, .455, .014)])
                s.recess(sh, s.sd(m, .4), "bF_mk", "SignalEmit", -.003, "SignalEmit", ("bF_paint",), node=s.nF)
        if s.H:
            if s.nh == 2:
                for i in range(3):
                    v = Outline([(.15, -1.46 + i * .10, .012), (.38, -1.42 + i * .10, .012), (.38, -1.38 + i * .10, .012), (.15, -1.42 + i * .10, .012)])
                    s.recess(sh, s.tp(v, .6), "h_vent", "Grille", .026, "Carbon", node=s.nH)
            g = lambda p: smax(smax(X(p) - (.560 + .085 * step(Z(p), -1.9, -.9)), Z(p) + .800 - .22 * X(p) ** 2, .05), smax(-(Z(p) + 2.055 - 1.0 * b.nosebow(X(p))), .5 - Y(p), .001), .05)
            s.panel(sh, g, "h_", s.nH, "Paint" if s.nh < 2 else "Carbon")
            if s.stock:
                s.cowl(sh, -.800, .22, .57)
        if s.Rr:
            pn = Outline([(-.4, .475, .02), (.275, .475, .02), (.275, .602, .02), (-.4, .602, .02)])
            s.tailhole(sh, pn, 2.1, .016, "Trim", "Paint", "plate", ("paint",))
            d = [Outline([(-.6, .10, .02), (.56, .10, .02), (.50, .275, .04), (-.6, .275, .02)]), Outline([(-.6, .08, .02), (.60, .08, .02), (.52, .345, .03), (-.6, .345, .02)])][s.nr]
            s.tailhole(sh, d, 1.9, .06, "Underbody" if not s.nr else "Carbon")
            s.panel(sh, lambda p: smax(Y(p) - .640, 1.43 - Z(p), .002), "bR_", s.nR, floor=True)
        if s.stock:
            tp = Outline([(.315, .672, .06), (.725, .672, .075), (.735, .830, .075), (.330, .830, .06)])
            s.recess(sh, s.fr(tp, 1.9, False), "tailpanel", "GlassDark", .003, "Trim", dir=(0, 0, -1))
            for i, o in enumerate(s.TL):
                s.recess(sh, s.fr(o, 1.8, False), f"tl{i}", "TailGlass", .005, "Trim", ("tailpanel",), dir=(0, 0, -1))
            g_h = lambda p: smin(smax(smax(X(p) - (.600 - .30 * np.maximum(Y(p) - .97, 0)), .880 - Y(p), .04), 1.00 - Z(p) + .1 * X(p) ** 2, .03), smax(smax(X(p) - .295, .665 - Y(p), .03), 1.6 - Z(p), .001), .02)
            sh.gap(g_h, .0045, where=lambda q: (q[:, 2] > .85))
            s.doorset(sh, C([(.15, -.60), (.4, -.635), (.75, -.625), (1.2, -.40)], .05), C([(.15, .46), (.35, .555), (.65, .635), (.86, .625), (1.2, .50)], .05), lambda y: .50 - .20 * (y - 1), (.470, .695), .210, (.16, .048))
            sh.gap(s.sd(Outline([(1.42, .745, .04), (1.55, .745, .04), (1.55, .855, .04), (1.42, .855, .04)]), .4), .003)

    def lamps(s):
        s.bucket("lens", .075, rim="Gloss")
        s.bar("body", "HeadlightEmit", [(.440, .584), (.60, .566), (.760, .592)], .007, .022, n=10)
        s.round_lamp("body", .605, .604, .030, .042, "projector", (.12, 0, -1), glass=False)
        s.round_lamp("body", .705, .616, .027, .046, "projector", (.25, 0, -1), glass=False)
        s.tail_loop(s.TL[0], core="SignalEmit", w=.22)
        s.tail_loop(s.TL[1], w=.22)
        s.round_lamp("part_bumperF_0", .640, .325, .036, .030, "bowl")
        s.lights((.60, .60), (.58, .752), .538, (.46, .215), (.052, .062), (.16, .18), both_ex=False)
        s.k.full.empty("exhaust_L", (.39, .215, s.ze + .03))

    def extras(s):
        k, S = s.k, s.surf
        k.add("part_bumperF_0", "Trim", lattice(S, s.LO[0], (0, .47, .225, .425), .035, "bars", .036, .0045))
        s.wipers([(.54, -.78), (-.04, -.83)], (-80, -83), (.52, .48))
        k.put("body", mirror_unit((.945, .905, -.34), .195, .118, .145, arm_to=(.770, .862, -.38), yaw=.15))
        k.add("body", "Paint", handle(S, .470, .695, .15))
        for n, x1 in ((1, .48), (2, .52)):
            k.add(f"part_bumperF_{n}", "Chrome", lattice(S, s.LO[n], (0, x1, .19, .47), .065, "bars", .019, .0055, .012))
        s.front(1, F1(), [("Trim", s.LO[1], (0, .48, .205, .435), .02, "mesh", .05, .0028)], (.112, .042, "Gloss"))
        s.front(2, F2(), [("Trim", s.LO[2], (0, .52, .19, .47), .015, "mesh", .06, .0028)], (.102, .080, "Carbon"), [(.26, -1.96, -1.70, .065, .06), (.38, -1.94, -1.70, .05, .05)], (.34, .102, .195, -2.32))
        S3 = s.rear(R1(), .9, 1.2)
        k.add("part_bumperR_1", "Carbon", fins(S3, (-.45, -.30, -.15, 0, .15, .30), .09, .33, s.ze - .15, s.ze + .05), sym=False)
        s.hood(1, H1(), -.5); s.hood(2, s.body, -.5)
        k.add("part_skirt_1", "Carbon", blade(S, s.zf + s.Ra + .01, s.zr - s.Ra - .01, .115, .060, up_h=.075, flick=.04))
        k.put("part_spoiler_0", gt_wing(S, 2.02, 1.115, 1.42, .22, foot_x=.44, foot_z=2.02, plate_h=.045, sweep=.06, tip_drop=.045, attack=5, mat="Paint", stand="Gloss"), sym=False)
        k.add("part_spoiler_1", "Paint", decklip(S, 2.02, lambda x: 2.265 - .19 * (x / .74) ** 2, .080, .70, over=.040), sym=False)
        k.put("part_spoiler_2", gt_wing(S, 1.94, 1.18, 1.52, .25, foot_x=.48, foot_z=2.00, plate_h=.13, attack=8, sweep=.03), sym=False)
        k.put("part_spoiler_3", gt_wing(S, 1.92, 1.34, 1.74, .30, foot_x=.42, foot_z=1.98, two=True, plate_h=.24, swan=True, attack=9), sym=False)
        s.arches(.050, .065, .115, 10, .170)


if __name__ == "__main__":
    main(Akatombo)
