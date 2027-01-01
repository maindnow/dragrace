"""gallowmane: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.cars.slagrunner.extra import *
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(ao_floor=[("body", "Gloss", .35), ("body", "Chrome", .35), ("body", "Grille", .30)] + [(f"part_bumperF_{i}", m, .35) for i in range(3) for m in ("Gloss", "Trim")])
T_TOP = 6.55


def build(parts="all"):
    c = PanelCar("gallowmane", S); polish(c)
    B, BC, C = c.B, c.BC, c.C
    F, R = "part_bumperF_0", "part_bumperR_0"
    c.cut_lines(hood=dict(z0=-2.20, rear=lambda x: -.640 + .15 * x * x, t=T_TOP, xr=.720, cowl=.15, low=[(0, 6.14), (.24, 6.14), (.36, 6.50), (.80, T_TOP)]), lid=dict(front=lambda x: 1.985 - .06 * x * x, z1=2.30, t=6.62, xr=.655, shelf=.14), foot=dict(dlo_r=.94))
    c.doors(lambda y: -.430 + .05 * (y - .5), lambda y: .640 + .14 * (y - .5))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    MOUTH = poly(rpoly([(0, 5.0), (.545, 5.0), (.580, 5.25, .05), (.490, 6.40, .04), (.36, 6.50), (.24, 6.14), (0, 6.14)], step=.03))
    FACE = biggest(rect(0, c.uh, 5.0, c.T_).difference(c.HOOD))                      # everything below the bonnet lip belongs to the nose panel
    c.side_panels(front=[c.BF], rear=[c.BR])
    XL, YL, RL = .712, .548, .070                                                     # single lamp in a tunnel
    a = np.linspace(0, 2 * np.pi, 49)[:-1]; q = np.stack([XL + (RL + .016) * np.cos(a), YL + (RL + .016) * np.sin(a)], 1)
    q[:, 1] = np.minimum(q[:, 1], YL + .040 + .32 * (q[:, 0] - XL))                    # the lid: upper edge cut off, falling towards the mouth
    LAMP = poly(B.shell.inv(q, "front"))
    for d in (-.004, .018, .037, .056, .075, .12):                                    # mesh lines along the step of the scoop
        y = np.linspace(.32, .80, 60); feats(c, "side", np.stack([shape.SCOOP[0] + d + shape.LEAN * (y - .5), y], 1))
    TAIL = B.rear([(0, .664), (.765, .668, .03), (.765, .800, .04), (0, .806)])
    z0, y0, y1 = shape.SCOOP
    LN = shape.LEAN; zs = lambda y, d: z0 + d + LN * (y - .5)
    SC = B.side([(zs(y0 + .02, -.004), y0 + .02, .012), (zs(y0 + .01, .068), y0 + .01, .012), (zs(y1, .074), y1, .020), (zs(y1 + .005, .002), y1 + .005, .012)], 4, .006)
    B.panel("body", c.WING.union(FACE).buffer(0), holes=[MOUTH, LAMP]); B.panel("body", c.DOORS[0].difference(c.door_handle("flush", .470, .620, .735, h=.022)))
    B.panel("body", c.QUART, holes=[TAIL, SC])
    B.opening("body", SC, (-.075, 0, .085), "Gloss", "Underbody", .86, start=.006)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD); BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(.775, 1.50, .25), (.70, 1.86, .04)])
    # sail panel: three slanted slots
    for i in range(3):
        q = [(float(c.cz(1.02 + .085 * i + d)), t) for d, t in ((.040, .95), (.072, .95), (.012, 1.72 - .10 * i), (-.020, 1.72 - .10 * i))]
        C.over(poly(q), "Gloss", .0012)
    # ── nose ──
    B.opening("body", MOUTH, (0, 0, .16), "Gloss", "Underbody", .93, flat=-2.02)
    c.honeycomb("body", B, MOUTH, .062, w=.0035, back=.075, depth=.014, mat="Gloss")
    for k in (.36,):                                                                  # one bright blade across the cave
        c.blades("body", B, .53, 5.0, 6.14, at=(k,), back=.050, mat="Chrome", h=.0075)
    B.opening("body", LAMP, (0, 0, .085), "Gloss", "Gloss", .96, start=.006, flat=True)
    zl = float(B.zf([[XL, YL]])[0]) + .052
    lamp(c, "body", B, XL, YL, RL - .004, z=zl)
    bumper(c, B, F)
    c.splitter(F, B, t=0)
    # ── tail ──
    B.opening("body", TAIL, (0, 0, -.045), "Gloss", "Gloss", .985, start=.004)
    tubes(c, B)
    rear(c, B, R)
    c.lights((XL, YL), (.64, .735))
    # ── furniture ──
    c.wipers(); c.mirrors((.905, 1.000, -.170), (.745, .935, -.215), kind="bullet", shell="Paint")
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.12, .880), seat=.34, floor=.15); c.linings(z1=.70)
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, bumper, rear)


def tubes(c, k, node="body"):
    """one big jet pipe a side and a thin line of light that joins them"""
    x, y, r = .640, .735, .057; z = float(k.zr([[x, y]])[0]) - .002; A = c.G.add; p = (x, y, z); ax = (0, 0, 1)
    R = lambda prof, n=36: facing(revolve(prof, n, axis=ax, center=p), (0, 0, 1))
    A(node, "Chrome", R([(r * 1.16, -.05), (r * 1.16, .006), (r * 1.10, .012), (r * 1.03, .008), (r * .95, -.030)]))
    A(node, "TailEmit", R([(r * 1.00, .002), (r * .78, -.008), (r * .76, -.022)]))
    A(node, "Gloss", R([(r * .77, -.018), (r * .40, -.020)]))
    A(node, "SignalEmit", R([(r * .41, -.030), (r * .38, -.010), (r * .2, -.004), (0, -.002)], 24))
    x = np.linspace(0, .545, 12); q = lambda h: np.stack([x, np.full(12, y + h)], 1); ut = lambda h: k.shell.inv(q(h), "rear")
    k.ribbon(node, ut(.0075), ut(-.0075), .014, "TailEmit")
    for h in (.0115, -.0095):
        k.ribbon(node, ut(h + .002), ut(h - .002), .011, "Chrome")


def bumper(c, k, node, jaw=0):
    """short chin under the mouth: brake ducts at the corners, slot in the middle"""
    a, h = [(.400, .300), (.480, .312), (.540, .322)][jaw]
    AIR = k.front([(0, .215), (a, .215, .02), (a - .050, h, .03), (0, h)])
    D = k.front([(.585 if jaw else .575, .212, .012), (.745, .226, .02), (.735, .322 + .012 * jaw, .03), (.545, .312 + .012 * jaw, .02)])
    k.panel(node, c.BF, holes=[AIR, D])
    k.opening(node, AIR, (0, 0, .11), "Trim", "Underbody", .96, flat=-2.0)
    k.opening(node, D, (-.03, 0, .10), "Trim", "Underbody", .90)
    if jaw == 2:
        c.honeycomb(node, k, AIR, .062)
    front_plate(c, node, k, .352, h=.070)
    if jaw < 2:
        k.pad(node, k.side([(-1.930, .455, .005), (-1.850, .455, .005), (-1.850, .475, .005), (-1.930, .475, .005)], 3, .02), "SignalEmit")


def rear(c, k, node, tuned=False):
    PL = k.rear([(0, .455), (.285, .455, .012), (.285, .583, .012), (0, .583)])
    top = .330 if not tuned else .415
    D = k.rear([(0, .20), (.62 if not tuned else .76, .20), (.56 if not tuned else .64, top, .04), (0, top)]).union(rect(c.UB - .30, c.UB, 0, 2.0)).intersection(rect(0, c.UB, 0, 9))
    D = biggest(D)
    k.panel(node, c.BR.difference(D), holes=[PL])
    k.opening(node, D, (0, 0, -.10), "Trim", "Trim", .98, start=.006, skip=lambda a, b: a[:, 1] + b[:, 1] < 1e-6)
    c.plate_rear(node, k, PL, .519)
    x, r = (.455, .056) if not tuned else (.500, .066)                                # one wide trumpet a side
    z = float(k.zr([[x, .36]])[0]) + .010
    trumpet(c, node, x, .262, z, r)
    for sx, n in ((-1, "L"), (1, "R")):
        c.G.full.empty(f"exhaust_{n}", (sx * x, .262, z + .02))
