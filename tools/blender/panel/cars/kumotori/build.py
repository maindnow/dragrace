"""kumotori: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip
from . import shape
from .tuning import tuning

S = shape.S
FINISH = dict(ao_floor=[("body", "Chrome", .30), ("part_bumperF_0", "Gloss", .45), ("part_bumperF_0", "Trim", .25), ("part_bumperF_1", "Gloss", .45), ("part_bumperF_1", "Trim", .25),
                        ("part_bumperF_2", "Gloss", .45), ("part_bumperF_2", "Trim", .25)])
XE, YE, RE = .560, .284, .050                       # exhaust


def build(parts="all"):
    c = PanelCar("kumotori", S)
    B, BC, body = c.B, c.BC, c.body
    BF0, BR0 = "part_bumperF_0", "part_bumperR_0"
    # ── cut lines ──
    c.cut_lines(hood=dict(z0=-2.02, rear=lambda x: -.790 + .17 * x * x, t=6.50, low=[(0, 6.12), (.4025, 6.12), (.86, 6.50)], xr=.735), lid=dict(front=lambda x: 1.500 - .10 * x * x, z1=2.10, t=6.55, xr=.71, drop=(.312, .78)), foot=dict(dlo_r=1.085))
    T = c.T_
    c.doors(lambda y: -.560 + .05 * (y - .5), lambda y: .560 + .10 * (y - .5) - .02 * np.sin(np.clip((y - .25) / .6, 0, 1) * np.pi))
    HL = poly(rpoly([(.4025, 5.0), (.94, 5.0), (1.095, 5.45, .04), (1.06, 6.35, .04), (.95, T), (.86, T), (.4025, 6.12)], step=.03))
    GR, DIV = rect(0, .368, 5.0, 6.12), rect(.368, .4025, 5.0, 6.12)
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.DIV = DIV
    c.side_panels(front=[c.BF, HL, DIV, GR], rear=[c.BR])
    TAILH = B.rear([(.330, .734, .024), (.752, .734, .024), (.752, .870, .024), (.330, .870, .024)])
    FUEL = B.side([(1.555, .725, .022), (1.695, .725, .022), (1.695, .835, .022), (1.555, .835, .022)], 5, .02)
    # ── panels ──
    B.panel("body", c.WING)
    B.panel("body", c.DOORS[0].difference(c.handle(.315, .495, .742)))
    B.panel("body", c.QUART, holes=[TAILH], sym=False, flip=True)
    B.panel("body", c.QUART.difference(FUEL), holes=[TAILH], sym=False)            # fuel flap on the right
    B.panel("body", FUEL, sym=False)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD)
    BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(.830, 1.58, .30), (.700, 1.885, .03)], pillars=[(.575, .050, .020, "Gloss")])
    # ── nose ──
    nose(c, B, BF0, B.front([(-.0, .214), (.535, .214, .025), (.470, .436, .03), (0, .436)]), [B.front([(.612, .232, .015), (.775, .240, .02), (.775, .440, .02), (.552, .452, .015)])])
    c.splitter(BF0, B)
    c.intercooler()
    B.opening("body", GR, (0, 0, .070), "Gloss", "Grille", .99)
    c.blades("body", B, .368, 5.0, 6.12, at=(.27, .72))
    B.panel("body", DIV)
    B.opening("body", HL, (-.03, 0, .080), "Gloss", "Gloss", .985, start=.004)
    B.lens("body", HL)
    c.brow("body", B, .408, 1.02, lambda q: 6.06 + .38 * min(1, max(0, (q - .4025) / .4575)), inner=.016, t_len=.050)
    for x in (.488, .612):
        c.projector("body", B, x, .572 + (x - .488) * .03, r=.019, bezel=.95)
    u = np.linspace(.424, 1.005, 30); t = np.linspace(5.355, 6.10, 8)                # light signature: blade along the lower edge that turns up at the outer end
    row = lambda q, v: np.stack([q, np.full(len(q), v)], 1)
    B.ribbon("body", row(u, 5.27), row(u, 5.355), .013, "HeadlightEmit")
    B.ribbon("body", np.stack([.996 + 0 * t, t], 1), np.stack([1.004 + .010 * (t - 5.40), t], 1), .013, "HeadlightEmit")
    B.ribbon("body", row(u, 5.10), row(u, 5.20), .010, "Chrome")
    for i in range(3):
        v = np.linspace(.880 - .012 * i, .972, 7); B.ribbon("body", row(v, 5.66 + .21 * i), row(v, 5.745 + .21 * i), .016, "SignalEmit")
    # ── tail ──
    B.opening("body", TAILH, (0, 0, -.060), "Gloss", "Gloss", .985, start=.004)
    B.lens("body", TAILH)
    c.square_tail("body", B, .648, .802, .056); c.square_tail("body", B, .450, .802, .056, core="SignalEmit")
    rear_bumper(c, B, BR0)
    c.lights((.55, .575), (.55, .802))
    # ── furniture ──
    c.wipers()
    c.mirrors((.922, .985, -.375), (.762, .930, -.405))
    c.G.add("part_spoiler_0", "Paint", hoop_wing(.655, .96, 1.030, 1.975, .165, .020, S.top)[0])
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.27, .862), seat=.27); c.linings()
    A = c.G.add                                                                       # half cage: main hoop, rear stays, diagonal
    A("body", "InteriorAccent", tube([(.60, .20, .60), (.60, .80, .60), (.575, 1.03, .60), (.525, 1.145, .59), (.435, 1.182, .585), (0, 1.192, .58)], .019, 7, cap=False))
    A("body", "InteriorAccent", tube([(.525, 1.14, .60), (.55, 1.00, .95), (.58, .84, 1.30)], .017, 7, cap=False))
    A("body", "InteriorAccent", tube([(-.515, 1.14, .60), (.58, .45, .62)], .016, 7, cap=False), sym=False)
    A("body", "InteriorAccent", tube([(.58, .98, .60), (0, .98, .60)], .016, 7, cap=False))
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper)
        c.log("tuning parts")
    return c


def nose(c, k, node, MOUTH, DUCTS, pitch=.062, frame="Trim", side_marker=True):
    """front bumper on skin k: one mouth with honeycomb, ducts at the corners, plate, side marker"""
    k.panel(node, c.BF, holes=[MOUTH, *DUCTS])
    k.opening(node, MOUTH, (0, -.01, .15), frame, "Underbody", flat=-2.020)
    c.honeycomb(node, k, MOUTH, pitch)
    for D in DUCTS:
        k.opening(node, D, (-.02, 0, .10), frame, "Grille", .86)
    c.plate_front(node, k, y=.484)
    if side_marker:
        k.pad(node, k.side([(-1.850, .440, .006), (-1.765, .440, .006), (-1.765, .462, .006), (-1.850, .462, .006)], 3, .02), "SignalEmit")


def rear_bumper(c, k, node, wide=False, r=RE):
    """rear bumper on skin k: plate recess, exhaust cut-outs, diffuser field"""
    U = c.UB
    PLATE = k.rear([(0, .432), (.272, .432, .012), (.272, .562, .012), (0, .562)])
    E = k.rear([(XE - .080, .19), (XE + .080, .19), (XE + .074, YE + .064, .058), (XE - .074, YE + .064, .058)])
    a, b = E.bounds[0], E.bounds[2]
    EXH = biggest(unary_union([E, rect(a, b, -1, 1.2)]).intersection(rect(0, U, 0, 9)))
    top_ = .405 if wide else .372
    D = k.rear([(0, .20), (.445, .20), (.425, top_, .030), (0, top_)]).union(rect(U - .40, U, 0, 2.2))
    if wide:
        D = D.union(rect(a - .02, U, 0, 2.2))
    DIFF = biggest(D.difference(EXH.buffer(.004)).intersection(rect(b - .001 if not wide else 0, U, 0, 9)))
    k.panel(node, c.BR.difference(DIFF), holes=[PLATE, EXH])
    k.panel(node, DIFF, "Carbon" if wide else "Trim")
    c.plate_rear(node, k, PLATE, .497)
    k.opening(node, EXH, (0, 0, -.16), "Underbody", None, start=.014, skip=lambda a_, b_: a_[:, 1] + b_[:, 1] < 1e-6)
    z = float(k.zr([[XE, YE + .05]])[0])
    c.exhausts(node, XE, YE, z + (.020 if wide else .006), r)
    if node.endswith("0"):
        c.G.add("body", "Trim", box((XE - .02, .285, 1.86), (.20, .15, .34), .05))
        c.G.add(node, "Trim", strakes((.09, .23, .36), 1.94, 2.272, .150, .350))
    k.pad(node, k.rear([(.600, .400, .008), (.742, .400, .008), (.742, .418, .008), (.600, .418, .008)], 3, .02), "TailGlass")
    return DIFF


from panel.tuning import strakes  # noqa: E402
