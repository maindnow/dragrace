"""gravelhorn: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.details import loop3, sweep, bars
from panel.cars.slagrunner.extra import *
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(ao_floor=[("body", "Gloss", .40), ("body", "Chrome", .40)] + [(f"part_bumperF_{i}", m, .35) for i in range(3) for m in ("Gloss", "Trim")])
T_TOP = 6.60
RIM = [(-.002, -.010), (-.007, .004), (-.006, .018), (.000, .027), (.009, .036), (.012, .034)]       # bright inner edge of both loops: draws them even on black paint
ZG = 1.640                                          # foot of the sunken rear screen


def build(parts="all"):
    c = PanelCar("gravelhorn", S); polish(c)
    B, BC = c.B, c.BC
    F, R = "part_bumperF_0", "part_bumperR_0"
    c.cut_lines(hood=dict(z0=-2.40, rear=lambda x: -.825 + .15 * x * x, t=T_TOP, xr=.745, cowl=.15), lid=dict(front=lambda x: 2.215 - .03 * x * x, z1=2.63, t=6.60, xr=.700, shelf=.66), foot=dict(dlo_r=1.12))
    c.doors(lambda y: -.610 + .03 * (y - .5), lambda y: .700 + .09 * (y - .5))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    FACE = rect(0, c.uh, 5.0, c.T_)
    c.side_panels(front=[c.BF], rear=[c.BR])
    CAVE = B.front([(0, .440), (.690, .440, .06), (.838, .548, .05), (.790, .652, .05), (0, .652)])
    TAIL = B.rear([(0, .652), (.735, .652, .05), (.825, .735, .05), (.780, .838, .05), (0, .838)])
    VENT = [B.side([(-.935 + d, y, .006), (-.700 + d, y + .004, .006), (-.690 + d, y + .024, .006), (-.925 + d, y + .020, .006)], 3, .02) for d, y in ((0, .640), (.020, .684))]
    B.panel("body", c.WING.union(FACE).buffer(0), holes=[CAVE, *VENT]); B.panel("body", c.DOORS[0])
    for v in VENT:
        B.opening("body", v, (-.030, 0, .020), "Gloss", "Underbody", .9, start=.006)
    B.panel("body", c.QUART, holes=[TAIL])
    B.panel("part_skirt_0", c.SILL, "Gloss")
    V = BC.top([(0, -2.105), (.225, -2.090, .012), (.250, -2.020, .012), (0, -2.035)], ur=(0, .85), tr=(7.9, 12.5)); c.VENT = V       # slot across the bonnet
    BC.panel("part_hood_0", c.HOOD, holes=[V]); BC.opening("part_hood_0", V, (0, -.045, .03), "Gloss", "Grille", .95)
    BC.panel("body", c.LID); c.cowl()
    buttress(c, dlo=[(.885, 1.50, .22), (.800, 1.875, .03)])
    # ── nose: loop round a cave with four lamps and upright teeth ──
    B.opening("body", CAVE, (0, 0, .150), "Gloss", "Underbody", .96, flat=-2.30)
    loop(c, "body", B, CAVE, [(.000, -.030), (.000, .022), (.007, .034), (.026, .038), (.038, .028), (.042, .010), (.043, -.006)], "Paint")
    loop(c, "body", B, CAVE, RIM, "Chrome")
    for x, r in ((.700, .064), (.548, .064)):
        lamp(c, "body", B, x, .548, r, back=.040)
    xs = np.linspace(.0, .455, 12); zf = lambda q: B.zf(q) + .050
    c.G.add("body", "Gloss", bars([((x, .436), (x, .656)) for x in xs[1:]], zf, .009, .035)); c.G.add("body", "Gloss", bars([((0, .436), (0, .656))], zf, .009, .035), sym=False)
    c.G.add("body", "Chrome", bars([((a, .548), (b, .548)) for a, b in zip(xs[:-1], xs[1:])], lambda q: zf(q) - .010, .010, .014))
    bumper(c, B, F); c.splitter(F, B, t=0)
    # ── tail: the same loop, three stacked lines of light ──
    B.opening("body", TAIL, (0, 0, -.055), "Gloss", "Gloss", .985, start=.004)
    loop(c, "body", B, TAIL, [(.000, -.030), (.000, .012), (.006, .020), (.020, .023), (.030, .016), (.033, .004), (.034, -.005)], "Paint")
    loop(c, "body", B, TAIL, RIM, "Chrome")
    for y, a, b in ((.682, .170, .740), (.743, .130, .790), (.804, .170, .765)):
        Q = B.rear([(a + .010, y - .0135, .003), (b - .014, y - .0135, .003), (b, y + .0135, .003), (a, y + .0135, .003)], 3, .03)
        B.opening("body", Q, (0, 0, -.040), "Gloss", None, 1.0, start=.006); c.light_bar("body", B, Q, back=.005, bevel=.003)
    rear(c, B, R)
    c.lights((.625, .548), (.56, .743))
    # ── furniture ──
    c.door_handle("pull", .490, .650, .765); c.wipers(); c.mirrors((.945, 1.020, -.395), (.775, .945, -.425), kind="boxy", w=.170, h=.092, d=.080)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.28, .890), seat=.28, floor=.17); c.linings()
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, bumper, rear)


def loop(c, node, skin, region, prof, mat):
    """frame round an opening that crosses the centre line: profile [(outwards, off the skin)]"""
    P, L = loop3(skin.cut, region, 0); N = skin.cut.frame(L)[3]
    m = P[:, 0] > 1e-6; i0 = np.flatnonzero(m & ~np.roll(m, 1))[0]; k = (np.arange(len(P) + 0) + i0) % len(P); n = m.sum(); k = k[:n]
    idx = np.r_[k[0] - 1, k, (k[-1] + 1) % len(P)]; p, up = P[idx].copy(), N[idx].copy(); p[0, 0] = p[-1, 0] = 0; up[0, 0] = up[-1, 0] = 0
    for _ in range(3):
        up[1:-1] = unit(up[:-2] + 2 * up[1:-1] + up[2:])
    t = unit(np.gradient(p, axis=0)); t[0] = t[-1] = 0; t[0, 0], t[-1, 0] = np.sign(t[1, 0]), np.sign(t[-2, 0]); up = unit(up - t * (up * t).sum(1)[:, None]); sd = np.cross(t, up)
    ce = p.mean(0); ce[0] = 0
    if ((p - ce) * sd).sum() < 0:
        sd = -sd
    q = np.asarray(prof, float); G = p[:, None] + q[None, :, :1] * sd[:, None] + q[None, :, 1:] * up[:, None]; G[0, :, 0] = G[-1, :, 0] = 0
    g = grid(G, angle=35); c.G.add(node, mat, g if (g.n * np.repeat(up, 1, 0).mean(0)).sum() > 0 else g.flip())


def buttress(c, **k):
    """glass house whose rear pane is left out; instead an upright screen stands between the two sail panels"""
    S, G, cab = c.S, c.G, c.cab; orig = c.glaze
    c.glaze = lambda skin, region, *a, **q: None if skin is c.C and region.centroid.x > c.UBL - .02 else orig(skin, region, *a, **q)
    c.glasshouse(**k); c.glaze = orig
    U, UBL = cab.U, c.UBL
    t = np.linspace(1.90, .05, 40); e = cab.raw(np.full(40, UBL), t); yd = S.top(e[:, 0], e[:, 2])                # edge of the sail panel, boot below it
    e = e[e[:, 1] > yd + .001]; yd = S.top(e[:, 0], e[:, 2])
    low = np.stack([e[:, 0] - .012, yd - .006, e[:, 2]], 1)
    W = np.stack([e * (1 - w) + low * w for w in np.linspace(0, 1, 5)], 1)
    g = facing(grid(W, angle=60), (-1, 0, 0)); G.add("body", "Paint", g)
    G.add("body", "Interior", Mesh(g.v + [.006, 0, 0], g.f, g.n).flip())
    xe = lambda z: np.interp(z, e[:, 2], e[:, 0])
    z = np.linspace(1.42, 2.225, 30); X = np.linspace(.50, .80, 9)                                                    # paint under the joint beside the sail foot
    G.add("body", "Paint", facing(grid(np.stack([np.stack([np.full(30, x), S.top(np.full(30, x), z) - .0045, z], 1) for x in X], 1), angle=180), (0, 1, 0)))
    # screen: from the rear edge of the roof down to the boot
    u = np.linspace(U, UBL, 17); tp = cab.raw(u, np.full(17, 1.90)); tp[0, 0] = 0; tp[:, 1] += .004
    w = tp[:, 0] / tp[-1, 0]; zb = ZG - .05 * w * w; xb = w * (xe(ZG - .05) - .004); bt = np.stack([xb, S.top(xb, zb) - .004, zb], 1)
    f = np.array([0, .015, .06, .1, .3, .5, .7, .9, .94, .985, 1.0])
    P = np.stack([tp * (1 - a) + bt * a + np.array([0, .0, .016 * 4 * a * (1 - a)]) for a in f], 1)               # slight crown
    n = np.array([0, .5, 1.0])
    for q, mat in ((P[:, :3], "Gloss"), (P[:-1, 2:9], "Glass"), (P[:, 8:], "Gloss")):                                # dark edge, pane, dark edge
        G.add("body", mat, facing(grid(q, angle=180), n))
    G.add("body", "Gloss", facing(grid(P[-2:, 2:9] + [0, .0006, .0006], angle=180), n))


def bumper(c, k, node, jaw=0):
    """low chin with two long slots, plate between them"""
    a, h = [(.640, .305), (.690, .322), (.735, .340)][jaw]
    x0 = .205 if jaw < 2 else 0
    AIR = k.front([(x0, .212, .012 if x0 else 0), (a, .216, .03), (a + .030, h, .04), (x0 + (.0 if jaw == 2 else -.030), h + .004, .012 if x0 else 0)])
    k.panel(node, c.BF, holes=[AIR])
    k.opening(node, AIR, (0, 0, .12), "Trim", "Underbody", .96, flat=-2.25)
    if jaw == 2:
        xs = np.linspace(0, .70, 15); c.G.add(node, "Gloss", bars([((x, .205), (x, h + .01)) for x in xs[1:]], lambda q: k.zf(q) + .045, .009, .03)); c.G.add(node, "Gloss", bars([((0, .205), (0, h + .01))], lambda q: k.zf(q) + .045, .009, .03), sym=False)
    else:
        u = np.linspace(.24, a - .01, 9)
        for y in (.245, .278):
            p = np.stack([u, np.full(9, y), k.zf(np.stack([u, np.full(9, y)], 1)) + .030], 1)
            c.G.add(node, "Gloss", facing(sweep(p, [(.030, .003), (.004, .0055), (0, .0025), (0, -.0025), (.004, -.0055), (.030, -.003)], np.tile([0, 1., 0], (9, 1)), angle=50), (0, 0, -1)))
    front_plate(c, node, k, .318 if jaw < 2 else .366, h=.070)
    if jaw < 2:
        k.pad(node, k.side([(-2.190, .435, .005), (-2.070, .435, .005), (-2.070, .455, .005), (-2.190, .455, .005)], 3, .02), "SignalEmit")


def rear(c, k, node, tuned=False):
    PL = k.rear([(0, .440), (.285, .440, .012), (.285, .568, .012), (0, .568)])
    top = .330 if not tuned else .400
    D = biggest(k.rear([(0, .20), (.690, .20), (.650, top, .03), (0, top)]).union(rect(c.UB - .30, c.UB, 0, 2.0)).intersection(rect(0, c.UB, 0, 9)))
    k.panel(node, c.BR.difference(D), holes=[PL])
    k.opening(node, D, (0, 0, -.11), "Trim", "Trim", .98, start=.006, skip=lambda a, b: a[:, 1] + b[:, 1] < 1e-6)
    c.plate_rear(node, k, PL, .504)
    z = float(k.zr([[.52, .36]])[0])
    oval_tip(c, node, .520, .262, z + .006, .084 if tuned else .072, squash=.56, slash=.10, L=.20)
