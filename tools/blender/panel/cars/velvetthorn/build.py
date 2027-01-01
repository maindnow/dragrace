"""velvetthorn, 1950 – stage 1 draft (stock body): chopped lead sled, skirts, chrome teeth"""
from panel.era_d import *
from panel.era_o import era_wheels, fspath, facing, frenched, tub, build_calm, lod_pieces

INSTALLED = True
FINISH = dict(ao_floor=[("body", "Paint", .60), ("body", "Grille", .45), ("body", "Chrome", .55), ("body", "Glass", .9)])
R, W, ZF, ZR = .350, .185, -1.45, 1.45


class Shape(Body):
    tub = Pod(-2.40, 3.9, [(-2.5, .70), (-1.6, .80), (.2, .80), (1.2, .80), (2.1, .76), (2.8, .66)], [(-2.5, .30), (-1.9, .215), (1.9, .215), (2.8, .33)],
              [(-2.45, .70), (-2.1, .83), (-1.5, .905), (-.6, .925), (.3, .925), (1.2, .915), (2.0, .86), (2.75, .70)], cy=.50, n=(3.6, 3.4), cap0=(.34, 1.5), cap1=(.50, 1.5), sm=.16)
    ff = Pod(-2.47, 1.90, [(-2.5, .795), (-2.1, .862), (-1.5, .905), (-.8, .905), (-.1, .884), (.6, .845), (1.2, .79), (1.9, .70)], .34, [(-2.5, .235), (-1.9, .285), (-.4, .290), (.5, .275), (1.2, .22), (1.9, .12)],
             cx=[(-2.5, .635), (-1.5, .655), (.2, .655), (1.9, .66)], cy=.57, n=(2.15, 3.2), cap0=(.34, 1.3), cap1=(1.0, 1.2), shear=-.10, ys=.6, sm=.16)
    rf = Pod(.12, 3.9, [(.1, .76), (.6, .860), (1.15, .906), (1.7, .886), (2.3, .815), (2.8, .735)], .30, [(.1, .20), (.8, .295), (1.5, .325), (2.2, .280), (2.8, .19)],
             cx=[(.3, .69), (.9, .655), (2.0, .645), (2.8, .60)], cy=.56, n=(2.2, 3.0), cap0=(1.0, 1.3), cap1=(.50, 1.5), shear=-.36, ys=.6, sm=.14)
    mid = Pod(-2.40, 3.9, [(-2.45, .745), (-2.15, .885), (-1.7, .962), (-1.1, 1.000), (-.55, 1.022), (.9, 1.015), (1.5, .968), (2.1, .862), (2.75, .69)], .40,
              [(-2.4, .44), (-1.6, .535), (-.7, .655), (.3, .735), (.9, .735), (1.4, .66), (2.0, .56), (2.7, .48)], cy=.60, n=(2.5, 3), cap0=(.42, 1.5), cap1=(.60, 1.5), sm=.16)
    roof = C([(-.7, 1.17), (-.35, 1.290), (0, 1.338), (.4, 1.352), (.8, 1.325), (1.2, 1.235), (1.6, 1.09), (1.9, .95)], .10)

    def ws(s, x, y, z):
        return (-.66 + 1.42 * (y - 1.0) - .25 * (y - 1.0) ** 2 * 2 + .10 * x + .26 * x * x - z) * .58

    def box(s, x, y, z):
        side = (x - (.735 - .40 * (y - 1.0) - .9 * np.maximum(y - 1.13, 0) ** 2) + .15 * np.maximum(z - .45, 0) ** 2 + .05 * np.maximum(-z, 0) ** 2) * .93
        t = (y - s.roof(z) + (.15 + .10 * np.maximum(z - .5, 0)) * x * x) * np.interp(z, [.3, 1.5], [1, .90])
        return smax(side, t, .085)

    def K(s, x, y, z):
        q = smax(s.box(x, y, z), s.ws(x, y, z), .035)
        return smax(q, .86 - y, .02)

    def field(s, x, y, z):
        q = smin(s.tub(x, y, z), s.ff(x, y, z), .05)
        q = smin(q, s.rf(x, y, z), .07)
        q = smin(q, s.mid(x, y, z), .055)
        q = smin(q, s.K(x, y, z), .045 + .07 * step(z, .7, 1.5))
        # one common tail surface, rounded in plan and side view
        q = smax(q, (z - 2.585 + 1.25 * np.maximum(y - .50, 0) ** 2 + .5 * np.maximum(.50 - y, 0) ** 2 + .30 * x * x + .22 * np.maximum(x - .45, 0) ** 2) * .93, .17)
        return smax(q, .172 + .05 * step(-z, 1.9, 2.5) + .10 * step(z, 1.9, 2.8) - y, .02)


