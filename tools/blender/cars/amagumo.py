"""amagumo – Japanese mid-engine supercar: cab-forward, black canopy, side intakes, one thin tail light line"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon.std import *

ZF, ZR = -1.32, 1.32


class Shape(Body):
    ledge = (0.6, .022); shelf = (.455, 0.42, .006); bonnet = (.34, .42, .003)
    plan = C([(-2.34, .830), (-2.0, .905), (-1.6, .950), (-1.32, .958), (-.7, .908), (-.2, .895), (.4, .925), (1.0, .972), (1.32, .985), (1.8, .965), (2.22, .885)], .13)
    waist = C([(-2.2, .52), (-1.3, .60), (-.3, .62), (.6, .68), (1.4, .74), (2.2, .78)], .18)
    sect = C([(-.55, -.110), (-.42, -.075), (-.28, -.032), (-.12, -.004), (0, 0), (.08, -.010), (.18, -.045), (.30, -.115)], .035)
    top = C([(-2.4, .520), (-2.1, .585), (-1.7, .675), (-1.32, .745), (-1.0, .795), (-.6, .815), (.2, .835), (.8, .885), (1.3, .930), (1.8, .935), (2.25, .915)], .12)
    crown = C([(-2.2, .06), (-1.2, .02), (0, .03), (1.5, .03), (2.2, .05)], .15)
    r_sh = C([(-2.2, .050), (-1.3, .060), (0, .06), (1.4, .070), (2.2, .040)], .1)
    nose = C([(.10, -2.10), (.16, -2.195), (.24, -2.255), (.34, -2.270), (.42, -2.255), (.50, -2.205), (.57, -2.120), (.66, -1.94)], .022)
    nosebow = C([(0, 0), (.3, .030), (.55, .095), (.76, .200), (.92, .36)], .06)
    tail = C([(.10, 1.92), (.2, 2.01), (.32, 2.085), (.46, 2.130), (.58, 2.135), (.68, 2.128), (.80, 2.150), (.88, 2.170), (.96, 2.145)], .016)
    tailbow = C([(0, 0), (.4, .018), (.7, .070), (.92, .185)], .06)
    rocker = K(.125)
    r_corner = .11; r_rock = .04
    ws = (-1.10, .765, 26, .20); wsconv = .10; wsL = .90
    bl = (1.90, .890, 15.5, .10); blconv = .06; blL = 1.0
    roof = C([(-.6, 1.115), (-.25, 1.172), (.05, 1.190), (.4, 1.180), (.8, 1.135), (1.3, 1.06)], .14)
    roofcrown = .050; r_roof = .085; r_pil = .035; r_hdr = .14; r_brow = .20; r_base = .030
    belt = C([(-1.2, .765), (-.6, .790), (0, .815), (.6, .865), (1.2, .925), (1.9, .930)], .13)
    cabw = C([(-1.2, .660), (-.8, .725), (-.3, .755), (.2, .735), (.7, .665), (1.2, .560), (1.9, .420)], .15)
    tumble = C([(-.1, .02), (0, 0), (.2, -.085), (.40, -.215)], .06)
    flares = ((ZF, .335, .366, .012, .12), (ZR, .335, .366, .016, .14))

    def extra_top(s, x, y, z):
        f = .055 * step(x, .45, .74) * step(z, -2.1, -1.5) * (1 - step(z, -1.1, -.6))      # wing crests
        valley = -.018 * bump(x, .40 + .10 * (z + 1.6), .12) * step(z, -2.0, -1.6) * (1 - step(z, -1.25, -1.05))
        r = .026 * step(x, .55, .84) * step(z, .5, 1.0) * (1 - step(z, 1.7, 2.1))
        return f + valley + r

    def extra_side(s, x, y, z):
        # door hollow that feeds the engine intake, and a blade-like sill
        k = step(z, -.75, .20) * (1 - step(z, .50, .62))
        h = -.050 * k * bump(y, .535 + .09 * z, .150)
        sill = .024 * step(z, -.95, -.80) * (1 - step(z, .88, .96)) * (1 - step(y, .200, .245))
        return h + sill

    def cowl(s, x):
        return .800 - .04 * x * x

    def deckline(s, x):
        return .930 + .02 * x * x


class F1(Shape):
    def extra_nose(s, x, y, z):
        return -.035 * (1 - step(y, .16, .28))


class F2(Shape):
    def extra_nose(s, x, y, z):
        return -.070 * (1 - step(y, .16, .34))

    def extra_side(s, x, y, z):
        return Shape.extra_side(s, x, y, z) + .025 * (1 - step(y, .20, .38)) * (1 - step(z, -2.0, -1.78))


class R1(Shape):
    def extra_tail(s, x, y, z):
        return .050 * (1 - step(y, .26, .44))


class Amagumo(Std):
    id = "amagumo"; plate_f = 0.405; wb = 2.64; R = .335; Ra = .366; track = (.767, .825); wide = (.012, .038); tyre = .265; xin = .52
    body = Shape(); seat_z = -.18; dash = (-.68, .775); rear_seat = None; floor = .145
    lining_z = (-1.25, .75)
    HL = Outline([(.455, .515, .012), (.62, .530, .015), (.800, .585, .012), (.835, .640, .014), (.74, .628, .02), (.60, .592, .02), (.47, .548, .012)])
    LO = [Outline([(-.6, .165, .02), (.360, .165, .03), (.300, .285, .04), (-.6, .300, .02)]),
          Outline([(-.6, .150, .02), (.390, .150, .03), (.330, .295, .04), (-.6, .310, .02)]),
          Outline([(-.6, .140, .02), (.440, .140, .03), (.360, .330, .04), (-.6, .345, .02)])]
    FO = [Outline([(.450, .185, .02), (.775, .200, .03), (.800, .400, .03), (.700, .425, .03), (.500, .330, .03)]),
          Outline([(.470, .170, .02), (.795, .185, .03), (.815, .415, .03), (.705, .440, .03), (.500, .340, .03)]),
          Outline([(.500, .160, .02), (.820, .175, .03), (.840, .440, .03), (.715, .465, .03), (.520, .360, .03)])]
    LINE = Outline([(-.9, .752, .008), (.860, .752, .010), (.890, .790, .010), (-.9, .790, .008)])

    def design(s, sh):
        b, X, Y, Z = s.body, s.X, s.Y, s.Z
        if s.stock:
            rear = lambda z, y: (z - (.565 - .55 * (y - .85))) * .87
            # engine cover glass between two painted spines
            eng = lambda p: smax(smax(X(p) - (.455 - .13 * step(Z(p), .9, 1.8)), .62 + .25 * X(p) ** 2 - Z(p), .05), smax(Z(p) - 1.72 + .15 * X(p) ** 2, .86 - Y(p), .001), .05)
            s.glass(sh, (.052, .045, .08), dlo=(.060, .056, .010, .045), rear=rear, frit=.024, seal=.011, bl_g=eng)
            # black canopy: roof skin between the glass areas
            can = lambda p: smax(smax(smax(Y(p) * 0 + .93 - Y(p), X(p) - .53, .03), Z(p) - .56 - .25 * X(p) ** 2, .03), -.62 - Z(p), .01)
            sh.cut(can, "canopy", ["paint"]); s.reg["canopy"] = R_("GlassDark", .002, wall="Trim")
            # side intake at the end of the door hollow
            it = Outline([(.585, .335, .03), (.700, .330, .04), (.835, .690, .05), (.700, .760, .04), (.620, .640, .05)])
            s.recess(sh, lambda p: smax(it(Z(p), Y(p)), .5 - X(p), .001), "intake", "Grille", .110, "Gloss", dir=(-.80, 0, .60))
            sl = lambda p: smax(Y(p) - .205, smax(-.93 - Z(p), Z(p) - .93, .01), .004)
            sh.cut(sl, "sill", ["paint"]); s.reg["sill"] = R_("Gloss")
            s.recess(sh, s.fr(s.LINE, 1.9, False), "tline", "TailGlass", .003, "Trim", dir=(0, 0, -1))
            tp = Outline([(-.9, .615, .02), (.760, .615, .03), (.850, .738, .02), (-.9, .738, .02)])
            s.recess(sh, s.fr(tp, 1.8, False), "tailpanel", "Grille", .035, "Trim", dir=(0, 0, -1))
        if s.F:
            s.recess(sh, lambda p: smax(s.HL(X(p), Y(p)), Z(p) + 1.50, .01), "lens", "HeadlightGlass", .002)
            s.mouth(sh, s.LO[s.nf], -1.9, .11, name="low", wallm="Gloss")
            s.mouth(sh, s.FO[s.nf], -1.75, .115, "Grille", name="fog", wallm="Gloss")
            s.panel(sh, lambda p: smax(Y(p) - .475 - .16 * step(X(p), .72, .95), Z(p) + 1.50, .01), "bF_", s.nF, floor=True)
        if s.H:
            v = Outline([(.150, -1.70, .02), (.400, -1.62, .025), (.430, -1.50, .025), (.180, -1.56, .02)])   # radiator outlet
            s.recess(sh, s.tp(v, .5), "h_vent", "Grille", .034, "Gloss", node=s.nH)
            if s.nh == 2:
                v2 = Outline([(.180, -1.48, .015), (.430, -1.41, .015), (.445, -1.36, .015), (.190, -1.43, .015)])
                s.recess(sh, s.tp(v2, .5), "h_vent2", "Grille", .028, "Gloss", node=s.nH)
            g = lambda p: smax(smax(X(p) - (.420 + .150 * step(Z(p), -2.0, -1.2)), Z(p) + 1.150 - .24 * X(p) ** 2, .05), smax(-(Z(p) + 2.080 - 1.0 * b.nosebow(X(p))), .45 - Y(p), .001), .05)
            s.panel(sh, g, "h_", s.nH, "Paint" if s.nh < 2 else "Carbon")
            if s.stock:
                s.cowl(sh, -1.145, .24, .56)
        if s.Rr:
            pn = Outline([(-.4, .435, .02), (.275, .435, .02), (.275, .562, .02), (-.4, .562, .02)])
            s.tailhole(sh, pn, 1.95, .016, "Trim", "Paint", "plate", ("paint",))
            d = [Outline([(-.8, .09, .02), (.720, .09, .02), (.640, .330, .03), (.33, .370, .05), (-.8, .370, .02)]), Outline([(-.8, .07, .02), (.780, .07, .02), (.700, .385, .03), (.35, .405, .05), (-.8, .405, .02)])][s.nr]
            s.tailhole(sh, d, 1.7, .07, "Underbody" if not s.nr else "Carbon", "Gloss")
            s.panel(sh, lambda p: smax(Y(p) - .600, 1.50 - Z(p), .002), "bR_", s.nR, floor=True)
        if s.stock:
            s.doorset(sh, C([(.12, -.83), (.35, -.865), (.7, -.87), (1.1, -.70)], .05), C([(.12, .46), (.35, .50), (.6, .555), (.85, .56), (1.2, .45)], .05), lambda y: .585 - .55 * (y - .85), (.36, .735), .215, None)

    def lamps(s):
        k, S = s.k, s.surf
        s.bucket("lens", .060, rim="Gloss")
        # five square light cells on a rising line and a daytime blade above them
        for i in range(5):
            t = i / 4
            x, y = .545 + .215 * t, .552 + .042 * t
            c = np.array([x, y, s.front_z(x, y) + .034])
            k.add("body", "Chrome", revolve([(.0215, -.008), (.0190, .004), (.0135, .010)], 4, axis=(.25, .1, -1), center=c))
            k.add("body", "HeadlightEmit", dome(c, .0125, .007, (.25, .1, -1), 10, 2, .004))
        s.bar("body", "HeadlightEmit", [(.480, .536), (.60, .578), (.74, .614), (.815, .630)], .008, .020, n=9)
        s.bar("body", "TailEmit", [(0, .771), (.862, .771)], .016, .016, False, n=19)
        s.bar("body", "SignalEmit", [(.690, .700), (.790, .700)], .020, .020, False, n=5)
        s.bar("body", "TailEmit", [(.560, .660), (.740, .660)], .016, .018, False, n=6)
        s.lights((.650, .575), (.60, .771), .4985, (.075, .300), (.044, .052), (.16, .18))

    def extras(s):
        k, S = s.k, s.surf
        k.add("part_bumperF_0", "Trim", lattice(S, s.LO[0], (0, .37, .165, .30), .040, "mesh", .045, .0032))
        k.add("part_bumperF_0", "Gloss", lattice(S, s.FO[0], (0, .81, .185, .425), .050, "bars", .060, .006, .03))
        k.add("body", "Trim", lattice(S, Outline([(-.9, .615, .02), (.760, .615, .03), (.850, .738, .02), (-.9, .738, .02)]), (0, .85, .615, .738), .018, "mesh", .035, .0028, front=False))
        # louvres over the engine glass
        for i in range(4):
            z = .86 + i * .20
            w = .40 - .13 * float(step(np.array([z]), .9, 1.8)[0])
            x = np.linspace(0, w, 7)
            y0 = fill(S.down(x, np.full(7, z))); y1 = fill(S.down(x, np.full(7, z + .085)))
            m = grid(np.stack([np.stack([x, y0 + .018, np.full(7, z)], 1), np.stack([x, y0 + .024, np.full(7, z + .004)], 1), np.stack([x, y1 + .010, np.full(7, z + .085)], 1), np.stack([x, y1 + .003, np.full(7, z + .080)], 1)]), angle=30)
            k.add("body", "Gloss", m if m.n[:, 1].sum() > 0 else m.flip())
        k.add("body", "Trim", wiper(S, (.42, -1.10), np.radians(-80), .60), sym=False)
        k.put("body", mirror_unit((.990, .905, -.62), .200, .105, .15, body="Gloss", arm_to=(.800, .815, -.68), yaw=.18))
        k.add("body", "Gloss", handle(S, .36, .735, .13))
        k.add("part_bumperR_0", "Trim", fins(S, (-.46, -.30, .30, .46), .125, .31, s.ze - .26, s.ze - .09), sym=False)
        s.front(1, F1(), [("Trim", s.LO[1], (0, .40, .15, .31), .03, "mesh", .045, .003), ("Gloss", s.FO[1], (0, .82, .17, .44), .05, "bars", .060, .006, .03)], (.085, .045, "Carbon"), z1=-1.4, y1=.72)
        s.front(2, F2(), [("Trim", s.LO[2], (0, .45, .14, .345), .02, "mesh", .05, .003), ("Gloss", s.FO[2], (0, .85, .16, .465), .05, "bars", .060, .006, .03)], (.078, .090, "Carbon"),
                [(.25, -2.02, -1.78, .070, .06), (.35, -2.00, -1.78, .055, .05)], (.34, .08, .16, 0), z1=-1.4, y1=.72)
        S3 = s.rear(R1(), .85, 1.3)
        k.add("part_bumperR_1", "Carbon", fins(S3, (-.62, -.46, -.30, .30, .46, .62), .075, .37, s.ze - .20, s.ze + .08), sym=False)
        s.hood(1, s.body, -.8); s.hood(2, s.body, -.8)
        lv = scoop(S, -1.42, -1.17, .20, .040, taper=.85)
        k.put("part_hood_1", lv, sym=False)
        k.add("part_skirt_1", "Carbon", blade(S, s.zf + s.Ra + .01, s.zr - .40, .095, .070, up_h=.075, flick=.05))
        k.add("part_spoiler_1", "Paint", decklip(S, 1.96, lambda x: 2.130 - .15 * (x / .80) ** 2, .070, .78, over=.030), sym=False)
        k.put("part_spoiler_2", gt_wing(S, 1.90, 1.13, 1.56, .25, foot_x=.56, foot_z=1.92, plate_h=.12, attack=7, sweep=.05), sym=False)
        k.put("part_spoiler_3", gt_wing(S, 1.88, 1.27, 1.80, .30, foot_x=.46, foot_z=1.90, two=True, plate_h=.23, swan=True, attack=8), sym=False)
        k.add("part_spoiler_0", None, None)
        s.arches(.045, .055, .110, 11, .150)


if __name__ == "__main__":
    main(Amagumo)
