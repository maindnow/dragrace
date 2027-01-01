"""slagrunner: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from .extra import *
from . import shape
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(ao_floor=[("body", "Gloss", .35), ("body", "Chrome", .35)] + [(f"part_bumperF_{i}", m, .35) for i in range(3) for m in ("Gloss", "Trim")])
T_TOP = 6.50                                        # bonnet edge = upper edge of the slot


def build(parts="all"):
    c = PanelCar("slagrunner", S); polish(c)
    B, BC = c.B, c.BC
    F, R = "part_bumperF_0", "part_bumperR_0"
    c.cut_lines(hood=dict(z0=-2.32, rear=lambda x: -.775 + .17 * x * x, t=T_TOP, xr=.740, cowl=.15), lid=dict(front=lambda x: 2.085 - .06 * x * x, z1=2.43, t=6.60, xr=.690, shelf=.16), foot=dict(dlo_r=1.28))
    c.doors(lambda y: -.565 + .04 * (y - .5), lambda y: .660 + .12 * (y - .5))
    UL = .965                                                                        # outer end of the slot
    SLOT = poly([(0, 5.0), (UL - .05, 5.0), (UL, 5.55), (UL - .03, T_TOP), (0, T_TOP)])
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, rect(0, c.uh, 5.0, c.T_), SLOT], rear=[c.BR])
    TAIL = B.rear([(0, .674), (.800, .680, .02), (.820, .860, .02), (0, .868)])
    GILL = [B.side([(z, .520 + d, .006), (z + .026, .520 + d, .006), (z + .082, .668, .006), (z + .056, .668, .006)], 3, .02) for z, d in ((-.985, .050), (-.915, .025), (-.845, 0))]      # three slashes behind the wheel
    B.panel("body", c.WING, holes=GILL); B.panel("body", c.DOORS[0])
    for g in GILL:
        B.opening("body", g, (-.03, 0, .020), "Gloss", "Underbody", .9, start=.008)
    B.panel("body", c.QUART, holes=[TAIL])
    B.panel("part_skirt_0", c.SILL, "Gloss")
    V = BC.top([(.452, -1.30, .008), (.520, -1.27, .008), (.560, -.93, .008), (.470, -.95, .008)], ur=(0, .85), tr=(7.9, 12.5))     # slots beside the raised centre
    c.VENT = V
    BC.panel("part_hood_0", c.HOOD, holes=[V]); BC.opening("part_hood_0", V, (0, -.030, .01), "Gloss", "Grille", .95)
    BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(1.02, 1.62, .25), (.90, 1.87, .03)], pillars=[(.675, .035, .015, "Gloss")])
    # ── nose ──
    Q = B.opening("body", SLOT, (-.02, 0, .095), "Gloss", "Grille", .96)
    c.blades("body", B, .505, 5.0, T_TOP, at=(.20, .40, .60, .80), back=.030, mat="Gloss", h=.0055)
    for x, y, r in ((.580, .516, .046), (.704, .526, .046)):
        lamp(c, "body", B, x, y, r, back=.050)
    u = np.linspace(.50, UL - .035, 24)
    eyelid(c, "body", B, u, lambda q: 5.78 + .52 * smooth(q, .52, .93), T_TOP, "Gloss")
    bumper(c, B, F)
    c.splitter(F, B, t=0)
    # ── tail ──
    B.opening("body", TAIL, (0, 0, -.050), "Gloss", "Gloss", .985, start=.004)
    claws(c, B)
    rear(c, B, R)
    c.lights((.645, .517), (.56, .765))
    # ── furniture ──
    c.door_handle("pull", .47, .62, .752); c.wipers(); c.mirrors((.920, 1.000, -.330), (.762, .935, -.370), kind="bullet", shell="Chrome")
    louvre_screen(c)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.25, .870), seat=.28, floor=.14); c.linings()
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, bumper, rear, claws)


def claws(c, k, node="body"):
    """five slashes, each one longer than the one before"""
    for i, a in enumerate((.300, .392, .486, .582, .680)):
        h0, h1 = .744 - .011 * i, .800 + .013 * i; l = .30 * (h1 - h0) / .10
        claw(c, node, k, [(a, h0), (a + .046, h0), (a + .046 + .13 * l, h1), (a + .13 * l, h1)], back=.0015, r=.004)


def bumper(c, k, node, jaw=0):
    """prow: broad low mouth whose corners climb outwards; jaw 1, 2 = tuned"""
    a, b, h = [(.610, .715, .372), (.650, .745, .385), (.700, .775, .412)][jaw]
    AIR = k.front([(0, .205), (a, .205, .02), (b, h, .03), (b - .13, h + .012, .03), (0, h - .008)])
    k.panel(node, c.BF, holes=[AIR])
    k.opening(node, AIR, (0, 0, .13), "Trim", "Underbody", .97, flat=-2.24)
    if jaw < 2:
        c.blades(node, k, .60, 1.95, 2.85, at=(.16, .44, .72), back=.030, h=.0055)
    else:
        c.honeycomb(node, k, AIR, .070)
    front_plate(c, node, k, .416 if jaw < 2 else .436)
    if jaw < 2:
        k.pad(node, k.side([(-2.080, .440, .005), (-1.985, .440, .005), (-1.985, .458, .005), (-2.080, .458, .005)], 3, .02), "SignalEmit")


EX = ((.455, .272), (.575, .276))


def rear(c, k, node, tuned=False, r=.040):
    PL = k.rear([(0, .470), (.285, .470, .012), (.285, .598, .012), (0, .598)])
    top = .360 if not tuned else .420
    D = k.rear([(0, .22), (.72 if not tuned else .80, .22), (.66, top, .03), (0, top)]).union(rect(c.UB - .40, c.UB, 0, 2.0)).intersection(rect(0, c.UB, 0, 9))
    D = biggest(D)
    k.panel(node, c.BR.difference(D), holes=[PL])
    k.opening(node, D, (0, 0, -.10), "Trim", "Trim", .98, start=.006, skip=lambda a, b: a[:, 1] + b[:, 1] < 1e-6)
    c.plate_rear(node, k, PL, .534)
    for i, (x, y) in enumerate(EX):
        z = float(k.zr([[x, .30]])[0])
        oval_tip(c, node, x, y + (.004 if tuned else 0), z - .002, r, squash=1.0, slash=.35, empties=i == 1)
    return D


def glass_y(c, x, z):
    """height of the rear screen above (x, z)"""
    t = np.linspace(.2, 2.3, 60); p = c.cab.raw(np.full(60, c.cab.U - max(x, .001)), t)
    return float(np.interp(-z, -p[:, 2], p[:, 1]))


def louvre_screen(c, n=6):
    """slats over the rear screen between two side rails"""
    ms = []
    for i in range(n):
        z = 1.20 + .142 * i; x = np.linspace(0, .485 - .020 * i, 9)
        a, b = (np.array([glass_y(c, q, z + d) for q in x]) for d in (0, .115)); P = lambda y, d: np.stack([x, y, np.full(9, z + d)], 1)
        ms.append(grid(np.stack([P(a + .008, 0), P(a + .017, .002), P(b + .036, .115), P(b + .029, .119), P(a + .008, .004)]), angle=30))
    for m in ms:
        c.G.add("body", "Gloss", m if m.n[np.abs(m.v[:, 1] - m.v[:, 1].max()) < .02, 1].sum() > 0 else m.flip())
    z = np.linspace(1.19, 2.03, 12); x = .492 - .020 * (z - 1.20) / .142
    y = np.array([glass_y(c, a, b) for a, b in zip(x, z)])
    for s in (0, .30):
        q = x if s == 0 else x * 0 + .17
        yy = y if s == 0 else np.array([glass_y(c, .17, b) for b in z])
        c.G.add("body", "Gloss", tube(np.stack([q, yy + .012, z], 1), .008, 6))