class Velvet(EraCar):
    id = "velvetthorn"; TRACK = (.790, .762); H = .0125
    lo = (-.02, .10, -2.60); hi = (1.04, 1.42, 2.90)


def teeth(c, MO):
    """mouth: chrome bar with nine hanging fangs, the middle one the longest"""
    f = lambda x, y, d: np.array([x, y, float(c.front([abs(x)], [y])[0, 2]) + d])
    xs = np.linspace(-.545, .545, 31); yb = lambda x: .604 - .10 * np.abs(x) ** 2.4 * 2
    c.add("Chrome", sweep(np.array([f(x, yb(x), .020) for x in xs])[::-1], [(.024, 0), (.018, .016), (0, .020), (-.014, .012), (-.014, -.012), (0, -.018), (.018, -.014)], k=np.clip((.60 - np.abs(xs)) / .12, .35, 1)), sym=False)
    for i in range(6):
        x = i * .098; h = .112 - .0055 * i * (1 + .3 * i); t = np.linspace(0, 1, 9)
        for s in ((1,) if i == 0 else (1, -1)):
            y = yb(x) + .012 - h * t; P = np.stack([np.full(9, s * x) + s * .010 * t, y, np.array([f(x, q, .010)[2] for q in y]) - .016 * np.sin(np.pi * np.clip(t + .15, 0, 1))], 1)
            r = .0225 * np.sqrt(np.clip(1 - (np.abs(t - .28) / .74) ** 2.2, .012, 1)); c.add("Chrome", tube(P, r, 12), sym=False)


