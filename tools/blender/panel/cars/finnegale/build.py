"""finnegale, 1957 – stage 1 draft (stock body): two-tone pillarless fin cruiser"""
from panel.era_d import *
from panel.era_o import era_wheels, fspath, facing, frenched, tub, build_calm, lod_pieces, crest

INSTALLED = True
FINISH = dict(ao_floor=[("body", "Paint", .60), ("body", "PaintSecondary", .60), ("body", "Grille", .45), ("body", "Chrome", .55), ("body", "Glass", .9)])
R, W, ZF, ZR = .355, .190, -1.50, 1.55


class Shape(Body):
    tub = Pod(-3.6, 3.9, [(-2.5, .84), (-1.5, .865), (0, .865), (1.5, .85), (2.7, .80)], [(-2.5, .28), (-1.9, .205), (2.0, .205), (2.8, .30)],
              [(-2.5, .905), (-2.0, .945), (-1.2, .965), (.2, .965), (1.4, .985), (2.2, .965), (2.8, .915)], cy=.56, n=(3.6, 4.2), cap0=(.3, 1.5), cap1=(.3, 1.5), sm=.18)
    ff = Pod(-3.6, 3.9, [(-2.6, .905), (-2.1, .925), (-1.2, .938), (-.2, .925), (.8, .905), (1.6, .885), (2.7, .84)], .40, [(-2.6, .215), (-1.8, .225), (.5, .215), (2.8, .21)],
             cx=[(-2.6, .705), (-1.5, .735), (.5, .745), (2.8, .715)], cy=.62, n=(2.7, 3.4), cap0=(.3, 1.5), cap1=(.3, 1.5), sm=.18)
    mid = Pod(-3.6, 3.9, [(-2.6, .775), (-2.2, .850), (-1.7, .915), (-1.1, .958), (-.6, .985), (1.0, .985), (1.6, .960), (2.2, .915), (2.8, .845)], .45, [(-2.6, .56), (-1.0, .62), (.5, .68), (2.0, .60), (2.8, .56)],
              cy=.66, n=(2.7, 3), cap0=(.3, 1.5), cap1=(.3, 1.5), sm=.18)
    roof = C([(-.8, 1.300), (-.40, 1.380), (0, 1.400), (.5, 1.402), (.95, 1.378), (1.3, 1.30), (1.7, 1.10)], .09)
    crest = C([(.3, .86), (.8, .905), (1.3, .972), (1.9, 1.080), (2.4, 1.195), (2.9, 1.320)], .12)

    def ws(s, x, y, z):
        return (-.925 + 1.42 * (y - .97) + .16 * x * x - z) * .58

    def side(s, x, y, z):
        return (x - (.775 - .30 * (y - .97) - .9 * np.maximum(y - 1.20, 0) ** 2) + .10 * np.maximum(z - .7, 0) ** 2 + .10 * np.maximum(-.2 - z, 0) ** 2) * .95

    def K(s, x, y, z):
        t = (y - s.roof(z) + .085 * x * x)
        b = (z - 1.66 + 1.42 * (y - .96) + .20 * x * x) * .58
        r = .24 - .14 * step(y, 1.0, 1.34)
        q = smax(s.side(x, y, z), s.ws(x, y, z), r)
        q = smax(q, b, r)
        q = smax(q, t, .055)
        return smax(q, .84 - y, .02)

    def cx(s, y, z):
        return .800 + .10 * (y - .85) - .035 * step(z, 2.0, 2.8)

    def fin(s, x, y, z):
        """blade that grows out of the rear wing and leans outwards"""
        u = s.crest(z) - y; cx = s.cx(y, z)
        t = .0085 + .17 * np.maximum(u, 0) ** .9 + .02 * np.maximum(u, 0)
        return smax((np.abs(x - cx) - np.minimum(t, .15)) * .95, -u * .96, .0035)

    def nose(s, x, y):
        brow = bump(x, .735, .16) * step(y, .70, .84); pod = 1 - step(np.hypot(x - .745, y - .735), .090, .215)
        return -2.395 - .055 * step(y, .50, .86) + .17 * x * x + .12 * np.maximum(x - .70, 0) + .30 * np.maximum(.45 - y, 0) ** 2 - .055 * brow - .115 * pod * (1 - .40 * step(y, .70, .84))

    def tail(s, x, y):
        return 2.560 + .36 * (y - .62) * step(y, .55, .8) - .13 * x * x - .45 * np.maximum(.50 - y, 0) ** 2

    def field(s, x, y, z):
        q = smin(s.tub(x, y, z), s.ff(x, y, z), .035)
        q = smin(q, s.mid(x, y, z), .045)
        f = smax(s.fin(x, y, z), .35 - z, .05)
        q = smin(q, f, .030)
        q = smax(q, (s.nose(x, y) - z) * .95, .050)
        q = smax(q, (z - s.tail(x, y)) * .93, .030)
        q = smin(q, s.K(x, y, z), .022)
        return smax(q, .190 + .05 * step(-z, 1.9, 2.5) + .08 * step(z, 1.9, 2.8) - y, .02)


