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
    c.cut_lines(hood=dict(z0=-2.02, rear=lambda x: -.890 + .17 * x * x, t=6.82, xr=.737), lid=dict(front=lambda x: 1.520 - .10 * x * x, z1=2.17, t=6.55, xr=.71, drop=(.312, .75)))
    T = c.T_
    c.doors(lambda y: -.640 + .05 * (y - .5), lambda y: .505 + .10 * (y - .5) - .02 * np.sin(np.clip((y - .25) / .6, 0, 1) * np.pi))
    HL = poly(rpoly([(.400, 5.0), (.94, 5.0), (1.085, 5.45, .04), (1.05, 6.30, .04), (.90, T), (.405, T)], step=.03))
    GR, DIV = rect(0, .368, 5.0, T), rect(.368, .4025, 5.0, T)
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.DIV = DIV
    c.side_panels(front=[c.BF, HL, DIV, GR], rear=[c.BR])
    TAILH = B.rear([(.332, .700, .026), (.752, .700, .026), (.752, .852, .026), (.332, .852, .026)])
    FUEL = B.side([(1.555, .705, .022), (1.695, .705, .022), (1.695, .815, .022), (1.555, .815, .022)], 5, .02)
    # ── panels ──
    B.panel("body", c.WING)
    B.panel("body", c.DOORS[0].difference(c.handle(.265, .445, .716)))
    B.panel("body", c.QUART, holes=[TAILH], sym=False, flip=True)
    B.panel("body", c.QUART.difference(FUEL), holes=[TAILH], sym=False)            # fuel flap on the right
    B.panel("body", FUEL, sym=False)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD)
    BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(.875, 1.55, .30), (.760, 1.885, .03)], pillars=[(.520, .050, .020, "Gloss")])
    # ── nose ──
    nose(c, B, BF0, B.front([(-.0, .232), (.500, .232, .03), (.455, .452, .035), (0, .452)]), [B.front([(.590, .262, .018), (.742, .268, .02), (.742, .405, .022), (.548, .425, .02)])])
    c.intercooler()
    B.opening("body", GR, (0, 0, .070), "Gloss", "Grille", .99)
    c.blades("body", B, .368, 5.0, T)
    B.panel("body", DIV)
    B.opening("body", HL, (-.03, 0, .080), "Gloss", "Gloss", .985, start=.004)
    B.lens("body", HL)
    for x in (.488, .612):
        c.projector("body", B, x, .6225)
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
    c.square_tail("body", B, .648, .776, .062); c.square_tail("body", B, .450, .776, .062, core="SignalEmit")
    rear_bumper(c, B, BR0)
    c.lights((.55, .622), (.55, .776))
    # ── furniture ──
    c.wipers()
    c.mirrors((.925, .972, -.475), (.770, .915, -.50))
    c.G.add("part_spoiler_0", "Paint", hoop_wing(.655, .93, 1.005, 2.045, .165, .020, S.top)[0])
    c.wheelhouses(); c.floor(); c.cabin(); c.linings()
    A = c.G.add                                                                       # half cage: main hoop, rear stays, diagonal
    A("body", "InteriorAccent", tube([(.60, .20, .60), (.60, .80, .60), (.575, 1.05, .60), (.53, 1.185, .59), (.44, 1.222, .585), (0, 1.232, .58)], .019, 7, cap=False))
    A("body", "InteriorAccent", tube([(.53, 1.18, .60), (.56, 1.00, .98), (.58, .84, 1.30)], .017, 7, cap=False))
    A("body", "InteriorAccent", tube([(-.52, 1.18, .60), (.58, .45, .62)], .016, 7, cap=False), sym=False)
    A("body", "InteriorAccent", tube([(.58, .98, .60), (0, .98, .60)], .016, 7, cap=False))
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper)
        c.log("tuning parts")
    return c


def nose(c, k, node, MOUTH, DUCTS, pitch=.052, frame="Trim", side_marker=True):
    """front bumper on skin k: one mouth with honeycomb, ducts at the corners, plate, side marker"""
    k.panel(node, c.BF, holes=[MOUTH, *DUCTS])
    k.opening(node, MOUTH, (0, -.01, .15), frame, "Underbody", flat=-2.020)
    c.honeycomb(node, k, MOUTH, pitch)
    for D in DUCTS:
        k.opening(node, D, (-.02, 0, .10), frame, "Grille", .86)
    c.plate_front(node, k)
    if side_marker:
        k.pad(node, k.side([(-1.850, .452, .006), (-1.765, .452, .006), (-1.765, .474, .006), (-1.850, .474, .006)], 3, .02), "SignalEmit")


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
        c.G.add("body", "Trim", box((XE - .02, .285, 1.93), (.20, .15, .34), .05))
        c.G.add(node, "Trim", strakes((.09, .23, .36), 2.02, 2.292, .175, .335))
    k.pad(node, k.rear([(.600, .400, .008), (.742, .400, .008), (.742, .418, .008), (.600, .418, .008)], 3, .02), "TailGlass")
    return DIFF


from panel.tuning import strakes  # noqa: E402
