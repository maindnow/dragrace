"""stormjaw: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import bars, sweep
from panel.cars.slagrunner.extra import *
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(ao_floor=[("body", "Gloss", .40), ("body", "Chrome", .40)] + [(f"part_bumperF_{i}", m, .35) for i in range(3) for m in ("Gloss", "Trim")])
T_TOP = 6.62
LX, LY, LR = .698, .566, .074


def build(parts="all"):
    c = PanelCar("stormjaw", S); polish(c)
    B, BC = c.B, c.BC
    F, R = "part_bumperF_0", "part_bumperR_0"
    c.cut_lines(hood=dict(z0=-2.12, rear=lambda x: -.775 + .15 * x * x, t=T_TOP, xr=.708, cowl=.15), lid=dict(front=lambda x: 1.720 - .06 * x * x, z1=2.19, t=6.60, xr=.680), foot=dict(dlo_r=1.12))
    c.doors(lambda y: -.560 + .03 * (y - .5), lambda y: .600 + .10 * (y - .5))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    FACE = rect(0, c.uh, 5.0, c.T_)
    c.side_panels(front=[c.BF], rear=[c.BR])
    EYE = B.front([(.596, .488, .012), (.772, .496, .05), (.810, .560, .05), (.806, .688, .012), (.584, .588, .010)])          # upper edge falls towards the middle: the frown
    GRILLE = B.front([(0, .492), (.552, .490, .012), (.540, .612, .010), (.190, .546, .015), (0, .546)])
    TAIL = B.rear([(.372, .634, .018), (.782, .634, .03), (.826, .812, .03), (.436, .812, .018)])
    B.panel("body", c.WING.union(FACE).buffer(0), holes=[EYE, GRILLE]); B.panel("body", c.DOORS[0].difference(c.door_handle("flap", .360, .520, .728)))
    B.panel("body", c.QUART, holes=[TAIL])
    B.panel("part_skirt_0", c.SILL, "Gloss")
    V = [BC.top([(.285 + d, -1.62, .010), (.395 + d, -1.60, .010), (.400 + d, -1.565, .010), (.290 + d, -1.585, .010)], ur=(0, .85), tr=(7.9, 12.5)) for d in (0,)]
    V += [BC.top([(.290, z, .010), (.405, z + .02, .010), (.410, z + .055, .010), (.295, z + .035, .010)], ur=(0, .85), tr=(7.9, 12.5)) for z in (-1.53, -1.44)]
    c.VENTS = V
    hood(c, "part_hood_0")
    BC.panel("body", c.LID); c.cowl()
    c.glasshouse(dlo=[(.980, 1.52, .22), (.835, 1.890, .035)], pillars=[(.625, .020, .030, "Gloss")])
    z = np.linspace(1.46, 1.735, 16); X = np.linspace(.60, .80, 7)                                                    # paint under the joint beside the foot of the rear pillar
    c.G.add("body", "Paint", facing(grid(np.stack([np.stack([np.full(16, x), S.top(np.full(16, x), z) - .0045, z], 1) for x in X], 1), angle=180), (0, 1, 0)))
    # ── nose: single lamps under a frown, coarse cage between them ──
    B.opening("body", EYE, (0, 0, .085), "Gloss", "Gloss", .97, start=.005)
    lamp(c, "body", B, LX, LY, LR, back=.062)                                           # deep enough for the brow to cut off its upper inner part
    B.opening("body", GRILLE, (0, 0, .110), "Gloss", "Underbody", .97, start=.005, flat=-2.08)
    zf = lambda q: B.zf(q) + .026
    top = lambda x: .546 + .066 * np.clip((x - .19) / .35, 0, 1)
    xs = np.linspace(0, .546, 6)
    c.G.add("body", "Gloss", bars([((x, .488), (x, top(x) + .006)) for x in xs[1:-1]], zf, .012, .045)); c.G.add("body", "Gloss", bars([((0, .488), (0, .552))], zf, .012, .045), sym=False)
    c.G.add("body", "Chrome", bars([((a, .519), (b, .519)) for a, b in zip(xs[:-1], xs[1:])], lambda q: zf(q) - .008, .011, .030))
    bumper(c, B, F); c.splitter(F, B, t=0)
    # ── tail: one block a side, a dark bar runs through both and ties them together ──
    B.opening("body", TAIL, (0, 0, -.045), "Gloss", "Gloss", .98, start=.005)
    c.light_bar("body", B, B.cut.inset(TAIL, .012), back=.012, bevel=.008)
    x = np.linspace(0, .812, 22)
    p = lambda h, o: np.stack([x, np.full(22, .723 + h), B.zr(np.stack([x, np.full(22, .723 + h)], 1)) + o], 1)
    c.G.add("body", "Gloss", facing(grid(np.stack([p(.019, -.03), p(.019, .006), p(.013, .012), p(-.013, .012), p(-.019, .006), p(-.019, -.03)], 1), angle=40), (0, 0, 1)))
    c.G.add("body", "Chrome", facing(grid(np.stack([p(.0035, .0125), p(-.0035, .0125)], 1), angle=40), (0, 0, 1)))
    rear(c, B, R)
    c.lights((LX, .630), (LY, .723))
    # ── furniture ──
    c.wipers(); c.mirrors((.915, .995, -.375), (.755, .935, -.415), kind="bullet", shell="Chrome")
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.27, .880), seat=.27, floor=.17); c.linings(z1=.70)
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, bumper, rear)


def hood(c, node, carbon=False, holes=()):
    BC = c.BC
    if carbon:
        NOSE = rect(0, 1, 5, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
        BC.panel(node, c.HOOD.difference(NOSE), "Carbon", holes=[*c.VENTS, *holes], seam=c.near("lip")); BC.panel(node, c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    else:
        BC.panel(node, c.HOOD, holes=[*c.VENTS, *holes])
    for v in c.VENTS:
        BC.opening(node, v, (0, -.030, .02), "Gloss", "Underbody", .95)


def bar(c, k, node, mat="Chrome", y=0.0):
    """heavy bar bumper: one blade from corner to corner on the shelf of the nose"""
    u = np.r_[np.linspace(0, .62, 12), np.linspace(.62, float(c.uz(-1.845)), 12)[1:]]; n = len(u)
    p = k.shell.raw(u, np.full(n, 4.35)); i = k.shell.inward(u); w = np.linspace(0, 1, n); tk = np.sqrt(np.clip((1 - w) / .06, 0, 1))
    o = np.stack([-i[:, 0], 0 * u, -i[:, 1]], 1); up = np.array([0, 1.0, 0])
    sec = np.array([(-.030, -.036), (.006, -.034), (.028, -.022), (.036, -.006), (.037, .010), (.028, .024), (.010, .031), (-.030, .033)])
    P = np.stack([p + o * (a * (.35 + .65 * tk) if a > 0 else np.full(n, a))[:, None] + up * (b * (.6 + .4 * tk) + y)[:, None] for a, b in sec], 1); P[0, :, 0] = 0
    g = grid(P, angle=45)
    c.G.add(node, mat, g if (g.n * (g.v - (p.mean(0) + [0, 0, .25]))).sum() > 0 else g.flip())


def bumper(c, k, node, jaw=0):
    """toothed lower jaw: blunt teeth of the bumper itself stand in one wide mouth"""
    y0, y1, x1 = [(.216, .350, .640), (.212, .366, .700), (.200, .384, .740)][jaw]
    A = k.front([(0, y0), (x1 - .035, y0 + .004, .03), (x1, y1 - .050, .04), (x1 - .060, y1, .04), (0, y1 - .004)])
    h = y1 - y0
    T = [k.front([(x - .052, y0 - .02), (x + .052, y0 - .02), (x + .009, y0 + h * .74, .006), (x - .009, y0 + h * .74, .006)]) for x in (.125, .300, .475)]
    A = biggest(A.difference(unary_union(T)))
    k.panel(node, c.BF, holes=[A])
    k.opening(node, A, (0, 0, .125), "Trim", "Underbody", .97, flat=-2.00)
    if jaw == 2:
        c.honeycomb(node, k, A, .060)
    if jaw < 2:
        bar(c, k, node, "Chrome" if jaw == 0 else "Gloss")
        k.pad(node, k.side([(-1.930, .372, .005), (-1.830, .372, .005), (-1.830, .392, .005), (-1.930, .392, .005)], 3, .02), "SignalEmit")
    front_plate(c, node, k, .392 if jaw < 2 else .440, h=.068, fwd=.010)


def rear(c, k, node, tuned=False):
    PL = k.rear([(0, .428), (.285, .428, .012), (.285, .556, .012), (0, .556)])
    top = .326 if not tuned else .392
    D = biggest(k.rear([(0, .20), (.700, .20), (.665, top, .03), (0, top)]).union(rect(c.UB - .28, c.UB, 0, 2.0)).intersection(rect(0, c.UB, 0, 9)))
    k.panel(node, c.BR.difference(D), holes=[PL])
    k.opening(node, D, (0, 0, -.11), "Trim", "Trim", .98, start=.006, skip=lambda a, b: a[:, 1] + b[:, 1] < 1e-6)
    c.plate_rear(node, k, PL, .492)
    if not tuned:
        bar_r(c, k, node)
    for x in ((.535,) if not tuned else (.480, .600)):
        z = float(k.zr([[x, .36]])[0]); oval_tip(c, node, x, .262, z + .008, .052, squash=1.0, slash=.30, L=.20, empties=x < .55)


def bar_r(c, k, node):
    """two short chrome blades beside the plate"""
    x = np.linspace(.335, .845, 16); y = .470; w = np.linspace(0, 1, 16); e = np.sqrt(np.clip(np.minimum(w, 1 - w) / .05, 0, 1))
    z = k.zr(np.stack([x, np.full(16, y)], 1)); sec = [(-.030, -.030), (.008, -.028), (.024, -.012), (.026, .006), (.016, .024), (-.030, .028)]
    P = np.stack([np.stack([x, y + b * (.5 + .5 * e), z + np.where(a_ > 0, a_ * (.3 + .7 * e), a_)], 1) for a_, b in sec], 1)
    c.G.add(node, "Chrome", facing(grid(P, angle=45), (0, 0, 1)))