class Finne(EraCar):
    id = "finnegale"; TRACK = (.800, .800); H = .0125
    lo = (-.02, .12, -2.66); hi = (1.06, 1.46, 2.90)


def build(h=None, **_):
    f = Shape(); c = Finne(f); c.R, c.TYRE, c.ZF, c.ZR = R, W, ZF, ZR; sh = c.sheet(float(h) if h else None); X = xyz
    era_wheels(c, rim=15, rimK=.63, white=(.695, .835), tall=True, drum=True, neon=(.70, .175, -.95, 1.0))
    BY = lambda z: .987 - .004 * (z > 9)
    sh.cut(lambda p: .990 - p[:, 1], "upper", ["paint"], lambda q: (q[:, 2] > -1.1) & (q[:, 2] < 1.85) & (q[:, 0] < .785)); c.region("upper", "PaintSecondary", back="Interior")
    # panoramic screens with upright pillars
    za = lambda y: -.415 - .20 * (y - .99); zc = lambda y: 1.175 - .62 * (y - .99)
    def ws(p):
        x, y, z = X(p); q = smax(y - 1.330 + .07 * x * x, 1.004 - y, .02); return smax(q, z - za(y), .10)
    def bl(p):
        x, y, z = X(p); q = smax(y - 1.322 + .05 * x * x, 1.012 - y, .02); return smax(q, zc(y) - z, .12)
    DLO = Outline([(za(1.0) + .040, 1.002, .012), (.945, 1.002, .03), (.800, 1.235, .12), (.690, 1.296, .07), (za(1.300) + .040, 1.304, .045)])
    for g, nm, w in ((ws, "ws", lambda q: q[:, 2] < 0), (zy(DLO), "dlo", lambda q: q[:, 0] > .45), (bl, "bl", lambda q: (q[:, 2] > .6) & (q[:, 2] < 1.74) & (q[:, 0] < .785))):
        sh.cut(g, nm, ["paint", "upper"], w); c.region(nm, "Glass", .005, wall="Trim")
    # cream flash on the flank, framed in chrome
    FL = Outline([(-.86, .742, .012), (.75, .792, .8), (1.7, .880, .8), (2.90, 1.030, .02), (2.90, .74, .05), (2.90, .578, .03), (1.35, .665, .8), (.55, .655, .8)])
    def flash(p):
        x, y, z = X(p); return np.maximum(np.maximum(FL(z, y), (z - f.tail(x, y) + .030)), f.cx(y, z) + .004 - x)
    sh.cut(flash, "flash", ["paint"], lambda q: (q[:, 0] > .60) & (q[:, 2] > -1.0)); c.region("flash", "PaintSecondary")
    # arches
    Ra = R + .036
    sh.cut(lambda p: np.hypot(p[:, 2] - ZF, p[:, 1] - R) - Ra, "void", ["paint", "flash"], lambda q: q[:, 0] > .45)
    RA = Outline([(ZR - .415, .02, .01), (ZR + .435, .02, .01), (ZR + .405, .46, .28), (ZR + .25, .662, .22), (ZR - .24, .662, .22), (ZR - .395, .46, .28)])
    sh.cut(zy(RA), "void", ["paint", "flash"], lambda q: q[:, 0] > .45)
    # doors, bonnet, lid
    DO = Outline([(-.545, .262, .05), (.88, .262, .05), (.985, .60, .4), (.975, 1.6, .02), (-.370, 1.6, .02), (-.370, .965, .01), (-.53, .90, .05)])
    sh.gap(zy(DO), .0042, only=("paint", "flash"), where=lambda q: (q[:, 0] > .55) & (q[:, 2] > -.7) & (q[:, 2] < 1.1) & (q[:, 1] < .992))
    HO = Outline([(-.7, -2.60, .01), (.50, -2.60, .03), (.525, -1.6, .6), (.575, -1.03, .05), (-.7, -1.075, .01)])
    sh.gap(lambda p: smax(HO(np.abs(p[:, 0]), p[:, 2]), .792 - p[:, 1], .03), .0042, where=lambda q: (q[:, 1] > .74) & (q[:, 2] < -.9))
    LI = Outline([(-.7, 1.74, .01), (.52, 1.72, .06), (.545, 2.2, .5), (.50, 3.2, .05), (-.7, 3.2, .01)])
    sh.gap(lambda p: smax(LI(np.abs(p[:, 0]), p[:, 2]), .540 - p[:, 1], .05), .0042, where=lambda q: (q[:, 2] > 1.5) & (q[:, 1] > .5))
    # grille, lamps
    GR = Outline([(-.600, .705, .05), (-.25, .738, .4), (0, .722, .2), (.25, .738, .4), (.600, .705, .05), (.560, .500, .05), (-.560, .500, .05)])
    sh.cut(xy(GR), "grille", ["paint"], lambda q: q[:, 2] < -2.0); c.region("grille", "Grille", .075, wall="Gloss", dir=(0, 0, 1))
    LX, LY, LR = .745, .735, .086
    HL = ellipse(LX, LY, LR, LR, 48); sh.cut(xy(HL), "lens", ["paint"], lambda q: q[:, 2] < -2.0); c.region("lens", "Paint", drop=True)
    TL = Outline([(.722, .640, .018), (.790, .640, .018), (.798, .90, .2), (.811, 1.170, .005), (.795, 1.170, .005), (.752, .90, .2)])
    sh.cut(lambda p: np.maximum(TL(p[:, 0], p[:, 1]), f.tail(p[:, 0], p[:, 1]) - .030 - p[:, 2]), "tl", ["paint", "flash"], lambda q: q[:, 2] > 2.3); c.region("tl", "TailGlass", .006, wall="Chrome", dir=(0, 0, -1))
    sh.cut(lambda p: f.crest(p[:, 2]) - .013 + .05 * (1 - step(p[:, 2], 1.60, 2.00)) - p[:, 1], "crest", ["paint"], lambda q: (q[:, 2] > 1.55) & (np.abs(q[:, 0] - f.cx(q[:, 1], q[:, 2])) < .034) & (q[:, 1] > .90)); c.region("crest", "Paint", drop=True)     # clean edge below the chrome moulding
    sh.cut(lambda p: p[:, 1] - (.222 + .05 * step(-p[:, 2], 1.9, 2.5) + .08 * step(p[:, 2], 1.9, 2.8)), "floor", ["paint"]); c.region("floor", "Underbody")
    build_calm(c); lod_pieces(c, budget=2500)

    # bright work ----------------------------------------------------------------------
    ring(c, DLO, "side", .0075, .0055); ring(c, GR, "front", .011, .012, 130); ring(c, TL, "back", .0070, .008, 80)
    # flash frame, led on to the lamp as one spear
    up_, lo_ = FL.p[:], None
    line(c, [(-2.30, .742), (-1.6, .740), (-.86, .742), (.75, .788), (1.7, .876), (2.30, .952), (2.56, .985)], "side", .0095, .0090, 130, (.25, .05))
    line(c, [(-.84, .740), (-.2, .697), (.55, .660), (1.35, .662), (2.0, .626), (2.475, .594)], "side", .0080, .0080, 90, (.05, .05))
    z = np.linspace(-.98, 1.06, 60); c.strip(c.side(z, 0 * z + .285), .0110, .007)
    # crests of the fins and the belt
    z = np.linspace(.72, 2.66, 70); z = np.linspace(1.00, 2.735, 80); y = f.crest(z) - .012; crest(c, np.c_[f.cx(y, z), y, z], .0135, taper=np.clip((z - .99) / .10, .1, 1) * np.clip((2.76 - z) / .06, .4, 1))
    def border(nm):
        """edge loop of the pane, straight from the sheet"""
        lab = sh.lab == sh.names.index(nm); e = np.sort(np.concatenate([sh.t[lab][:, [0, 1]], sh.t[lab][:, [1, 2]], sh.t[lab][:, [2, 0]]]), 1); u, n = np.unique(e, axis=0, return_counts=True); u = u[n == 1]
        u = u[~((sh.v[u[:, 0], 0] == 0) & (sh.v[u[:, 1], 0] == 0))]; nb = {}
        for a, b in u:
            nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
        s_ = [k for k, v in nb.items() if len(v) == 1]; s_ = min(s_, key=lambda k: sh.v[k, 1]); L = [s_]; seen = {s_}
        while True:
            q = [k for k in nb[L[-1]] if k not in seen]
            if not q: break
            L.append(q[0]); seen.add(q[0])
        P = sh.v[L]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.linspace(0, d[-1], 130); return np.stack([np.interp(q, d, P[:, k]) for k in range(3)], 1)
    for nm in ("ws", "bl"):
        c.strip(border(nm), .0100, .0075)
    # grille: fine uprights and a gull wing bar that floats in front of them
    fz = lambda x, y, d: np.array([x, y, float(c.front([abs(x)], [y])[0, 2]) + d])
    for i in range(-14, 15):
        x = i * .040; y = np.array([q for q in np.linspace(.49, .75, 40) if GR(x, q) < 0]); c.add("Chrome", tube([fz(x, y.min(), .058), fz(x, y.max(), .058)], .0042, 6), sym=False)
    for dy in (-.045, .045):
        xs = np.linspace(-.56, .56, 15); c.add("Chrome", tube([fz(x, .618 + dy, .052) for x in xs], .0042, 6), sym=False)
    xs = np.linspace(-.655, .655, 41); gy = .612 + .060 * np.abs(xs / .655) ** 1.3 + 0 * xs
    c.add("Chrome", sweep(np.array([fz(x, y, -.006) for x, y in zip(xs, gy)])[::-1], [(.030, 0), (.022, .017), (.0, .022), (-.02, .014), (-.02, -.014), (0, -.022), (.022, -.017)], k=np.clip((.66 - np.abs(xs)) / .2, .25, 1)), sym=False)
    c.add("Chrome", out(revolve([(.0006, -.050), (.022, -.042), (.040, -.018), (.046, .010), (.040, .03)], 30, axis=(0, 0, 1), center=fz(0, .612, -.020))), sym=False)
    # lamps
    zr = c.front(HL.p[:, 0], HL.p[:, 1])[:, 2].min(); z0 = float(c.front([LX], [LY])[0, 2]); zl = frenched(c, LX, LY, LR, zr - z0 + .030); c.add("HeadlightGlass", dome((LX, LY, zr + .012), LR * .96, .016, (0, 0, -1), 32, 5, .002))
    c.add("Chrome", out(revolve([(LR * 1.09, .150), (LR * 1.10, .0), (LR * 1.07, -.012), (LR * 1.01, -.013), (LR * .96, .0), (LR * .95, .035)], 40, axis=(0, 0, 1), center=(LX, LY, zr + .004)), np.array([LX, LY, zr + .03])))
    P = []
    for y in np.linspace(.668, 1.120, 13):
        q = c.front([.759 + .042 * max(0, y - .68) / .47], [y], True)[0]; P.append(q - [0, 0, .016])
    ya = np.linspace(.645, 1.165, 14); xl, xr = [np.interp(ya, [.64, .90, 1.17], k) for k in ((.722, .752, .795), (.790, .798, .811))]; zb = f.tail(.78, ya) - .034     # dark bed, else one looks through the lens
    c.add("Gloss", facing(grid(np.stack([np.c_[xl, ya, zb], np.c_[xr, ya, zb]])), (0, 0, 1)))
    for q in P:
        c.add("TailEmit", dome(q, .0085 if q[1] < .95 else .0055, .006, (0, 0, 1), 10, 3, .001))
    # a chrome cone closes the foot of each lamp
    q = c.front([.756], [.600], True)[0]; c.add("Chrome", out(revolve([(.0006, .085), (.012, .078), (.026, .052), (.040, .018), (.046, -.006), (.046, -.03)], 28, axis=(0, 0, 1), center=q)))
    # bonnet spears, script-free badge wings
    for x in (.34,):
        z = np.linspace(-2.25, -1.45, 30); c.strip(c.above(x + .02 * (z + 2.2), z), .0095, .016, taper=np.sin(np.pi * np.linspace(.02, .98, 30)) ** .55)
    z = np.linspace(-2.36, -2.05, 16); c.strip(c.above(0 * z, z), .012, .020, sym=False, taper=np.sin(np.pi * np.linspace(.05, .97, 16)) ** .6)
    for k in range(4):                                                  # four slanted dashes in front of the door
        y = np.linspace(.800, .855, 8); z = -.98 + .050 * k + .30 * (y - .80); c.strip(c.side(z, y), .0075, .0075, taper=np.sin(np.pi * np.linspace(.08, .92, 8)) ** .5)
    # bumpers ------------------------------------------------------------------------------
    fb = [(0, -2.515), (.45, -2.500), (.76, -2.415), (.925, -2.27), (.995, -2.00)]
    blade(c, fb, .135, .050, lambda x: .395 + .02 * (x / .9) ** 2, rib=.010, tip=.20); blade(c, [(0, -2.440), (.45, -2.425), (.74, -2.36), (.86, -2.27)], .055, .030, .300, tip=.14)
    for s_ in (1,):                                                     # bullets
        b = np.array([.430, .420, -2.500]); c.add("Chrome", out(revolve([(.0006, -.140), (.018, -.132), (.038, -.108), (.056, -.070), (.067, -.025), (.071, .02)], 34, axis=(.0, .02, 1), center=b), b + [0, 0, -.05]), "part_bumperF_0")
        q = c.front([.735], [.545])[0]; n = tuple(c.normal(q[None])[0]); c.add("SignalEmit", dome(q + np.array(n) * .004, .024, .012, n, 18, 3, .002)); c.add("Chrome", lamp_ring(tuple(q + np.array(n) * .003), .024, .034, n, 22, .008, .003))
    rb = [(0, 2.700), (.45, 2.690), (.76, 2.655), (.930, 2.54), (.995, 2.28)]
    blade(c, rb, .135, .050, lambda x: .430 + .03 * (x / .9) ** 2, "part_bumperR_0", rib=.010, front=False, tip=.20); blade(c, [(0, 2.645), (.45, 2.635), (.74, 2.59), (.86, 2.50)], .055, .030, .315, "part_bumperR_0", front=False, tip=.14)
    for x in (.430,):
        b = np.array([x, .448, 2.700]); c.add("Chrome", out(revolve([(.046, .030), (.052, .050), (.060, .052), (.067, .030), (.070, -.02)], 30, axis=(0, 0, 1), center=b), b), "part_bumperR_0"); c.add("Underbody", revolve([(0, .010), (.047, .032)], 24, axis=(0, 0, 1), center=b), "part_bumperR_0")
    for nd, z, k in (("part_bumperF_0", -2.49, 1), ("part_bumperR_0", 2.67, -1)):
        c.add("Trim", tube([(.40, .36, z + k * .02), (.40, .33, z + k * .40)], .020, 7), nd)
    plate_front(c, .272, -2.485); plate_rear(c, .640, 2.620, .40, .088, -8); c.add("Chrome", out(box((0, .697, 2.632), (.26, .016, .050), .005)), sym=False)
    # handles, mirror, wipers
    handle(c, .68, .895, .150); mirror_round(c, c.side([-.50], [.935])[0] + [-.05, .01, 0], (.955, 1.035, -.53), .056)
    wipers(c, ((-.34, -1.00), (.34, -1.00)), ((-.40, 1.10), (.28, 1.10)))
    # wheel houses, cabin
    c.well(ZF, Ra, .54, lambda z, y: c.side(z, np.maximum(y, .26))[:, 0] - .004); c.well(ZR, R + .09, .54, .90)
    fl = .25; tub(c, lambda z: .76 - .13 * step(z, .98, 1.12), fl, .975, -.80, 1.30)
    dashboard(c, .700, .990, -.46, .16, .17); gauges(c, [(-.40, .925, .058), (-.27, .925, .034), (-.53, .925, .034), (.0, .925, .030)], lambda x: -.445 - .16 * (x / .70) ** 2)
    steering(c, -.40, .925, -.13, .205, 34, 2, rim="PaintSecondary")
    c.add("PaintSecondary", spoon(1.34, .15, .52).transform(rx(5), (0, fl + .25, .30)), sym=False); c.add("PaintSecondary", spoon(1.32, .15, .56).transform(rx(106), (0, fl + .54, .60)), sym=False)
    c.add("PaintSecondary", spoon(1.26, .15, .48).transform(rx(5), (0, fl + .25, 1.06)), sym=False); c.add("PaintSecondary", spoon(1.24, .15, .50).transform(rx(108), (0, fl + .50, 1.36)), sym=False)
    c.add("Interior", up(grid(np.array([[[-.62, .925, 1.30], [.62, .925, 1.30]], [[-.42, .905, 1.56], [.42, .905, 1.56]]]))), sym=False)
    c.empties((LX, LY, zl), (.800, .80, 2.63), (0, .640, 2.63), (.430, .448, 2.75), (-.38, 1.14, .34))
    return c
