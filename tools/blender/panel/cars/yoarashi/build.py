"""yoarashi: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import tip, hoop_wing
from panel.tuning import strakes
from panel.cars.tetsuarashi.extra import clean_ao, light_line, slats
from . import shape
from .flare import BoxFlare, clear_skin, even_ao
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(limit=76500, ao_floor=[("body", "Chrome", .35), ("body", "Gloss", .30), ("body", "HeadlightEmit", .8)] + [(f"part_bumperF_{i}", m, v) for i in range(3) for m, v in (("Gloss", .45), ("Trim", .25))])


def build(parts="all"):
    c = PanelCar("yoarashi", S)
    B, BC = c.B, c.BC
    T = 6.04
    BOX = ((S.ZF, .040, (.440, .440, .392), (.470, .476, .420)), (S.ZR, .046, (.446, .440, .408), (.484, .470, .438)))
    for z, _, f, g in BOX:
        clear_skin(c, z, f, g)
    c.cut_lines(hood=dict(z0=-1.99, rear=lambda x: -.765 + .12 * x * x, t=T, xr=.752), lid=dict(front=lambda x: 1.440 - .05 * x * x, z1=2.02, t=6.55, xr=.715, shelf=.14), foot=dict(dlo_r=1.11, root=.020))
    c.doors(lambda y: -.600 + .02 * (y - .5), lambda y: .520 + .07 * (y - .5))
    GR, HL = rect(0, .415, 5.0, T), rect(.415, 1.075, 5.0, T)
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, HL, GR], rear=[c.BR])
    BAND = B.rear([(0, .688), (.318, .688, .004), (.318, .838, .004), (0, .838)])
    TAIL = B.rear([(.322, .688, .004), (.800, .688, .012), (.800, .838, .012), (.322, .838, .004)])
    FUEL = B.side([(1.560, .690, .008), (1.690, .690, .008), (1.690, .800, .008), (1.560, .800, .008)], 4, .02)
    # ── panels ──
    B.panel("body", c.WING)
    B.panel("body", c.DOORS[0].difference(c.door_handle("flap", .285, .455, .716, h=.017)))
    B.panel("body", c.QUART, holes=[TAIL, BAND], sym=False, flip=True)
    B.panel("body", c.QUART.difference(FUEL), holes=[TAIL, BAND], sym=False); B.panel("body", FUEL, sym=False)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD); BC.panel("body", c.LID); c.cowl()
    c.glasshouse(dlo=[(1.005, 1.60, .10), (.880, 1.885, .03)], pillars=[(.515, .055, .014, "Gloss")])
    for z, A, f, g in BOX:     # box arches
        q = BoxFlare(c, z, A, f, g); q.build("body", bolts=0); S.TRACK[z > 0] = q.track()
    print("  track", S.TRACK)
    # ── nose: lamps and grille in one slim strip ──
    nose(c, B, "part_bumperF_0")
    c.splitter("part_bumperF_0", B, inset=.08)
    c.intercooler(x=.37, y0=.235, y1=.405, z=-1.985, n=8)
    B.opening("body", GR, (0, 0, .060), "Gloss", "Grille", .99); c.blades("body", B, .410, 5.0, T, at=(.24, .50, .76))
    B.opening("body", HL, (-.02, 0, .075), "Gloss", "Gloss", .985, start=.004); B.lens("body", HL)
    sq = lambda a, b, y0, y1, r=.006: B.front([(a, y0, r), (b, y0, r), (b, y1, r), (a, y1, r)], 3)
    lo, hi = .5435, .604
    for a, b in ((.437, .572), (.588, .723)):                                       # two square lamps a side: chrome frame, lit block, dark eyelid
        o, i = sq(a, b, lo + .006, hi - .006), sq(a + .012, b - .012, lo + .016, hi - .024)
        c.light_bar("body", B, o.difference(i), "Chrome", back=.020, bevel=.003); c.light_bar("body", B, i, "HeadlightEmit", back=.026)
    am = rect(.890, 1.050, 5.16, 5.46); c.light_bar("body", B, am, "SignalEmit", back=.020)
    c.brow("body", B, .004, 1.060, T - .02, inner=.018, outer=1.0, t_len=.085)
    # ── tail: three stacked lines a side, plate between them ──
    B.opening("body", TAIL, (0, 0, -.050), "Gloss", "Gloss", .985, start=.004); B.lens("body", TAIL)
    for j, y in enumerate((.7145, .763, .8115)):
        bar = lambda a, b: B.rear([(a, y - .0115, .003), (b, y - .0115, .003), (b, y + .0115, .003), (a, y + .0115, .003)], 3)
        if j == 1:
            c.light_bar("body", B, bar(.352, .655), back=.014); c.light_bar("body", B, bar(.668, .776), "SignalEmit", back=.014)
        else:
            c.light_bar("body", B, bar(.352, .776), back=.014)
    c.plate_rear("body", B, BAND, .763, back=.020, mat="Gloss")
    rear_bumper(c, B, "part_bumperR_0")
    c.lights((.58, .575), (.57, .763))
    # ── furniture ──
    m, _ = hoop_wing(.655, 0, 1.030, 1.985, .135, .020, S.top, r=.035, tilt=6)
    c.G.add("part_spoiler_0", "Paint", m if (m.n[:, 1] * (m.v[:, 1] - 1.03)).sum() > 0 else m.flip())
    c.wipers(); c.mirrors((.905, .968, -.420), (.772, .900, -.455), kind="boxy", w=.190, h=.108)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.25, .835), seat=.24); c.linings()
    even_ao(c, [(z, f) for z, _, _, f in BOX] + [(S.ZF, (.500, .508, .432)), (S.ZR, (.514, .502, .452))])
    clean_ao(c)
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper); c.log("tuning parts")
    return c


def nose(c, k, node, mouth=(.228, .405, .418), side=(.452, .716, .395), frame="Trim", fogs=True, pitch=0, flat=-1.960):
    """three square letterboxes: mouth (low edge, half width, top), side openings (inner, outer, top) with square fog lamps"""
    y0, a, y1 = mouth; b, d, y2 = side
    M = k.front([(0, y0), (a, y0, .010), (a, y1, .010), (0, y1)]); D = k.front([(b, y0, .010), (d, y0 + .010, .010), (d, y2, .010), (b, y2, .010)])
    k.panel(node, c.BF, holes=[M, D])
    k.opening(node, M, (0, -.01, .15), frame, "Underbody", flat=flat)
    k.opening(node, D, (-.01, 0, .085), frame, "Grille", .90)
    if pitch:
        c.honeycomb(node, k, M, pitch)
    else:
        q = k.shell.inv([[.01, y0], [.01, y1]], "front")[:, 1]; c.blades(node, k, float(k.shell.inv([[a, .5 * (y0 + y1)]], "front")[0, 0]) + .002, q[0], q[1], at=(.27, .52, .77), mat="Gloss", h=.006)
    if fogs:
        o = lambda g: k.front([(b + .030 + g, y0 + .040 + g, .006), (d - .050 - g, y0 + .044 + g, .006), (d - .050 - g, y2 - .032 - g, .006), (b + .030 + g, y2 - .032 - g, .006)], 3)
        c.light_bar(node, k, o(0).difference(o(.012)), "Chrome", back=.030, bevel=.003); c.light_bar(node, k, o(.012), "HeadlightGlass", back=.034)
    c.plate_front(node, k, y=.470, h=.070)
    k.pad(node, k.side([(-1.880, .440, .004), (-1.765, .440, .004), (-1.765, .466, .004), (-1.880, .466, .004)], 3, .02), "SignalEmit")


def rear_bumper(c, k, node, wide=False, r=.046):
    """deep square bumper with a dark valance; two round tips side by side, on the right only"""
    U = c.UB; XE, YE = .520, .262
    top_ = .410 if wide else .375
    D = k.rear([(0, .18), (.690 if wide else .655, .18), (.665 if wide else .630, top_, .012), (0, top_)]).union(rect(U - .60, U, 0, 2.2)).intersection(rect(0, U, 0, 9))
    D = biggest(D)
    k.panel(node, c.BR.difference(D))
    w = r * 2 + .018
    E = k.rear([(XE - w, .12), (XE + w, .12), (XE + w, YE + r + .012, .030), (XE - w, YE + r + .012, .030)])
    a, b = E.bounds[0], E.bounds[2]; E = biggest(unary_union([E, rect(a, b, -1, 1.5)]).intersection(rect(0, U, 0, 9)))
    m = "Carbon" if wide else "Trim"
    k.panel(node, D, m, sym=False, flip=True); k.panel(node, D.difference(E.buffer(.003)), m, sym=False)
    z = float(k.zr([[XE, YE + .05]])[0]) + (.014 if wide else -.004)
    for dx in (-r - .006, r + .006):
        c.G.put(node, tip((XE + dx, YE, z), r, slash=.10), sym=False)
    if node.endswith("0"):
        c.G.full.empty("exhaust_L", (XE - r, YE, z + .02)); c.G.full.empty("exhaust_R", (XE + r, YE, z + .02))
        c.G.add("body", "Trim", box((.50, .262, 1.78), (.26, .15, .36), .05), sym=False)
    k.pad(node, k.rear([(.480, .487, .004), (.745, .487, .004), (.745, .512, .004), (.480, .512, .004)], 3, .02), "TailGlass")
    k.pad(node, k.rear([(0, .487), (.472, .487, .004), (.472, .512, .004), (0, .512)], 3, .02), "Trim")
