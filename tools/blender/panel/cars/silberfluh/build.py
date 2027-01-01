"""silberfluh, stage 1 draft (stock body)"""
from panel.era_d import *
from panel.era_o import era_wheels
from . import shape as Q

FINISH = dict(ao_floor=[("body", "Paint", .62), ("body", "Grille", .45), ("body", "Chrome", .55), ("body", "Glass", .9)])


class Silberfluh(EraCar):
    id = "silberfluh"; R, TYRE, ZF, ZR, TRACK = Q.R, Q.TYRE, Q.ZF, Q.ZR, Q.TRACK; H = .0115


def nose(y):
    return -2.16 + .22 * (y - .55)


def build(h=None, **_):
    f = Q.Shape(); c = Silberfluh(f); sh = c.sheet(float(h) if h else None)
    X = xyz
    # cabin interior side
    sh.cut(lambda p: 1.0 - p[:, 1], "upper", ["paint"]); c.region("upper", "Paint", back="Interior")
    # split screen, tear-drop side glass, split rear window
    def ws(p):
        x, y, z = X(p)
        q = smax(f.K(x, y, z) + .042, .017 - x, .006); q = smax(smax(q, .020 - f.B(x, y, z), .03), 1.012 - y, .02)
        return np.maximum(q, np.abs(f.screen(x, y, z)) - .012)
    DLO = Outline([(-.335, 1.052, .05), (.98, 1.050, .03), (1.30, 1.056, .02), (1.02, 1.215, .22), (.42, 1.310, .5), (.02, 1.318, .07), (-.10, 1.300, .05)])
    BL = Outline([(.036, 1.08, .03), (.235, 1.10, .07), (.215, 1.50, .12), (.036, 1.72, .03)])
    side = lambda q: q[:, 0] > .25
    for g, nm, w in ((ws, "ws", lambda q: q[:, 2] < .2), (zy(DLO), "dlo", side), (lambda p: BL(p[:, 0], p[:, 2]), "bl", lambda q: (q[:, 1] > .8) & (q[:, 2] > .6))):
        sh.cut(g, nm, ["paint", "upper"], w)
        c.region(nm, "Glass", .004, wall="Trim")
    sh.cut(lambda p: np.abs(p[:, 2] - .60) - .011, "bp", ["dlo"]); c.region("bp", "Chrome")
    # arches, spat, floor
    Ra = c.R + .038
    sh.cut(lambda p: np.maximum(np.hypot(p[:, 2] - c.ZF, p[:, 1] - c.R + .01) - Ra, .612 - p[:, 0]), "void", ["paint"], lambda q: q[:, 0] > .40)
    sh.cut(lambda p: np.maximum(np.abs(p[:, 0] - c.TRACK[1]) - .125, np.maximum(np.abs(p[:, 2] - c.ZR) - .345, p[:, 1] - .235 + .030 * step(p[:, 0], .793, .811))), "void", ["paint"], lambda q: q[:, 1] < .5)
    SP = Outline([(c.ZR - .44, .05, .02), (c.ZR + .44, .05, .02), (c.ZR + .40, .46, .20), (c.ZR + .16, .665, .25), (c.ZR - .18, .665, .25), (c.ZR - .42, .46, .2)])
    sh.gap(zy(soft(SP, .045)), .0055, where=lambda q: (q[:, 0] > .70) & (q[:, 2] > .8))
    # door (hinged at the rear) and bonnet
    DO = Outline([(-.52, .285, .10), (.60, .262, .10), (.655, .8, .6), (.615, 1.6, .05), (-.40, 1.6, .05), (-.47, .95, .4)])
    sh.gap(zy(soft(DO)), .0052, only=("paint", "upper"), where=lambda q: (q[:, 0] > .30) & (q[:, 2] > -.75) & (q[:, 2] < .75) & (q[:, 1] < 1.03))
    off_ = Outline([(-.48, 1.0, .01), (.617, 1.0, .01), (.617, 1.330, .03), (.42, 1.335, .5), (.02, 1.343, .07), (-.125, 1.325, .05)])
    sh.gap(zy(off_), .0052, only=("upper",), where=lambda q: (q[:, 0] > .30) & (q[:, 2] > -.75) & (q[:, 2] < .75) & (q[:, 1] > 1.03))
    def hood(p):
        x, y, z = X(p)
        q = smax(.80 + .055 * (z + 2.0) - y, .050 - f.W(x, y, z), .03)
        return smax(smax(q, z + .74 - .10 * x, .05), nose(y) + .10 - z, .04)
    sh.gap(hood, .0052, where=lambda q: (q[:, 2] < -.55) & (q[:, 1] > .6))
    # grille: a leaf on each side of the prow
    GR = Outline([(.030, .300, .02), (.085, .310, .03), (.330, .770, .07), (.285, .815, .05), (.050, .800, .03)])
    sh.cut(lambda p: GR(p[:, 2] - nose(p[:, 1]), p[:, 1]), "grille", ["paint"], lambda q: (q[:, 0] < .45) & (q[:, 2] < -1.6) & (q[:, 1] > .22))
    c.region("grille", "Grille", .030, wall="Paint")
    # lamps in the wing tips
    LX, LY = .640, .630
    HL = ellipse(LX, LY, .098, .108, 48)
    sh.cut(lambda p: HL(p[:, 0], p[:, 1]), "lens", ["paint"], lambda q: q[:, 2] < -1.95); c.region("lens", "HeadlightGlass", .003, wall="Chrome")
    sh.cut(lambda p: p[:, 1] - (.212 + .05 * step(p[:, 2], 1.9, 2.5) + .03 * step(-p[:, 2], 1.6, 2.1)), "floor", ["paint"], lambda q: True | (q[:, 0] > 0)); c.region("floor", "Underbody")
    c.build()

    # mouldings ------------------------------------------------------------------------
    ring(c, DLO, "side", .0085, .006)
    ring(c, HL, "front", .0095, .008)
    ring(c, BL, "top", .0065, .005)
    # screen frame: outer edge of the pane and centre bar
    a = np.linspace(1.006, 1.345, 22); c.strip(c.front(0 * a, a), .012, .008, sym=False)
    z = np.linspace(-2.02, -.60, 46); T = c.above(0 * z, z); c.strip(T, .0075, .007, sym=False, taper=np.clip((z + 2.04) / .2, .3, 1))
    yy = np.linspace(.235, .865, 26); c.strip(c.front(0 * yy, yy), .013, .012, sym=False, taper=np.clip(np.minimum(1, (yy - .20) / .12), .2, 1))
    # bars of the grille follow the prow
    prow = lambda p: f.B(np.abs(p[:, 0]), p[:, 1], p[:, 2])
    for y in np.arange(.325, .812, .0335):
        o = np.linspace(.004, .36, 40); g = GR(o, np.full(40, y)); o = o[g < .004]
        if len(o) < 3:
            continue
        o = np.linspace(.020, o.max() + .010, 12); P = c.side(nose(y) + o, np.full(12, y), 1.0, prow); P[0, 0] = max(P[0, 0], 0)
        N = c.normal(P); P = P - N * .004; c.thin("Chrome", tube(P, .0062, 7, squash=.8), tube(P[::3], .0066, 3, cap=False))
    # belt line from the bonnet to the tail, sill spear
    line(c, [(-1.17, .8945), (-1.0, .914), (-.7, .945), (-.3, .982), (.15, .999), (.5, 1.000), (.9, .992), (1.2, .978), (1.7, .925), (2.07, .840)], "side", .008, .0062, 90, (.5, .6))
    zs = np.linspace(-.90, .84, 50); c.strip(c.side(zs, np.full(50, .262) + .0 * zs), .0095, .007, taper=np.clip(np.minimum((zs + .92) / .15, (.86 - zs) / .15), .2, 1))
    # bonnet: three long gills above the belt line, each one shorter
    for i, (z0, z1) in enumerate(((-1.40, -.84), (-1.33, -.87), (-1.26, -.90))):
        q = np.linspace(z0, z1, 24); P = c.above(.295 + .11 * (q + 1.35) - .042 * (i + 1), q)
        c.strip(P, .0068, .0095, taper=np.sin(np.pi * np.linspace(.04, .96, 24)) ** .5, far=7)
    # lamps ------------------------------------------------------------------------------
    zl = float(c.front([LX], [LY])[0, 2]); ax = (.10, .03, -1)
    c.add("Chrome", bowl((LX + .004, LY - .004, zl + .070), .094, .060, ax, 30, .12)); c.add("HeadlightEmit", dome((LX, LY, zl + .088), .030, .036, ax, 18, 4, .01))
    c.add("Chrome", lamp_ring((LX + .002, LY - .002, zl + .075), .040, .050, ax, 26, .012, .003))
    tl = c.above([.628], [2.13])[0]; c.add("Paint", sweep([tl + [0, -.02, -.01], tl + [0, .016, 0]], [(a * .010, b * .035) for a, b in ((1, 0), (.6, .8), (-.6, .8), (-1, 0), (-.6, -.8), (.6, -.8))], up=(0, 0, 1)))
    tp = tl + [0, .046, .045]; teardrop_lamp(c, tp, .036, .19)
    # bumpers --------------------------------------------------------------------------------
    blade(c, [(0, -2.45), (.35, -2.435), (.62, -2.37), (.80, -2.24), (.875, -2.06)], .080, .034, .385, rib=.006)
    blade(c, [(0, 2.68), (.30, 2.665), (.55, 2.60), (.74, 2.47), (.83, 2.29)], .080, .034, .375, "part_bumperR_0", rib=.006, front=False)
    for nd, z, k in (("part_bumperF_0", -2.432, 1), ("part_bumperR_0", 2.667, -1)):
        b = spoon(.040, .165, .050, 10, 9, 2.6); c.add("Chrome", b.transform(None, (.300, .395, z - k * .012)), nd)
        c.add("Trim", tube([(.300, .375, z + k * .01), (.300, .345, z + k * .45)], .014, 7), nd)
    # fin
    fh = Curve([(.70, -.004), (.95, .010), (1.3, .040), (1.7, .085), (2.05, .130), (2.30, .145), (2.44, .100), (2.54, .012), (2.6, -.02)], .06)
    fin(c, .78, 2.545, fh, .010, .0035, .020)
    # doors, mirrors, wipers
    handle(c, -.40, .905, .135); mirror_round(c, c.side([-.47], [1.01])[0], (.690, 1.085, -.47), .048)
    wipers(c, ((-.30, -.66), (.20, -.64)), ((-.25, 1.12), (.22, 1.12)))
    # plates, pipes
    plate_front(c, .283, -2.43); plate_rear(c, .272, 2.655)
    for x in (.250, .318):
        pipe(c, x, .215, 2.42)
    # wheel houses, cabin ------------------------------------------------------------------------
    c.well(c.ZF, Ra, .588, lambda z, y: c.side(z, np.maximum(y, .24))[:, 0] - .004); c.well(c.ZR, c.R + .05, .50, .80)
    fl = .235
    tub(c, .60, fl, .99, -.52, 1.35, xin=.50)
    dashboard(c, .560, 1.005, -.30, .07, .17, clean=True)
    gauges(c, [(-.40, .945, .050), (-.27, .945, .050), (.0, .945, .036), (.085, .945, .030), (-.085, .945, .030)], lambda x: -.285 - .07 * (x / .585) ** 2)
    steering(c, -.335, .915, -.02, .205, 30)
    for x in (-.315, .315):
        seat(c, x, .32, fl, .53, .60)
    c.add("InteriorAccent", spoon(1.05, .16, .36).transform(rx(70), (0, .70, 1.06)), sym=False)
    c.add("Interior", up(grid(np.array([[[-.58, .86, 1.0], [.58, .86, 1.0]], [[-.36, .84, 1.72], [.36, .84, 1.72]]]))), sym=False)
    c.empties((LX, LY, zl), tuple(tp + [0, 0, .02]), (0, .272, 2.66), (.285, .215, 2.45), (-.315, 1.13, .36))
    calm_glass(c); era_wheels(c, front=dict(r=c.R, w=.165), rear=dict(r=c.R, w=.165), rim=17, rimK=.66, white=(.735, .85), tall=True, drum=True, enamel=True)
    return c
