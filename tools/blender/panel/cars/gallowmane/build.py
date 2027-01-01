"""gallowmane: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.cars.slagrunner.extra import *
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = False
FINISH = dict(ao_floor=[("body", "Gloss", .35), ("body", "Chrome", .35), ("body", "Grille", .30)] + [(f"part_bumperF_{i}", m, .35) for i in range(3) for m in ("Gloss", "Trim")])
T_TOP = 6.55


def build(parts="all"):
    c = PanelCar("gallowmane", S)
    B, BC, C = c.B, c.BC, c.C
    F, R = "part_bumperF_0", "part_bumperR_0"
    c.cut_lines(hood=dict(z0=-2.20, rear=lambda x: -.640 + .15 * x * x, t=T_TOP, xr=.720, cowl=.15, low=[(0, 6.14), (.24, 6.14), (.36, 6.50), (.80, T_TOP)]), lid=dict(front=lambda x: 1.985 - .06 * x * x, z1=2.30, t=6.62, xr=.655, shelf=.14), foot=dict(dlo_r=.94))
    c.doors(lambda y: -.430 + .05 * (y - .5), lambda y: .640 + .14 * (y - .5))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    MOUTH = poly(rpoly([(0, 5.0), (.560, 5.0), (.600, 5.25, .05), (.500, 6.40, .04), (.36, 6.50), (.24, 6.14), (0, 6.14)], step=.03))
    FACE = biggest(rect(0, c.uh, 5.0, c.T_).difference(c.HOOD))                      # everything below the bonnet lip belongs to the nose panel
    c.side_panels(front=[c.BF], rear=[c.BR])
    XL, YL, RL = .712, .548, .072                                                     # single lamp in a tunnel
    a = np.linspace(0, 2 * np.pi, 33)[:-1]
    LAMP = poly(B.shell.inv(np.stack([XL + (RL + .016) * np.cos(a), YL + (RL + .016) * np.sin(a)], 1), "front"))
    TAIL = B.rear([(0, .664), (.765, .668, .03), (.765, .800, .04), (0, .806)])
    z0, y0, y1 = shape.SCOOP
    SC = B.side([(z0 - .035, y0 + .035, .012), (z0 + .018, y0 + .020, .012), (z0 + .062, y1 - .030, .02), (z0 + .010, y1 - .018, .012)], 4, .02)
    B.panel("body", c.WING.union(FACE).buffer(0), holes=[MOUTH, LAMP]); B.panel("body", c.DOORS[0].difference(c.door_handle("flush", .470, .620, .735, h=.022)))
    B.panel("body", c.QUART, holes=[TAIL, SC])
    B.opening("body", SC, (-.02, 0, .13), "Gloss", "Underbody", .82)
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
    c.lights((XL, YL), (.60, .735))
    # ── furniture ──
    c.wipers(); c.mirrors((.905, 1.000, -.170), (.745, .935, -.215), kind="bullet", shell="Paint")
    side_pipe(c)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.12, .880), seat=.34, floor=.15); c.linings()
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, bumper, rear)


def tubes(c, k, node="body"):
    """two round lamps a side like jet pipes: big one outside, small one inside"""
    for x, y, r in ((.640, .735, .054), (.505, .735, .037)):
        z = float(k.zr([[x, y]])[0]) - .004; A = c.G.add; p = (x, y, z)
        A(node, "Chrome", facing(revolve([(r * 1.16, -.05), (r * 1.16, .004), (r * 1.10, .010), (r * 1.02, .006), (r * .92, -.030)], 30, axis=(0, 0, 1), center=p), (0, 0, 1)))
        A(node, "TailEmit", facing(revolve([(r * .99, .001), (r * .74, -.010), (r * .72, -.022)], 30, axis=(0, 0, 1), center=p), (0, 0, 1)))
        A(node, "Gloss", facing(revolve([(r * .73, -.018), (r * .46, -.020)], 30, axis=(0, 0, 1), center=p), (0, 0, 1)))
        A(node, "TailEmit" if r > .04 else "SignalEmit", facing(revolve([(r * .47, -.030), (r * .44, -.012), (r * .25, -.005), (0, -.003)], 24, axis=(0, 0, 1), center=p), (0, 0, 1)))


def bumper(c, k, node, jaw=0):
    """short chin under the mouth: brake ducts at the corners, slot in the middle"""
    a, h = [(.400, .300), (.480, .312), (.540, .322)][jaw]
    AIR = k.front([(0, .215), (a, .215, .02), (a - .050, h, .03), (0, h)])
    D = k.front([(.585 if jaw else .575, .212, .012), (.745, .226, .02), (.735, .322 + .012 * jaw, .03), (.545, .312 + .012 * jaw, .02)])
    k.panel(node, c.BF, holes=[AIR, D])
    k.opening(node, AIR, (0, 0, .11), "Gloss", "Underbody", .96, flat=-2.0)
    k.opening(node, D, (-.03, 0, .10), "Gloss", "Grille", .86)
    if jaw == 2:
        c.honeycomb(node, k, AIR, .062)
    front_plate(c, node, k, .352, h=.070)
    if jaw < 2:
        k.pad(node, k.side([(-1.930, .455, .005), (-1.850, .455, .005), (-1.850, .475, .005), (-1.930, .475, .005)], 3, .02), "SignalEmit")


def rear(c, k, node, tuned=False):
    PL = k.rear([(0, .455), (.285, .455, .012), (.285, .583, .012), (0, .583)])
    top = .330 if not tuned else .415
    D = k.rear([(0, .20), (.56 if not tuned else .76, .20), (.46 if not tuned else .62, top, .04), (0, top)]).union(rect(c.UB - .30, c.UB, 0, 2.0)).intersection(rect(0, c.UB, 0, 9))
    D = biggest(D)
    k.panel(node, c.BR.difference(D), holes=[PL])
    k.opening(node, D, (0, 0, -.10), "Trim", "Trim", .98, start=.006, skip=lambda a, b: a[:, 1] + b[:, 1] < 1e-6)
    c.plate_rear(node, k, PL, .519)


def side_pipe(c, node="body"):
    """short trumpets that come out of the sill in front of the rear wheel"""
    S = c.S; z = S.ZR - S.RA - .050; x = float(c.body.raw(c.uz(np.array([z])), np.array([1.6]))[0, 0]); G = c.G
    d = unit(np.array([.55, .0, .84]))
    for i, dz in enumerate((0, -.150)):
        p = np.array([x + .020, .168, z + dz]); q = p - d * .20 - [0, .004, 0]
        G.add(node, "Chrome", revolve([(.030, 0), (.031, .10), (.036, .185), (.039, .204), (.036, .206), (.032, .180), (.026, .10)], 20, axis=tuple(d), center=tuple(q), angle=50))
        G.add(node, "Underbody", facing(revolve([(.030, .150), (0, .150)], 16, axis=tuple(d), center=tuple(q)), d))
    for sx, n in ((-1, "L"), (1, "R")):
        G.full.empty(f"exhaust_{n}", (sx * (x + .03), .17, z + .02))
