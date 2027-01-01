"""kumotori: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True                                    # the GLB in public/assets/cars comes from here
FINISH = dict(ao_floor=[("body", "Chrome", .30), ("part_bumperF_0", "Gloss", .45), ("part_bumperF_0", "Trim", .25), ("part_bumperF_1", "Gloss", .45), ("part_bumperF_1", "Trim", .25),
                        ("part_bumperF_2", "Gloss", .45), ("part_bumperF_2", "Trim", .25)])
XE, YE, RE = .560, .284, .050                       # exhaust


def build(parts="all"):
    c = PanelCar("kumotori", S)
    B, BC, body = c.B, c.BC, c.body
    BF0, BR0 = "part_bumperF_0", "part_bumperR_0"
    # ── cut lines ──
    c.cut_lines(hood=dict(z0=-2.02, rear=lambda x: -.790 + .17 * x * x, t=6.62, low=[(0, 6.02), (.345, 6.02), (.4025, 5.80), (.86, 6.62)], xr=.735), lid=dict(front=lambda x: 1.565 - .10 * x * x, z1=2.03, t=6.55, xr=.71, drop=(.312, .78)), foot=dict(dlo_r=1.145))
    T = c.T_
    c.doors(lambda y: -.560 + .05 * (y - .5), lambda y: .560 + .10 * (y - .5) - .02 * np.sin(np.clip((y - .25) / .6, 0, 1) * np.pi))
    HL = poly(rpoly([(.4025, 5.0), (.90, 5.0), (1.105, 5.62, .04), (1.07, 6.55, .04), (.95, T), (.86, T), (.4025, 5.80)], step=.03))
    GR, DIV = poly([(0, 5.0), (.368, 5.0), (.368, 5.932), (.345, 6.02), (0, 6.02)]), poly([(.368, 5.0), (.4025, 5.0), (.4025, 5.80), (.368, 5.932)])
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.DIV = DIV
    c.side_panels(front=[c.BF, HL, DIV, GR], rear=[c.BR])
    TAILH = B.rear([(.322, .770, .020), (.752, .770, .020), (.752, .888, .020), (.322, .888, .020)])
    FUEL = B.side([(1.555, .725, .022), (1.695, .725, .022), (1.695, .835, .022), (1.555, .835, .022)], 5, .02)
    # ── panels ──
    B.panel("body", c.WING)
    B.panel("body", c.DOORS[0].difference(c.door_handle("flap", .300, .480, .748)))
    B.panel("body", c.QUART, holes=[TAILH], sym=False, flip=True)
    B.panel("body", c.QUART.difference(FUEL), holes=[TAILH], sym=False)            # fuel flap on the right
    B.panel("body", FUEL, sym=False)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD)
    BAND = B.rear([(0, .776), (.300, .776, .006), (.300, .882, .006), (0, .882)])      # dark band between the tail lamps, let into the lid
    BC.panel("body", c.LID, holes=[BAND])
    BC.panel("body", BAND, "Gloss", gap=0, bevel=0, flange=0, skirt=0, depth=.002)
    c.cowl()
    c.glasshouse(dlo=[(.875, 1.58, .30), (.735, 1.885, .03)], pillars=[(.575, .050, .020, "Gloss")])
    # ── nose ──
    nose(c, B, BF0, *c.intakes(B, 3))
    c.splitter(BF0, B)
    c.intercooler()
    B.opening("body", GR, (0, 0, .070), "Gloss", "Grille", .99)
    c.blades("body", B, .362, 5.0, 5.95, at=(.30, .72))
    B.panel("body", DIV)
    B.opening("body", HL, (-.03, 0, .100), "Gloss", "Underbody", .985, start=.004)
    B.lens("body", HL)
    UP = lambda q: 5.76 + .80 * min(1, max(0, (q - .4025) / .4575))                   # upper edge of the lamp: falls towards the grille
    c.brow("body", B, .408, 1.04, UP, outer=.55, t_len=.060)
    for x in (.560, .680):
        c.projector("body", B, x, .569 + (x - .488) * .05, r=.0155, back=.052, bezel=.90)
    u = np.linspace(.424, 1.03, 30); v0 = np.array([UP(q) for q in u]) - np.linspace(.50, .30, 30)     # light signature: one blade under the brow
    row = lambda q, v: np.stack([q, v + 0 * q], 1)
    B.ribbon("body", row(u, v0), row(u, v0 - .12), .012, "HeadlightEmit")
    for i in range(2):
        v = np.linspace(.900 + .02 * i, 1.02, 7); B.ribbon("body", row(v, 5.66 + .20 * i), row(v, 5.745 + .20 * i), .016, "SignalEmit")
    # ── tail ──
    B.opening("body", TAILH, (0, 0, -.060), "Gloss", "Gloss", .985, start=.004)
    B.lens("body", TAILH)
    c.square_tail("body", B, .656, .829, .049); c.square_tail("body", B, .452, .829, .049, core="SignalEmit")
    rear_bumper(c, B, BR0)
    c.lights((.62, .575), (.55, .829))
    # ── furniture ──
    c.wipers()
    c.mirrors((.930, .992, -.365), (.765, .930, -.420), kind="wedge")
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


def nose(c, k, node, MOUTH, DUCTS, pitch=.070, frame="Trim", side_marker=True):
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
    PLATE = k.rear([(0, .492), (.272, .492, .012), (.272, .618, .012), (0, .618)])
    E = k.rear([(XE - .080, .19), (XE + .080, .19), (XE + .074, YE + .064, .058), (XE - .074, YE + .064, .058)])
    a, b = E.bounds[0], E.bounds[2]
    EXH = biggest(unary_union([E, rect(a, b, -1, 1.2)]).intersection(rect(0, U, 0, 9)))
    top_ = .470 if wide else .452
    D = k.rear([(0, .20), (.452, .20), (.380, top_, .030), (0, top_)]).union(rect(U - .40, U, 0, 2.2))
    if wide:
        D = D.union(rect(a - .02, U, 0, 2.2))
    DIFF = biggest(D.difference(EXH.buffer(.004)).intersection(rect(b - .001 if not wide else 0, U, 0, 9)))
    VENT = k.side([(1.905, .335, .010), (1.985, .350, .010), (1.985, .545, .010), (1.895, .545, .010)], 4, .03)          # tall outlet behind the wheel breaks up the corner
    k.panel(node, c.BR.difference(DIFF), holes=[PLATE, EXH, VENT])
    k.opening(node, VENT, (-.05, 0, .015), "Trim", "Underbody", .90)
    k.panel(node, DIFF, "Carbon" if wide else "Trim")
    c.plate_rear(node, k, PLATE, .555)
    k.opening(node, EXH, (0, 0, -.16), "Underbody", None, start=.014, skip=lambda a_, b_: a_[:, 1] + b_[:, 1] < 1e-6)
    z = float(k.zr([[XE, YE + .05]])[0])
    c.exhausts(node, XE, YE, z + (.004 if wide else -.016), r)
    if node.endswith("0"):
        c.G.add("body", "Trim", box((XE - .02, .285, 1.77), (.20, .15, .34), .05))
        c.G.add(node, "Trim", strakes((.085, .215, .335), 1.82, 2.150, .135, .425, sweep=.06))
    k.pad(node, k.rear([(.560, .430, .008), (.700, .430, .008), (.700, .446, .008), (.560, .446, .008)], 3, .02), "TailGlass")
    return DIFF


from panel.tuning import strakes  # noqa: E402
