"""hibana – 90s Japanese three-door hatchback"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.std import *


class Shape(Body):
    ledge = (0.6, .022); shelf = (.52, 0.47, .007); valance = (.05, .21)
    plan = C([(-2.15, .760), (-1.8, .815), (-1.31, .842), (-.5, .834), (.5, .838), (1.31, .845), (1.7, .826), (2.02, .775)], .12)
    waist = C([(-2.1, .66), (-1.3, .71), (0, .75), (1.4, .80), (2.0, .82)], .15)
    sect = C([(-.64, -.080), (-.48, -.034), (-.25, -.010), (-.06, 0), (.03, -.003), (.12, -.028), (.24, -.08)], .035)
    top = C([(-2.2, .655), (-1.95, .690), (-1.6, .745), (-1.3, .790), (-1.0, .832), (-.8, .862), (.2, .885), (1.3, .905), (1.9, .915), (2.1, .905)], .08)
    crown = C([(-2.1, .035), (-1.2, .045), (0, .03), (1.6, .02), (2.1, .03)], .1)
    r_sh = C([(-2.1, .055), (-1.3, .060), (0, .05), (1.6, .05), (2.1, .05)], .1)
    nose = C([(.10, -1.99), (.18, -2.045), (.28, -2.080), (.40, -2.090), (.50, -2.075), (.58, -2.035), (.66, -1.975), (.76, -1.84)], .025)
    nosebow = C([(0, 0), (.35, .022), (.55, .062), (.72, .135), (.85, .245)], .06)
    tail = C([(.10, 1.86), (.2, 1.915), (.32, 1.960), (.50, 1.968), (.58, 1.945), (.63, 1.925), (.80, 1.905), (.92, 1.885), (1.0, 1.86)], .016)
    tailbow = C([(0, 0), (.4, .015), (.62, .045), (.82, .125)], .06)
    rocker = K(.160)
    r_corner = .13; r_rock = .05
    ws = (-.93, .862, 29.5, .13); wsconv = .10
    bl = (1.865, .945, 48, .10); blconv = .10; zcut = .04
    roof = C([(-.5, 1.262), (-.1, 1.306), (.25, 1.318), (.8, 1.296), (1.2, 1.254), (1.8, 1.172)], .12)
    roofcrown = .040; r_roof = .070; r_pil = .035; r_hdr = .11; r_brow = .045; r_base = .015
    belt = C([(-1.0, .842), (0, .862), (.9, .885), (1.8, .905)], .1)
    cabw = C([(-1.1, .690), (-.7, .735), (0, .760), (.8, .758), (1.4, .735), (1.9, .690)], .12)
    tumble = C([(-.1, .02), (0, 0), (.2, -.052), (.45, -.150)], .05)
    flares = ((-1.31, .315, .350, .014, .11), (1.31, .315, .350, .017, .12))

    def extra_top(s, x, y, z):
        k = step(z, -1.95, -1.5) * (1 - step(z, -1.0, -.8))
        return .010 * k * (1 - step(x, .34 + .06 * (z + 1.4), .50 + .06 * (z + 1.4)))

    def extra_side(s, x, y, z):  # protective strip crease and sill step
        k = step(z, -.95, -.80) * (1 - step(z, .80, .95))
        return .006 * k * (1 - step(y, .27, .32)) + .004 * ridge(y - s.waist(z) - .005, .005, .045)

    def cowl(s, x):
        return .876 - .03 * x * x

    def deckline(s, x):
        return .955 + .02 * x * x


class F1(Shape):  # sporty lip
    def extra_nose(s, x, y, z):
        return -.045 * (1 - step(y, .20, .34))


class F2(Shape):  # drag/show bumper with big intercooler mouth
    def extra_nose(s, x, y, z):
        return -.070 * (1 - step(y, .22, .44)) - .015 * step(x, .45, .7) * (1 - step(y, .3, .48))

    def extra_side(s, x, y, z):
        return Shape.extra_side(s, x, y, z) + .028 * (1 - step(y, .25, .45)) * (1 - step(z, -1.88, -1.70))


class R1(Shape):
    def extra_tail(s, x, y, z):
        return .045 * (1 - step(y, .28, .46))

    def extra_side(s, x, y, z):
        return Shape.extra_side(s, x, y, z) + .020 * (1 - step(y, .25, .45)) * step(z, 1.66, 1.80)


class H1(Shape):
    def extra_top(s, x, y, z):
        k = step(z, -1.65, -1.25) * (1 - step(z, -1.085, -1.065))
        return Shape.extra_top(s, x, y, z) + .034 * k * (1 - step(x, .20, .32))


class Hibana(Std):
    id = "hibana"; ex = (0.46, 0.25, 0.036); ex_both = False; wb = 2.62; R = .315; Ra = .350; plate_f = .452; track = (0.723, 0.720); wide = (0.025, 0.031); tyre = .215; xin = .47
    body = Shape(); seat_z = .10; dash = (-.50, .865); rear_seat = .88; floor = .19
    HL = Outline([(.405, .592, .012), (.62, .586, .02), (1.0, .612, .02), (1.0, .684, .02), (.62, .668, .02), (.420, .648, .012)])
    GR = Outline([(-.5, .590, .012), (.375, .590, .015), (.385, .648, .015), (-.5, .655, .012)])
    LO = [Outline([(-.6, .235, .03), (.42, .235, .045), (.44, .375, .045), (-.6, .380, .03)]),
          Outline([(-.6, .215, .03), (.52, .215, .05), (.50, .385, .05), (-.6, .390, .03)]),
          Outline([(-.6, .195, .03), (.56, .195, .05), (.50, .455, .06), (-.6, .460, .03)])]
    FO = [Outline([(.530, .275, .03), (.680, .280, .03), (.680, .370, .03), (.520, .365, .03)]),
          Outline([(.595, .235, .02), (.740, .250, .03), (.735, .385, .03), (.570, .385, .02)]),
          Outline([(.630, .215, .02), (.775, .240, .03), (.770, .450, .03), (.580, .455, .02)])]
    TL = Outline([(.535, .660, .02), (1.0, .660, .02), (1.0, .865, .02), (.560, .865, .025)])

    def design(s, sh):
        b, X, Y, Z = s.body, s.X, s.Y, s.Z
        if s.stock:
            s.glass(sh, rear=lambda z, y: (z - (1.40 - .70 * (y - .9))) * .85, pillars=((.385, -.16, .034),), dlo=(.052, .046, .010, .030), bl=(.060, .040, .05))
            s.recess(sh, lambda p: smax(s.TL(X(p), Y(p)), 1.735 - .30 * (Y(p) - .76) - Z(p), .02), "tlens", "TailGlass", .003)
        if s.F:
            s.recess(sh, lambda p: smax(s.HL(X(p), Y(p)), Z(p) + 1.715 - .5 * (Y(p) - .62), .02), "lens", "HeadlightGlass", .002)
            s.mouth(sh, s.GR, -1.8, .05, name="grille", wallm="Gloss")
            s.mouth(sh, s.LO[s.nf], -1.8, .10, name="low")
            s.mouth(sh, s.FO[s.nf], -1.7, .055, "Underbody", name="fog")
            s.panel(sh, lambda p: smax(Y(p) - .550 - .113 * (1 - step(X(p), .375, .43)) * (1 - step(Z(p), -1.75, -1.7)), Z(p) + 1.40, .01), "bF_", s.nF, floor=True)
            if s.nf == 0:
                m = Outline([(-1.79, .435, .012), (-1.68, .440, .012), (-1.68, .468, .012), (-1.79, .463, .012)])
                s.recess(sh, s.sd(m), "bF_mk", "SignalEmit", -.004, "SignalEmit", ("bF_paint",), node=s.nF)
        if s.H:
            if s.nh == 2:
                for i in range(2):
                    v = Outline([(.14, -1.42 + i * .11, .015), (.36, -1.38 + i * .11, .015), (.36, -1.335 + i * .11, .015), (.14, -1.375 + i * .11, .015)])
                    s.recess(sh, s.tp(v, .65), "h_vent", "Grille", .028, "Carbon", node=s.nH)
            g = lambda p: smax(smax(X(p) - .625 - .055 * step(Z(p), -1.9, -.9), Z(p) + .995 - .15 * X(p) ** 2, .03), smax(-(Z(p) + 1.985 - 1.0 * b.nosebow(X(p))), .6 - Y(p), .001), .03)
            s.panel(sh, g, "h_", s.nH, "Paint" if s.nh < 2 else "Carbon")
            if s.stock:
                s.cowl(sh, -.995, .15, .600)
        if s.Rr:
            d = [Outline([(-.6, .10, .02), (.40, .10, .02), (.36, .235, .02), (-.6, .235, .02)]), Outline([(-.6, .08, .02), (.60, .08, .02), (.54, .330, .03), (-.6, .330, .02)])][s.nr]
            s.tailhole(sh, d, 1.6, .06, "Underbody" if not s.nr else "Carbon")
            s.panel(sh, lambda p: smax(Y(p) - .600, 1.42 - Z(p), .002), "bR_", s.nR, floor=True)
        if s.stock:
            pn = Outline([(-.4, .685, .02), (.285, .685, .02), (.285, .812, .02), (-.4, .812, .02)])
            s.recess(sh, s.fr(pn, 1.7, False), "plate", "Trim", .030, "Paint", dir=(0, 0, -1))
            # tailgate with the rear screen
            gate = lambda p: smin(smax(smax(X(p) - .500, .640 - Y(p), .03), Y(p) - .95, .001), smax(smax(X(p) - (.655 - .33 * (Y(p) - .9)), .885 - Y(p), .02), Y(p) - 1.270, .03), .03)
            sh.gap(lambda p: smax(gate(p), 1.45 - Z(p), .001), .0045, ("paint",), where=lambda q: q[:, 2] > 1.4)
            s.doorset(sh, C([(.15, -.70), (.45, -.735), (.85, -.72), (1.3, -.45)], .05), C([(.15, .43), (.35, .505), (.65, .585), (.9, .575), (1.3, .50)], .05), lambda y: .43 - .16 * (y - 1), (.405, .740), .215)
            sh.gap(s.sd(Outline([(1.36, .67, .03), (1.49, .67, .03), (1.49, .79, .03), (1.36, .79, .03)])), .003)

    def lamps(s):
        s.bucket("lens", .070, rim="Gloss")
        s.round_lamp("body", .490, .620, .024, .040, "projector", glass=False)
        s.round_lamp("body", .585, .624, .027, .040, "projector", (.1, 0, -1), glass=False)
        s.bar("body", "HeadlightEmit", [(.440, .598), (.62, .596), (.735, .610)], .007, .020, n=10)
        s.bucket("tlens", .045, "Trim", "Trim", None)
        s.bar("body", "TailEmit", [(.565, .815), (.77, .815)], .060, .028, False)
        s.bar("body", "TailEmit", [(.555, .708), (.655, .708)], .055, .028, False, n=5)
        s.bar("body", "SignalEmit", [(.675, .708), (.77, .708)], .055, .028, False, n=5)
        s.bar("body", "Trim", [(.545, .762), (.785, .762)], .014, .018, False)
        for n in range(2):  # fog lamps
            s.round_lamp(f"part_bumperF_{n}", .610 if n == 0 else .66, .322 if n == 0 else .312, .036, .030, "bowl")
        s.lights((.60, .622), (.67, .762), .7485, (.46, .215), (.032, .050), (.14, .18), both_ex=False, plate_nodes=("body",))
        s.k.full.empty("exhaust_L", (.40, .215, s.ze + .03))

    def extras(s):
        k, S = s.k, s.surf
        for n in range(3):
            k.add(f"part_bumperF_{n}", "Trim", lattice(S, s.GR, (0, .39, .59, .655), .02, "bars", .022, .0035))
        k.add("part_bumperF_0", "Trim", lattice(S, s.LO[0], (0, .44, .235, .38), .035, "bars", .034, .0045))
        s.wipers([(.56, -.95), (-.06, -1.0)], (-80, -83), (.55, .48))
        w = grid(np.stack([np.stack([np.linspace(-.02, .40, 6), np.full(6, y), S.end(np.linspace(-.02, .40, 6), np.full(6, y), False) + .010], 1) for y in (.972, .984)]))
        k.add("body", "Trim", w if w.n[:, 2].sum() > 0 else w.flip(), sym=False)
        k.put("body", mirror_unit((.925, .945, -.52), .190, .118, .125, arm_to=(.765, .895, -.57)))
        k.add("body", "Paint", handle(S, .405, .740, .155))
        ic = lambda n, x1: k.add(f"part_bumperF_{n}", "Chrome", lattice(S, s.LO[n], (0, x1, .20, .46), .060, "bars", .019, .0055, .012))
        ic(2, .56)
        s.front(1, F1(), [("Trim", s.LO[1], (0, .52, .215, .39), .03, "mesh", .045, .0028)], (.115, .040, "Trim"))
        s.front(2, F2(), [("Trim", s.LO[2], (0, .56, .195, .46), .02, "mesh", .060, .0028)], (.105, .075, "Carbon"), [(.27, -1.92, -1.70, .06, .06), (.38, -1.91, -1.70, .05, .05)], (.36, .105, .20, -2.20))
        S3 = s.rear(R1(), .85, 1.2)
        k.add("part_bumperR_1", "Carbon", fins(S3, (-.45, -.30, -.15, 0, .15, .30), .095, .31, s.ze - .14, s.ze + .045), sym=False)
        s.hood(1, H1(), -.6); s.hood(2, s.body, -.6)
        k.add("part_skirt_1", "Paint", blade(S, s.zf + s.Ra + .01, s.zr - s.Ra - .01, .120, .050, up_h=.075, flick=.03))
        # roof spoiler family
        lip = lambda z0, z1, h, over: decklip(S, z0, z1, h, .56, over=over, tip=.7, fall=.05)
        k.add("part_spoiler_0", "Paint", lip(1.30, lambda x: 1.475 - .06 * (x / .56) ** 2, .012, .035), sym=False)
        k.add("part_spoiler_1", "Paint", lip(1.22, lambda x: 1.475 - .06 * (x / .56) ** 2, .050, .110), sym=False)
        k.put("part_spoiler_2", gt_wing(S, 1.44, 1.385, 1.16, .21, foot_x=.44, foot_z=1.38, plate_h=.10, attack=6, mat="Carbon", stand="Paint"), sym=False)
        k.put("part_spoiler_3", gt_wing(S, 1.47, 1.50, 1.50, .27, foot_x=.36, foot_z=1.34, plate_h=.22, two=True, swan=True, attack=8), sym=False)
        s.arches(.045, .050, .105, 9, .175)


if __name__ == "__main__":
    main(Hibana)