def build(h=None, **_):
    f = Shape(); c = Velvet(f); c.R, c.TYRE, c.ZF, c.ZR = R, W, ZF, ZR; sh = c.sheet(float(h) if h else None); X = xyz
    era_wheels(c, rim=14, rimK=.63, white=(.685, .865), tall=True, drum=True, neon=(.66, .165, -.95, .95))
    sh.cut(lambda p: 1.005 - p[:, 1], "upper", ["paint"], lambda q: (q[:, 2] > -.9) & (q[:, 2] < 1.8)); c.region("upper", "Paint", back="Interior")
    def ws(p):
        x, y, z = X(p); q = smax(f.box(x, y, z) + .040, 1.040 - y + .02 * x, .03); q = smax(q, .0075 - x, .002); return np.maximum(q, np.abs(f.ws(x, y, z)) - .014)
    DLO = Outline([(-.385, 1.040, .02), (1.00, 1.030, .03), (1.205, 1.036, .05), (1.03, 1.170, .22), (.62, 1.232, .5), (.16, 1.250, .35), (-.105, 1.232, .05)])
    bl = lambda p: Outline([(-.6, .97, .01), (.47, .99, .09), (.405, 1.53, .14), (-.6, 1.57, .01)])(np.abs(p[:, 0]), p[:, 2])
    for g, nm, w in ((ws, "ws", lambda q: q[:, 2] < .2), (zy(DLO), "dlo", lambda q: q[:, 0] > .35), (bl, "bl", lambda q: (q[:, 1] > .98) & (q[:, 2] > .7))):
        sh.cut(g, nm, ["paint", "upper"], w); c.region(nm, "Glass", .005, wall="Trim")
    sh.cut(lambda p: np.abs(p[:, 2] - .50 - .55 * (p[:, 1] - 1.04)) - .009, "bp", ["dlo"]); c.region("bp", "Chrome", .002)
    # front arch, skirts over the rear wheels
    Ra = R + .034
    sh.cut(lambda p: np.hypot(p[:, 2] - ZF, (p[:, 1] - R) * np.where(p[:, 1] > R, 1.0, .8)) - Ra, "void", ["paint"], lambda q: q[:, 0] > .45)
    SK = Outline([(ZR - .46, .02, .02), (ZR + .47, .02, .02), (ZR + .40, .40, .25), (ZR + .20, .605, .28), (ZR - .18, .630, .30), (ZR - .41, .42, .25)])
    sh.gap(zy(SK), .0045, where=lambda q: (q[:, 0] > .70) & (q[:, 2] > .8))
    sh.cut(lambda p: smax(smax(p[:, 0] - .874, np.abs(p[:, 2] - ZR) - .365, .05), p[:, 1] - .50, .02), "void", ["paint"], lambda q: (q[:, 1] < .55) & (q[:, 0] > .45))
    # doors (shaved), bonnet, lid
    DO = Outline([(-.48, .262, .07), (.60, .262, .10), (.79, .62, .35), (.66, 1.6, .02), (-.40, 1.6, .02), (-.52, .86, .3)])
    sh.gap(zy(DO), .0042, only=("paint",), where=lambda q: (q[:, 0] > .45) & (q[:, 2] > -.7) & (q[:, 2] < .95) & (q[:, 1] < 1.006))
    OF = Outline([(-.455, .98, .01), (.66, .98, .01), (.745, 1.268, .03), (.16, 1.280, .35), (-.138, 1.262, .05)])
    sh.gap(zy(OF), .0042, only=("upper",), where=lambda q: (q[:, 0] > .40) & (q[:, 2] > -.55) & (q[:, 2] < .85) & (q[:, 1] > 1.005))
    HO = Outline([(-.7, -2.30, .01), (.30, -2.285, .15), (.475, -2.02, .25), (.585, -.90, .6), (.56, -.735, .08), (-.7, -.775, .01)])
    sh.gap(lambda p: HO(np.abs(p[:, 0]), p[:, 2]), .0042, where=lambda q: (q[:, 1] > .74) & (q[:, 2] < -.6))
    LI = Outline([(-.7, 1.72, .01), (.44, 1.70, .09), (.47, 2.2, .5), (.40, 3.2, .05), (-.7, 3.2, .01)])
    sh.gap(lambda p: smax(LI(np.abs(p[:, 0]), p[:, 2]), .560 - p[:, 1], .05), .0042, where=lambda q: (q[:, 2] > 1.5) & (q[:, 1] > .5))
    # mouth, lamps
    MO = Outline([(-.58, .575, .05), (-.52, .640, .06), (0, .662, .5), (.52, .640, .06), (.58, .575, .05), (.50, .492, .06), (0, .468, .5), (-.50, .492, .06)])
    sh.cut(xy(MO), "mouth", ["paint"], lambda q: q[:, 2] < -2.0); c.region("mouth", "Grille", .085, wall="Gloss", dir=(0, 0, 1))
    LX, LY, LR = .655, .712, .080
    HL = ellipse(LX, LY, LR, LR, 48); sh.cut(xy(HL), "lens", ["paint"], lambda q: q[:, 2] < -2.0); c.region("lens", "HeadlightGlass", .022, wall="Paint", dir=(0, 0, 1))
    TL = Outline([(.540, .600, .012), (.560, .578, .016), (.735, .640, .014), (.742, .672, .014), (.715, .690, .014)])
    sh.cut(xy(TL), "tl", ["paint"], lambda q: q[:, 2] > 2.0); c.region("tl", "TailGlass", .012, wall="Chrome", dir=(0, 0, -1))
    sh.cut(lambda p: p[:, 1] - (.205 + .05 * step(-p[:, 2], 1.9, 2.5) + .10 * step(p[:, 2], 1.9, 2.8)), "floor", ["paint"]); c.region("floor", "Underbody")
    build_calm(c); lod_pieces(c, budget=2300, tail=.026)

    # bright work ----------------------------------------------------------------------
    ring(c, DLO, "side", .0075, .0055); ring(c, MO, "front", .0125, .012, 120); ring(c, HL, "front", .0075, .006, 60); ring(c, TL, "back", .0055, .005, 60)
    a = np.linspace(1.018, 1.292, 20); c.strip(c.front(0 * a, a), .0085, .006, sym=False)
    fr = lambda y, d=0: (.735 - .40 * (y - 1) - .9 * max(y - 1.13, 0) ** 2) - .042                    # chrome round the screen
    ya = np.linspace(1.060, 1.245, 9); P = [(0, 1.040), (.30, 1.042), (.60, 1.047)] + [(fr(y) - .012, y) for y in ya] + [(.56, 1.272), (.40, 1.290), (.2, 1.297), (0, 1.300)]
    from scipy.interpolate import splprep, splev
    tk, _ = splprep(np.array(P).T, s=2e-5, k=3); W_ = np.array(splev(np.linspace(0, 1, 90), tk)); c.strip(c.front(np.maximum(W_[0], 0), W_[1]), .0075, .006)
    teeth(c, MO)
    # one falling spear from the front wheel into the door, answered by a short one in front of the skirt
    line(c, [(-.98, .700), (-.60, .698), (-.10, .668), (.28, .590), (.50, .470), (.585, .375)], "side", .0115, .0095, 80, (.10, .45))
    zs = np.linspace(-.985, .955, 50); c.strip(c.side(zs, 0 * zs + .232), .0085, .007, taper=np.clip(np.minimum((zs + 1.0) / .15, (.97 - zs) / .15), .2, 1))
    z = np.linspace(-2.20, -1.72, 22); c.strip(c.above(0 * z, z), .0085, .016, sym=False, taper=np.sin(np.pi * np.linspace(.03, .97, 22)) ** .6)
    # lake pipes under the sill
    P = fspath([(.700, .215, -1.02), (.800, .182, -.90), (.858, .168, -.70), (.866, .165, .2), (.862, .165, .92)], 30); c.add("Chrome", tube(P, np.interp(np.arange(30), [0, 8, 29], [.022, .029, .027]), 16))
    c.add("Chrome", revolve([(.027, -.01), (.034, -.008), (.034, .006), (.016, .010), (0, .016)], 18, axis=(0, 0, 1), center=P[-1]))
    for z in (-.62, .10, .80):
        c.add("Trim", box((.840, .195, z), (.03, .05, .018), .004))
    # lamps
    zl = frenched(c, LX, LY, LR, .062)
    for i, (x, y) in enumerate(((.585, .605), (.630, .623), (.675, .641), (.715, .659))):
        q = c.front([x], [y], True)[0]; c.add("TailEmit", dome(q - [0, 0, .030], .0125, .010, (0, 0, 1), 14, 3, .002))
    # bumpers: smooth full-width blades, wrapped
    blade(c, [(0, -2.525), (.40, -2.515), (.70, -2.445), (.870, -2.29), (.940, -2.05)], .098, .046, lambda x: .395 - .02 * x ** 2, rib=.007, tip=.16)
    blade(c, [(0, 2.700), (.40, 2.690), (.70, 2.620), (.875, 2.47), (.945, 2.22)], .098, .046, lambda x: .430 - .02 * x ** 2, "part_bumperR_0", rib=.007, front=False, tip=.16)
    for nd, z, k, y in (("part_bumperF_0", -2.540, 1, .395), ("part_bumperR_0", 2.712, -1, .430)):
        b = spoon(.052, .190, .070, 10, 9, 2.4); c.add("Chrome", b.transform(None, (.345, y + .010, z + k * .012)), nd)
        c.add("Trim", tube([(.345, y - .01, z + k * .03), (.345, y - .04, z + k * .50)], .016, 7), nd)
    plate_front(c, .300, -2.525); plate_rear(c, .575, 2.672, .40, .088, 0)
    c.add("Chrome", out(box((0, .632, 2.668), (.30, .014, .050), .005)), "part_bumperR_0", sym=False); c.add("Gloss", box((0, .575, 2.630), (.42, .10, .07), .01), "part_bumperR_0", sym=False)
    for x in (.560,):
        pipe(c, x, .300, 2.600, .030, .35)
    # spotlights at the screen pillars, wipers, aerials
    q = c.front([.640], [1.075])[0]; L = q + [.085, .050, -.060]; t = np.linspace(0, 1, 10); r = .058
    c.add("Chrome", out(revolve([(max(.0006, r * np.sqrt(1 - (1 - u) ** 2)), .125 * (1 - u) ** 1.1) for u in t][::-1] + [(r * 1.05, -.004), (r * 1.02, -.012), (r * .9, -.010)], 28, axis=(-.08, -.05, 1), center=L), L + [0, 0, .04])); c.add("HeadlightGlass", dome(L + [0, 0, -.008], r * .92, .014, (.08, .05, -1), 24, 4, .002)); c.add("Chrome", bowl(L + [0, 0, -.006], r * .9, .03, (.08, .05, -1), 24, .2))
    c.add("Chrome", tube(fspath([q - [.02, .01, 0], q + [.05, -.005, -.02], L + [.0, -.050, .05], L + [0, -.030, .05]], 12), .0085, 8))
    wipers(c, ((-.30, -.70), (.30, -.70)), ((-.33, 1.13), (.27, 1.13)))
    for z, L_ in ((2.02, .62),):                                       # one raked aerial on the left rear wing
        p = c.above([.655], [z])[0]; c.add("Chrome", tube([p * [-1, 1, 1], p * [-1, 1, 1] + [0, .03, .006]], [.012, .006], 10), sym=False); c.add("Chrome", tube([p * [-1, 1, 1] + [0, .02, .005], p * [-1, 1, 1] + [0, .40, .24]], [.0032, .0016], 6), sym=False)
    # wheel houses, cabin
    c.well(ZF, Ra, .52, lambda z, y: c.side(z, np.maximum(y, .25))[:, 0] - .004); c.well(ZR, R + .05, .52, .885)
    fl = .25; tub(c, lambda z: .70 - .11 * step(z, .92, 1.06), fl, 1.0, -.60, 1.30)
    dashboard(c, .640, 1.012, -.36, .10, .17); gauges(c, [(-.40, .945, .060), (-.26, .945, .036), (.0, .945, .036)], lambda x: -.345 - .10 * (x / .64) ** 2)
    steering(c, -.355, .930, -.06, .205, 32)
    for x in (-.34, .34):
        seat(c, x, .34, fl, .62, .62, ribs=7)
    c.add("InteriorAccent", spoon(1.16, .16, .46).transform(rx(74), (0, .72, 1.16)), sym=False); c.add("InteriorAccent", spoon(1.16, .15, .46).transform(rx(4), (0, .47, .98)), sym=False)
    c.add("Interior", up(grid(np.array([[[-.62, .955, 1.12], [.62, .955, 1.12]], [[-.50, .945, 1.60], [.50, .945, 1.60]]]))), sym=False)
    c.empties((LX, LY, zl), (.655, .632, 2.50), (0, .575, 2.68), (.560, .300, 2.62), (-.34, 1.13, .36))
    return c
