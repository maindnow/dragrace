"""stormjaw – 1969 pony-car coupe: long bonnet, short deck, recessed grille with hidden lamps, hockey-stick crease"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.std import *

ZF, ZR = -1.372, 1.372


class Shape(Body):
    shelf = (.5, .5, 0); crease = (.0, .003, .05); bonnet = (.36, .46, .004)
    plan = C([(-2.36, .850), (-2.0, .905), (-1.37, .930), (-.6, .905), (.1, .893), (.7, .912), (1.37, .938), (1.9, .915), (2.42, .845)], .15)
    waist = K(.655)
    sect = C([(-.50, -.115), (-.38, -.060), (-.22, -.016), (-.05, 0), (.03, 0), (.10, -.010), (.20, -.034), (.30, -.075), (.42, -.14)], .03)
    top = C([(-2.42, .775), (-2.1, .808), (-1.5, .845), (-.9, .875), (-.55, .892), (.4, .895), (1.1, .915), (1.55, .942), (2.0, .940), (2.45, .905)], .09)
    crown = C([(-2.3, .02), (-1.2, .025), (0, .02), (1.7, .02), (2.4, .03)], .1)
    r_sh = C([(-2.3, .030), (-1.3, .032), (0, .034), (1.5, .040), (2.4, .035)], .1)
    nose = C([(.12, -2.14), (.22, -2.215), (.32, -2.260), (.43, -2.285), (.52, -2.295), (.62, -2.300), (.72, -2.288), (.78, -2.255), (.86, -2.16)], .016)
    nosebow = C([(0, 0), (.3, .020), (.6, .060), (.82, .105), (.95, .175)], .05)
    tail = C([(.12, 2.24), (.22, 2.315), (.34, 2.365), (.46, 2.385), (.56, 2.378), (.62, 2.372), (.76, 2.392), (.86, 2.402), (.95, 2.385)], .014)
    tailbow = C([(0, 0), (.4, .012), (.7, .045), (.92, .115)], .05)
    rocker = K(.180)
    r_corner = .075; r_rock = .055
    ws = (-.61, .890, 34, .16); wsconv = .10
    bl = (1.52, .935, 26, .10); blconv = .06; blL = .85
    roof = C([(-.4, 1.265), (-.05, 1.325), (.3, 1.342), (.65, 1.322), (1.0, 1.255), (1.4, 1.13)], .12)
    roofcrown = .042; r_roof = .080; r_pil = .035; r_hdr = .12; r_brow = .20; r_base = .025
    belt = C([(-.9, .862), (0, .878), (.7, .890), (1.1, .925), (1.6, .945)], .1)
    cabw = C([(-1.0, .690), (-.6, .742), (0, .772), (.6, .775), (1.1, .745), (1.6, .670)], .13)
    tumble = C([(-.1, .02), (0, 0), (.2, -.068), (.42, -.180)], .06)
    flares = ((ZF, .335, .375, .020, .10), (ZR, .335, .375, .020, .11))

    def extra_top(s, x, y, z):
        k = step(z, -2.2, -1.7) * (1 - step(z, -.85, -.65))
        return .020 * step(x, .55, .82) * (1 - step(z, -.6, -.1)) + .018 * k * (1 - step(x, .20 + .05 * (z + 1.5), .36 + .05 * (z + 1.5))) + .022 * step(x, .6, .84) * step(z, .6, 1.2) * (1 - step(z, 1.8, 2.3))

    def extra_side(s, x, y, z):
        # speed lines that flow backwards from both wheel arches
        t = 0
        for zc in (ZF, ZR):
            k = step(z, zc + .05, zc + .30) * (1 - step(z, zc + .55, zc + 1.15 if zc < 0 else zc + .95))
            t = t + k * (.012 * (1 - step(y, .655, .672)) * step(y, .48, .64) + .004 * ridge(y - .672, .004, .02))
        return t

    def cowl(s, x):
        return .905 - .05 * x * x

    def deckline(s, x):
        return .958


class F1(Shape):
    def extra_nose(s, x, y, z):
        return -.055 * (1 - step(y, .20, .36))


class F2(Shape):
    def extra_nose(s, x, y, z):
        return -.095 * (1 - step(y, .19, .40)) + .022 * bump(y, .43, .05)


class R1(Shape):
    def extra_tail(s, x, y, z):
        return .035 * (1 - step(y, .30, .46))


class Cowl(Shape):
    def extra_top(s, x, y, z):
        k = step(z, -2.05, -1.1) * (1 - step(z, -.790, -.765))
        return Shape.extra_top(s, x, y, z) + .078 * k * (1 - step(x, .30, .40))


class Stormjaw(Std):
    id = "stormjaw"; ex = (.52, .235, .046); plate_f = 0.35; wb = 2.744; R = .335; Ra = .375; track = (.795, .803); wide = (.019, .045); tyre = .250; xin = .50; trim = "Chrome"
    body = Shape(); seat_z = .16; dash = (-.33, .878); rear_seat = .92
    GR = Outline([(-.95, .500, .02), (.770, .515, .03), (.795, .695, .035), (-.95, .705, .02)])
    AIR = [Outline([(-.7, .235, .015), (.50, .235, .02), (.47, .315, .02), (-.7, .315, .015)]), Outline([(-.7, .215, .015), (.56, .215, .03), (.52, .345, .03), (-.7, .345, .015)]),
          Outline([(-.7, .205, .015), (.66, .205, .04), (.60, .385, .04), (-.7, .385, .015)])]
    TB = [(.345, .545), (.565, .765)]

    def design(s, sh):
        b, X, Y, Z = s.body, s.X, s.Y, s.Z
        if s.stock:
            s.glass(sh, (.045, .035, .045), (.075, .050, .05), (.052, .048, .012, .034), lambda z, y: (z - (.945 - .25 * (y - .9) - 1.3 * np.maximum(y - 1.03, 0) ** 1.4)) * .9, .020, .013)
            # rear quarter gills
            for i in range(3):
                g = Outline([(.755 + i * .055, .50, .006), (.772 + i * .055, .50, .006), (.795 + i * .055, .62, .006), (.778 + i * .055, .62, .006)])
                s.recess(sh, s.sd(g), "gill", "Trim", .012, "Trim")
        if s.F:
            s.mouth(sh, s.GR, -2.0, .085, name="grille", wallm="Gloss")
            fr_ = lambda p: smax(off(s.fr(s.GR, -2.0), -.013)(p), Z(p) + 2.05, .001)
            s.recess(sh, fr_, "bF_frame", "Chrome" if s.nf == 0 else "Gloss", -.004, "Chrome" if s.nf == 0 else "Gloss", node=s.nF)
            air = s.AIR[s.nf]
            s.mouth(sh, air, -1.95, .07, "Grille", name="low")
            if s.nf < 2:
                t = Outline([(.60, .275, .02), (.72, .275, .02), (.72, .335, .02), (.60, .335, .02)])
                s.recess(sh, s.fr(t, -1.95), "bF_turn", "SignalEmit", .003, "Chrome", node=s.nF, dir=(0, 0, 1))
            if s.nf == 0:  # slim chrome blade bumper
                bar = lambda p: smax(np.abs(Y(p) - .428 - .03 * step(Z(p), -2.15, -1.95)) - .036, Z(p) + 1.86, .02)
                s.recess(sh, bar, "bF_bar", "Chrome", -.026, "Chrome", node=s.nF)
            s.panel(sh, lambda p: smax(Y(p) - .507 - .250 * (1 - step(Z(p), -2.17, -2.11)), Z(p) + 1.55, .02), "bF_", s.nF, floor=True)
        if s.H:
            g = lambda p: smax(smax(X(p) - .685 - .035 * step(Z(p), -2.0, -.8), Z(p) + .745 - .18 * X(p) ** 2, .02), smax(-(Z(p) + 2.205 - b.nosebow(X(p))), .6 - Y(p), .001), .02)
            s.panel(sh, g, "h_", s.nH)
            if s.nh == 1:
                bk = Outline([(-.4, .905, .008), (.30, .905, .012), (.29, .960, .012), (-.4, .962, .008)])
                s.recess(sh, lambda p: smax(bk(X(p), Y(p)), smax(-.82 - Z(p), Z(p) + .74, .001), .001), "h_open", "Grille", .05, "Trim", ("h_paint",), node=s.nH, dir=(0, 0, -1))
            if s.stock:
                s.cowl(sh, -.745, .18, .62)
        if s.Rr:
            if s.nr == 0:
                s.recess(sh, lambda p: smax(np.abs(Y(p) - .505) - .038, 1.98 - Z(p), .02), "bR_bar", "Chrome", -.026, "Chrome", node=s.nR)
            pn = Outline([(-.4, .310, .015), (.275, .310, .015), (.275, .435, .015), (-.4, .435, .015)])
            s.tailhole(sh, pn, 2.0, .014, "Trim", "Paint", "plate", ("paint",))
            s.tailhole(sh, None, 2.0)
            s.panel(sh, lambda p: smax(Y(p) - .570, 1.62 - Z(p), .002), "bR_", s.nR, floor=True)
        if s.stock:
            tp = Outline([(-.95, .612, .02), (.785, .612, .025), (.795, .755, .025), (-.95, .755, .02)])
            s.recess(sh, s.fr(tp, 2.1, False), "tailpanel", "Trim", .010, "Chrome", dir=(0, 0, -1))
            for i, (a, c) in enumerate(s.TB):
                o = Outline([(a, .632, .012), (c, .632, .012), (c, .735, .012), (a, .735, .012)])
                s.recess(sh, s.fr(o, 2.1, False), f"tb{i}", "TailGlass", .004, "Chrome", ("tailpanel",), dir=(0, 0, -1))
            sh.gap(lambda p: smax(smax(X(p) - .665, 1.575 - .1 * X(p) ** 2 - Z(p), .03), .80 - Y(p), .02), .0045, where=lambda q: q[:, 2] > 1.4)
            s.doorset(sh, C([(.18, -.535), (.5, -.545), (.9, -.53), (1.3, -.40)], .05), C([(.18, .545), (.4, .60), (.9, .655), (1.3, .65)], .05), lambda y: .60 + 0 * y, (.505, .760), .230, (.13, .034), "Chrome")
            for nm, z, mat in (("mk", -1.98, "SignalEmit"), ("mkr", 2.06, "TailEmit")):
                m = Outline([(z - .05, .545, .008), (z + .05, .545, .008), (z + .05, .575, .008), (z - .05, .575, .008)])
                s.recess(sh, s.sd(m), nm, mat, -.004, "Chrome")

    def lamps(s):
        k = s.k
        for n in range(3):
            nd = f"part_bumperF_{n}"
            s.round_lamp(nd, .625, .607, .062, .044)
            # slatted lamp doors frame the lamps: hidden-lamp look
            for y in (.535, .679):
                s.bar(nd, "Gloss", [(.520, y), (.735, y)], .018, .016, n=5)
            for x in (.515, .737):
                s.bar(nd, "Gloss", [(x, .530), (x + .004, .684)], .014, .016, n=4)
        for a, c in s.TB:
            for i in range(4):  # vertical light slats
                x = a + .031 + i * .046
                s.bar("body", "TailEmit", [(x, .641), (x, .726)], .030, .020, False, n=4)
        s.lights((.625, .607), (.56, .684), .3725, (.52, .205), (.036, .050), (.18, .18), plate_in=-.006)

    def extras(s):
        k, S = s.k, s.surf
        inner = Outline([(-.95, .500, .02), (.505, .515, .01), (.505, .700, .01), (-.95, .705, .02)])
        for n in range(3):
            nd = f"part_bumperF_{n}"
            k.add(nd, "Trim", lattice(S, inner, (0, .51, .50, .705), .032, "bars", .042, .0050, .02))
            k.add(nd, "Trim", lattice(S, s.GR, (0, .80, .50, .705), .045, "vbars", .105, .005, .02))
        s.wipers([(.50, -.65), (-.02, -.69)], (-82, -85), (.46, .46), "Chrome")
        k.put("body", mirror_unit((.930, .955, -.30), .150, .095, .11, body="Chrome", arm_to=(.820, .882, -.33)))
        k.add("body", "Chrome", handle(S, .505, .760, .12))
        s.front(1, F1(), [("Trim", s.AIR[1], (0, .67, .205, .385), .03, "mesh", .05, .003)], (.125, .040, "Gloss"))
        s.front(2, F2(), [("Trim", s.AIR[2], (0, .67, .205, .385), .03, "mesh", .05, .003)], (.110, .070, "Carbon"), rods=(.42, .11, .19, -2.42))
        k.add("part_bumperF_0", "Trim", lattice(S, s.AIR[0], (0, .67, .205, .385), .03, "mesh", .05, .003))
        s.rear(R1(), .8, 1.35)
        k.put("part_bumperR_1", wheelie_bars(s.ze - .06, s.ze + .60, .22, .085, .26), sym=False)
        k.put("part_bumperR_1", chute(.42, .3725, s.rear_z(.42, .3725) + .05), sym=False)
        s.hood(1, Cowl(), -.45); s.hood(2, s.body, -.45)
        k.put("part_hood_2", blower(S, -1.32), sym=False)
        k.add("part_skirt_1", "Gloss", blade(S, s.zf + s.Ra + .01, s.zr - s.Ra - .01, .145, .035, up_h=.065))
        k.add("part_spoiler_0", None, None)
        k.add("part_spoiler_1", "Paint", decklip(S, 2.17, lambda x: 2.375 - .09 * (x / .8) ** 2, .080, .78, over=.030), sym=False)
        k.put("part_spoiler_2", gt_wing(S, 2.08, 1.13, 1.56, .22, foot_x=.60, foot_z=2.16, plate_h=.03, attack=8, mat="Paint", stand="Paint"), sym=False)
        k.put("part_spoiler_3", gt_wing(S, 2.05, 1.20, 1.52, .42, foot_x=.46, foot_z=2.12, plate_h=.26, attack=12, mat="Gloss", stand="Chrome"), sym=False)
        s.arches(.030, .080, .12)


if __name__ == "__main__":
    main(Stormjaw)
