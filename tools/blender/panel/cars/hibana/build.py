"""hibana: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip, ring_lamp
from panel.tuning import strakes
from panel.cars.tetsuarashi.extra import clean_ao
from . import shape
from .roofwing import roof_blade
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(limit=76500, ao_floor=[("body", "Chrome", .35), ("body", "Gloss", .30)] + [(f"part_bumperF_{i}", m, v) for i in range(3) for m, v in (("Gloss", .45), ("Trim", .25), ("Chrome", .4))])
GLASS = 1.315                                       # upper edge of the rear screen


def build(parts="all"):
    c = PanelCar("hibana", S)
    B, BC = c.B, c.BC
    c.cut_lines(hood=dict(z0=-1.850, rear=lambda x: -.900 + .17 * x * x, t=6.50, low=[(0, 5.0), (.300, 5.0), (.322, 5.26), (.770, 6.30)], xr=.726),
                lid=dict(front=lambda x: 1.800 - .07 * x * x, z1=1.810, t=6.60, xr=.690, drop=(.500, .78), shelf=.070), foot=dict(dlo_r=1.46))
    T = c.T_
    c.doors(lambda y: -.620 + .05 * (y - .5), lambda y: .560 + .10 * (y - .5) - .03 * np.sin(np.clip((y - .25) / .6, 0, 1) * np.pi))
    HL = poly(rpoly([(.300, 5.0), (.92, 5.0), (1.100, 5.34, .03), (1.245, 6.62, .008), (1.02, T + .06), (c.uh, T), (.770, 6.30), (.322, 5.26)], step=.03))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, HL], rear=[c.BR])
    TAIL = B.rear([(.556, .692, .012), (.756, .692, .030), (.740, .882, .022), (.556, .884, .012)])
    FUEL = B.side([(1.500, .700, .030), (1.625, .700, .030), (1.625, .815, .030), (1.500, .815, .030)], 5, .02)
    # ── panels ──
    B.panel("body", c.WING)
    c.door_handle("pull", .335, .490, .742, mat="Trim", h=.013); B.panel("body", c.DOORS[0])
    B.panel("body", c.QUART, holes=[TAIL], sym=False, flip=True)
    B.panel("body", c.QUART.difference(FUEL), holes=[TAIL], sym=False); B.panel("body", FUEL, sym=False)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD); BC.panel("body", c.LID); c.cowl()
    c.glasshouse(dlo=[(1.345, 1.20, .20), (1.040, 1.885, .03)], pillars=[(.545, .055, .012, "Gloss")])
    u = np.linspace(c.UBL - .05, c.cab.U, 20); c.C.groove("body", np.stack([u, 0 * u + 2.05], 1)); t = np.linspace(.75, 2.05, 12); c.C.groove("body", np.stack([0 * t + c.UBL - .05, t], 1))
    # ── nose: closed brow, big eyes under heavy lids, frown ──
    nose(c, B, "part_bumperF_0")
    c.splitter("part_bumperF_0", B)
    c.intercooler(x=.34, y0=.225, y1=.330, z=-1.945, n=5)
    B.opening("body", HL, (-.03, 0, .100), "Gloss", "Underbody", .985, start=.004); B.lens("body", HL)
    UP = lambda q: np.interp(q, [.322, .77, c.uh, 1.02, 1.245], [5.26, 6.30, T, T + .06, 6.62])
    c.brow("body", B, .335, 1.19, UP, inner=.030, outer=.80, t_len=.090)
    c.round_lamp("body", B, .596, .572, .054, back=.070)
    z = float(B.zf([[.596, .572]])[0]); c.G.add("body", "HeadlightEmit", dome((.596, .572, z + .058), .040, .010, (0, 0, -1), 20, 3, .0))
    v = np.linspace(1.00, 1.17, 9); row = lambda q, w: np.stack([q, w + 0 * q], 1); B.ribbon("body", row(v, 5.34 + (v - 1.0) * 3.6), row(v, 5.66 + (v - 1.0) * 3.6), .018, "SignalEmit")
    # ── tail: two rings stacked at each corner ──
    B.opening("body", TAIL, (0, 0, -.060), "Gloss", "Gloss", .985, start=.004); B.lens("body", TAIL)
    ring_tail(c, B, .652, .835, .0435); ring_tail(c, B, .657, .742, .0435, core="SignalEmit")
    rear_bumper(c, B, "part_bumperR_0")
    c.lights((.60, .574), (.654, .79))
    roof_blade(c, "part_spoiler_0", 1.200, 1.505, .525, .034, GLASS)
    # ── furniture ──
    c.wipers(); c.mirrors((.915, .955, -.500), (.762, .888, -.555), kind="aero", w=.180, h=.112)
    c.G.add("body", "Trim", wiper_rear(c))
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.40, .835), seat=.18, rear=.92); c.linings()
    clean_ao(c)
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper); c.log("tuning parts")
    return c


def ring_tail(c, skin, x, y, r, core="TailEmit"):
    """round lamp: lit ring in a chrome collar, funnel, lit dome in the middle"""
    p = np.array([x, y]); z = skin.zr; A = c.G.add; R = lambda h, prof: ring_lamp(p, h, h, z, prof, seg=7)
    q, _ = R(r, [(0, -.055), (0, -.012), (.002, -.009), (.0125, -.009), (.0145, -.012), (.0145, -.030)]); A("body", "TailEmit", q)
    q, _ = R(r + .005, [(0, -.055), (0, -.018), (.002, -.016), (.004, -.016), (.005, -.019)]); A("body", "Gloss", q)
    q, _ = R(r - .0145, [(0, -.015), (.003, -.018), (.014, -.040)]); A("body", "Chrome", q)
    q, w = R(r * .40, [(0, -.050), (0, -.030), (.003, -.025), (r * .2, -.022)]); A("body", core, join([q, facing(disc_fan(w[-1]), (0, 0, 1))]))


def wiper_rear(c):
    """single wiper on the rear screen"""
    from panel.details import wiper
    u = lambda x: c.cab.U - max(abs(x), .001) / float(c.cab.raw(np.array([c.cab.U - .62]), np.array([.6]))[0, 0]) * .62
    def at(x, t):
        p = c.cab.raw(np.array([u(x)]), np.array([t]))[0]; p[0] = x; return p
    n = c.cab.J(np.array([c.cab.U - .2]), np.array([.6]))[2][0]; n[0] = 0; n = unit(n)
    return wiper(lambda t: at(.02 + .36 * t, .62 + .05 * t), None, at(.0, .40) + n * .004, n) if False else wiper(lambda t: at(.03 + .36 * t, .66), None, at(.05, .50) + n * .004, n)


def nose(c, k, node, mouth=(.198, .645, .430, .330), fog=(.515, .282, .040), frame="Gloss", pitch=.064, bars=None, flat=-1.925):
    """one wide mouth with falling corners (low edge, half width there, top edge, half width there), round fog lamps inside"""
    y0, a, y1, b = mouth
    M = k.front([(0, y0), (a, y0 + .012, .030), (a + .012, y0 + .085, .025), (b, y1, .03), (0, y1)])
    k.panel(node, c.BF, holes=[M])
    k.opening(node, M, (0, -.005, .13), frame, "Underbody", flat=None, scale=.95)
    c.honeycomb(node, k, M, pitch)
    if fog:
        c.round_lamp(node, k, *fog, back=.052)
        c.G.add(node, "Gloss", revolve([(fog[2] * 1.12, .060), (fog[2] * 1.30, .050), (fog[2] * 1.30, -.004), (fog[2] * 1.10, -.010), (fog[2] * 1.08, .010)], 24, axis=(0, 0, 1), center=(fog[0], fog[1], float(k.zf([fog[:2]])[0]) + .052)))
    c.plate_front(node, k, y=.452, h=.068)
    k.pad(node, k.side([(-1.775, .410, .010), (-1.700, .410, .010), (-1.700, .434, .010), (-1.775, .434, .010)], 4, .02), "SignalEmit")


def rear_bumper(c, k, node, wide=False, r=.050):
    """high plate recess, one fat pipe in the middle of a short diffuser"""
    U = c.UB; YE = .252
    PLATE = k.rear([(0, .462), (.268, .462, .014), (.268, .586, .014), (0, .586)])
    top_ = .410 if wide else .392
    D = k.rear([(0, .17), (.600 if wide else .600, .17), (.520 if wide else .500, top_, .035), (0, top_)]).union(rect(U - .46, U, 0, 2.2)).intersection(rect(0, U, 0, 9)); D = biggest(D)
    w = r + .020; E = k.rear([(0, .10), (w, .10), (w, YE, .002), (w * .72, YE + w * .72, .02), (0, YE + w)]); E = biggest(unary_union([E, rect(E.bounds[0], U, -1, 1.5)]).intersection(rect(0, U, 0, 9)))
    k.panel(node, c.BR.difference(D), holes=[PLATE]); k.panel(node, D.difference(E), "Carbon" if wide else "Trim")
    c.plate_rear(node, k, PLATE, .524)
    z = float(k.zr([[.06, YE + .06]])[0]) + (.030 if wide else .006)
    c.G.put(node, tip((0, YE, z), r, slash=.12), sym=False)
    if node.endswith("0"):
        c.G.full.empty("exhaust_L", (-.03, YE, z + .02)); c.G.full.empty("exhaust_R", (.03, YE, z + .02))
        c.G.add("body", "Trim", box((.0, .262, 1.66), (.34, .14, .30), .05), sym=False)
        c.G.add(node, "Trim", strakes((.155, .275), 1.66, 1.960, .140, .355, sweep=.05))
    k.pad(node, k.rear([(.470, .470, .010), (.600, .470, .010), (.600, .492, .010), (.470, .492, .010)], 4, .02), "TailGlass")
