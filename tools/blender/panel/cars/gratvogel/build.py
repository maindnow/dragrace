"""gratvogel, stage 1 draft (stock body)"""
from panel.era_d import *
from panel.era_o import era_wheels
from . import shape as Q

FINISH = dict(ao_floor=[("body", "Paint", .66), ("body", "Grille", .45), ("body", "Chrome", .55), ("body", "Glass", .9)])


class Gratvogel(EraCar):
    id = "gratvogel"; R, TYRE, ZF, ZR, TRACK, lo, hi = Q.R, Q.TYRE, Q.ZF, Q.ZR, Q.TRACK, Q.lo, Q.hi; H = .0105


def build(h=None, **_):
    f = Q.Shape(); c = Gratvogel(f); sh = c.sheet(float(h) if h else None)
    def ws(p):
        x, y, z = xyz(p)
        q = smax(f.K(x, y, z) + .040, .022 - f.B(x, y, z), .035)
        return np.maximum(q, np.abs(f.screen(x, y, z)) - .012)
    DLO = Outline([(-.160, .888, .03), (.62, .893, .03), (1.03, .925, .025), (.76, 1.062, .22), (.45, 1.116, .5), (.175, 1.112, .045)])
    BL = Outline([(-.6, .90, .03), (.370, .93, .06), (.265, 1.48, .07), (-.6, 1.52, .03)])
    screens(c, ws, DLO, BL, lambda q: (q[:, 1] > .75) & (q[:, 2] > .6), top=.875)
    sh.cut(lambda p: np.abs(p[:, 2] - .575 - .10 * (p[:, 1] - .9)) - .010, "bp", ["dlo"]); c.region("bp", "Chrome")
    arches(c)
    doors(c, Outline([(-.335, .245, .07), (.585, .245, .09), (.640, .60, .5), (.590, 1.5, .05), (-.20, 1.5, .05), (-.395, .76, .25)]), DLO, .590, .872, (-.6, .8))
    HO = Outline([(-.6, -2.00, .03), (.20, -1.965, .25), (.375, -1.70, .25), (.470, -1.0, .4), (.505, -.60, .05), (-.6, -.545, .05)])
    sh.gap(xz(soft(HO)), .0052, where=lambda q: (q[:, 2] < -.3) & (q[:, 1] > .55))
    LI = Outline([(-.6, 1.60, .03), (.235, 1.585, .05), (.33, 1.99, .06), (-.6, 2.005, .03)])
    sh.gap(xz(soft(LI, .015)), .0052, where=lambda q: (q[:, 2] > 1.3) & (q[:, 1] > .68))
    # nose: wide mouth with small lamps at its ends
    MO = Outline([(-.8, .335, .03), (.33, .345, .06), (.475, .425, .045), (.37, .490, .06), (-.8, .512, .03)])
    sh.cut(xy(MO), "mouth", ["paint"], lambda q: q[:, 2] < -1.7); c.region("mouth", "Grille", .060, wall="Paint", dir=(0, 0, 1))
    LX, LY = Q.LX, Q.LY; HL = ellipse(LX, LY, .086, .086, 48)
    sh.cut(xy(HL), "lens", ["paint"], lambda q: q[:, 2] < -1.6); c.region("lens", "Chrome", drop=True)
    # side gills: a wing of five feathers, each one shorter
    FE = [(-.775 + .052 * i, .400 + .016 * i, .640 - .034 * i) for i in range(5)]
    for i, (z, y0, y1) in enumerate(FE):
        k = .16 * (y1 - y0); G = Outline([(z, y0, .009), (z + .024, y0 + .006, .010), (z + .026 + k, y1 - .008, .012), (z + k, y1, .008)])
        sh.cut(zy(G), f"gill{i}", ["paint"], lambda q: q[:, 0] > .45); c.region(f"gill{i}", "Grille", .024, wall="Paint")
    floor(c, .187, (1.5, 2.1, .115), (1.5, 2.0, .08))
    c.build()

    # chrome -------------------------------------------------------------------------------
    ring(c, DLO, "side", .0070, .0055); ring(c, BL, "top", .0070, .0055); ring(c, HL, "front", .0110, .012); ring(c, MO, "front", .0085, .008)
    for z, y0, y1 in FE:
        line(c, [(z - .003, y0 - .006), (z - .003 + .16 * (y1 - y0), y1 + .006)], "side", .0045, .010, 14, (.03, .03), far=3)
    zs = np.linspace(-.84, .80, 40); line(c, [(-.84, .212), (.82, .212)], "side", .009, .007, 40, (.1, .1))
    x = np.linspace(0, .66, 30)
    xs = np.linspace(0, .58, 24); sc = c.front(xs, np.full(24, .0) + .874 + .0 * xs)
    for y, w in ((.372, .395), (.400, .440), (.428, .450), (.456, .425)):
        q = np.linspace(0, w, 16); P = c.front(q, np.full(16, y)); P[:, 2] += .022
        P = np.r_[(P * [-1, 1, 1])[:0:-1], P]; c.thin("Chrome", tube(P, .0055, 6, squash=1.2), tube(P[::3], .0060, 3, cap=False), sym=False)
    for q in np.arange(.05, .30, .05):
        P = c.front([q], [.42])[0]; q = [(q, .350, P[2] + .030), (q, .495, P[2] + .030)]; c.thin("Chrome", tube(q, .0026, 5), tube(q, .0028, 3, cap=False))
    p = c.front([.350], [.415])[0]; fog = p + [0, 0, .022]
    c.add("Chrome", bowl(fog, .043, .028, (0, 0, -1), 24, .1)); c.add("HeadlightEmit", dome(fog + [0, 0, .014], .016, .014, (0, 0, -1), 14, 3, .004)); c.add("Chrome", lamp_ring(fog, .042, .049, (0, 0, -1), 26, .009, .003)); c.add("HeadlightGlass", dome(fog - [0, 0, .004], .043, .010, (0, 0, -1), 20, 2))
    zl = headlamp(c, LX, LY, .083, .030, (.02, .04, -1))
    c.add("HeadlightGlass", dome((LX, LY, zl - .002), .085, .022, (0, .06, -1), 30, 4))
    tr = [tail_round(c, a, .600, .046, mat=m) for a, m in ((.535, "TailEmit"), (.415, "TailEmit"))]; tail_round(c, .320, .600, .026, mat="SignalEmit")
    corner_blade(c, .318, 18, 84, .42, -1.66, .040, .060, .026); corner_blade(c, .445, 14, 84, .36, 1.62, .040, .060, .026, False, "part_bumperR_0")
    # details -------------------------------------------------------------------------------
    handle(c, .400, .800, .115); mirror_round(c, c.side([-.20], [.868])[0], (.735, .955, -.16), .046)
    k = c.above([.575], [1.52])[0]; n = tuple(c.normal(k[None])[0]); c.add("Chrome", revolve([(.050, -.004), (.050, .006), (.043, .012), (.018, .014), (.014, .022), (0, .022)], 30, axis=n, center=k, angle=40), sym=False)
    wipers(c, ((-.28, -.50), (.16, -.515)), ((-.20, .955), (.22, .955)))
    zn = float(c.front([0], [.30])[0, 2]); zt = float(c.front([0], [.46], True)[0, 2])
    plate_front(c, .262, zn - .020, .36, .079); plate_rear(c, .470, zt + .014, .40, .088, -8)
    c.add("Chrome", spoon(.20, .030, .034).transform(None, (0, .542, zt + .030)), "part_bumperR_0", False)
    for a in (.345, .425):
        pipe(c, a, .262, 2.06, .027, .30)
    # cabin ------------------------------------------------------------------------------------
    houses(c); tub(c, .60, .20, .865, -.44, 1.30, xin=.47)
    dashboard(c, .570, .862, -.14, .06, .15, deep=.20, clean=True)
    gauges(c, [(-.40, .805, .046), (-.285, .805, .046), (-.05, .812, .030), (.03, .812, .030), (.11, .812, .030)], lambda x: -.125 - .06 * (x / .57) ** 2)
    steering(c, -.335, .775, .13, .195, 26)
    for q in (-.315, .315):
        seat(c, q, .46, .20, .48, .54, 20)
    c.add("Interior", up(grid(np.array([[[-.56, .74, .95], [.56, .74, .95]], [[-.36, .76, 1.66], [.36, .76, 1.66]]]))), sym=False)
    c.empties((LX, LY, zl), tuple(tr[0]), (0, .470, zt + .02), (.385, .262, 2.08), (-.315, .96, .50))
    calm_glass(c); era_wheels(c, front=dict(r=c.R, w=.170), rear=dict(r=c.R, w=.180), rim=16, rimK=.69, tall=True)
    return c
