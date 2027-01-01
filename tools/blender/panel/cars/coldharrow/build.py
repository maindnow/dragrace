"""coldharrow: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip, facing, mirror
from panel.tuning import strakes, louvres
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True 
FINISH = dict(limit=76000, ao_floor=[("body", "Chrome", .30), ("body", "Grille", .35), ("body", "Gloss", .40), ("body", "HeadlightEmit", .8)] + [(f"part_bumperF_{i}", k, v) for i in range(3) for k, v in (("Gloss", .45), ("Trim", .30), ("Grille", .30))])
TE = 6.30                                           # bonnet edge over the grille field


def build(parts="all"):
    c = PanelCar("coldharrow", S)
    B, BC, body = c.B, c.BC, c.body
    BF0, BR0 = "part_bumperF_0", "part_bumperR_0"
    # ── cut lines ──
    c.cut_lines(hood=dict(z0=-2.222, rear=lambda x: -.785 + .10 * x * x, t=TE, xr=.752), lid=dict(front=lambda x: 1.385 - .03 * x * x, z1=2.262, t=6.62, xr=.742, shelf=.12), foot=dict(dlo_r=.800))
    c.doors(lambda y: -.620 + .0 * y, lambda y: .640 + .05 * (y - .5))
    FACE = poly(rpoly([(0, 5.0), (.98, 5.0), (.98, TE, .01), (0, TE)], step=.03))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, FACE], rear=[c.BR])
    FIELD = B.rear([(0, .648), (.806, .648, .010), (.806, .838, .010), (0, .838)])
    # ── panels ──
    B.panel("body", c.WING)
    B.panel("body", c.DOORS[0].difference(c.door_handle("flush", .385, .580, .715, h=.021)))
    B.panel("body", c.QUART, holes=[FIELD])
    B.panel("part_skirt_0", c.SILL)
    BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(.820, 1.0, .04), (.790, 1.885, .05)], pillars=[(.560, .040, .010, "Gloss")])
    for i in range(3):                                                              # three dark slats on the broad rear pillar
        a = float(c.cz(.965 + .062 * i)); w = .032
        c.C.over(poly([(a, 1.02), (a + w, 1.02), (a + w - .045, 1.82), (a - .045, 1.82)]), "Gloss")
    bonnet(c, "part_hood_0")
    # ── nose: dark field with upright bars, two slim lamps stacked on each side, amber corner ──
    nose(c, B, BF0)
    c.splitter(BF0, B)
    c.intercooler(x=.52, y0=.265, y1=.385, z=-2.190, n=6)
    B.opening("body", FACE, (-.008, 0, .100), "Gloss", "Gloss", .98)
    ubars(c, B, .020, .400, 11)
    lamp(c, B, .440, .780, 5.16, 5.46, lit=False); lamp(c, B, .440, .780, 5.66, 5.98)
    for u0 in (.418, .800):                                                         # uprights between grille, lamps and indicator
        v = np.linspace(5.02, TE - .02, 7)
        B.ribbon("body", np.stack([0 * v + u0, v], 1), np.stack([0 * v + u0 + .010, v], 1), .010, "Gloss")
    c.brow("body", B, .004, .965, TE - .01, t_len=.18, inner=.040, outer=1.0)
    for a, b in ((5.16, 5.46), (5.66, 5.98)):
        AMB = rect(.826, .960, a, b)
        c.light_bar("body", B, AMB, "SignalEmit", back=.014, bevel=.004)
    # rubbing strip round the whole car
    strip(c, B, "body", [(-.895, -.640), (-.600, .625), (.660, .885)])
    # ── tail: two slim bars stacked on each side in a black field, plate between them ──
    B.opening("body", FIELD, (0, 0, -.040), "Gloss", "Gloss", .985, start=.004)
    for y0, y1 in ((.668, .722), (.764, .818)):
        R_ = B.rear([(.310, y0, .004), (.786, y0, .004), (.786, y1, .004), (.310, y1, .004)])
        B.panel("body", R_, "Gloss", gap=0, bevel=.003, flange=.030, skirt=0, depth=.006, open_=lambda a, b: np.ones(len(a), bool))
        for x0, x1, m in ((.319, .640, "TailEmit"), (.650, .700, "SignalEmit"), (.710, .777, "TailEmit")):
            c.light_bar("body", B, B.rear([(x0, y0 + .009), (x1, y0 + .009), (x1, y1 - .009), (x0, y1 - .009)]), m, back=.003, bevel=.003)
        B.lens("body", R_, "TailGlass")
    from neon.parts import plate
    z = float(B.zr([[0, .743]])[0])
    c.G.put("body", plate((0, .743, z - .012), 0, .50, .108), sym=False); c.G.full.empty("plate_R", (0, .743, z - .004))
    rear_bumper(c, B, BR0)
    c.lights((.62, .660), (.60, .745))
    # ── furniture ──
    c.wipers(runs=((-.60, -.06, -.02), (-.02, .54, .58)))
    m = mirror("boxy", (.945, .985, -.400), (.765, .930, -.450), w=.190, h=.105, d=.095)
    m["Gloss"] = m.pop("Paint"); c.G.put("body", m)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.33, .865), half=.69, seat=.20, floor=.170, rear=.84, scale=.91); c.linings()
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper, bonnet, strip)
        c.log("tuning parts")
    return c


def ubars(c, k, u0, u1, n, w=.0042):
    """upright grille bars between ring 5 and the bonnet edge"""
    for u in np.linspace(u0, u1, n):
        v = np.linspace(5.03, TE - .03, 5); P, _, _, N = k.cut.frame(np.stack([0 * v + u, v], 1))
        q = np.stack([P + [sx, 0, dz] for sx, dz in ((-w, .060), (-w, .022), (-w * .5, .018), (w * .5, .018), (w, .022), (w, .060))], 1)
        c.G.add("body", "Trim", facing(grid(q, angle=40), (0, 0, -1)))


def lamp(c, k, u0, u1, t0, t1, lit=True):
    """slim rectangular lamp: chrome bowl, one wide light bar, clear glass"""
    R = rect(u0, u1, t0, t1)
    k.opening("body", R, (0, 0, .045), "Chrome", "Chrome", .80, start=.012)
    e = (u1 - u0) * .07; f = (t1 - t0) * .30
    if lit:
        c.light_bar("body", k, rect(u0 + e, u1 - e, t0 + f, t1 - f), "HeadlightEmit", back=.026, bevel=.004)
    else:                                                                            # main beam: four unlit cells
        for i in range(1, 4):
            v = np.linspace(t0, t1, 3); q = u0 + (u1 - u0) * i / 4
            k.ribbon("body", np.stack([0 * v + q - .004, v], 1), np.stack([0 * v + q + .004, v], 1), .016, "Gloss")
    fr = R.buffer(.012, join_style=2).difference(R)
    k.panel("body", fr, "Gloss", gap=0, bevel=.002, flange=.030, skirt=0, depth=.008, open_=lambda a, b: np.ones(len(a), bool))
    k.panel("body", R, "HeadlightGlass", gap=0, bevel=0, flange=0, skirt=0, depth=.010)


def strip(c, k, node, runs, y0=.470, y1=.512):
    """rubber strip along the flank between the given z"""
    for a, b in runs:
        k.pad(node, k.side([(a, y0, .004), (b, y0, .004), (b, y1, .004), (a, y1, .004)], 3, .03), "Trim", lift=.007)


def nose(c, k, node, y0=.214, y1=.408, half=.640, pitch=None, lamps=False):
    """front bumper on skin k: one straight slot, rubber strip, square fog lamps"""
    M = k.front([(0, y0), (half, y0, .012), (half, y1, .012), (0, y1)])
    F = [k.front([(.690, y0 + .035, .010), (.815, y0 + .035, .010), (.815, y1 - .025, .010), (.690, y1 - .025, .010)])]
    k.panel(node, c.BF, holes=[M, *F])
    k.opening(node, M, (0, -.01, .12), "Trim", "Underbody" if node[-1] != "0" else None, flat=float(c.S.rings[3].nose(0)) + .18)
    for f in F:
        if lamps:
            k.opening(node, f, (0, 0, .040), "Chrome", "Chrome", .7, start=.008)
            c.light_bar(node, k, f.buffer(-.030), "HeadlightEmit", back=.022, bevel=.003); k.lens(node, f)
        else:
            k.opening(node, f, (-.02, 0, .09), "Gloss", "Underbody", .9)
    if pitch:
        c.honeycomb(node, k, M, pitch, w=.0040, back=.020)
    else:
        for y in np.linspace(y0 + .045, y1 - .045, 3):
            x = np.linspace(0, half - .006, 7); z = k.zf(np.stack([x, 0 * x + y], 1)) + .018
            c.G.add(node, "Gloss", facing(sweep(np.stack([x, 0 * x + y, z], 1), [(.030, .004), (.003, .006), (0, 0), (.003, -.006), (.030, -.004)], np.tile([0, 1., 0], (7, 1)), angle=50), (0, 0, -1)))
    S_ = rect(0, c.uz(c.S.ZF - c.S.RA - .125), *ts(c, .440, .482, .30))
    k.pad(node, S_, "Trim", lift=.007)
    c.plate_front(node, k, y=.461)


def ts(c, y0, y1, u):
    """t of two heights at the column u"""
    return [float(c.body.t_at_y(np.array([u]), y)[0]) for y in (y0, y1)]


def rear_bumper(c, k, node, wide=False, r=.040):
    """rear bumper on skin k: rubber strip, flat rectangular tips, straight dark field"""
    U = c.UB
    XE, YE = .590, .292
    E = k.rear([(XE - .096, .19), (XE + .096, .19), (XE + .096, YE + .062, .010), (XE - .096, YE + .062, .010)])
    a, b = E.bounds[0], E.bounds[2]
    EXH = biggest(unary_union([E, rect(a, b, -1, 1.2)]).intersection(rect(0, U, 0, 9)))
    top_ = .360 if not wide else .430
    D = k.rear([(0, .20), (.480, .20), (.480, top_, .008), (0, top_)]).union(rect(U - .40, U, 0, 2.2))
    if wide:
        D = D.union(rect(a - .02, U, 0, 2.2))
    DIFF = biggest(D.difference(EXH.buffer(.004)).intersection(rect(b - .001 if not wide else 0, U, 0, 9)))
    k.panel(node, c.BR.difference(DIFF), holes=[EXH])
    k.panel(node, DIFF, "Carbon" if wide else "Trim")
    k.opening(node, EXH, (0, 0, -.16), "Underbody", None, start=.014, skip=lambda a_, b_: a_[:, 1] + b_[:, 1] < 1e-6)
    z = float(k.zr([[XE, YE + .05]])[0])
    for x in (XE - .043, XE + .043):
        c.exhausts(node, x, YE, z + (.016 if wide else .002), r, empties=x < XE)
    S_ = rect(c.uz(c.S.ZR + c.S.RA + .125), U, *ts(c, .482, .526, U - .3))
    k.pad(node, S_, "Trim", lift=.007)
    k.pad(node, k.rear([(.640, .415, .005), (.790, .415, .005), (.790, .440, .005), (.640, .440, .005)], 3, .02), "TailGlass")
    return DIFF


def bonnet(c, node, mat="Paint"):
    """stock bonnet: hard-edged bulge with a slot at its rear end and a row of cuts on each flank"""
    BC = c.BC
    V = BC.top([(0, -.935), (.225, -.935, .010), (.235, -.865, .010), (0, -.865)], ur=(0, .85), tr=(7.9, 12.5))
    W = [BC.top([(.400, z, .006), (.600, z, .006), (.600, z + .030, .006), (.400, z + .030, .006)], ur=(0, .85), tr=(7.9, 12.5)) for z in (-1.46, -1.39, -1.32, -1.25)]
    BC.panel(node, c.HOOD, mat, holes=[V, *W])
    BC.opening(node, V, (0, -.045, .02), "Underbody", "Underbody", .96)
    for q in W:
        BC.opening(node, q, (0, -.030, .02), "Gloss", "Underbody", .96)


from panel.details import sweep  # noqa: E402
