"""kagero – low, curvy 90s Japanese rotary coupe"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.std import *

ZF, ZR = -1.2125, 1.2125


class Shape(Body):
    ledge = (0.612, .022); shelf = (.455, 0.425, .006); bonnet = (.28, .40, .003); valance = (.05, .19)
    plan = C([(-2.16, .710), (-1.8, .800), (-1.45, .858), (-1.15, .868), (-.5, .826), (.1, .824), (.7, .855), (1.2, .880), (1.6, .852), (2.12, .690)], .15)
    waist = C([(-2.1, .54), (-1.2, .60), (0, .60), (1.3, .68), (2.1, .72)], .18)
    sect = C([(-.48, -.085), (-.36, -.050), (-.22, -.018), (-.08, -.002), (0, 0), (.08, -.006), (.16, -.025), (.24, -.060), (.34, -.12)], .04)
    top = C([(-2.25, .560), (-2.0, .605), (-1.6, .665), (-1.2, .705), (-.85, .748), (-.6, .785), (.3, .80), (1.0, .828), (1.5, .858), (1.85, .860), (2.2, .838)], .12)
    crown = C([(-2.1, .055), (-1.2, .03), (0, .03), (1.5, .045), (2.1, .06)], .15)
    r_sh = C([(-2.1, .075), (-1.2, .085), (0, .07), (1.4, .080), (2.1, .05)], .1)
    nose = C([(.10, -1.98), (.17, -2.055), (.26, -2.115), (.36, -2.138), (.45, -2.130), (.52, -2.095), (.58, -2.035), (.66, -1.92)], .03)
    nosebow = C([(0, 0), (.3, .032), (.5, .088), (.68, .185), (.82, .33)], .07)
    tail = C([(.10, 1.88), (.2, 1.965), (.32, 2.055), (.44, 2.105), (.56, 2.105), (.64, 2.090), (.76, 2.090), (.86, 2.095), (.95, 2.06)], .022)
    tailbow = C([(0, 0), (.3, .020), (.55, .072), (.72, .15), (.85, .27)], .07)
    rocker = K(.150)
    r_corner = .16; r_rock = .06
    ws = (-.86, .765, 27.5, .19); wsconv = .10; wsL = .85
    bl = (1.66, .845, 20.5, .12); blconv = .10; blL = .85
    roof = C([(-.4, 1.140), (-.1, 1.205), (.25, 1.236), (.6, 1.222), (1.0, 1.165), (1.4, 1.08)], .14)
    roofcrown = .060; r_roof = .11; r_pil = .045; r_hdr = .16; r_brow = .20; r_base = .035
    belt = C([(-1.0, .735), (0, .770), (.7, .792), (1.2, .838), (1.7, .858)], .14)
    cabw = C([(-1.0, .640), (-.6, .700), (0, .728), (.5, .715), (1.0, .655), (1.6, .520)], .15)
    tumble = C([(-.1, .02), (0, 0), (.2, -.075), (.42, -.205)], .06)
    flares = ((ZF, .315, .343, .014, .14), (ZR, .315, .343, .020, .15))

    def extra_top(s, x, y, z):
        f = .062 * step(x, .40, .66) * step(z, -2.0, -1.35) * (1 - step(z, -.95, -.35))   # high front wings
        r = .030 * step(x, .45, .72) * step(z, .5, 1.1) * (1 - step(z, 1.5, 2.0))
        p = .014 * (1 - step(x, .16, .34)) * step(z, -1.9, -1.4) * (1 - step(z, -1.0, -.75))
        return f + r + p

    def extra_side(s, x, y, z):  # scooped door with a soft crease into the rear wing
        k = step(z, -.85, -.3) * (1 - step(z, .55, 1.0))
        return -.005 * k * bump(y, .42 + .05 * z, .17)

    def cabin(s, p):  # double-bubble roof
        d = Body.cabin(s, p)
        x, z = np.abs(p[:, 0]), p[:, 2]
        return d + .006 * bump(x, 0, .13) * step(p[:, 1], 1.02, 1.12) * step(z, -.35, -.1) * (1 - step(z, .7, 1.2))

    def cowl(s, x):
        return .790 - .03 * x * x

    def deckline(s, x):
        return .868 + .02 * x * x


class F1(Shape):
    def extra_nose(s, x, y, z):
        return -.045 * (1 - step(y, .19, .33))


class F2(Shape):
    def extra_nose(s, x, y, z):
        return -.080 * (1 - step(y, .20, .40)) - .015 * step(x, .4, .65) * (1 - step(y, .28, .44))

    def extra_side(s, x, y, z):
        return Shape.extra_side(s, x, y, z) + .030 * (1 - step(y, .24, .42)) * (1 - step(z, -1.80, -1.60))


class R1(Shape):
    def extra_tail(s, x, y, z):
        return .050 * (1 - step(y, .26, .46))


class H1(Shape):
    def extra_top(s, x, y, z):
        k = step(z, -1.65, -1.2) * (1 - step(z, -1.035, -1.012))
        return Shape.extra_top(s, x, y, z) + .036 * k * (1 - step(x, .20, .33))


class Kagero(Std):
    id = "kagero"; ex = (0.4, 0.25, 0.05); plate_f = 0.462; wb = 2.425; R = .315; Ra = .343; track = (.718, .734); wide = (.029, .043); tyre = .245; xin = .47
    body = Shape(); seat_z = .16; dash = (-.42, .770); rear_seat = None; floor = .17
    lining_z = (-1.0, 1.55)
    HL = Outline([(.400, .560, .03), (.52, .546, .03), (.725, .548, .035), (.745, .600, .03), (.60, .622, .03), (.420, .598, .03)])
    LO = [Outline([(-.6, .215, .04), (.285, .215, .07), (.330, .310, .07), (.250, .400, .07), (-.6, .405, .04)]),
          Outline([(-.6, .200, .04), (.340, .200, .06), (.380, .310, .07), (.290, .410, .07), (-.6, .415, .04)]),
          Outline([(-.6, .185, .04), (.400, .185, .05), (.420, .330, .07), (.320, .440, .06), (-.6, .445, .04)])]
    FO = [Outline([(.430, .255, .035), (.600, .265, .035), (.600, .345, .035), (.450, .355, .035)]),
          Outline([(.455, .215, .02), (.660, .235, .03), (.655, .370, .03), (.470, .385, .03)]),
          Outline([(.485, .200, .02), (.725, .225, .03), (.720, .420, .04), (.470, .435, .03)])]
    TL = [Outline([(x, .656, .006), (x + .046, .656, .006), (x + .070, .706, .006), (x + .024, .706, .006)]) for x in (.315, .390, .465, .540)] + [Outline([(-.6, .722, .006), (.600, .718, .008), (.600, .736, .008), (-.6, .741, .006)])]

    def design(s, sh):
        b, X, Y, Z = s.body, s.X, s.Y, s.Z
        if s.stock:
            s.glass(sh, (.055, .045, .07), (.070, .014, .07), (.062, .058, .010, .05), lambda z, y: (z - (.925 - .75 * (y - .82))) * .8, .026, .011, ((.395, -.22, .026),))
        if s.F:
            s.recess(sh, s.fr(s.HL, -1.5), "lens", "HeadlightGlass", .002)
            s.mouth(sh, s.LO[s.nf], -1.7, .10, name="low")
            s.mouth(sh, s.FO[s.nf], -1.55, .055, "Underbody", name="fog")
            s.panel(sh, lambda p: smax(Y(p) - .520 + .0 * X(p), Z(p) + 1.32, .01), "bF_", s.nF, floor=True)
            if s.nf == 0:
                m = Outline([(-1.70, .395, .014), (-1.60, .400, .014), (-1.60, .430, .014), (-1.70, .425, .014)])
                s.recess(sh, s.sd(m, .4), "bF_mk", "SignalEmit", -.003, "SignalEmit", ("bF_paint",), node=s.nF)
        if s.H:
            if s.nh == 2:
                for i in range(3):
                    v = Outline([(.13, -1.50 + i * .10, .012), (.33, -1.44 + i * .10, .012), (.33, -1.40 + i * .10, .012), (.13, -1.46 + i * .10, .012)])
                    s.recess(sh, s.tp(v, .55), "h_vent", "Grille", .026, "Carbon", node=s.nH)
            g = lambda p: smax(smax(X(p) - (.375 + .185 * step(Z(p), -1.85, -1.0)), Z(p) + .905 - .22 * X(p) ** 2, .05), smax(-(Z(p) + 1.975 - 1.0 * b.nosebow(X(p))), .5 - Y(p), .001), .05)
            s.panel(sh, g, "h_", s.nH, "Paint" if s.nh < 2 else "Carbon")
            if s.stock:
                s.cowl(sh, -.905, .22, .54)
                lid = Outline([(.405, -1.80, .03), (.655, -1.70, .03), (.665, -1.42, .04), (.445, -1.46, .04)])  # pop-up lamp lids
                sh.gap(s.tp(lid, .5), .0035)
        if s.Rr:
            pn = Outline([(-.4, .445, .02), (.275, .445, .02), (.275, .572, .02), (-.4, .572, .02)])
            s.tailhole(sh, pn, 1.9, .016, "Trim", "Paint", "plate", ("paint",))
            d = [Outline([(-.6, .10, .02), (.52, .10, .02), (.46, .275, .04), (-.6, .275, .02)]), Outline([(-.6, .08, .02), (.56, .08, .02), (.48, .335, .03), (-.6, .335, .02)])][s.nr]
            s.tailhole(sh, d, 1.7, .06, "Underbody" if not s.nr else "Carbon")
            s.panel(sh, lambda p: smax(Y(p) - .612, 1.36 - Z(p), .002), "bR_", s.nR, floor=True)
        if s.stock:
            tp = Outline([(-.8, .640, .02), (.625, .640, .05), (.635, .750, .052), (-.8, .756, .02)])
            s.recess(sh, s.fr(tp, 1.7, False), "tailpanel", "GlassDark", .003, "Trim", dir=(0, 0, -1))
            for i, o in enumerate(s.TL):
                s.recess(sh, s.fr(o, 1.6, False), f"tl{i}", "TailGlass", .005, "Trim", ("tailpanel",), dir=(0, 0, -1))
            g_h = lambda p: smax(smax(X(p) - (.575 - .30 * np.maximum(Y(p) - .9, 0)), .800 - Y(p), .04), .92 - Z(p) + .1 * X(p) ** 2, .03)
            sh.gap(g_h, .0045, where=lambda q: (q[:, 2] > .75))
            s.doorset(sh, C([(.15, -.60), (.4, -.635), (.7, -.625), (1.1, -.42)], .05), C([(.15, .40), (.35, .49), (.6, .565), (.8, .56), (1.2, .46)], .05), lambda y: .435 - .22 * (y - 1), (.40, .640), .205, None)
            sh.gap(s.sd(Outline([(1.29, .735, .04), (1.41, .735, .04), (1.41, .835, .04), (1.29, .835, .04)]), .4), .003)

    def lamps(s):
        s.bucket("lens", .070, rim="Gloss")
        s.round_lamp("body", .470, .576, .022, .050, "projector", (.05, .1, -1), glass=False)
        s.round_lamp("body", .560, .578, .024, .052, "projector", (.1, .1, -1), glass=False)
        s.round_lamp("body", .655, .578, .024, .056, "signal", (.2, 0, -1))
        for i in range(4):  # light slashes under one full-width line
            x = .338 + i * .075
            s.bar("body", "SignalEmit" if i == 0 else "TailEmit", [(x + .002, .663), (x + .020, .699)], .034, .014, False, n=4)
        s.bar("body", "TailEmit", [(0, .7315), (.592, .7275)], .011, .010, False, n=15)
        s.round_lamp("part_bumperF_0", .525, .306, .034, .030, "bowl")
        s.lights((.56, .58), (.49, .696), .508, (.40, .205), (.045, .058), (.16, .18), both_ex=True)
        s.k.full.empty("exhaust_L", (.34, .205, s.ze + .03))

    def extras(s):
        k, S = s.k, s.surf
        k.add("part_bumperF_0", "Trim", lattice(S, s.LO[0], (0, .34, .215, .405), .035, "bars", .034, .0045))
        s.wipers([(.50, -.88), (-.05, -.94)], (-80, -83), (.50, .46))
        k.put("body", mirror_unit((.905, .850, -.42), .195, .115, .15, arm_to=(.745, .800, -.46), yaw=.16))
        k.add("body", "Trim", handle(S, .425, .800, .12))
        for n, x1 in ((1, .39), (2, .43)):
            k.add(f"part_bumperF_{n}", "Chrome", lattice(S, s.LO[n], (0, x1, .185, .445), .065, "bars", .019, .0055, .012))
        s.front(1, F1(), [("Trim", s.LO[1], (0, .39, .20, .415), .02, "mesh", .05, .0028)], (.110, .042, "Gloss"))
        s.front(2, F2(), [("Trim", s.LO[2], (0, .43, .185, .445), .015, "mesh", .06, .0028)], (.100, .078, "Carbon"), [(.25, -1.86, -1.62, .065, .06), (.36, -1.84, -1.62, .05, .05)], (.30, .10, .19, -2.26))
        S3 = s.rear(R1(), .85, 1.1)
        k.add("part_bumperR_1", "Carbon", fins(S3, (-.42, -.28, -.14, 0, .14, .28), .09, .32, s.ze - .15, s.ze + .05), sym=False)
        s.hood(1, H1(), -.6); s.hood(2, s.body, -.6)
        k.add("part_skirt_1", "Carbon", blade(S, s.zf + s.Ra + .01, s.zr - s.Ra - .01, .110, .060, up_h=.075, flick=.04))
        k.put("part_spoiler_0", hoop(S, 1.80, 1.90, .66, .085, .135), sym=False)
        k.add("part_spoiler_1", "Paint", decklip(S, 1.84, lambda x: 2.065 - .19 * (x / .7) ** 2, .080, .66, over=.040), sym=False)
        k.put("part_spoiler_2", gt_wing(S, 1.76, 1.10, 1.46, .24, foot_x=.46, foot_z=1.80, plate_h=.13, attack=8, sweep=.03), sym=False)
        k.put("part_spoiler_3", gt_wing(S, 1.74, 1.26, 1.70, .30, foot_x=.40, foot_z=1.78, two=True, plate_h=.23, swan=True, attack=9), sym=False)
        s.arches(.050, .065, .115, 10, .165)


if __name__ == "__main__":
    main(Kagero)
