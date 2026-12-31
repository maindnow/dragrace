"""yamori – early-2000s Japanese all-wheel-drive rally sedan: box flares, vented bonnet, big rear wing"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.std import *

ZF, ZR = -1.3125, 1.3125


class Shape(Body):
    ledge = (0.64, .022); shelf = (.560, 0.48, .007); valance = (.05, .20)
    plan = C([(-2.26, .770), (-1.95, .822), (-1.6, .846), (-1.31, .852), (-.6, .845), (.4, .848), (1.31, .852), (1.9, .840), (2.30, .790)], .10)
    waist = C([(-2.1, .68), (-1.3, .76), (0, .81), (1.3, .87), (2.2, .89)], .15)
    sect = C([(-.72, -.080), (-.52, -.034), (-.28, -.010), (-.06, 0), (.03, -.002), (.12, -.024), (.24, -.08)], .025)
    top = C([(-2.3, .765), (-2.0, .806), (-1.6, .850), (-1.2, .895), (-.9, .935), (-.6, .955), (.4, .975), (1.4, 1.030), (1.8, 1.058), (2.1, 1.062), (2.35, 1.045)], .07)
    crown = C([(-2.2, .035), (-1.2, .040), (0, .03), (1.8, .02), (2.3, .03)], .1)
    r_sh = C([(-2.2, .040), (-1.3, .045), (0, .045), (1.6, .045), (2.3, .035)], .1)
    nose = C([(.12, -2.09), (.20, -2.150), (.30, -2.185), (.42, -2.192), (.54, -2.182), (.60, -2.165), (.70, -2.135), (.78, -2.095), (.86, -1.99)], .018)
    nosebow = C([(0, 0), (.4, .018), (.62, .062), (.78, .150), (.88, .26)], .05)
    tail = C([(.12, 2.15), (.22, 2.215), (.34, 2.255), (.54, 2.265), (.62, 2.245), (.68, 2.225), (.88, 2.232), (1.0, 2.245), (1.08, 2.22)], .014)
    tailbow = C([(0, 0), (.45, .012), (.7, .048), (.86, .13)], .05)
    rocker = K(.165)
    r_corner = .095; r_rock = .04
    ws = (-.95, .955, 31.5, .13); wsconv = .10
    bl = (1.70, 1.065, 33, .10); blconv = .08
    roof = C([(-.5, 1.395), (-.1, 1.452), (.3, 1.468), (.7, 1.452), (1.1, 1.400), (1.5, 1.32)], .12)
    roofcrown = .040; r_roof = .065; r_pil = .030; r_hdr = .11; r_brow = .11; r_base = .02
    belt = C([(-1.0, .925), (0, .948), (.8, .975), (1.3, 1.010), (1.8, 1.050)], .1)
    cabw = C([(-1.1, .690), (-.7, .742), (0, .770), (.8, .762), (1.3, .735), (1.8, .670)], .12)
    tumble = C([(-.1, .02), (0, 0), (.2, -.055), (.46, -.160)], .05)
    flares = ((ZF, .325, .358, .034, .085), (ZR, .325, .358, .036, .095))

    def extra_top(s, x, y, z):
        k = step(z, -2.1, -1.8) * (1 - step(z, -1.05, -.9))
        return .016 * k * (1 - step(x, .30 + .10 * (z + 1.5), .42 + .10 * (z + 1.5)))

    def extra_side(s, x, y, z):  # sill step
        k = step(z, -.98, -.90) * (1 - step(z, .88, .96))
        return .012 * k * (1 - step(y, .27, .30)) + .003 * ridge(y - s.waist(z) + .01, .005, .03)

    def cowl(s, x):
        return .968 - .03 * x * x

    def deckline(s, x):
        return 1.076


class F1(Shape):
    def extra_nose(s, x, y, z):
        return -.045 * (1 - step(y, .20, .32))


class F2(Shape):
    def extra_nose(s, x, y, z):
        return -.075 * (1 - step(y, .22, .42)) - .012 * step(x, .45, .7) * (1 - step(y, .3, .48))

    def extra_side(s, x, y, z):
        return Shape.extra_side(s, x, y, z) + .025 * (1 - step(y, .28, .46)) * (1 - step(z, -1.95, -1.78))


class R1(Shape):
    def extra_tail(s, x, y, z):
        return .045 * (1 - step(y, .30, .46))


class H1(Shape):
    def extra_top(s, x, y, z):
        k = step(z, -1.75, -1.25) * (1 - step(z, -1.080, -1.058))
        return Shape.extra_top(s, x, y, z) + .036 * k * (1 - step(x, .20, .30))


class Yamori(Std):
    id = "yamori"; limit = 89500; ex = (0.5, 0.27, 0.05); ex_both = False; plate_f = 0.566; wb = 2.625; R = .325; Ra = .358; track = (0.748, 0.743); wide = (0.022, 0.027); tyre = .245; xin = .48
    body = Shape(); seat_z = -.06; dash = (-.56, .945); rear_seat = .76; floor = .21
    HL = Outline([(.385, .672, .012), (.52, .652, .015), (1.0, .690, .02), (1.0, .782, .02), (.72, .756, .02), (.405, .724, .012)])
    GR = Outline([(-.5, .625, .012), (.290, .640, .012), (.325, .722, .012), (-.5, .722, .012)])
    LO = [Outline([(-.6, .235, .02), (.43, .235, .03), (.47, .505, .03), (-.6, .505, .02)]),
          Outline([(-.6, .215, .02), (.47, .215, .03), (.49, .515, .03), (-.6, .515, .02)]),
          Outline([(-.6, .195, .02), (.53, .195, .03), (.52, .530, .04), (-.6, .530, .02)])]
    FO = [Outline([(.555, .300, .02), (.720, .310, .02), (.720, .430, .02), (.565, .430, .02)]),
          Outline([(.565, .235, .02), (.735, .255, .02), (.735, .440, .02), (.575, .440, .02)]),
          Outline([(.600, .215, .02), (.765, .235, .02), (.765, .480, .02), (.605, .480, .02)])]
    TL = Outline([(.490, .755, .02), (1.0, .755, .02), (1.0, .945, .02), (.440, .945, .02)])

    def design(s, sh):
        b, X, Y, Z = s.body, s.X, s.Y, s.Z
        if s.stock:
            rear = lambda z, y: (z - (1.375 - 1.05 * (y - 1.02))) * .70
            s.glass(sh, (.045, .038, .05), (.060, .045, .05), (.052, .046, .010, .026), rear, pillars=((.185, -.05, .030), (1.045, -.30, .010)))
            s.recess(sh, lambda p: smax(s.TL(X(p), Y(p)), 2.02 - Z(p), .01), "tlens", "TailGlass", .003)
        if s.F:
            s.recess(sh, lambda p: smax(s.HL(X(p), Y(p)), Z(p) + 1.86 - .4 * (Y(p) - .69), .015), "lens", "HeadlightGlass", .002)
            s.mouth(sh, s.GR, -1.9, .06, name="grille", wallm="Gloss")
            s.mouth(sh, s.LO[s.nf], -1.9, .11, name="low")
            s.mouth(sh, s.FO[s.nf], -1.8, .055, "Underbody", name="fog")
            s.panel(sh, lambda p: smax(Y(p) - .605 - .130 * (1 - step(X(p), .300, .365)) * (1 - step(Z(p), -1.9, -1.85)), Z(p) + 1.55, .01), "bF_", s.nF, floor=True)
            if s.nf == 0:
                m = Outline([(-1.93, .500, .010), (-1.80, .505, .010), (-1.80, .532, .010), (-1.93, .527, .010)])
                s.recess(sh, s.sd(m), "bF_mk", "SignalEmit", -.004, "SignalEmit", ("bF_paint",), node=s.nF)
        if s.H:
            v = Outline([(.20, -1.62, .012), (.43, -1.56, .012), (.46, -1.33, .012), (.24, -1.36, .012)])     # twin heat extractors
            s.recess(sh, s.tp(v, .7), "h_vent", "Grille", .030, "Trim" if s.nh < 2 else "Carbon", node=s.nH)
            if s.nh != 1:
                nd_ = Outline([(-.2, -1.78, .01), (.09, -1.78, .02), (.075, -1.62, .02), (-.2, -1.60, .01)])  # centre inlet
                s.recess(sh, s.tp(nd_, .7), "h_naca", "Grille", .026, "Trim", node=s.nH)
            g = lambda p: smax(smax(X(p) - .625 - .055 * step(Z(p), -2.0, -1.0), Z(p) + .985 - .15 * X(p) ** 2, .02), smax(-(Z(p) + 2.095 - 1.0 * b.nosebow(X(p))), .6 - Y(p), .001), .02)
            s.panel(sh, g, "h_", s.nH, "Paint" if s.nh < 2 else "Carbon")
            if s.stock:
                s.cowl(sh, -.985, .15, .600)
        if s.Rr:
            d = [Outline([(-.6, .10, .02), (.42, .10, .02), (.38, .255, .02), (-.6, .255, .02)]), Outline([(-.6, .08, .02), (.60, .08, .02), (.55, .350, .02), (-.6, .350, .02)])][s.nr]
            s.tailhole(sh, d, 1.9, .06, "Underbody" if not s.nr else "Carbon")
            s.panel(sh, lambda p: smax(Y(p) - .640, 1.55 - Z(p), .002), "bR_", s.nR, floor=True)
        if s.stock:
            pn = Outline([(-.4, .735, .015), (.300, .735, .015), (.300, .880, .015), (-.4, .880, .015)])
            s.recess(sh, s.fr(pn, 2.0, False), "plate", "Trim", .030, "Paint", dir=(0, 0, -1))
            sh.gap(lambda p: smax(smax(X(p) - (.425 + .22 * step(Y(p), .94, 1.0)), .690 - Y(p), .03), 1.735 - .1 * X(p) ** 2 - Z(p), .02), .0045, ("paint",), where=lambda q: q[:, 2] > 1.5)
            za = C([(.15, -.80), (.5, -.815), (.95, -.80), (1.3, -.6)], .04)
            zb = C([(.15, .90), (.40, .915), (.60, 1.00), (.78, 1.17), (.95, 1.25), (1.4, 1.20)], .05)
            s.door(sh, za, zb, s.dlo, lambda y: 1.31 - .85 * (y - 1.02), .240)
            pil = lambda y: .185 + .05 * (1 - step(y, .3, .9))
            sh.gap(lambda p: Z(p) - pil(Y(p)), .0045, where=lambda q: (q[:, 0] > .4) & (np.abs(q[:, 2] - .2) < .12) & (q[:, 1] > .238) & (q[:, 1] < b.belt(q[:, 2]) - .004))
            for z in (.03, 1.02):
                s.cup(sh, z, .845, .16, .046)
            sh.gap(s.sd(Outline([(1.45, .76, .02), (1.58, .76, .02), (1.58, .89, .02), (1.45, .89, .02)])), .003)

    def lamps(s):
        s.bucket("lens", .080, rim="Gloss")
        s.round_lamp("body", .500, .692, .026, .042, "projector", glass=False)
        s.round_lamp("body", .610, .702, .030, .042, "projector", (.1, 0, -1), glass=False)
        s.bar("body", "HeadlightEmit", [(.660, .682), (.735, .690), (.775, .715), (.782, .745)], .008, .022, n=10)
        s.bucket("tlens", .045, "Trim", "Trim", None)
        for x in (.545, .665):
            s.tail_round(x, .865, .050, .034)
        s.bar("body", "TailEmit", [(.505, .782), (.76, .782)], .028, .030, False)
        s.bar("body", "SignalEmit", [(.735, .865), (.795, .865)], .080, .030, False, n=4)
        s.round_lamp("part_bumperF_0", .640, .365, .040, .030, "bowl")
        s.lights((.600, .698), (.62, .865), .8075, (.50, .235), (.046, .058), (.16, .18), both_ex=False, plate_nodes=("body",))
        s.k.full.empty("exhaust_L", (.44, .235, s.ze + .03))

    def extras(s):
        k, S = s.k, s.surf
        for n in range(3):
            k.add(f"part_bumperF_{n}", "Gloss", lattice(S, s.GR, (0, .33, .625, .722), .022, "bars", .032, .0045))
            k.add(f"part_bumperF_{n}", "Chrome", lattice(S, s.LO[n], (0, .53, .195, .53), .070, "bars", .019, .0055, .012))
        k.add("part_bumperF_0", "Trim", lattice(S, s.LO[0], (0, .47, .235, .505), .030, "mesh", .055, .0028))
        s.wipers([(.56, -.95), (-.06, -1.0)], (-80, -83), (.56, .48))
        k.put("body", mirror_unit((.945, 1.045, -.58), .190, .118, .125, arm_to=(.775, .985, -.64)))
        for z in (.03, 1.02):
            k.add("body", "Paint", handle(S, z, .845, .145))
        s.front(1, F1(), [("Trim", s.LO[1], (0, .49, .215, .515), .03, "mesh", .05, .0028)], (.118, .042, "Gloss"), z1=-1.35)
        s.front(2, F2(), [("Trim", s.LO[2], (0, .54, .195, .53), .02, "mesh", .06, .0028)], (.108, .080, "Carbon"), [(.28, -2.02, -1.76, .065, .06), (.40, -2.00, -1.76, .05, .05)], (.36, .108, .20, -2.32), z1=-1.35)
        S3 = s.rear(R1(), .95, 1.3)
        k.add("part_bumperR_1", "Carbon", fins(S3, (-.44, -.29, -.145, 0, .145, .29), .095, .335, s.ze - .14, s.ze + .05), sym=False)
        s.hood(1, H1(), -.6); s.hood(2, s.body, -.6)
        k.add("part_skirt_1", "Carbon", blade(S, s.zf + s.Ra + .01, s.zr - s.Ra - .01, .122, .055, up_h=.075, flick=.03))
        k.put("part_spoiler_0", gt_wing(S, 2.00, 1.285, 1.44, .24, foot_x=.58, foot_z=2.02, plate_h=.10, attack=6, mat="Paint", stand="Paint"), sym=False)
        k.add("part_spoiler_1", "Paint", decklip(S, 2.02, lambda x: 2.205 - .10 * (x / .74) ** 2, .070, .72, over=.030), sym=False)
        k.put("part_spoiler_2", gt_wing(S, 2.04, 1.40, 1.56, .27, foot_x=.46, foot_z=2.00, plate_h=.17, attack=8), sym=False)
        k.put("part_spoiler_3", gt_wing(S, 2.02, 1.50, 1.72, .30, foot_x=.42, foot_z=2.00, two=True, plate_h=.24, swan=True, attack=9), sym=False)
        s.arches(.045, .050, .105, 9, .180)


if __name__ == "__main__":
    main(Yamori)
