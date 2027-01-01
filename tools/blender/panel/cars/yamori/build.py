"""yamori: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip
from panel.tuning import strakes, scoop, wing
from panel.cars.yoarashi.flare import BoxFlare, clear_skin, even_ao
from panel.cars.tetsuarashi.extra import clean_ao, slats
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(limit=76500, ao_floor=[("body", "Chrome", .35), ("body", "Gloss", .30)] + [(f"part_bumperF_{i}", m, v) for i in range(3) for m, v in (("Gloss", .45), ("Trim", .25))])
# arches: z, how far out, face and foot of the wall (front, rear, top); rounder and with a longer slope than on yoarashi
BOX = ((S.ZF, .046, (.405, .410, .388), (.480, .490, .448)), (S.ZR, .056, (.415, .405, .400), (.505, .485, .476)))
WIDE = ((S.ZF, (.500, .512, .470)), (S.ZR, (.528, .508, .498)))
P_ = 2.9


def build(parts="all"):
    c = PanelCar("yamori", S)
    B, BC = c.B, c.BC
    for z, _, f, g in BOX:
        clear_skin(c, z, f, g, p=P_)
    c.cut_lines(hood=dict(z0=-1.930, rear=lambda x: -.935 + .17 * x * x, t=6.62, low=[(0, 6.20), (.300, 6.20), (.335, 5.66), (.760, 6.50)], xr=.738),
                lid=dict(front=lambda x: 1.665 - .08 * x * x, z1=2.12, t=6.55, xr=.710, drop=(.395, .80), shelf=.16), foot=dict(dlo_r=1.300))
    T = c.T_
    c.doors(lambda y: -.735 + .05 * (y - .5), lambda y: .135 + .05 * (y - .5), lambda y: .772 + .275 * smooth(y, .58, .96))
    HL = poly(rpoly([(.335, 5.0), (.94, 5.0), (1.180, 5.60, .04), (1.235, 6.62, .03), (1.05, T + .05), (c.uh, T), (.760, 6.50), (.335, 5.66)], step=.03))
    GR = poly([(0, 5.0), (.300, 5.0), (.300, 6.20), (0, 6.20)]); DIV = poly([(.300, 5.0), (.335, 5.0), (.335, 5.66), (.300, 6.20)])
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, HL, GR, DIV], rear=[c.BR])
    TAIL = B.rear([(.408, .778, .006), (.740, .778, .020), (.806, .858, .016), (.762, .930, .020), (.408, .930, .006)])
    FUEL = B.side([(1.560, .842, .012), (1.690, .842, .012), (1.690, .925, .012), (1.560, .925, .012)], 5, .02)
    # ── panels ──
    B.panel("body", c.WING)
    B.panel("body", c.DOORS[0].difference(c.door_handle("flap", -.095, .070, .800))); B.panel("body", c.DOORS[1].difference(c.door_handle("flap", .660, .825, .822)))
    B.panel("body", c.QUART, holes=[TAIL], sym=False, flip=True); B.panel("body", c.QUART.difference(FUEL), holes=[TAIL], sym=False); B.panel("body", FUEL, sym=False)
    B.panel("body", DIV)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD); c.G.put("part_hood_0", scoop(BC, -1.500, -1.000, .215, .056, tail=.80, lean=.035, r=.022, ribs=2)); BC.panel("body", c.LID); c.cowl()
    c.glasshouse(dlo=[(1.170, 1.60, .16), (1.010, 1.885, .03)], pillars=[(.130, .062, .010, "Gloss"), (1.000, .024, .012, "Gloss")])
    a = float(c.cz(.161)); t = np.linspace(.35, 2.05, 14); c.C.groove("body", np.stack([a - .005 * t * 2, t], 1), lift=.0016)
    for z, A, f, g in BOX:
        q = BoxFlare(c, z, A, f, g, p=P_, edge=.006, crown=.008); q.build("body", bolts=0); S.TRACK[z > 0] = q.track()
    # ── nose: one upright grille through the bumper, hawk lamps, slanted corner ducts ──
    nose(c, B, "part_bumperF_0")
    c.splitter("part_bumperF_0", B)
    c.intercooler(x=.27, y0=.235, y1=.455, z=-2.055, n=9)
    B.opening("body", GR, (0, 0, .065), "Gloss", "Grille", .99); c.honeycomb("body", B, GR, .058, back=.016)
    B.opening("body", HL, (-.03, 0, .095), "Gloss", "Underbody", .985, start=.004); B.lens("body", HL)
    UP = lambda q: np.interp(q, [.335, .760, c.uh, 1.05, 1.235], [5.66, 6.50, T, T + .05, 6.62])
    c.brow("body", B, .345, 1.19, UP, outer=.45, t_len=.062)
    for x, y, r in ((.560, .598, .0215), (.668, .606, .0215)):
        c.projector("body", B, x, y, r=r, back=.058, bezel=.95)
    for i in range(5):                                                              # row of square lights along the lower edge
        u0 = .385 + .092 * i; u = np.linspace(u0, u0 + .060, 4); row = lambda q, v: np.stack([q, v + 0 * q], 1); B.ribbon("body", row(u, 5.10), row(u, 5.215), .012, "HeadlightEmit")
    v = np.linspace(1.015, 1.165, 9); B.ribbon("body", row(v, 5.55 + (v - 1.015) * 2), row(v, 5.80 + (v - 1.015) * 2), .016, "SignalEmit")
    # ── tail: nested arrows that point outwards ──
    B.opening("body", TAIL, (0, 0, -.055), "Gloss", "Gloss", .985, start=.004); B.lens("body", TAIL)
    for x, m in ((.668, "TailEmit"), (.580, "TailEmit"), (.492, "SignalEmit")):
        h, w, k, y = .058, .026, .058, .854
        c.light_bar("body", B, B.rear([(x, y - h, .003), (x + w, y - h, .003), (x + w + k, y, .004), (x + w, y + h, .003), (x, y + h, .003), (x + k, y, .004)], 3), m, back=.014)
    rear_bumper(c, B, "part_bumperR_0")
    c.lights((.61, .600), (.63, .854))
    wing(c, "part_spoiler_0", 2.020, 1.225, .705, .205, .56, attack=6, plate=(.205, .030), mat="Paint", stand="Paint", plate_mat="Paint", droop=0, sweep=.01, foot_z=2.105)
    # ── furniture ──
    c.wipers(); c.mirrors((.930, 1.020, -.560), (.778, .955, -.610), kind="wedge", w=.200, h=.098)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.44, .890), seat=.06, rear=.86); c.linings()
    even_ao(c, [(z, g) for z, _, _, g in BOX] + list(WIDE), p=P_)
    clean_ao(c)
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper); c.log("tuning parts")
    return c


def nose(c, k, node, mouth=(.214, .395, .508, .318), duct=(.500, .770, .440), flat=-2.030, pitch=.058, marker=True):
    """centre grille that widens towards the road (low edge, half width, top edge, half width) and slanted ducts (inner, outer, top)"""
    y0, a, y1, b = mouth; f, g, y2 = duct
    M = k.front([(0, y0), (a, y0, .020), (b, y1, .012), (0, y1)])
    D = k.front([(f, y0 + .020, .012), (g, y0 + .034, .020), (g + .006, y2, .020), (f + .085, y2 - .062, .015)])
    k.panel(node, c.BF, holes=[M, D])
    k.opening(node, M, (0, -.005, .14), "Gloss", "Underbody", flat=flat); c.honeycomb(node, k, M, pitch)
    k.opening(node, D, (-.02, 0, .085), "Gloss", "Grille", .88); slats(k, node, D, 3, dep=.018, h=.42)
    c.plate_front(node, k, y=.475, h=.070)
    if marker:
        k.pad(node, k.side([(-1.905, .480, .006), (-1.815, .480, .006), (-1.815, .502, .006), (-1.905, .502, .006)], 4, .02), "SignalEmit")


def rear_bumper(c, k, node, wide=False, r=.058):
    """high plate recess, black lower third over the full width, one fat pipe on the right"""
    U = c.UB; XE, YE = .545, .290
    PLATE = k.rear([(0, .512), (.272, .512, .012), (.272, .638, .012), (0, .638)])
    top_ = .465 if wide else .440
    D = k.rear([(0, .18), (.735, .18), (.690, top_ - .070, .020), (.470, top_ - .050, .020), (.400, top_, .020), (0, top_)]).union(rect(U - .62, U, 0, 2.2)).intersection(rect(0, U, 0, 9)); D = biggest(D)
    VENT = k.side([(1.985, .360, .010), (2.060, .375, .010), (2.095, .570, .010), (1.965, .570, .010)], 4, .03)
    k.panel(node, c.BR.difference(D), holes=[PLATE, VENT]); k.opening(node, VENT, (-.05, 0, .015), "Gloss", "Underbody", .90)
    w = r + .016; E = k.rear([(XE - w, .12), (XE + w, .12), (XE + w, YE, .002), (XE + w * .7, YE + w * .7, .02), (XE, YE + w, .02), (XE - w * .7, YE + w * .7, .02), (XE - w, YE, .002)])
    E = biggest(unary_union([E, rect(E.bounds[0], E.bounds[2], -1, 1.5)]).intersection(rect(0, U, 0, 9)))
    m = "Carbon" if wide else "Trim"
    k.panel(node, D, m, sym=False, flip=True); k.panel(node, D.difference(E), m, sym=False)
    c.plate_rear(node, k, PLATE, .575)
    z = float(k.zr([[XE, YE + .07]])[0]) + (.022 if wide else .004)
    c.G.put(node, tip((XE, YE, z), r, slash=.18), sym=False)
    if node.endswith("0"):
        c.G.full.empty("exhaust_L", (XE - .03, YE, z + .02)); c.G.full.empty("exhaust_R", (XE + .03, YE, z + .02))
        c.G.add("body", "Trim", box((.48, .282, 1.88), (.26, .15, .34), .05), sym=False)
        c.G.add(node, "Trim", strakes((.095, .245, .395), 1.92, 2.250, .155, .400, sweep=.05))
    k.pad(node, k.rear([(.540, .520, .006), (.700, .520, .006), (.700, .540, .006), (.540, .540, .006)], 4, .02), "TailGlass")
