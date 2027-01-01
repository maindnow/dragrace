"""amagumo: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.tuning import strakes, edge_blade
from .extra import *
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
PAINT_AO = [("body", "Paint", .70)] + [(f"part_{n}", "Paint", .78) for n in ("bumperF_0", "bumperF_1", "bumperF_2", "bumperR_0", "bumperR_1", "skirt_0", "skirt_1", "wide_1")]    # no dark streaks beside the gaps on light paint
FINISH = dict(limit=77000, ao_floor=PAINT_AO + [("body", "Gloss", .35), ("body", "Grille", .35)] + [(f"part_bumperF_{i}", m, .40) for i in range(3) for m in ("Gloss", "Trim")])
UP = lambda u: np.interp(u, [.36, .44, 1.10], [5.0, 5.42, 6.42])                    # upper edge of the lamp slit, climbs along the wing
UL = 1.10                                                                            # its outer end


def build(parts="all"):
    c = PanelCar("amagumo", S)
    B, BC = c.B, c.BC
    F, R = "part_bumperF_0", "part_bumperR_0"
    line = lambda w, z0, d=0: B.cut.feats.append(B.shell.inv((lambda z: np.stack([z, S.edge(z) - w(S.run(z)) * S.run(z) + d], 1))(np.linspace(z0, .628, 44)), "side"))
    line(lambda r: 0, -.52)                         # mesh lines along the channel: crisp upper edge, then across the curve
    for d in (-.004, .004):
        line(lambda r: 0, -.40, d)
    for k, z0 in ((.5, -.20), (1, -.34)):
        line(lambda r, k=k: k * S.valley(r), z0)
    for k, z0 in ((.33, -.10), (.66, -.22), (1, -.40)):
        line(lambda r, k=k: S.valley(r) + k * (S.FACE - S.valley(r)), z0)
    u = np.linspace(.36, .80, 14)
    c.cut_lines(hood=dict(z0=-1.93, rear=lambda x: -1.150 + .20 * x * x, t=6.55, low=[(0, 5.0)] + [(a, float(UP(a))) for a in u], xr=.700, cowl=.13), lid=dict(front=lambda x: 1.600 - .08 * x * x, z1=2.02, t=6.60, xr=.690, shelf=.12), foot=dict(ua=.70, dlo_r=.74))
    c.doors(lambda y: -.820 + .02 * (y - .5), lambda y: .585 + .16 * (y - .5))
    q = np.linspace(.36, UL - .06, 24)
    HL = poly(np.concatenate([[[.36, 5.0], [UL - .16, 5.0], [UL, 6.20]], np.stack([q, UP(q)], 1)[::-1]])).buffer(0)
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, HL, rect(0, c.uh, 5.0, c.T_)], rear=[c.BR])
    U = c.UB
    TAIL = poly(rpoly([(U, 5.12), (U - .80, 5.12), (U - .90, 5.40, .05), (U - .90, 5.82), (U, 5.80)], step=.03))
    BLADE = poly(rpoly([(U, 5.90), (U - 1.06, 5.94), (U - 1.13, 6.20), (U, 6.20)], step=.03))
    SIDE = B.side([(.632, .470, .012), (.715, .470, .03), (.865, .720, .035), (.835, .768, .012), (.655, .768, .012)], 5, .02)
    OUT = [B.side([(1.965, .285, .006), (2.020, .295, .006), (2.020, .525, .006), (1.945, .525, .006)], 4, .03)]
    # ── panels ──
    B.panel("body", c.WING); B.panel("body", c.DOORS[0].difference(c.door_handle("flap", .400, .545, .775, h=.011)))
    B.panel("body", c.QUART, holes=[TAIL, BLADE, SIDE])
    B.opening("body", SIDE, (-.12, 0, .07), "Gloss", "Grille", .90, start=.010)
    for k in (.33, .66):                            # two vanes in the side intake
        y = .47 + .30 * k; z = np.linspace(.66, .73 + .11 * k, 5)
        p = B.at("side", np.stack([z, 0 * z + y], 1)) - [.030, 0, 0]
        c.G.add("body", "Gloss", grid(np.stack([p, p + [0, .005, 0], p + [-.06, .005, .02], p + [-.06, 0, .02], p]), angle=30))
    B.panel("part_skirt_0", c.SILL, "Gloss")
    bonnet(c, "part_hood_0")
    DECK = BC.top([(0, 1.690), (.330, 1.680, .02), (.395, 1.990, .02), (0, 2.005)], ur=(U - .85, U), tr=(7.9, 12.5))
    BC.panel("body", c.LID, holes=[DECK]); BC.opening("body", DECK, (0, -.050, 0), "Gloss", "Grille", .98)
    c.DECK = DECK
    from panel.tuning import louvres
    louvres(BC, "body", 0.0, lambda z: .322 + (z - 1.68) * .20, 1.700, 1.995, 4, mat="Gloss", h=.014)
    engine_deck(c, .692, .30, lambda x: 1.600 - .08 * x * x)
    c.cowl(shelf=None)
    canopy(c, .66, dlo=[(.60, 1.55, .30), (.36, 1.885, .03)], pillars=[])
    calm_glass(c, upright=1.3, tilt=.035)
    engine_slats(c, .90, 1.30, 4, .36, .44)
    # ── nose ──
    nose(c, B, F)
    c.splitter(F, B)
    B.opening("body", HL, (-.03, 0, .085), "Gloss", "Underbody", .985, start=.004)
    B.lens("body", HL)
    u = np.linspace(.43, UL - .05, 32); row = lambda d: np.stack([u, UP(u) - d], 1)
    B.ribbon("body", row(.10), row(.27), .010, "HeadlightEmit")
    for x in (.610, .685, .755):
        y = float(np.interp(x, [.60, .76], [.446, .482])); c.projector("body", B, x, y, r=.0125, back=.040, bezel=.85)
    # ── tail ──
    B.opening("body", TAIL, (0, 0, -.075), "Gloss", "Grille", .985, start=.006)
    c.G.add("body", "Gloss", bars(hexgrid(B.xy(TAIL).buffer(-.004), .060), lambda q: B.zr(q) - .022, .0045, -.012))
    B.opening("body", BLADE, (0, 0, -.030), "Gloss", "Gloss", .99, start=.004)
    c.light_bar("body", B, poly([(U, 5.93), (U - 1.055, 5.965), (U - 1.10, 6.17), (U, 6.17)]), back=.010); B.lens("body", BLADE, "TailGlass")
    for i in range(3):                              # brake cells behind the mesh, stepped
        a = poly([(U - .66 - .055 * i, 5.30), (U - .695 - .055 * i, 5.30), (U - .715 - .055 * i, 5.72), (U - .68 - .055 * i, 5.72)]); c.light_bar("body", B, a, "TailEmit" if i < 2 else "SignalEmit", back=.016)
    plate_on(c, "body", .668, float(B.zr([[0, .668]])[0]) - .006)
    rear(c, B, R)
    c.lights((.66, .460), (.62, .790))
    # ── furniture ──
    c.wipers(runs=((-.50, .30, .0),)); c.mirrors((.950, .905, -.560), (.760, .815, -.640), kind="wedge")
    c.wheelhouses(); c.floor(y=.118); c.cabin(dash=(-.66, .775), seat=-.06, rear=None, floor=.115, scale=.88, half=.66); c.linings(z0=-.95, z1=.70)
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, nose, rear)


def bonnet(c, node, mat="Paint", vents=True):
    """deep outlets in the valleys behind the nose"""
    BC = c.BC
    if not vents:
        return BC.panel(node, c.HOOD, mat)
    V = BC.top([(.120, -1.720, .012), (.400, -1.610, .020), (.440, -1.380, .025), (.120, -1.440, .012)], ur=(0, .85), tr=(7.9, 12.5))
    BC.panel(node, c.HOOD, mat, holes=[V])
    BC.opening(node, V, (0, -.060, .03), "Gloss", "Underbody", .97)
    from panel.tuning import louvres
    louvres(BC, node, .124, lambda z: .405 + (z + 1.61) * .17, -1.640, -1.420, 3, mat="Trim", h=.014)


def nose(c, k, node, lvl=0):
    """closed shark nose: two tall corner ducts that join the lamps, a low slot for air in the middle"""
    y0 = (.168, .158, .150)[lvl]; a = (.520, .490, .455)[lvl]
    D = k.front([(a, y0, .012), (.770, y0 + .020, .02), (.845, .380), (.640, .380), (a + .030, .285, .03)], 5, .02)
    TOPB = poly([(.60, 3.3), (.90, 3.3), (.94, 5.0), (.47, 5.0)])
    D = biggest(unary_union([D, TOPB]).intersection(rect(0, c.uF - .30, 0, 5.0)).buffer(-.004).buffer(.004)); D = biggest(D.union(rect(.52, .92, 4.9, 5.0)).intersection(rect(0, 9, 0, 5.0)))
    M = k.front([(0, y0 - .006), (a - .085, y0 - .006, .012), (a - .120, (.245, .262, .280)[lvl], .02), (0, (.225, .240, .255)[lvl])])
    k.panel(node, c.BF, holes=[M, D])
    k.opening(node, M, (0, 0, .12), "Gloss", "Grille", .96, flat=-2.14)
    k.opening(node, D, (-.03, 0, .15), "Gloss", "Grille", .88)
    for i, t in enumerate((.36, .68)):                 # two vanes across the duct
        y = y0 + (.38 - y0) * t; x = np.linspace(a + .02 + .05 * i, .815 - .02 * (1 - i), 9)
        p = np.stack([x, 0 * x + y, k.zf(np.stack([x, 0 * x + y], 1)) + .022], 1)
        m = grid(np.stack([p, p + [0, .004, -.003], p + [0, .009, 0], p + [0, .014, .06], p + [0, .004, .06], p]), angle=40)
        c.G.add(node, "Gloss", m if (m.n[:, 1] * (m.v[:, 1] - m.v[:, 1].mean())).sum() > 0 else m.flip())
    c.plate_front(node, k, y=.318, w=.32, h=.066)


def rear(c, k, node, tuned=False):
    """twin tips high in the middle, tall corner outlets, deep diffuser"""
    U = c.UB; G = c.G
    EX = k.rear([(0, .365), (.205, .365, .035), (.215, .505, .035), (0, .505)])
    top = .345 if not tuned else .350
    w = .60 if not tuned else .78
    D = k.rear([(0, .20), (w + .05, .20), (w - .04, top, .03), (.30, top, .02), (0, top)]).union(rect(U - .40, U, 0, 1.9)).intersection(rect(0, U, 0, 9))
    TW = k.rear([(0, top - .05), (.290, top - .05), (.262, .532, .025), (0, .532)], 5, .02)           # black tower round the tips
    D = biggest(unary_union([D, TW]))
    V = k.rear([(.735, .330, .012), (.815, .340, .012), (.865, .530, .012), (.650, .530, .012)])
    k.panel(node, c.BR.difference(D), holes=[V])
    k.opening(node, V, (-.01, 0, -.09), "Gloss", "Grille", .9)
    k.panel(node, D, "Carbon" if tuned else "Trim", holes=[EX])
    k.opening(node, EX, (0, 0, -.12), "Gloss", "Underbody", .95)
    r = .056 if tuned else .050
    c.exhausts(node, .112, .434, float(k.zr([[.11, .434]])[0]) + .010, r)
    if not tuned:
        G.add(node, "Trim", strakes((.13, .31, .48), 1.72, 2.085, .118, .335, sweep=.07))
