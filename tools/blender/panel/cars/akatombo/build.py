"""akatombo: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.tuning import strakes
from .extra import *
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
PAINT_AO = [("body", "Paint", .70)] + [(f"part_{n}", "Paint", .78) for n in ("bumperF_0", "bumperF_1", "bumperF_2", "bumperR_0", "bumperR_1", "skirt_0", "skirt_1", "wide_1")]    # no dark streaks beside the gaps on light paint
FINISH = dict(limit=77000, ao_floor=PAINT_AO + [("body", "Chrome", .35), ("body", "Gloss", .30)] + [(f"part_bumperF_{i}", m, .40) for i in range(3) for m in ("Gloss", "Trim")])
UP = lambda u: np.interp(u, [.38, .44, .60, .80, .98, 1.12], [5.10, 5.62, 6.20, 6.52, 6.62, 6.50])       # upper edge of the lamp, one arc
T_TOP = 6.58


def build(parts="all"):
    c = PanelCar("akatombo", S)
    B, BC = c.B, c.BC
    F, R = "part_bumperF_0", "part_bumperR_0"
    u = np.linspace(.38, float(B.shell.inv([[float(S.X2(-1.905)), -1.905]], 'top', tr=(7.9, 9.5), ur=(.63, 3))[0, 0]) - .012, 18)      # up to the side line of the bonnet
    c.cut_lines(hood=dict(z0=-1.905, rear=lambda x: -.745 + .18 * x * x, t=float(UP(u[-1])), low=[(0, 5.0), (.38, 5.0)] + [(a, float(UP(a))) for a in u], xr=.725), lid=dict(front=lambda x: 1.905 - .09 * x * x, z1=2.128, t=6.55, xr=.592, shelf=.25, drop=(.262, .76)), foot=dict(dlo_r=1.30))
    c.doors(lambda y: -.550 + .04 * (y - .5), lambda y: .660 + .12 * (y - .5) - .03 * np.sin(np.clip((y - .25) / .6, 0, 1) * np.pi))
    q = np.linspace(.38, 1.12, 40)
    HL = poly(np.concatenate([rpoly_open([(.38, 5.0), (1.04, 5.0), (1.17, 5.55, .35), (1.12, 6.50)], 6), np.stack([q, UP(q)], 1)[::-1]])).buffer(0)
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, HL, rect(0, c.uh, 5.0, c.T_)], rear=[c.BR])
    TAIL = B.rear([(x, y) for x, y in oval(.500, .725, .215, .072, .12)], 1, .02)
    GILL = B.side([(-.800, .455, .012), (-.765, .455, .012), (-.655, .665, .020), (-.745, .675, .020)], 5, .02)
    B.panel("body", c.WING, holes=[GILL]); B.opening("body", GILL, (-.05, 0, .03), "Gloss", "Underbody", .90, start=.010)
    B.panel("body", c.DOORS[0].difference(c.door_handle("flush", .415, .590, .742, h=.024)))
    B.panel("body", c.QUART, holes=[TAIL])
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD); BC.panel("body", c.LID)
    shelf(c, lambda x: 1.905 - .09 * x * x, .592, .36)
    c.cowl()
    c.glasshouse(dlo=[(1.10, 1.50, .32), (.86, 1.885, .04)], pillars=[(.680, .045, .025, "Gloss")])
    calm_glass(c)
    # ── nose ──
    nose(c, B, F)
    c.splitter(F, B)
    B.opening("body", HL, (-.03, 0, .115), "Gloss", "Underbody", .985, start=.004)
    B.lens("body", HL)
    eye(c, B, "body", .700, .606, .030, .070); eye(c, B, "body", .588, .584, .022, .056)
    v = np.linspace(.50, 1.10, 30); t = 5.12 + .50 * smooth(v, .92, 1.10)           # light blade along the lower edge, hooks up at the outer end
    B.ribbon("body", np.stack([v, t + .17], 1), np.stack([v, t], 1), .014, "HeadlightEmit")
    # ── tail ──
    B.opening("body", TAIL, (0, 0, -.045), "Gloss", "Gloss", .985, start=.004)
    f = lambda k, d=0: B.rear([(x, y) for x, y in oval(.500, .725, .215 * k - d, .072 * k - d, .12)], 1, .02)
    c.light_bar("body", B, f(.95).difference(f(.86, .010)), back=.012)
    core = B.rear([(x, y) for x, y in oval(.500, .725, .125, .026, .12, e=2.2)], 1, .012); us = float(B.shell.inv([[.435, .717]], "rear")[0, 0])
    c.light_bar("body", B, core.intersection(rect(0, us - .004, 0, 9)), back=.016); c.light_bar("body", B, core.intersection(rect(us + .004, 9, 0, 9)), "SignalEmit", back=.016)
    B.lens("body", TAIL, "HeadlightGlass")
    rear(c, B, R)
    c.lights((.66, .620), (.50, .725))
    # ── furniture ──
    c.wipers(); c.mirrors((.920, .985, -.330), (.775, .925, -.390), kind="aero")
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.24, .855), seat=.29, floor=.15, scale=.90); c.linings()
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, nose, rear)


def nose(c, k, node, lvl=0):
    """one wide oval mouth, round brake ducts beside it"""
    a, y0, y1 = [(.490, .206, .440), (.520, .194, .446), (.590, .182, .458)][lvl]
    r = .5 * (y1 - y0) - .004
    M = k.front([(0, y0), (a, y0, r), (a - .030, y1, r), (0, y1)], 7)
    D = [k.front([(.620, .235, .03), (.760, .245, .04), (.775, .400, .05), (.700, .385, .03)], 5)] if lvl == 0 else [k.front([(.640, y0 + .020, .02), (.790, y0 + .050, .04), (.800, .420, .04), (.700, .400, .03)], 5)] if lvl == 1 else [k.front([(.690, y0 + .020, .02), (.800, y0 + .040, .03), (.815, .440, .04), (.735, .430, .03)], 5)]
    k.panel(node, c.BF, holes=[M, *D])
    k.opening(node, M, (0, 0, .15), "Gloss", "Underbody", .97, flat=-2.00)
    for d in D:
        k.opening(node, d, (-.02, 0, .09), "Gloss", "Grille", .82)
    if lvl:
        c.honeycomb(node, k, M, .062)
    else:
        xy = k.xy(M); s = []
        for y in (.262, .318, .374):
            e = xy.intersection(LineString([(0, y), (1, y)])); s.append((np.array([0, y]), np.array([e.bounds[2] + .004, y])))
            s = s[:-1] + [(np.array([e.bounds[2] * i / 6, y]), np.array([e.bounds[2] * (i + 1) / 6 + .001, y])) for i in range(6)]
        c.G.add(node, "Gloss", bars(s, lambda q: k.zf(q) + .030, .010, .030))
    x1 = float(k.xy(M).bounds[2]) - .03
    for y in np.linspace(y0 + .05, y1 - .05, 5) if lvl else ():    # intercooler
        c.G.add(node, "Chrome", box((x1 * .40, y, -2.035), (x1 * .80, .010, .030), 0))
    c.plate_front(node, k, y=.492, h=.066)
    if lvl < 2:
        k.pad(node, k.side([(-1.765, .440, .006), (-1.685, .440, .006), (-1.685, .460, .006), (-1.765, .460, .006)], 3, .02), "SignalEmit")


def rear(c, k, node, tuned=False):
    """single cannon on the right, low dark valance that climbs round it"""
    U = c.UB; x, y, r = .470, .292, .078 if tuned else .064
    PLATE = k.rear([(0, .470), (.272, .470, .014), (.272, .596, .014), (0, .596)])
    top = .415 if tuned else .385; w = .700 if tuned else .610
    D = biggest(k.rear([(0, .20), (w + .06, .20), (w - .03, top, .07), (0, top)], 6).union(rect(U - .36, U, 0, 2.0)).intersection(rect(0, U, 0, 9)))
    E = k.rear(oval(x, y, r + .020, r + .016, 0, e=2.2), 1)
    H = biggest(unary_union([E, rect(E.bounds[0] + .02, E.bounds[2] - .02, -1, 1.2)]).intersection(rect(0, U, 0, 9)))
    V = k.rear([(.722, .335, .010), (.772, .345, .010), (.800, .512, .010), (.742, .512, .010)], 4, .02)                  # slot at the corner
    k.panel(node, c.BR.difference(D.union(H)), holes=[PLATE, V], sym=False); k.panel(node, c.BR.difference(D), holes=[PLATE, V], sym=False, flip=True)
    k.opening(node, V, (-.03, 0, -.05), "Gloss", "Underbody", .9, start=.010)
    m = "Carbon" if tuned else "Trim"
    k.panel(node, biggest(D.difference(H)) if D.difference(H).geom_type == "Polygon" else D.difference(H), m, sym=False); k.panel(node, D, m, sym=False, flip=True)
    k.opening(node, H, (0, 0, -.14), "Gloss", None, start=.010, skip=lambda a_, b_: a_[:, 1] + b_[:, 1] < 1e-6, sym=False)
    cannon(c, node, x, y, float(k.zr([[x, y + .03]])[0]) + (.030 if tuned else .012), r)
    c.G.add(node, "Trim", box((x, y, 1.90), (.22, .16, .30), .06), sym=False)
    c.plate_rear(node, k, PLATE, .533)
    if not tuned:
        c.G.add(node, "Trim", strakes((.10, .24), 1.86, 2.18, .140, top - .01, sweep=.06))
    k.pad(node, k.rear([(.560, .452, .008), (.690, .464, .008), (.690, .480, .008), (.560, .468, .008)], 3, .02), "TailGlass")


from panel.kit import rpoly_open  # noqa: E402
