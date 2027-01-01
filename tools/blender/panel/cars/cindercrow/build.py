"""cindercrow, 1932 – stage 1 draft (stock body): chopped hot rod coupe, no wings, open engine bay"""
from panel.era_d import *
from panel.era_o import era_wheels, build_calm, lod_pieces

FINISH = dict(ao_floor=[("body", "Paint", .55), ("body", "Grille", .45), ("body", "Chrome", .6), ("body", "Glass", .9)])
ZF, ZR = -1.42, 1.27
RF, RR, WF, WR, XF, XR = .310, .360, .150, .255, .735, .800
RED = "InteriorAccent"
INSTALLED = True


class Shape(Body):
    w = C([(-1.5, .205), (-1.42, .228), (-1.0, .352), (-.64, .468), (-.35, .556), (.1, .612), (.6, .640), (1.0, .634), (1.4, .588), (1.75, .512), (2.05, .42)], .09)
    top = C([(-1.5, .978), (-1.0, 1.004), (-.64, 1.022), (-.30, 1.040), (.5, 1.048), (.95, 1.030), (1.25, .985), (1.55, .893), (1.80, .770), (2.0, .62)], .08)
    roof = C([(-.5, 1.372), (-.25, 1.396), (.15, 1.412), (.5, 1.405), (.8, 1.372), (1.1, 1.30)], .08)

    def M(s, x, y, z):
        r = .060 + .05 * step(z, -.9, .2) + .07 * step(z, .8, 1.6)
        side = (x - s.w(z) + .30 * np.maximum(y - .80, 0) ** 2 + .14 * np.maximum(.74 - y, 0) ** 2)
        t = (y - s.top(z) + (.16 - .05 * step(z, -.9, 0)) * x * x) * .95
        q = smax(side * .95, t, r)
        zt = 1.985 - .62 * np.maximum(y - .60, 0) ** 2 - .45 * np.maximum(.60 - y, 0) ** 2
        q = smax(q, z - zt + .34 * x * x, .15)
        q = smax(q, -1.425 - z, .004)
        return smax(q, .400 - y, .018)

    def ws(s, x, y, z):
        return (-.385 + .36 * (y - 1.04) + .07 * x * x - z) * .94

    def K(s, x, y, z):
        side = x - (.583 - .17 * (y - 1.04) - .9 * np.maximum(y - 1.22, 0) ** 2) + .16 * np.maximum(z - .25, 0) ** 2 + .05 * np.maximum(-z, 0) ** 2
        t = y - s.roof(z) + .11 * x * x
        b = (z - (1.06 - .50 * (y - 1.0) - 1.15 * np.maximum(y - 1.06, 0) ** 2) + .32 * x * x) * .88
        q = smax(side, t, .085)
        q = smax(q, b, .13)
        q = smax(q, s.ws(x, y, z), .030)
        return smax(q, .90 - y, .02)

    def field(s, x, y, z):
        return smin(s.M(x, y, z), s.K(x, y, z), .022)


class Crow(EraCar):
    id = "cindercrow"; R, TYRE, TRACK = RR, WR, (XF, XR); H = .0105
    lo = (-.02, .36, -1.50); hi = (.72, 1.46, 2.06)


hood_edge = lambda z: .846 + .055 * (z + 1.42)


def shell_outline(k=0.0, n=72):
    """own face: a shield that narrows to a blunt beak"""
    o = Outline([(-.222, .965, .085), (-.10, .992, .25), (.10, .992, .25), (.222, .965, .085), (.226, .74, .5), (.150, .385, .10), (.045, .318, .05), (-.045, .318, .05), (-.150, .385, .10), (-.226, .74, .5)])
    P = resample(o, n)
    T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); N = np.stack([T[:, 1], -T[:, 0]], 1)
    N *= np.sign((N * (P - P.mean(0))).sum())
    return P - N * k


def shell_z(x, y, d=0.0):
    """prow in plan, raked"""
    return -1.505 + .075 * (y - .33) + .30 * np.sqrt(x * x + .0005) * .62 + d


