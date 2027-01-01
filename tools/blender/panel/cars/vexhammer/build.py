"""vexhammer: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip
from panel.tuning import strakes
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True 
FINISH = dict(limit=76000, ao_floor=[("body", "Chrome", .30), ("body", "Grille", .35), ("body", "Gloss", .45)] + [(f"part_bumperF_{i}", k, v) for i in range(3) for k, v in (("Gloss", .45), ("Trim", .25), ("Grille", .30))])
TE = 6.08                                           # bonnet edge = upper edge of the slot


def build(parts="all"):
    c = PanelCar("vexhammer", S)
    B, BC, body = c.B, c.BC, c.body
    BF0, BR0 = "part_bumperF_0", "part_bumperR_0"
    # ── cut lines: clamshell bonnet down to the slot, short lid above the tail panel ──
    c.cut_lines(hood=dict(z0=-2.262, rear=lambda x: -.825 + .17 * x * x, t=TE, xr=.745), lid=dict(front=lambda x: 1.545 - .10 * x * x, z1=2.415, t=6.62, xr=.735), foot=dict(dlo_r=1.02))
    c.doors(lambda y: -.640 + .05 * (y - .5), lambda y: .690 + .10 * (y - .5) - .03 * np.sin(np.clip((y - .25) / .7, 0, 1) * np.pi))
    SLOT = poly(rpoly([(0, 5.0), (.99, 5.0), (1.045, 5.45, .05), (1.03, TE, .03), (0, TE)], step=.03))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, SLOT], rear=[c.BR])
    # tail: black field over the full width, two light hooks in it
    FIELD = B.rear([(0, .722), (.800, .722, .030), (.830, .952, .035), (0, .952)])
    HOOK = B.rear([(.215, .938, .006), (.812, .938, .024), (.790, .737, .018), (.648, .737, .010), (.662, .872, .016), (.240, .872, .006)])
    FUEL = B.side([(1.62, .800, .040), (1.77, .806, .040), (1.77, .930, .040), (1.62, .926, .040)], 5, .02)
    # ── panels ──
    GILL = B.side([(-.935, .585, .008), (-.865, .585, .008), (-.775, .760, .008), (-.860, .760, .008)], 4, .03)     # slanted outlet behind the front wheel
    B.panel("body", c.WING, holes=[GILL])
    B.opening("body", GILL, (-.045, 0, .030), "Gloss", "Underbody", .92)
    B.panel("body", c.DOORS[0].difference(c.door_handle("flush", .350, .610, .765, h=.027)))
    B.panel("body", c.QUART, holes=[FIELD], sym=False, flip=True)
    B.panel("body", c.QUART.difference(FUEL), holes=[FIELD], sym=False)
    B.panel("body", FUEL, sym=False)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(.930, 1.46, .30), (.800, 1.885, .04)], pillars=[(.560, .060, .020, "Gloss")])
    bonnet(c, "part_hood_0")
    # ── nose: one hooded slot from wing to wing, hook lights at its ends ──
    nose(c, B, BF0)
    c.splitter(BF0, B)
    B.opening("body", SLOT, (-.012, 0, .115), "Gloss", "Underbody", .97)
    c.honeycomb("body", B, rect(0, .470, 5.02, TE - .03), .058, w=.0046, back=.045)
    c.blades("body", B, .480, 5.0, TE, at=(.52,), back=.020, h=.011, depth=.045)
    c.brow("body", B, .01, 1.02, TE - .01, t_len=.17, outer=.45)
    for a, b in ((.498, .508),):                                                     # upright between grille and lamp
        B.ribbon("body", np.stack([np.full(9, a), np.linspace(5.02, TE - .02, 9)], 1), np.stack([np.full(9, b), np.linspace(5.02, TE - .02, 9)], 1), .018, "Gloss")
    for x in (.715, .815):
        c.projector("body", B, x, .652, r=.021, back=.070, bezel=.95)
    row = lambda q, v: np.stack([q, v + 0 * q], 1)
    u = np.linspace(.530, .985, 26)
    B.ribbon("body", row(u, 5.855), row(u, 5.775), .016, "HeadlightEmit")
    v = np.linspace(5.775, 5.17, 9)
    B.ribbon("body", np.stack([0 * v + .952 - (5.775 - v) * .03, v], 1), np.stack([0 * v + .985 - (5.775 - v) * .03, v], 1), .016, "HeadlightEmit")
    c.B.pad("body", B.side([(-2.035, .640, .006), (-1.945, .642, .006), (-1.945, .668, .006), (-2.035, .666, .006)], 3, .02), "SignalEmit")
    # ── tail ──
    B.opening("body", FIELD, (0, 0, -.050), "Gloss", "Gloss", .985, start=.004)
    B.panel("body", HOOK, "Gloss", gap=0, bevel=.003, flange=.040, skirt=0, depth=.012, open_=lambda a, b: np.ones(len(a), bool))
    k = B.cut.inset(HOOK, .011)
    c.light_bar("body", B, k, back=.008)
    B.lens("body", HOOK, "TailGlass")
    for y in (.775, .800, .825):                                                     # fins in the dark middle
        z = float(B.zr([[0, y]])[0]); c.G.add("body", "Trim", box((.300, y, z - .030), (.60, .007, .020), .002))
    rear_bumper(c, B, BR0)
    c.lights((.765, .652), (.64, .905))
    # ── furniture ──
    c.wipers(runs=((-.64, -.06, -.02), (-.02, .56, .60)))
    c.mirrors((.985, 1.075, -.420), (.810, 1.005, -.470), kind="aero", w=.205, h=.120, d=.130)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.30, .945), half=.70, seat=.24, floor=.20); c.linings()
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper, bonnet)
        c.log("tuning parts")
    return c


def nose(c, k, node, y0=.232, y1=.492, half=.640, wide=.765, pitch=.066, frame="Trim", marker=True, strut=True):
    """front bumper on skin k: one broad mouth, cut off at the lower corners, painted fangs, plate on the beam above it"""
    M = k.front([(0, y0), (half, y0, .02), (wide, y0 + .085, .03), (wide - .010, y1, .03), (0, y1)])
    F = k.front([(.452, y0 - .002), (.512, y0 - .002), (.585, y1 + .002), (.505, y1 + .002)]) if strut else Polygon()
    k.panel(node, c.BF, holes=[M.difference(F)] if strut else [M])
    k.opening(node, M, (0, -.01, .16), frame, "Underbody", flat=float(c.S.rings[3].nose(0)) + .20)
    if strut:
        a = M.intersection(F)
        k.opening(node, a, (0, 0, .035), "Paint", None, start=.002)
    c.honeycomb(node, k, M, pitch, w=.0046, back=.050)
    c.plate_front(node, k, y=.540)


def rear_bumper(c, k, node, wide=False, r=.046):
    """rear bumper on skin k: plate recess, two square-cut tips a side, dark lower field"""
    U = c.UB
    PLATE = k.rear([(0, .510), (.278, .510, .012), (.278, .636, .012), (0, .636)])
    X0, X1, YE = .470, .730, .338
    E = k.rear([(X0, .19), (X1, .19), (X1 - .010, YE + .070, .030), (X0 + .010, YE + .070, .030)])
    a, b = E.bounds[0], E.bounds[2]
    EXH = biggest(unary_union([E, rect(a, b, -1, 1.2)]).intersection(rect(0, U, 0, 9)))
    top_ = .468 if not wide else .496
    D = k.rear([(0, .20), (.452, .20), (.400, top_, .025), (0, top_)]).union(rect(U - .40, U, 0, 2.2))
    if wide:
        D = D.union(rect(a - .02, U, 0, 2.2))
    DIFF = biggest(D.difference(EXH.buffer(.004)).intersection(rect(b - .001 if not wide else 0, U, 0, 9)))
    k.panel(node, c.BR.difference(DIFF), holes=[PLATE, EXH])
    k.panel(node, DIFF, "Carbon" if wide else "Trim")
    c.plate_rear(node, k, PLATE, .573)
    k.opening(node, EXH, (0, 0, -.16), "Underbody", None, start=.014, skip=lambda a_, b_: a_[:, 1] + b_[:, 1] < 1e-6)
    z = float(k.zr([[.6, YE + .05]])[0])
    for x in (.545, .655):
        c.exhausts(node, x, YE, z + (.016 if wide else -.006), r, empties=x < .6, squash=1.05)
    if node.endswith("0"):
        c.G.add(node, "Trim", strakes((.085, .250), 2.10, 2.475, .150, .430, sweep=.06, th=.010))
    k.pad(node, k.rear([(.620, .470, .008), (.790, .470, .008), (.790, .490, .008), (.620, .490, .008)], 3, .02), "TailGlass")
    return DIFF


def bonnet(c, node, mat="Paint", scoop_=True):
    """stock bonnet: two slanted outlets on the shoulders of the raised centre, low wide intake"""
    BC = c.BC
    V = BC.top([(.430, -1.86, .015), (.560, -1.80, .015), (.600, -1.50, .015), (.500, -1.52, .015)], ur=(0, .85), tr=(7.9, 12.5))
    BC.panel(node, c.HOOD, mat, holes=[V])
    BC.opening(node, V, (0, -.055, .02), "Underbody", "Underbody", .98)
    from panel.tuning import louvres
    louvres(BC, node, lambda z: .436 + (z + 1.86) * .20, lambda z: .556 + (z + 1.80) * .14, -1.835, -1.515, 5, mat="Gloss", h=.010)
    if scoop_:
        from panel.tuning import scoop
        c.G.put(node, scoop(BC, -1.60, -.98, .250, .044, tail=.86, r=.022))
