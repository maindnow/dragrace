"""duskrider: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip
from panel.tuning import strakes, louvres
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True 
FINISH = dict(limit=76000, ao_floor=[("body", "Chrome", .30), ("body", "Grille", .35), ("body", "Gloss", .45)] + [(f"part_bumperF_{i}", k, v) for i in range(3) for k, v in (("Gloss", .45), ("Trim", .25), ("Grille", .30))])
row = lambda q, v: np.stack([q, v + 0 * q], 1)


def build(parts="all"):
    c = PanelCar("duskrider", S)
    B, BC, body = c.B, c.BC, c.body
    BF0, BR0 = "part_bumperF_0", "part_bumperR_0"
    # ── cut lines: clamshell edge runs over the grille and steps up around the lamps ──
    c.cut_lines(hood=dict(z0=-2.097, rear=lambda x: -.680 + .18 * x * x, t=6.66, low=[(0, 6.06), (.470, 6.06), (.515, 6.22), (.717, 6.66)], xr=.708), lid=dict(front=lambda x: 2.075 - .05 * x * x, z1=2.165, t=6.60, xr=.655, shelf=.10), foot=dict(dlo_r=1.40))
    T = c.T_
    c.doors(lambda y: -.505 + .07 * (y - .5), lambda y: .700 + .10 * (y - .5) - .03 * np.sin(np.clip((y - .25) / .6, 0, 1) * np.pi))
    # nose: grille between the lamps, lamps are leaning blades in their own sockets
    GR = poly([(0, 5.0), (.455, 5.0), (.480, 5.55), (.470, 6.06), (0, 6.06)])
    HL = poly(rpoly([(.530, 5.10, .02), (.93, 5.40, .03), (1.155, 6.08, .03), (1.115, 6.30, .03), (.560, 5.64, .03)], step=.03))
    FACE = rect(0, c.uh, 5.0, T).difference(GR)
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, HL], rear=[c.BR])
    LOW = poly([(0, 6.06), (.470, 6.06), (.515, 6.22), (c.uh, T), (c.uh + .002, T), (c.uh + .002, 5.0), (0, 5.0)])
    c.WING = biggest(c.WING.union(LOW.difference(GR)).difference(HL).buffer(0))
    # tail: an arrowhead a side, sunk into the body, dark field between them
    AR = lambda d=0., x0=.505: B.rear([(x0 + d * 1.8, .865 - d, .006), (.668 - d * .3, .865 - d, .006), (.838 - d * 1.6, .774, .008), (.668 - d * .3, .683 + d, .006), (x0 + d * 1.8, .683 + d, .006), (x0 + .165 + d * .9, .774, .006)])
    TAILH = AR()
    FUEL = B.side([(1.560, .745, .020), (1.680, .735, .020), (1.710, .835, .020), (1.590, .845, .020)], 5, .02)
    # ── panels ──
    B.panel("body", c.WING)
    c.door_handle("pull", .410, .610, .742, mat="Gloss", h=.009)
    B.panel("body", c.DOORS[0])
    BAND = B.rear([(0, .700), (.515, .700, .004), (.662, .774, .006), (.515, .848, .004), (0, .848)])
    TAILH = biggest(TAILH.difference(BAND))
    for k in (dict(sym=False, flip=True), dict(sym=False)):
        B.panel("body", c.QUART if k.get("flip") else c.QUART.difference(FUEL), holes=[TAILH, BAND], **k)
    B.panel("body", FUEL, sym=False)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(1.080, 1.60, .25), (.930, 1.885, .03)], pillars=[(.690, .040, .018, "Gloss")])
    bonnet(c, "part_hood_0")
    # ── nose ──
    nose(c, B, BF0)
    c.splitter(BF0, B)
    B.opening("body", GR, (0, 0, .120), "Gloss", "Underbody", .97)
    teeth(c, "body", B, B.xy(GR))
    c.brow("body", B, .004, .468, 6.05, t_len=.15, outer=.8)
    B.opening("body", HL, (-.03, 0, .085), "Gloss", "Gloss", .985, start=.004)
    B.lens("body", HL)
    UP = lambda q: np.interp(q, [.560, 1.115], [5.64, 6.30])
    c.brow("body", B, .566, 1.100, lambda q: UP(q) - .015, t_len=.15, inner=.020, outer=.6)
    u = np.linspace(.576, 1.108, 26)                                                       # light blade under the brow, bent down at the grille like a tooth
    a = UP(u) - .20 + .02 * smooth(u, .9, 1.1)
    B.ribbon("body", row(u, a), row(u, a - .085), .012, "HeadlightEmit")
    v = np.linspace(5.60, 5.20, 9); x0 = .568 - (5.60 - v) * .050
    B.ribbon("body", np.stack([x0, v], 1), np.stack([x0 + .020, v - .01], 1), .012, "HeadlightEmit")
    for x in (.735, .815):
        c.projector("body", B, x, .574 + (x - .735) * .16, r=.0165, back=.052, bezel=.95)
    v = np.linspace(1.000, 1.085, 7); B.ribbon("body", row(v, 5.66 + (v - 1.0) * 2.6), row(v, 5.75 + (v - 1.0) * 2.6), .014, "SignalEmit")
    # ── tail ──
    B.opening("body", BAND, (0, 0, -.030), "Gloss", "Gloss", .985, start=.004, skip=lambda a_, b_: on([TAILH])(a_, b_))
    B.opening("body", TAILH, (0, 0, -.055), "Gloss", "Gloss", .985, start=.004)
    ARROW = AR(.014)
    c.light_bar("body", B, ARROW, back=.014, bevel=.003)
    B.lens("body", TAILH, "TailGlass")
    rear_bumper(c, B, BR0)
    c.lights((.80, .590), (.68, .774))
    # ── furniture ──
    c.wipers(runs=((-.58, -.06, -.02), (-.02, .50, .54)))
    c.mirrors((.910, .985, -.235), (.735, .925, -.270), kind="aero", w=.180, h=.088, d=.160)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.13, .865), half=.66, seat=.36, floor=.155, scale=.90, rear=1.05); c.linings()
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper, bonnet, FUEL)
        c.log("tuning parts")
    return c


def teeth(c, node, k, xy, x0=.055, dx=.082, w=.0085, lean=.10, back=.020):
    """grille of upright, leaning fins"""
    b = xy.bounds; ms = []
    for i in range(9):
        q = xy.intersection(LineString([(x0 + dx * i - lean * .5 * i * .16, b[1] - .1), (x0 + dx * i + lean * .5 * i * .16, b[3] + .1)]))
        if q.is_empty or q.geom_type != "LineString" or q.length < .03:
            continue
        p = np.array(q.interpolate(np.linspace(0, 1, 5), normalized=True).tolist() if False else [q.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, 5)])
        z = k.zf(np.clip(p, [0, b[1] + .004], [9, b[3] - .004])) + back
        P = np.stack([np.stack([p[:, 0] + sx, p[:, 1], z + dz], 1) for sx, dz in ((-w * .6, .05), (-w * .5, .004), (0, 0), (w * .5, .004), (w * .6, .05))], 1)
        ms.append(facing(grid(P, angle=40), (0, 0, -1)))
    c.G.add(node, "Gloss", join(ms))


def nose(c, k, node, y0=.215, y1=.405, half=.480, lean=-.060, duct=(.625, .800), dy=(.235, .440), pitch=.052, plate=True):
    """front bumper on skin k: low wide mouth, triangular ducts under the lamps"""
    M = k.front([(0, y0), (half, y0, .02), (half - lean, y1, .02), (0, y1)])
    a, b = duct
    D = k.front([(a, dy[0], .012), (b, dy[0] + .020, .015), (b + .015, dy[1], .02)])
    k.panel(node, c.BF, holes=[M, D])
    k.opening(node, M, (0, -.01, .15), "Trim", "Underbody", flat=float(c.S.rings[3].nose(0)) + .23)
    c.honeycomb(node, k, M, pitch, w=.0036, back=.030)
    k.opening(node, D, (-.03, 0, .09), "Gloss", "Grille", .85)
    c.plate_front(node, k, y=.452)
    k.pad(node, k.side([(-1.880, .430, .005), (-1.780, .436, .005), (-1.780, .452, .005), (-1.880, .446, .005)], 3, .02), "SignalEmit")


def rear_bumper(c, k, node, wide=False, r=.054):
    """rear bumper on skin k: plate recess, pairs of round tips far out, narrow dark field"""
    U = c.UB
    PLATE = k.rear([(0, .478), (.272, .478, .012), (.272, .604, .012), (0, .604)])
    X = (.515, .635) if not wide else (.505, .640); YE = .318
    E = k.rear([(X[0] - .078, .19), (X[1] + .078, .19), (X[1] + .074, YE + .070, .058), (X[0] - .074, YE + .070, .058)])
    a, b = E.bounds[0], E.bounds[2]
    EXH = biggest(unary_union([E, rect(a, b, -1, 1.2)]).intersection(rect(0, U, 0, 9)))
    top_ = .445 if not wide else .462
    D = k.rear([(0, .20), (.410, .20), (.320, top_, .030), (0, top_)]).union(rect(U - .36, U, 0, 2.2))
    if wide:
        D = D.union(rect(a - .02, U, 0, 2.2))
    DIFF = biggest(D.difference(EXH.buffer(.004)).intersection(rect(b - .001 if not wide else 0, U, 0, 9)))
    k.panel(node, c.BR.difference(DIFF), holes=[PLATE, EXH])
    k.panel(node, DIFF, "Carbon" if wide else "Trim")
    c.plate_rear(node, k, PLATE, .541)
    k.opening(node, EXH, (0, 0, -.16), "Underbody", None, start=.014, skip=lambda a_, b_: a_[:, 1] + b_[:, 1] < 1e-6)
    z = float(k.zr([[.57, YE + .05]])[0])
    for x in X:
        c.exhausts(node, x, YE, z + (.014 if wide else -.004), r, empties=x < .6, slash=.25)
    if node.endswith("0"):
        c.G.add(node, "Trim", strakes((.130,), 1.86, 2.195, .145, .400, sweep=.06, th=.014))
    k.pad(node, k.rear([(.600, .462, .006), (.770, .474, .006), (.770, .490, .006), (.600, .478, .006)], 3, .02), "TailGlass")
    return DIFF


def bonnet(c, node, mat="Paint", vents=True):
    """stock bonnet: a pair of long slits on the raised centre"""
    BC = c.BC
    V = BC.top([(.175, -1.72, .012), (.255, -1.68, .012), (.315, -1.28, .012), (.235, -1.30, .012)], ur=(0, .85), tr=(7.9, 12.5))
    BC.panel(node, c.HOOD, mat, holes=[V] if vents else [])
    if vents:
        BC.opening(node, V, (0, -.050, .02), "Underbody", "Underbody", .98)
        louvres(BC, node, lambda z: .181 + (z + 1.72) * .145, lambda z: .250 + (z + 1.68) * .150, -1.690, -1.300, 7, mat="Gloss", h=.009)


from panel.details import facing  # noqa: E402