def face(c):
    rows = []
    for k, d, flat in ((.006, None, 0), (.0, .030, 0), (.002, .012, 0), (.010, .001, 0), (.020, -.003, 0), (.030, .000, 0), (.036, .010, 0), (.037, .030, 0)):
        P = shell_outline(k)
        z = np.full(len(P), -1.418) if d is None else shell_z(P[:, 0], P[:, 1], d)
        rows.append(np.stack([P[:, 0], P[:, 1], z], 1))
    def skin(R, mat):
        m = grid(np.stack(R), close_v=True, angle=60); q = m.v - [0, .66, -1.38]
        c.add(mat, m if (m.n * q).sum() > 0 else m.flip(), sym=False)
    skin(rows[:6], "Paint")
    m = grid(np.stack(rows[5:]), close_v=True, angle=60); q = m.v - [0, .66, -1.38]
    c.add("Chrome", m if (m.n * q).sum() < 0 else m.flip(), sym=False)
    i = rows[5]; c.add("Chrome", tube(np.r_[i, i[:1]], .0042, 6, cap=False), sym=False)
    inner = Outline([(0, 0), (1, 0), (0, 1)]); inner.p = shell_outline(.036)
    ys = np.linspace(.30, 1.0, 160)
    g = ys[inner(0 * ys, ys) < .004]; y = np.linspace(g.min(), g.max(), 24); c.add("Chrome", tube(np.stack([0 * y, y, shell_z(0, y, .002)], 1), .0115 - .004 * np.linspace(1, 0, 24), 8), sym=False)
    for y0 in np.arange(.06, .99, .0285):                              # feathers: bars that rise outwards from the quill in the middle
        o = np.linspace(.004, .24, 90); q = lambda x: y0 + .95 * x + 1.1 * x * x; ok = inner(o, q(o)) < .003
        if ok.sum() < 6:
            continue
        o = np.linspace(o[ok].min(), o[ok].max(), 12); c.add("Chrome", tube(np.stack([o, q(o), shell_z(o, q(o), .010)], 1), .0056, 7))
    P = shell_outline(.030); c.add("Grille", facing(Mesh(np.r_[np.c_[P, shell_z(P[:, 0], P[:, 1], .040)], [[0, .66, shell_z(0, .66, .040)]]], [[a, (a + 1) % len(P), len(P)] for a in range(len(P))]).normals(), (0, 0, -1)), sym=False)
    # back of the shell and radiator
    c.add("Underbody", box((0, .66, -1.395), (.36, .54, .05), .01), sym=False)
    # filler cap: a low beak
    c.add("Chrome", revolve([(.030, 0), (.031, .010), (.026, .018), (.020, .021), (0, .024)], 20, axis=(0, 1, 0), center=(0, .984, -1.445)), sym=False)
    c.add("Chrome", tube([(0, 1.000, -1.425), (0, 1.012, -1.455), (0, 1.006, -1.500)], [.007, .0085, .002], 8), sym=False)


def facing(m, d):
    return m if (m.n * np.asarray(d, float)).sum() >= 0 else m.flip()


