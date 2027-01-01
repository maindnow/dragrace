"""nightrasp: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip
from panel.tuning import strakes, louvres
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True 
FINISH = dict(limit=76000, ao_floor=[("body", "Chrome", .30), ("body", "Gloss", .45)] + [(f"part_bumperF_{i}", k, v) for i in range(3) for k, v in (("Gloss", .45), ("Trim", .25), ("Grille", .30))])
row = lambda q, v: np.stack([q, v + 0 * q], 1)


def build(parts="all"):
    c = PanelCar("nightrasp", S)
    B, BC, body = c.B, c.BC, c.body
    BF0, BR0 = "part_bumperF_0", "part_bumperR_0"
    # ── cut lines: the bonnet dips into the slit towards the centre ──
    c.cut_lines(hood=dict(z0=-2.030, rear=lambda x: -.765 + .17 * x * x, t=6.60, low=[(0, 5.66), (.60, 6.06), (.713, 6.60)], xr=.745), lid=dict(front=lambda x: 1.665 - .10 * x * x, z1=2.225, t=6.62, xr=.715), foot=dict(dlo_r=1.14))
    T = c.T_
    c.doors(lambda y: -.580 + .06 * (y - .5), lambda y: .640 + .16 * (y - .5) - .02 * np.sin(np.clip((y - .25) / .7, 0, 1) * np.pi))
    TOP = lambda q: np.interp(q, [0, .60, 1.12], [5.66, 6.06, 6.14])
    SLIT = poly(rpoly([(0, 5.0), (.93, 5.0), (1.13, 5.72, .03), (1.10, 6.14, .02), (.60, 6.06), (0, 5.66)], step=.03))
    SHUT = poly([(.60, 6.06), (.90, 6.10), (.90, T), (c.uh, T)])                             # strip between slit and bonnet corner belongs to the wing
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, SLIT], rear=[c.BR])
    c.WING = biggest(c.WING.union(SHUT.difference(SLIT)).difference(SLIT).buffer(0))
    # tail: one slit over the full width, falling to the centre, short claw below it at the ends
    L0, L1 = (lambda x: .846 + .072 * x), (lambda x: .846 + .072 * x - .070)
    FIELD = B.rear([(0, L0(0) - .025), (.470, L0(.47) - .025), (.560, L1(.56) - .020, .015), (.795, L1(.795) - .020, .015), (.822, L0(.822) + .020, .012), (0, L0(0) + .023)])
    # ── panels ──
    B.panel("body", c.WING)
    B.panel("body", c.DOORS[0].difference(c.door_handle("flap", .330, .560, .800, h=.014)))
    B.panel("body", c.QUART, holes=[FIELD])
    B.panel("part_skirt_0", c.SILL)
    BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(1.000, 1.42, .25), (.800, 1.885, .03)], pillars=[(.560, .055, .030, "Gloss")])
    bonnet(c, "part_hood_0")
    # ── nose ──
    nose(c, B, BF0)
    c.splitter(BF0, B)
    B.opening("body", SLIT, (-.014, 0, .085), "Gloss", "Gloss", .97)
    B.lens("body", poly(rpoly([(.47, 5.02), (.925, 5.02), (1.115, 5.72, .03), (1.088, 6.11, .02), (.60, 6.03), (.47, 5.95)], step=.03)))
    c.brow("body", B, .004, 1.085, lambda q: TOP(q) - .01, t_len=.062, inner=.010, outer=.9)
    u = np.linspace(0, 1.075, 44)                                                          # one line of light from wing to wing
    a = TOP(u) - .22
    B.ribbon("body", row(u, a), row(u, a - .15 - .10 * smooth(u, .45, .8)), .014, "HeadlightEmit")
    for x in (.560, .640, .720):
        c.projector("body", B, x, .583 + (x - .56) * .06, r=.0125, back=.044, bezel=.9)
    for i in range(2):
        v = np.linspace(.99 + .02 * i, 1.065, 6); B.ribbon("body", row(v, 5.34 + .18 * i), row(v, 5.42 + .18 * i), .014, "SignalEmit")
    # ── tail ──
    B.opening("body", FIELD, (0, 0, -.045), "Gloss", "Gloss", .985, start=.004)
    BAR = B.rear([(0, L0(0) - .010), (.786, L0(.786) - .011), (.796, L0(.796) + .009), (0, L0(0) + .010)])
    CLAW = B.rear([(.590, L1(.59) - .006), (.776, L1(.776) - .006), (.784, L1(.784) + .018), (.606, L1(.606) + .010)])
    for q in (BAR, CLAW):
        c.light_bar("body", B, q, back=.012, bevel=.003)
    B.lens("body", FIELD, "TailGlass")
    rear_bumper(c, B, BR0)
    c.lights((.70, .585), (.62, .890))
    # ── furniture ──
    c.wipers(runs=((-.60, -.06, -.02), (-.02, .53, .57)))
    c.mirrors((.945, 1.075, -.340), (.780, 1.010, -.390), kind="wedge", w=.215, h=.078, d=.165)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.24, .925), half=.68, seat=.28, floor=.155, scale=.90); c.linings()
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper, bonnet)
        c.log("tuning parts")
    return c


def nose(c, k, node, y0=.205, y1=.488, half=.540, wide=.735, mid=.335, top=.610, nb=6, curtain=True):
    """front bumper on skin k: six-sided maw with thin blades, upright slits at the corners"""
    M = k.front([(0, y0), (half, y0, .015), (wide, mid, .015), (top, y1, .015), (0, y1)])
    H = [k.side([(-1.985, .265, .006), (-1.945, .262, .006), (-1.900, .500, .006), (-1.955, .505, .006)], 3, .03)] if curtain else []
    k.panel(node, c.BF, holes=[M, *H])
    k.opening(node, M, (0, -.01, .15), "Trim", "Underbody", flat=float(c.S.rings[3].nose(0)) + .23)
    for h in H:
        k.opening(node, h, (-.05, 0, .02), "Gloss", "Underbody", .92)
    # blades: follow the outline of the maw
    for y in np.linspace(y0 + .040, y1 - .035, nb):
        x1 = np.interp(y, [y0, mid, y1], [half, wide, top]) - .006
        x = np.linspace(0, x1, 9); z = k.zf(np.stack([x, 0 * x + y], 1)) + .022
        p = np.stack([x, 0 * x + y, z], 1)
        c.G.add(node, "Gloss", facing(sweep(p, [(.034, .004), (.003, .0065), (0, 0), (.003, -.0065), (.034, -.004)], np.tile([0, 1., 0], (9, 1)), angle=50), (0, 0, -1)))
    x = .330                                                                               # two slanted struts hold the blades
    q = k.front([(x - .012, y0 + .004), (x + .012, y0 + .004), (x + .052, y1 - .004), (x + .028, y1 - .004)])
    k.panel(node, q, "Gloss", gap=0, bevel=.003, flange=.05, skirt=0, depth=.010, open_=lambda a, b: np.ones(len(a), bool))
    c.plate_front(node, k, y=.505)


def rear_bumper(c, k, node, wide=False, r=.078):
    """rear bumper on skin k: plate recess, one flat oval a side, tall dark field with fins"""
    U = c.UB
    PLATE = k.rear([(0, .580), (.278, .580, .012), (.278, .706, .012), (0, .706)])
    XE, YE = .585, .372
    E = k.rear([(XE - .105, .20), (XE + .105, .20), (XE + .100, YE + .064, .030), (XE - .100, YE + .064, .030)])
    a, b = E.bounds[0], E.bounds[2]
    EXH = biggest(unary_union([E, rect(a, b, -1, 1.2)]).intersection(rect(0, U, 0, 9)))
    top_ = .548 if not wide else .560
    D = k.rear([(0, .22), (.480, .22), (.420, top_, .015), (0, top_)]).union(rect(U - .40, U, 0, 2.2))
    if wide:
        D = D.union(rect(a - .02, U, 0, 2.2))
    DIFF = biggest(D.difference(EXH.buffer(.004)).intersection(rect(b - .001 if not wide else 0, U, 0, 9)))
    V = k.side([(2.085, .420, .008), (2.135, .420, .008), (2.165, .640, .008), (2.105, .640, .008)], 4, .03)
    k.panel(node, c.BR.difference(DIFF), holes=[PLATE, EXH, V])
    k.opening(node, V, (-.05, 0, .02), "Gloss", "Underbody", .92)
    k.panel(node, DIFF, "Carbon" if wide else "Trim")
    c.plate_rear(node, k, PLATE, .643)
    k.opening(node, EXH, (0, 0, -.16), "Underbody", None, start=.014, skip=lambda a_, b_: a_[:, 1] + b_[:, 1] < 1e-6)
    z = float(k.zr([[XE, YE + .05]])[0])
    c.exhausts(node, XE, YE, z + (.012 if wide else -.008), r, squash=.60)
    if node.endswith("0"):
        c.G.add(node, "Trim", strakes((.070, .190, .310), 1.95, 2.262, .175, .470, sweep=.07, th=.009))
    k.pad(node, k.rear([(.560, .505, .006), (.760, .520, .006), (.760, .536, .006), (.560, .521, .006)], 3, .02), "TailGlass")
    return DIFF


def bonnet(c, node, mat="Paint"):
    """stock bonnet: louvred outlet in the sunken centre, two cuts beside the ribs"""
    BC = c.BC
    V = BC.top([(0, -1.40), (.165, -1.40, .012), (.235, -1.11, .012), (0, -1.11)], ur=(0, .85), tr=(7.9, 12.5))
    W = BC.top([(.420, -1.80, .010), (.470, -1.79, .010), (.560, -1.44, .010), (.515, -1.44, .010)], ur=(0, .85), tr=(7.9, 12.5))
    BC.panel(node, c.HOOD, mat, holes=[V, W])
    BC.opening(node, V, (0, -.055, .02), "Underbody", "Underbody", .98)
    BC.opening(node, W, (0, -.035, .02), "Gloss", "Underbody", .96)
    louvres(BC, node, 0, lambda z: .160 + (z + 1.40) * .24, -1.375, -1.120, 4, mat="Gloss", h=.011)


from panel.details import sweep, facing  # noqa: E402
