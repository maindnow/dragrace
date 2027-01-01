"""minazuki, stage 1 draft (stock body)"""
from panel.era_d import *
from panel.era_o import era_wheels
from . import shape as Q

FINISH = dict(ao_floor=[("body", "Paint", .72), ("body", "Grille", .45), ("body", "Chrome", .55), ("body", "Glass", .9)])


class Minazuki(EraCar):
    id = "minazuki"; R, TYRE, ZF, ZR, TRACK, lo, hi = Q.R, Q.TYRE, Q.ZF, Q.ZR, Q.TRACK, Q.lo, Q.hi; H = .0100


def build(h=None, **_):
    f = Q.Shape(); c = Minazuki(f); sh = c.sheet(float(h) if h else None)
    def ws(p):
        x, y, z = xyz(p)
        q = smax(f.K(x, y, z) + .027, .018 - f.B(x, y, z), .035)
        return np.maximum(q, np.abs(f.screen(x, y, z)) - .012)
    # thin pillars: the side glass runs to a point behind the door, the rear window wraps up to it
    DLO = Outline([(-.130, .800, .03), (.50, .800, .03), (.900, .832, .03), (.70, .945, .22), (.37, 1.046, .5), (.145, 1.052, .04)])
    BL = Outline([(-.6, .70, .03), (.365, .735, .05), (.395, .90, .15), (.275, 1.300, .08), (-.6, 1.335, .03)])
    screens(c, ws, DLO, BL, lambda q: (q[:, 1] > .68) & (q[:, 2] > .5), top=.790)
    sh.line(lambda p: np.where(p[:, 0] > .42, p[:, 1] - f.line(p[:, 2]), 1.0))
    arches(c, .030)
    doors(c, Outline([(-.315, .225, .07), (.490, .225, .09), (.545, .55, .5), (.505, 1.5, .05), (-.20, 1.5, .05), (-.365, .69, .25)]), DLO, .505, .785, (-.6, .7), .019)
    HO = Outline([(-.6, -1.70, .03), (.22, -1.675, .2), (.345, -1.52, .2), (.405, -.9, .4), (.435, -.545, .05), (-.6, -.500, .05)])
    sh.gap(xz(soft(HO)), .0052, where=lambda q: (q[:, 2] < -.3) & (q[:, 1] > .5))
    LI = Outline([(-.6, 1.385, .03), (.300, 1.370, .05), (.335, 1.665, .05), (-.6, 1.675, .03)])
    sh.gap(xz(soft(LI, .015)), .0052, where=lambda q: (q[:, 2] > 1.2) & (q[:, 1] > .62))
    # covered lamps: one long drop of glass in each wing
    LX, LY = .505, .545; HL = Outline([(.395, .470, .05), (.500, .455, .08), (.632, .500, .07), (.618, .605, .08), (.490, .628, .09), (.405, .575, .07)])
    sh.cut(xy(HL), "lens", ["paint"], lambda q: q[:, 2] < -1.3); c.region("lens", "HeadlightGlass", .002, wall="Chrome")
    # narrow slot below the nose
    MO = Outline([(-.8, .335, .02), (.34, .345, .03), (.400, .385, .03), (.33, .418, .03), (-.8, .425, .02)])
    sh.cut(xy(MO), "mouth", ["paint"], lambda q: q[:, 2] < -1.5); c.region("mouth", "Grille", .050, wall="Paint", dir=(0, 0, 1))
    # tail lamps: long ovals in a shallow recess
    TL = Outline([(.275, .548, .035), (.560, .556, .035), (.548, .632, .035), (.275, .628, .035)])
    sh.cut(xy(TL), "tl", ["paint"], lambda q: q[:, 2] > 1.5); c.region("tl", "TailGlass", .002, wall="Chrome")
    # two slots in the rear quarter
    for i in range(2):
        z = .675 + .060 * i; G = Outline([(z, .640, .010), (z + .030, .642, .010), (z + .060, .730 - .008 * i, .012), (z + .030, .734 - .008 * i, .010)])
        sh.cut(zy(G), f"q{i}", ["paint"], lambda q: q[:, 0] > .35); c.region(f"q{i}", "Grille", .016, wall="Paint")
    floor(c, .170, (1.3, 1.8, .115), (1.3, 1.8, .075))
    c.build()

    # chrome -------------------------------------------------------------------------------
    ring(c, DLO, "side", .0060, .0050); ring(c, BL, "top", .0060, .0050); ring(c, HL, "front", .0065, .0055); ring(c, TL, "back", .0070, .0070)
    line(c, [(.505, .803), (.515, .90), (.525, 1.010)], "side", .0055, .006, 16, (0, 0))
    line(c, [(-.74, .192), (.70, .192)], "side", .008, .006, 40, (.1, .1))
    q = np.linspace(0, .375, 18); P = c.front(q, np.full(18, .381)); P[:, 2] += .012
    c.add("Chrome", tube(np.r_[(P * [-1, 1, 1])[:0:-1], P], .0070, 8, squash=1.0), sym=False)
    # lamps -----------------------------------------------------------------------------------
    zl = float(c.front([LX + .01], [LY])[0, 2]); p = np.array([LX + .006, LY - .002, zl + .062])
    c.add("Chrome", bowl(p, .070, .045, (.04, .02, -1), 30, .1)); c.add("HeadlightEmit", dome(p + [0, 0, .018], .022, .024, (0, 0, -1), 16, 4, .006)); c.add("Chrome", lamp_ring(p - [0, 0, .002], .068, .078, (.04, .02, -1), 30, .010, .004))
    HI = Outline([(a, b, r) for a, b, r in ((.380, .455, .05), (.500, .440, .08), (.650, .490, .07), (.635, .620, .08), (.490, .645, .09), (.390, .590, .07))]); r_ = resample(HI, 40); g = c.front(r_[:, 0], r_[:, 1]); g[:, 2] += .012
    bk = g.copy(); bk[:, 2] = np.maximum(bk[:, 2], p[2] + .012) + .01; m = grid(np.stack([g, bk]), close_v=True, angle=50); cc = p
    m = m if (m.n * (cc - m.v)).sum() > 0 else m.flip(); c.add("Gloss", m); d = disc_fan(bk); c.add("Gloss", d if d.n[:, 2].sum() < 0 else d.flip())
    for x, r, mat in ((.345, .030, "SignalEmit"), (.418, .031, "TailEmit"), (.491, .031, "TailEmit")):
        q = c.front([x], [.592], True)[0] - [0, 0, .020]; c.add("Chrome", revolve([(r * 1.16, -.012), (r * 1.16, .004), (r, .006), (r, -.004)], 24, axis=(0, 0, 1), center=q)); c.add(mat, dome(q, r, .010, (0, 0, 1), 20, 4, .004))
    r_ = resample(TL, 40); g = c.front(r_[:, 0], r_[:, 1], True); g[:, 2] -= .030; d = disc_fan(g); c.add("Gloss", d if d.n[:, 2].sum() > 0 else d.flip())
    # bumpers: thin corner blades
    corner_blade(c, .402, 4, 70, .34, -1.40, .032, .042, .019); corner_blade(c, .440, 4, 62, .30, 1.30, .032, .042, .019, False, "part_bumperR_0")
    # details -----------------------------------------------------------------------------------
    handle(c, .335, .715, .100); mirror_low(c, .556, -.72)
    wipers(c, ((-.25, -.455), (.14, -.47)), ((-.17, .87), (.20, .87)))
    zn = float(c.front([0], [.29])[0, 2]); zt = float(c.front([0], [.50], True)[0, 2])
    plate_front(c, .280, zn - .016, .34, .075); plate_rear(c, .515, zt + .012, .38, .084, -11)
    for a in (.300, .360):
        pipe(c, a, .238, 1.72, .020, .24)
    # cabin ------------------------------------------------------------------------------------
    houses(c, .030, .44, .185); tub(c, .54, .19, .775, -.40, 1.05, xin=.44)
    dashboard(c, .520, .778, -.12, .05, .13, deep=.18, clean=True)
    gauges(c, [(-.375, .727, .040), (-.275, .727, .040), (-.19, .727, .026), (-.13, .727, .026)], lambda x: -.105 - .05 * (x / .52) ** 2)
    steering(c, -.300, .700, .115, .180, 26)
    for q in (-.275, .275):
        seat(c, q, .40, .18, .43, .50, 20, ribs=4)
    c.add("Interior", up(grid(np.array([[[-.50, .655, .78], [.50, .655, .78]], [[-.36, .665, 1.40], [.36, .665, 1.40]]]))), sym=False)
    c.empties((LX, LY, zl), (.455, .592, 1.75), (0, .515, zt + .02), (.33, .238, 1.74), (-.275, .90, .44))
    calm_glass(c); era_wheels(c, front=dict(r=c.R, w=.150), rear=dict(r=c.R, w=.150), rim=18, rimK=.68, tall=True, enamel=True)
    return c