def smooth_path(p, n=40):
    from scipy.interpolate import PchipInterpolator as PI
    p = np.asarray(p, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.linspace(0, L[-1], n)
    return np.stack([PI(L, p[:, k])(q) for k in range(3)], 1)


def bar(c, a, b, r=.008, mat="Chrome", segs=8, **k):
    c.add(mat, tube([a, b], r, segs), **k)


def chassis(c):
    # frame rails with a pressed edge
    P = smooth_path([(.245, .365, -1.72), (.262, .385, -1.55), (.315, .395, -1.2), (.425, .375, -.62), (.505, .362, -.1), (.520, .362, .55), (.505, .400, .95), (.495, .530, 1.24), (.490, .530, 1.42), (.485, .440, 1.72), (.470, .420, 1.93)], 46)
    c.add("Paint", sweep(P, [(.030, .052), (.034, .046), (.034, -.046), (.030, -.052), (-.030, -.052), (-.030, .052)], k=np.interp(np.arange(46), [0, 6, 40, 45], [.62, 1, 1, .75])))
    bar(c, (-.262, .365, -1.700), (.262, .365, -1.700), .013, "Chrome", 12, sym=False)            # spreader bar
    for s in (1,):
        c.add("Chrome", dome((.262, .365, -1.700), .020, .010, (1, 0, 0), 14, 3, .01))
    bar(c, (-.48, .43, 1.90), (.48, .43, 1.90), .016, "Paint", 10, sym=False)
    # dropped front axle, kingpins, spring
    z = ZF; A = smooth_path([(0, .215, z), (.42, .215, z), (.52, .235, z), (.60, .315, z), (.655, .325, z)], 26); A = np.r_[A[::-1] * [-1, 1, 1], A[1:]]
    c.add("Chrome", sweep(A, [(.016, .030), (.007, .020), (.007, -.020), (.016, -.030), (-.016, -.030), (-.007, -.020), (-.007, .020), (-.016, .030)]), sym=False)
    c.add("Chrome", revolve([(0, -.075), (.019, -.072), (.019, .072), (0, .075)], 14, axis=(.10, 1, 0), center=(.657, .315, z)))
    c.add("Trim", revolve([(0, 0), (.04, 0), (.04, .05), (0, .05)], 16, axis=(1, 0, 0), center=(.650, RF, z)))
    for i in range(6):
        h = .47 - i * .052; x = np.linspace(-h, h, 23); y = .410 - .016 * i - .62 * np.abs(x) ** 2.0 * .9 + .0
        c.add("Trim" if i else "Chrome", sweep(np.stack([x, y, np.full(23, z + .055)], 1), [(.024, .006), (.024, -.006), (-.024, -.006), (-.024, .006)]), sym=False)
    for h in (-.05, .05):
        bar(c, (h, .30, z + .055), (h, .425, z + .055), .007, "Chrome", 6, sym=False)
    bar(c, (.452, .300, z + .055), (.452, .215, z + .02), .009)
    # tie rod, hairpins, shock absorbers, drag link
    bar(c, (-.62, .262, z + .135), (.62, .262, z + .135), .010, "Chrome", 8, sym=False); bar(c, (.640, .300, z), (.620, .262, z + .140), .012, "Trim")
    for y in (.262, .176):
        c.add("Chrome", tube(smooth_path([(.475, y, z), (.50, y * .55 + .27 * .45, z + .30), (.530, .297 if y > .2 else .283, -.72), (.535, .290, -.60)], 18), .0098, 8))
    c.add("Trim", dome((.535, .290, -.60), .022, .02, (1, 0, 0), 12, 3, .03)); bar(c, (.50, .33, -.60), (.54, .285, -.60), .014, "Trim")
    bar(c, (.50, .215, z + .01), (.330, .520, z + .10), .017, "Chrome", 12); bar(c, (.455, .300, z + .035), (.325, .530, z + .103), .024, "Trim", 12)
    bar(c, (.330, .400, z + .12), (.330, .54, z + .11), .012, "Paint")
    # rear axle, nerf bar
    c.add("Underbody", tube([(-.68, RR, ZR), (.68, RR, ZR)], .040, 12), sym=False); c.add("Underbody", out(revolve([(0, -.16), (.06, -.15), (.13, -.06), (.135, 0), (.13, .06), (.06, .15), (0, .16)], 20, axis=(0, 0, 1), center=(0, RR, ZR))), sym=False)
    c.add("Trim", revolve([(0, 0), (.16, 0), (.16, .05), (.0, .05)], 20, axis=(1, 0, 0), center=(.62, RR, ZR)))
    c.add("Chrome", tube(smooth_path([(0, .400, 2.075), (.28, .400, 2.070), (.400, .405, 2.045), (.452, .415, 1.97), (.460, .420, 1.85)], 30), .0145, 12))


def engine(c):
    """side-valve V8: block, finned flat heads with acorn nuts, three carburettors, lake pipes"""
    z0, z1 = -1.22, -.70; zm = (z0 + z1) / 2; L = z1 - z0
    c.add("Trim", extrude([(-.13, .40), (.13, .40), (.20, .53), (.235, .600), (.150, .690), (-.150, .690), (-.235, .600), (-.20, .53)], z0, z1, "xy"), sym=False)
    c.add("Underbody", extrude([(-.12, .28), (.12, .28), (.14, .41), (-.14, .41)], z0 + .04, z1 - .06, "xy"), sym=False)
    u, v = np.array([np.cos(np.radians(-45)), np.sin(np.radians(-45)), 0]), np.array([np.cos(np.radians(45)), np.sin(np.radians(45)), 0])    # u down and out along the head, v outwards
    o = np.array([.200, .655, zm])
    Rm = np.stack([u, v, [0, 0, 1.0]], 1)
    c.add("Chrome", out(box((0, 0, 0), (.165, .030, L - .01), .006)).transform(Rm, o))
    for i in range(17):
        c.add("Chrome", box((0, .019, (i - 8) * .0285), (.120, .016, .0065), .002).transform(Rm, o))
    for a in (-.071, .071):
        for i in range(8):
            c.add("Chrome", revolve([(.0095, 0), (.0095, .010), (.0060, .018), (0, .021)], 8, axis=tuple(v), center=o + u * a + v * .014 + np.array([0, 0, (i - 3.5) * .064])))
    for i in range(4):                                                  # plugs and red leads
        q = o + v * .03 + np.array([0, 0, (i - 1.5) * .122]); c.add(RED, tube(smooth_path([q, q + v * .035, q + [.01, .075, .02], [.115, .775, zm + (i - 1.5) * .05], [.05, .79, z1 - .02]], 16), .0045, 6)); c.add("Trim", tube([q, q + v * .034], .0085, 8))
    c.add("Chrome", out(box((0, .705, zm), (.17, .035, L - .08), .012)), sym=False)
    for k in (-1, 0, 1):                                                # carburettors with low chrome hats
        zc = zm + k * .158
        c.add("Trim", revolve([(.036, 0), (.030, .02), (.038, .045), (.030, .085), (0, .085)], 16, axis=(0, 1, 0), center=(0, .715, zc)), sym=False)
        c.add("Chrome", revolve([(.050, .0), (.070, .006), (.071, .012), (.066, .016), (.066, .036), (.072, .040), (.070, .047), (.035, .058), (0, .062)], 26, axis=(0, 1, 0), center=(0, .800, zc)), sym=False)
    c.add("Chrome", tube([(.058, .742, zm - .17), (.058, .742, zm + .17)], .0045, 6))
    # front: pulleys, fan, generator, hoses
    for x, y, r in ((0, .46, .068), (0, .635, .060), (.085, .735, .036)):
        c.add("Chrome", out(revolve([(0, -.030), (r * .5, -.030), (r * .9, -.022), (r, -.020), (r * .88, -.010), (r, 0), (r * .5, .004), (0, .004)], 24, axis=(0, 0, 1), center=(x, y, z0 - .008))), sym=False)
    c.add("Trim", out(revolve([(0, -.11), (.045, -.10), (.048, -.08), (.048, .08), (.040, .10), (0, .105)], 18, axis=(0, 0, 1), center=(.085, .735, z0 + .10))), sym=False)
    for s in (1,):
        c.add("Trim", tube(smooth_path([(.170, .700, z0 + .03), (.155, .775, z0 - .02), (.125, .840, -1.33), (.110, .855, -1.385)], 16), .023, 10)); c.add("Trim", tube(smooth_path([(.16, .52, z0 + .02), (.15, .49, -1.29), (.12, .45, -1.385)], 12), .021, 10))
        for p, d in (((.158, .765, z0 - .012), (-.1, 1, -.6)), ((.113, .852, -1.372), (-.2, .3, -1))):
            c.add("Chrome", tube([np.array(p) - .006 * unit(np.array([d], float))[0], np.array(p) + .006 * unit(np.array([d], float))[0]], .0255, 12))
    # lake pipes: three ports into a tapering cone that runs down along the cowl
    cone = smooth_path([(.400, .520, z0 + .02), (.470, .470, zm + .02), (.580, .405, -.56), (.640, .340, -.20), (.652, .318, .10)], 40)
    k = np.linspace(0, 1, 40); r = np.interp(k, [0, .12, .45, 1], [.028, .034, .047, .040])
    c.add("Chrome", tube(cone, r, 18))
    for i, kk in ((0, .03), (1, .26), (2, .47)):
        zp = zm + (i - 1) * .175; t = cone[int(kk * 39)]
        c.add("Chrome", tube(smooth_path([(.215, .555, zp), (.300, .580, zp + .005), (.375, .565, zp + .03), tuple(t + [-.004, .010, .0])], 18), [.027] * 15 + [.0265, .0255, .024], 12))
        c.add("Trim", box((.226, .555, zp), (.016, .062, .085), .005))
    e, d = cone[-1], unit((cone[-1] - cone[-2])[None])[0]
    c.add("Chrome", out(revolve([(.042, -.012), (.056, -.010), (.057, .004), (.030, .006), (.026, .014), (0, .016)], 22, axis=tuple(d), center=e)))
    for a in range(3):
        t = a * 2.094 + .5; n1 = unit(np.cross(d, [0, 1, 0])[None])[0]; n2 = np.cross(d, n1); q = e + (n1 * np.cos(t) + n2 * np.sin(t)) * .046; c.add("Chrome", tube([q, q + d * .013], .006, 6))
    bar(c, (.50, .36, -.02), (.640, .345, -.02), .008, "Trim")


def lamps(c):
    """bullet lamps on a curved chrome bar"""
    L = np.array([.395, .742, -1.515]); r = .092
    B = smooth_path([(0, .560, -1.395), (.235, .560, -1.400), (.330, .590, -1.430), (.392, .650, -1.470)], 20)
    c.add("Chrome", tube(B, .0105, 10)); c.add("Chrome", revolve([(.022, -.02), (.018, .0), (.013, .012), (.012, .03)], 14, axis=(0, 1, 0), center=(L[0], .655, L[2] + .045)))
    t = np.linspace(0, 1, 12); prof = [(max(.0006, r * np.sqrt(1 - (1 - q) ** 1.9)), .165 * (1 - q) ** 1.05) for q in t]
    c.add("Paint", out(revolve(prof[::-1], 34, axis=(0, 0, 1), center=L), L + [0, 0, .06]))
    c.add("Chrome", out(revolve([(r * .99, .010), (r * 1.05, .004), (r * 1.075, -.006), (r * 1.05, -.016), (r * .97, -.020), (r * .93, -.014)], 34, axis=(0, 0, 1), center=L), L + [0, 0, .02]))
    c.add("Chrome", bowl(L + [0, 0, -.010], r * .95, .055, (0, 0, -1), 30, .12)); c.add("HeadlightEmit", dome(L + [0, 0, .012], .028, .032, (0, 0, -1), 18, 4, .01)); c.add("Chrome", lamp_ring(tuple(L + [0, 0, .000]), .036, .046, (0, 0, -1), 24, .012, .003))
    c.add("HeadlightGlass", dome(L + [0, 0, -.016], r * .95, .020, (0, 0, -1), 30, 5, .002))
    return L


def build(h=None, **_):
    f = Shape(); c = Crow(f); c.ZF, c.ZR = ZF, ZR; sh = c.sheet(float(h) if h else None); X = xyz
    era_wheels(c, front=dict(r=RF, w=WF), rear=dict(r=RR, w=WR), rim=13, rimK=.66, tall=True, drum=True, enamel=True, open=True, neon=(.52, .27, -1.0, .80))
    sh.cut(lambda p: 1.052 - p[:, 1], "upper", ["paint"]); c.region("upper", "Paint", back="Interior")
    # open engine bay: only the bonnet top stays
    sh.cut(lambda p: p[:, 2] + .640, "bay", ["paint"]); c.region("bay", "Paint", back="Underbody")
    sh.cut(lambda p: p[:, 1] - hood_edge(p[:, 2]), "void", ["bay"])
    sh.gap(lambda p: -(p[:, 2] + .625), .0045, where=lambda q: (q[:, 2] < -.5) & (q[:, 1] > .5))
    # glass
    wsO = Outline([(-.6, 1.072, .01), (.475, 1.072, .030), (.430, 1.322, .035), (-.6, 1.335, .01)])
    DLO = Outline([(-.262, 1.083, .030), (.470, 1.083, .035), (.470, 1.290, .060), (.10, 1.308, .6), (-.172, 1.296, .035)])
    BL = Outline([(-.27, 1.120, .05), (.27, 1.120, .05), (.235, 1.262, .06), (-.235, 1.262, .06)])
    for g, nm, w in ((xy(wsO), "ws", lambda q: (q[:, 2] < .2) & (q[:, 1] > 1.055)), (zy(DLO), "dlo", lambda q: q[:, 0] > .35), (xy(BL), "bl", lambda q: q[:, 2] > .7)):
        sh.cut(g, nm, ["upper", "paint"], w); c.region(nm, "Glass", .007, wall="Trim")
    # door: hinged at the rear, low handle; deck lid
    DO = Outline([(-.395, .445, .05), (.500, .445, .05), (.545, .80, 2), (.535, 1.6, .02), (-.27, 1.6, .02), (-.372, 1.04, .05)])
    sh.gap(zy(DO), .0042, only=("paint",), where=lambda q: (q[:, 0] > .35) & (q[:, 2] > -.5) & (q[:, 2] < .7) & (q[:, 1] < 1.056))
    DU = Outline([(-.300, 1.0, .02), (.535, 1.0, .02), (.525, 1.315, .07), (.10, 1.336, .6), (-.190, 1.322, .05)])
    sh.gap(zy(DU), .0042, only=("upper",), where=lambda q: (q[:, 0] > .35) & (q[:, 2] > -.5) & (q[:, 2] < .7) & (q[:, 1] > 1.05))
    LID = Outline([(-.6, 1.125, .01), (.405, 1.125, .07), (.375, 1.60, .5), (.315, 2.4, .05), (-.6, 2.4, .01)])
    def lid(p):
        return smax(LID(np.abs(p[:, 0]), p[:, 2]), .560 - p[:, 1], .05)
    sh.gap(lid, .0042, where=lambda q: q[:, 2] > 1.0)
    sh.cut(lambda p: p[:, 1] - .404, "floor", ["paint"]); c.region("floor", "Underbody")
    build_calm(c); lod_pieces(c, budget=2700)

    # firewall
    y = np.r_[np.linspace(.40, hood_edge(-.64), 14)]; w = c.side(np.full(14, -.634), y)[:, 0]
    tz = np.linspace(0, 1, 9); tp = c.above(np.linspace(w[-1] * .995, 0, 12), np.full(12, -.634))[:, :2]; rim = np.r_[np.c_[w, y], tp]; R = np.r_[rim, (rim * [-1, 1])[::-1]]
    c.add("Paint", facing(Mesh(np.c_[np.r_[R, [[0, .7]]], np.full(len(R) + 1, -.642)], [[i, (i + 1) % len(R), len(R)] for i in range(len(R))]).normals(), (0, 0, -1)), sym=False)
    for x in (.16, .30):
        for yy in (.50, .80):
            c.add("Chrome", dome((x, yy, -.643), .012, .008, (0, 0, -1), 12, 3))
    # rolled edge of the bonnet, belt bead, arch bead
    z = np.linspace(-1.412, -.645, 30); P = c.side(z, hood_edge(z) + .004); c.add("Paint", tube(P - [.003, 0, 0], .0065, 7))
    zb = np.linspace(-.618, 1.02, 60); c.strip(c.side(zb, .985 + .018 * step(zb, -.6, .1)), .0115, .0085, "Paint")
    from scipy.interpolate import PchipInterpolator as PI
    th = np.linspace(0, 1, 60); xx, zz = PI([0, .3, .62, 1], [.560, .500, .330, 0])(th), PI([0, .3, .62, 1], [1.03, 1.11, 1.17, 1.19])(th)
    a = np.linspace(.05, np.pi * .80, 40); q = np.c_[ZR + .435 * np.cos(a), RR + .435 * np.sin(a)]; q = q[(q[:, 1] > .43)]; c.strip(c.side(q[:, 0], q[:, 1]), .012, .010, "Paint", taper=np.clip(np.minimum(np.arange(len(q)), np.arange(len(q))[::-1]) / 4, .2, 1))
    # drip rail over the door, frame of the screen, glass frames
    line(c, [(-.235, 1.335), (-.10, 1.346), (.20, 1.350), (.48, 1.338), (.60, 1.29)], "side", .0065, .008, 40, (.05, .12), mat="Paint")
    for o, v_ in ((DLO, "side"), (BL, "back")):
        ring(c, o, v_, .0055, .0045)
    half = resample(wsO, 220); half = half[(half[:, 0] > 0)]; i = np.argsort(np.arctan2(half[:, 1] - 1.2, half[:, 0])); hp = half[i]; W = c.front(hp[:, 0], hp[:, 1]); W[[0, -1], 0] = 0; c.strip(W, .0085, .0075)
    # louvres: bonnet and deck lid
    for z in np.arange(-1.28, -.74, .052):
        w_ = float(f.w(z)); q = np.linspace(w_ * .34, w_ * .76, 11); c.strip(c.above(q, z + 0 * q), .0135, .0085, "Paint", taper=np.sin(np.pi * np.linspace(.06, .94, 11)) ** .35, sink=.004)
    for k, z in enumerate(np.arange(1.24, 1.72, .047)):
        for a, b in ((.030, .150), (.185, .305)):
            b = min(b, .33 - .08 * max(0, z - 1.45)); q = np.linspace(a, b, 9); c.strip(c.above(q, z + 0 * q), .0125, .0085, "Paint", taper=np.sin(np.pi * np.linspace(.07, .93, 9)) ** .35, sink=.004)
    face(c); chassis(c); engine(c); L = lamps(c)
    # tail lamps: upright almonds in chrome beds, own shape
    TL = []
    for s_ in (0,):
        yy = np.linspace(-1, 1, 15); wd = .024 * (1 - np.abs(yy) ** 2.2) ** .75 + .0005
        o = np.r_[np.c_[wd, yy * .070], np.c_[-wd, yy * .070][::-1][1:-1]]; x0, y0 = .405, .665
        B = c.front(x0 + o[:, 0] * 1.45, y0 + o[:, 1] * 1.16, True); n = c.normal(c.front([x0], [y0], True))[0]; ctr = c.front([x0], [y0], True)[0]
        rows = [B - n * .004, B + n * .010, c.front(x0 + o[:, 0] * 1.1, y0 + o[:, 1] * 1.02, True) + n * .014]; m = grid(np.stack(rows), close_v=True, angle=50); c.add("Chrome", m if (m.n * (m.v - ctr)).sum() > 0 else m.flip())
        I = rows[2]; rr = [ctr + (I - ctr) * k + n * (.016 * np.sqrt(1 - k * k)) for k in (1, .85, .6, .3, .02)]; m = grid(np.stack(rr), close_v=True, angle=80); c.add("TailGlass", facing(m, n)); tl = ctr + n * .02
        for yy in (-.034, 0, .034):
            q = ctr + np.array([0, yy, 0]) * .9 + n * .004; c.add("TailEmit", dome(q, .0125 if yy == 0 else .0095, .008, tuple(n), 14, 3, .002))
    # handle, hinges, mirror, wiper, plates, pipes
    handle(c, -.300, .905, .115);
    for y in (.52, .78, .965):
        p = c.side([.549], [y])[0]; c.add("Chrome", tube([p + [.004, -.022, 0], p + [.004, .022, 0]], .0085, 8))
    mirror_round(c, c.side([-.33], [1.01])[0], (.720, 1.120, -.33), .050)
    b0, b1 = np.array([-.16, 1.338, -.290]), np.array([-.22, 1.13, -.373]); n = np.array([0, .33, -.94]); c.add("Chrome", tube([b0 + n * .01, b0 + n * .022, b1 + n * .016], [.006, .0045, .003], 6), sym=False); c.add("Trim", tube([b1 + n * .010 + [-.03, -.045, -.018], b1 + n * .010 + [.03, .095, .034]], .004, 5), sym=False)
    plate_rear(c, .520, 2.030, .36, .079); bar(c, (.10, .565, 1.97), (.10, .555, 2.026), .006); c.add("Chrome", out(box((0, .572, 2.030), (.09, .018, .040), .006)), sym=False)
    plate_front(c, .300, -1.705, .30, .066)
    for s_ in (1,):
        pipe(c, .300, .285, 1.985, .030, .5, "part_bumperR_0")
    # cabin
    fl = .43; tub(c, .56, fl, 1.035, -.40, .98)
    dashboard(c, .500, 1.045, -.215, .04, .15); gauges(c, [(-.27, .975, .046), (-.15, .975, .046), (.0, .975, .032), (.08, .975, .032)], lambda x: -.200 - .04 * (x / .5) ** 2)
    steering(c, -.265, .985, .02, .195, 32)
    for x in (-.245, .245):
        seat(c, x, .33, fl, .47, .52, mat=RED, ribs=6)
    c.add("Chrome", tube(smooth_path([(0, .45, -.02), (.0, .66, .03), (.0, .80, .09)], 10), .007, 8), sym=False); c.add(RED, dome((0, .80, .09), .024, .030, (0, 1, .3), 14, 5, .02), sym=False)
    c.add("Interior", up(grid(np.array([[[-.48, 1.00, .70], [.48, 1.00, .70]], [[-.45, 1.02, 1.03], [.45, 1.02, 1.03]]]))), sym=False)
    c.empties(tuple(L + [0, 0, -.02]), tuple(tl), (0, .520, 2.035), (.300, .285, 2.0), (-.245, 1.16, .32))
    return c


from neon.prims import extrude  # noqa: E402
