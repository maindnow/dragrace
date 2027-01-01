"""bramblefang: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.cars.slagrunner.extra import *
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(ao_floor=[("body", "Gloss", .40), ("body", "Chrome", .40)] + [(f"part_bumperF_{i}", m, .35) for i in range(3) for m in ("Gloss", "Trim")])
T_TOP = 6.50


def build(parts="all"):
    c = PanelCar("bramblefang", S); polish(c)
    B, BC = c.B, c.BC
    F, R = "part_bumperF_0", "part_bumperR_0"
    c.cut_lines(hood=dict(z0=-2.16, rear=lambda x: -.760 + .15 * x * x, t=T_TOP, xr=.715, cowl=.15), lid=dict(front=lambda x: 1.545 - .08 * x * x, z1=2.02, t=6.60, xr=.665), foot=dict(dlo_r=1.05))
    c.doors(lambda y: -.545 + .05 * (y - .5), lambda y: .545 + .12 * (y - .5))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    CAVE = poly([(0, 5.0), (.905, 5.0), (.955, 5.45), (.910, 6.30), (c.uh - .004, T_TOP), (0, T_TOP)])       # one dark band from edge to edge
    c.side_panels(front=[c.BF, rect(0, c.uh, 5.0, c.T_), CAVE], rear=[c.BR])
    FANGS = [B.rear([(.676, .856, .012), (.834, .838, .014), (.815, .660, .05), (.782, .546, .006), (.742, .650, .05)]),
             B.rear([(.520, .862, .012), (.640, .858, .012), (.632, .740, .04), (.606, .652, .006), (.572, .740, .04)])]
    PANEL = B.rear([(0, .650), (.410, .650, .03), (.462, .815, .03), (0, .822)])
    THORN = B.side([(.600, .742, .004), (.895, .800, .010), (.872, .728, .012)], 4, .01)
    B.panel("body", c.WING); B.panel("body", c.DOORS[0].difference(c.door_handle("flap", .310, .470, .712)))
    B.panel("body", c.QUART, holes=[*FANGS, PANEL, THORN])
    B.opening("body", THORN, (-.045, 0, .030), "Gloss", "Underbody", .85, start=.006)
    B.panel("part_skirt_0", c.SILL)
    V = BC.top([(.155, -1.86, .006), (.190, -1.88, .006), (.290, -1.46, .010), (.235, -1.46, .010)], ur=(0, .85), tr=(7.9, 12.5))        # nostrils along the V of the bonnet
    c.VENT = V
    BC.panel("part_hood_0", c.HOOD, holes=[V]); BC.opening("part_hood_0", V, (0, -.035, .02), "Gloss", "Grille", .95)
    BC.panel("body", c.LID); c.cowl()
    c.glasshouse(dlo=[(.800, 1.55, .28), (.690, 1.885, .03)], pillars=[(.560, .045, .020, "Gloss")])
    # ── nose: dark blades from edge to edge, lamps behind them ──
    B.opening("body", CAVE, (-.01, 0, .120), "Gloss", "Underbody", .97, start=.004)
    LIT = B.front([(.470, .540, .012), (.800, .556, .02), (.812, .640, .02), (.500, .606, .012)], 3, .02)             # a slanted field of light far behind: only slits of it show
    c.light_bar("body", B, LIT, "HeadlightEmit", back=.058)
    slats(c, "body", B, 0, .900)
    bumper(c, B, F); c.splitter(F, B, t=0)
    # ── tail ──
    B.opening("body", PANEL, (0, 0, -.022), "Gloss", "Gloss", .985, start=.004)
    for i, q in enumerate(FANGS):
        B.opening("body", q, (0, 0, -.045), "Gloss", "Gloss", .96, start=.004)
        c.light_bar("body", B, B.cut.inset(q, .008), back=.008, bevel=.006)
    rear(c, B, R)
    c.lights((.640, .585), (.755, .745))
    # ── furniture ──
    c.wipers(); c.mirrors((.900, .975, -.345), (.738, .915, -.395), kind="wedge")
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.26, .852), seat=.26, floor=.15); c.linings(z1=.60)
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, bumper, rear)


def slats(c, node, skin, u0, u1, n=6):
    """blades that follow the nose and droop towards the keel"""
    u = np.r_[np.linspace(u0, u1 - .10, 8), np.linspace(u1 - .10, u1, 5)[1:]]
    lo, hi = skin.shell.raw(u, np.full(12, 5.0)), skin.shell.raw(u, np.full(12, T_TOP))
    for k in np.linspace(.07, .93, n):
        p = lo * (1 - k) + hi * k; i = skin.shell.inward(u); p = p + np.stack([i[:, 0], 0 * u, i[:, 1]], 1) * .012; p[0, 0] = 0
        m = sweep(p, [(.046, .007), (.005, .0120), (0, .0090), (0, -.0015), (.004, -.0040), (.046, -.0005)], np.tile([0, 1., 0], (12, 1)), angle=40)
        c.G.add(node, "Gloss", facing(m, (0, 0, -1)))


from panel.details import sweep  # noqa: E402


def bumper(c, k, node, jaw=0):
    """lower mouth split by two fangs that hang from the bumper"""
    y0, y1, w, x1 = [(.212, .392, .050, .715), (.206, .402, .052, .745), (.196, .418, .058, .770)][jaw]
    A = k.front([(0, y0), (.318, y0, .010), (.262, y1, .030), (0, y1 - .006)])
    D = k.front([(.332, y0, .006), (x1 - .060, y0 + .006, .03), (x1, y1 - .030, .05), (x1 - .07, y1 + .010, .03), (.262 + w * 2.0, y1 + .004, .03)])
    k.panel(node, c.BF, holes=[A, D])
    k.opening(node, A, (0, 0, .13), "Trim", "Underbody", .97, flat=-2.04); k.opening(node, D, (-.02, 0, .12), "Trim", "Underbody", .93)
    if jaw == 2:
        c.honeycomb(node, k, A, .058); c.honeycomb(node, k, D, .058)
    else:
        for q, u1 in ((.30, .255), (.64, .245)):
            c.blades(node, k, u1, 1.95, 3.25, at=(q,), back=.045, h=.0055)
    front_plate(c, node, k, .424 if jaw < 2 else .440, h=.068)
    if jaw < 2:
        k.pad(node, k.side([(-1.940, .436, .003), (-1.845, .446, .003), (-1.850, .424, .003)], 3, .02), "SignalEmit")


def rear(c, k, node, tuned=False):
    """plate high in the bumper, two (tuned four) trumpets in the middle"""
    PL = k.rear([(0, .368), (.285, .368, .012), (.285, .496, .012), (0, .496)])
    w, top = (.250, .335) if not tuned else (.620, .350)
    D = biggest(k.rear([(0, .20), (w + .05, .20), (w, top, .04), (0, top)]).union(rect(c.UB - .18, c.UB, 0, 2.0)).intersection(rect(0, c.UB, 0, 9)))
    k.panel(node, c.BR.difference(D), holes=[PL])
    k.opening(node, D, (0, 0, -.11), "Trim", "Trim", .98, start=.006, skip=lambda a, b: a[:, 1] + b[:, 1] < 1e-6)
    c.plate_rear(node, k, PL, .432)
    for x in ((.082, .205) if tuned else (.082,)):
        trumpet(c, node, x, .272, float(k.zr([[x, .36]])[0]) + .012, .056)
    for sx, n in ((-1, "L"), (1, "R")):
        c.G.full.empty(f"exhaust_{n}", (sx * .082, .272, float(k.zr([[.08, .36]])[0]) + .03))
    k.pad(node, k.rear([(.600, .400, .004), (.735, .400, .004), (.735, .416, .004), (.600, .416, .004)], 3, .02), "TailGlass")
