"""oboro: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip
from panel.tuning import strakes
from panel.cars.hibana.roofwing import roof_blade
from panel.cars.hibana.build import wiper_rear
from panel.cars.tetsuarashi.extra import clean_ao, two_tone, light_line, slats
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(limit=76500, ao_floor=[("body", "Chrome", .35), ("body", "Gloss", .30)] + [(f"part_bumperF_{i}", m, v) for i in range(3) for m, v in (("Gloss", .45), ("Trim", .25), ("Chrome", .4))])
GLASS = 1.590                                       # upper edge of the rear screen
HATCH = .610                                        # half width of the tailgate below the lamps


def build(parts="all"):
    c = PanelCar("oboro", S)
    B, BC = c.B, c.BC
    c.cut_lines(hood=dict(z0=-1.900, rear=lambda x: -.960 + .17 * x * x, t=6.60, low=[(0, 5.0), (.330, 5.0), (.362, 5.92), (.780, 6.34)], xr=.762),
                lid=dict(front=lambda x: 1.965 - .07 * x * x, z1=1.975, t=6.60, xr=.720, shelf=.060), foot=dict(dlo_r=1.56))
    T = c.T_
    c.doors(lambda y: -.680 + .05 * (y - .5), lambda y: .600 + .12 * (y - .5) - .03 * np.sin(np.clip((y - .25) / .6, 0, 1) * np.pi))
    HL = poly(rpoly([(.330, 5.0), (.94, 5.0), (1.330, 5.30, .02), (1.385, 6.10, .01), (1.10, 6.50, .04), (c.uh, T), (.780, 6.34), (.362, 5.92)], step=.03))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, HL], rear=[c.BR])
    TAIL = B.rear([(0, .886), (.596, .880, .012), (.648, .792, .014), (.800, .792, .020), (.842, .940, .016), (0, .949)])
    FUEL = B.side([(1.560, .760, .020), (1.690, .770, .020), (1.690, .875, .020), (1.560, .865, .020)], 5, .02)
    # ── panels ──
    B.panel("body", c.WING)
    B.panel("body", c.DOORS[0].difference(c.door_handle("flush", .345, .525, .800, h=.021)))
    B.panel("body", c.QUART, holes=[TAIL], sym=False, flip=True)
    B.panel("body", c.QUART.difference(FUEL), holes=[TAIL], sym=False); B.panel("body", FUEL, sym=False)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD); BC.panel("body", c.LID); c.cowl()
    with two_tone(c, rect(0, c.cab.U, -1, 4)):
        c.glasshouse(dlo=[(1.530, .75, .12), (1.270, 1.885, .03)], pillars=[(.590, .060, .014, "Gloss")])
    u = np.linspace(c.UBL - .05, c.cab.U, 20); c.C.groove("body", np.stack([u, 0 * u + 2.05], 1)); t = np.linspace(.75, 2.05, 12); c.C.groove("body", np.stack([0 * t + c.UBL - .05, t], 1))
    y = np.linspace(.742, .880, 9); B.groove("body", B.shell.inv(np.stack([HATCH + (y - .880) * .10, y], 1), "rear"))
    # ── nose: closed face, hairline lights on top, main lamps deep in the corners ──
    nose(c, B, "part_bumperF_0")
    c.splitter("part_bumperF_0", B)
    c.intercooler(x=.33, y0=.235, y1=.440, z=-2.085, n=8)
    B.opening("body", HL, (-.03, 0, .070), "Gloss", "Underbody", .985, start=.004); B.lens("body", HL)
    row = lambda q, v: np.stack([q, v + 0 * q], 1)
    u = np.linspace(.385, 1.290, 44); lo = np.interp(u, [.385, .94, 1.290], [5.38, 5.38, 5.52]); B.ribbon("body", row(u, lo), row(u, lo + .20), .010, "HeadlightEmit")
    v = np.linspace(1.02, 1.28, 11); B.ribbon("body", row(v, np.interp(v, [1.02, 1.28], [5.80, 5.90])), row(v, np.interp(v, [1.02, 1.28], [5.96, 6.04])), .012, "SignalEmit")
    # ── tail: one thin line across the car that hooks down at the ends ──
    B.opening("body", TAIL, (0, 0, -.050), "Gloss", "Gloss", .985, start=.004); B.lens("body", TAIL)
    light_line(B, "body", "rear", [(0, .9195), (.600, .9150), (.800, .9120)], .017, .012, "TailEmit", 40)
    light_line(B, "body", "rear", [(.7925, .9040), (.770, .816)], .018, .012, "TailEmit", 8)
    light_line(B, "body", "rear", [(.718, .890), (.700, .816)], .012, .020, "SignalEmit", 8)
    rear_bumper(c, B, "part_bumperR_0")
    c.lights((.700, .450), (.68, .915))
    roof_blade(c, "part_spoiler_0", 1.440, 1.775, .575, .030, GLASS, sweep=.09, mat="Gloss")
    # ── furniture ──
    c.wipers(); c.mirrors((.985, 1.030, -.590), (.800, .965, -.640), kind="wedge", w=.196, h=.100)
    c.G.add("body", "Trim", wiper_rear(c))
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.48, .910), seat=.10, rear=.92); c.linings()
    clean_ao(c)
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper); c.log("tuning parts")
    return c


def nose(c, k, node, mouth=(.208, .330, .520, .470), duct=(.470, .800, .540), lamp=True, flat=-2.060, pitch=.062):
    """mouth that widens upwards (low edge, half width, top edge, half width); beside it a corner pocket with the same slant that carries the lamps"""
    y0, a, y1, b = mouth; f, g, y2 = duct
    M = k.front([(0, y0), (a, y0, .025), (b, y1 - .050, .015), (b - .035, y1, .015), (0, y1)])
    D = k.front([(f - .030, y0 + .020, .012), (g, y0 + .034, .022), (g + .014, y2, .020), (f + .100, y2 - .012, .012)])
    k.panel(node, c.BF, holes=[M, D])
    k.opening(node, M, (0, -.005, .14), "Gloss", "Underbody", flat=flat); c.honeycomb(node, k, M, pitch)
    k.opening(node, D, (-.02, 0, .095), "Gloss", "Grille", .90)
    if lamp:                                                                        # two square lamps above each other, an air blade below
        for y, x in ((y2 - .052, .5 * (f + g) + .072), (y2 - .125, .5 * (f + g) + .058)):
            c.projector(node, k, x, y, r=.0225, back=.040, bezel=.95)
    light_line(k, node, "front", [(f + .004, y0 + .046), (f + .112, y2 - .036)], .010, .016)
    slats(k, node, k.front([(f, y0 + .030), (g - .002, y0 + .044), (g + .002, y0 + .150), (f + .060, y0 + .140)]), 2, dep=.022, h=.40)
    c.plate_front(node, k, y=.462, h=.070)
    k.pad(node, k.side([(-1.845, .470, .006), (-1.745, .472, .006), (-1.745, .490, .006), (-1.845, .488, .006)], 4, .02), "SignalEmit")


def rear_bumper(c, k, node, wide=False, r=.040):
    """plate high in the bumper, two pairs of pipes, upright slots at the corners"""
    U = c.UB; XE, DX, YE = .560, .052 if not wide else .060, .292
    PLATE = k.rear([(0, .502), (.272, .502, .012), (.272, .630, .012), (0, .630)])
    top_ = .440 if wide else .415
    D = k.rear([(0, .18), (.760, .18), (.735, .345, .015), (.420, .375, .020), (.360, top_, .020), (0, top_)]).union(rect(U - .66, U, 0, 2.2)).intersection(rect(0, U, 0, 9)); D = biggest(D)
    V = k.rear([(.765, .360, .010), (.815, .372, .010), (.850, .585, .010), (.812, .580, .010)])
    w, h = DX + r + .014, r + .014
    E = k.rear([(XE - w, .12), (XE + w, .12), (XE + w, YE, .002), (XE + w - .02, YE + h, .018), (XE - w + .02, YE + h, .018), (XE - w, YE, .002)])
    E = biggest(unary_union([E, rect(E.bounds[0], E.bounds[2], -1, 1.5)]).intersection(rect(0, U, 0, 9)))
    k.panel(node, c.BR.difference(D), holes=[PLATE, V]); k.opening(node, V, (-.03, 0, -.060), "Gloss", "Underbody", .90)
    k.panel(node, D.difference(E), "Carbon" if wide else "Trim")
    c.plate_rear(node, k, PLATE, .566)
    for d in (-DX, DX):
        z = float(k.zr([[XE + d, YE + .06]])[0]) + (.018 if wide else -.002)
        c.G.put(node, tip((XE + d, YE, z), r, slash=.16))
    if node.endswith("0"):
        for sx, n in ((-1, "L"), (1, "R")):
            c.G.full.empty(f"exhaust_{n}", (sx * XE, YE, z + .02))
        c.G.add("body", "Trim", box((XE - .03, .290, 1.72), (.26, .14, .32), .05))
        c.G.add(node, "Trim", strakes((.080, .215, .350), 1.74, 2.085, .150, .385, sweep=.06))
    k.pad(node, k.rear([(.500, .520, .006), (.690, .522, .006), (.690, .538, .006), (.500, .536, .006)], 4, .02), "TailGlass")
