"""tsumuji: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import bars
from panel.tuning import strakes
from .extra import *
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
PAINT_AO = [("body", "Paint", .70)] + [(f"part_{n}", "Paint", .78) for n in ("bumperF_0", "bumperF_1", "bumperF_2", "bumperR_0", "bumperR_1", "skirt_0", "skirt_1", "wide_1")]    # no dark streaks beside the gaps on light paint
FINISH = dict(limit=77000, ao_floor=PAINT_AO + [("body", "Chrome", .35), ("body", "Gloss", .30)] + [(f"part_bumperF_{i}", m, .40) for i in range(3) for m in ("Gloss", "Trim")])
TB = 6.42                                            # upper edge of the dark nose band at its outer end
UPB = lambda u: TB - .50 * (1 - smooth(np.asarray(u, float), .36, .80))                        # comes down between the lamps: the bonnet frowns


def build(parts="all"):
    c = PanelCar("tsumuji", S)
    B, BC = c.B, c.BC
    F, R = "part_bumperF_0", "part_bumperR_0"
    front = lambda x: 1.545 - .05 * x * x
    c.cut_lines(hood=dict(z0=-1.820, rear=lambda x: -.760 + .10 * x * x, t=TB, low=[(a, float(UPB(a))) for a in np.r_[0, np.linspace(.34, .84, 16)]], xr=.700, cowl=.17), lid=dict(front=front, z1=1.975, t=6.60, xr=.640, shelf=.20), foot=dict(dlo_r=1.13))
    c.doors(lambda y: -.560 + .03 * (y - .5), lambda y: .640 + .05 * (y - .5))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    uE = 1.03
    BAND = poly(rpoly_open([(-.5, 5.0), (uE, 5.0, .02), (uE - .05, TB, .02)], 4).tolist() + [(a, float(UPB(a))) for a in np.r_[np.linspace(.84, .34, 16), 0]] + [(0, 5.0)]).buffer(0).intersection(rect(0, 9, 0, 9))
    c.side_panels(front=[c.BF, BAND, rect(0, c.uh, 5.0, TB)], rear=[c.BR])
    TAIL = biggest(B.rear([(0, .664), (.722, .664, .012), (.722, .806, .012), (0, .806)], 4, .02).intersection(rect(0, c.UB, 0, 9)))
    c.door_handle("pull", .440, .580, .716, mat="Gloss", h=.013)
    c.over_handle = B.over(B.side([(.425, .692, .012), (.595, .694, .012), (.595, .742, .012), (.425, .740, .012)], 4, .02), "Gloss")
    two(c, B, "body", c.WING); two(c, B, "body", c.DOORS[0]); two(c, B, "body", c.QUART, holes=[TAIL])
    B.panel("part_skirt_0", c.SILL, "Gloss")
    BC.panel("part_hood_0", c.HOOD); BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(1.085, 1.50, .05), (.900, 1.885, .03)], pillars=[(.640, .050, .010, "Gloss")])
    calm_glass(c)
    # ── nose: full-width dark band with two rectangular units a side ──
    nose(c, B, F)
    c.splitter(F, B)
    B.opening("body", BAND, (0, 0, .050), "Gloss", "Gloss", .99, start=.006, skip=lambda a, b: a[:, 0] + b[:, 0] < 1e-6)
    y0, y1 = .552, .606
    sealed(c, "body", B, .438, .572, y0, y1, .022); sealed(c, "body", B, .590, .722, y0 + .003, y1 + .012, .022)
    c.light_bar("body", B, rect(.905, uE - .045, 5.25, TB - .35), "SignalEmit", back=.016)
    LENS = BAND.intersection(rect(float(B.front([(.424, .55), (.43, .55), (.43, .56)]).bounds[0]), 9, 0, 9))
    B.lens("body", LENS)
    s = []
    for y in np.linspace(.558, .612, 4):
        s += [(np.array([.404 * i / 5, y]), np.array([.404 * (i + 1) / 5 + .001, y])) for i in range(5)]
    c.G.add("body", "Trim", bars(s, lambda q: B.zf(q) + .012, .007, .030))
    # ── tail: dark panel, bricks of 2 x 3 cells, plate between them ──
    B.opening("body", TAIL, (0, 0, -.045), "Gloss", "Gloss", .99, start=.006, skip=lambda a, b: a[:, 0] + b[:, 0] > 2 * c.UB - 1e-6)
    xs = np.linspace(.292, .712, 4)
    for i in range(3):
        for j in range(2):
            a, b = xs[i] + .005, xs[i + 1] - .005; y0, y1 = (.674, .7315)[j], (.7285, .796)[j]
            m = "TailEmit" if (i, j) != (0, 0) and (i, j) != (1, 0) else "SignalEmit" if i == 1 else "TailGlass"
            c.light_bar("body", B, B.rear([(a, y0, .006), (b, y0, .006), (b, y1, .006), (a, y1, .006)], 3, .02), m, back=.014)
    B.lens("body", TAIL.intersection(rect(0, float(B.rear([(.284, .70), (.29, .70), (.29, .71)]).bounds[2]), 0, 9)))
    plate_on(c, "body", .735, float(B.zr([[.10, .735]])[0]) - .012, w=.46, h=.100)
    rear(c, B, R)
    c.lights((.575, .596), (.53, .735))
    # ── furniture ──
    c.wipers(); c.mirrors((.905, .915, -.395), (.770, .862, -.440), kind="boxy", w=.180, h=.108, d=.095)
    c.wheelhouses(xi=.47); c.floor(x=.72); c.cabin(dash=(-.30, .835), seat=.20, floor=.150, scale=.90, half=.64); c.linings(z0=-.70, z1=1.05)
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, nose, rear)


def nose(c, k, node, lvl=0):
    """square-cut air dam; stock: black lower half with rectangular fog lamps, tuned: all painted with one big box mouth"""
    a, y0, y1 = [(.450, .205, .352), (.500, .190, .412), (.560, .176, .446)][lvl]
    M = k.front([(0, y0), (a, y0, .018), (a - .012, y1, .018), (0, y1)], 4)
    if lvl < 2:
        D = k.front([(.530 + .01 * lvl, .232, .012), (.700, .236, .012), (.696, .336, .012), (.530 + .01 * lvl, .332, .012)], 4)
    else:
        D = k.front([(.630, .200, .014), (.716, .204, .014), (.712, .430, .014), (.626, .426, .014)], 4)
    (two if not lvl else lambda c_, k_, n_, r_, holes: k_.panel(n_, r_, holes=holes))(c, k, node, c.BF, holes=[M, D])
    k.opening(node, M, (0, 0, .13), "Gloss", "Underbody", .98, flat=-1.86)
    if lvl:
        c.honeycomb(node, k, M, .058)
    else:
        s = []
        for y in (.236, .264, .292, .320):
            s += [(np.array([a * i / 5, y]), np.array([a * (i + 1) / 5 + .001, y])) for i in range(5)]
        c.G.add(node, "Trim", bars(s, lambda q: k.zf(q) + .020, .008, .034))
    for y in np.linspace(y0 + .035, y1 - .035, 6) if lvl else ():  # intercooler
        c.G.add(node, "Chrome", box((a * .44, y, -1.885), (a * .84, .011, .030), 0))
    k.opening(node, D, (0, 0, .060), "Gloss", "Gloss" if lvl < 2 else "Grille", .97, start=.006)
    if lvl < 2:
        x0, x1 = .552 + .01 * lvl, .680
        c.light_bar(node, k, k.front([(x0, .250, .008), (x1, .253, .008), (x1, .318, .008), (x0, .315, .008)], 4), "Chrome", back=.030, bevel=.010)
        c.light_bar(node, k, k.front([(x0 + .016, .266, .005), (x1 - .016, .268, .005), (x1 - .016, .302, .005), (x0 + .016, .300, .005)], 3), "HeadlightEmit", back=.024)
        k.lens(node, D)
        c.plate_front(node, k, y=.452 if not lvl else .470, h=.066)
        k.pad(node, k.side([(-1.790, .440, .004), (-1.690, .442, .004), (-1.690, .468, .004), (-1.790, .466, .004)], 3, .02), "SignalEmit")
    else:
        c.plate_front(node, k, y=.486, h=.060)


def rear(c, k, node, tuned=False):
    U = c.UB; r = .048 if tuned else .034; xs = (-.505, -.385) if tuned else (-.515, -.430); y = .262
    top = .400 if tuned else .300; w = .640 if tuned else .600
    D = biggest(k.rear([(0, .18), (w, .18), (w, top, .015), (0, top)], 4).union(rect(U - .34, U, 0, 2.0)).intersection(rect(0, U, 0, 9)))
    V = k.rear([(.560, .400, .008), (.700, .400, .008), (.700, .440, .008), (.560, .440, .008)], 3) if not tuned else k.rear([(.672, .250, .010), (.742, .258, .010), (.742, .410, .010), (.672, .404, .010)], 4, .02)
    if tuned:
        k.panel(node, c.BR.difference(D), holes=[V]); k.opening(node, V, (-.02, 0, -.06), "Gloss", "Grille", .92, start=.010)
    else:
        two(c, k, node, c.BR.difference(D)); k.pad(node, k.rear([(.540, .462, .006), (.690, .464, .006), (.690, .486, .006), (.540, .484, .006)], 3, .02), "TailGlass")
    k.panel(node, D, "Carbon" if tuned else "Trim")
    z = float(k.zr([[abs(xs[0]), y + .03]])[0]) + (.030 if tuned else .022)
    twin(c, node, xs, y, z, r, slash=.04)
    for x in xs:
        c.G.add(node, "Trim", box((x, y, z - .15), (r * 1.7, r * 1.7, .18), .02), sym=False)
    if not tuned:
        c.G.add(node, "Trim", strakes((.08, .22), 1.72, 1.985, .130, top - .01, sweep=.03))


from panel.kit import rpoly_open  # noqa: E402
