"""slagrunner – ROUGH proof body: shows fastback, slot front with round lamps, slanted tail lamps, louvres. No tuning parts yet."""
from panel.car import *
from . import shape

S = shape.S


def build():
    c = PanelCar("slagrunner", S)
    B, BC = c.B, c.BC
    F, R = "part_bumperF_0", "part_bumperR_0"
    c.cut_lines(hood=dict(z0=-2.30, rear=lambda x: -.775 + .17 * x * x, t=6.50, xr=.750, cowl=.15), lid=dict(front=lambda x: 2.075 - .06 * x * x, z1=2.42, t=6.55, xr=.690, shelf=.16), foot=dict(dlo_r=1.28))
    c.doors(lambda y: -.565 + .04 * (y - .5), lambda y: .640 + .10 * (y - .5))
    SLOT = rect(0, .985, 5.0, 6.42)
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, rect(0, c.uh, 5.0, c.T_), SLOT], rear=[c.BR])
    TL = [B.rear([(a, .672, .012), (a + .125, .672, .012), (a + .150, .806, .012), (a + .025, .806, .012)]) for a in (.330, .485, .640)]
    for q in (c.WING, c.DOORS[0]):
        B.panel("body", q)
    B.panel("body", c.QUART, holes=TL)
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD); BC.panel("body", c.LID)
    c.cowl()
    c.glasshouse(dlo=[(1.02, 1.62, .25), (.90, 1.87, .03)], pillars=[(.655, .035, .015, "Gloss")])
    # nose: one slot across the car with two small round lamps a side, low mouth, blade
    AIR = B.front([(0, .222), (.56, .222, .025), (.50, .372, .03), (0, .372)])
    B.panel(F, c.BF, holes=[AIR])
    B.opening(F, AIR, (0, 0, .11), "Trim", "Grille", .95); c.blades(F, B, .46, 2.3, 2.9, at=(.3, .7), mat="Trim")
    B.panel("body", rect(0, c.uh, 6.42, c.T_))
    B.opening("body", SLOT, (-.01, 0, .085), "Gloss", "Grille", .97)
    c.blades("body", B, .50, 5.0, 6.42, at=(.2, .4, .6, .8), mat="Trim")
    for x in (.600, .722):
        c.round_lamp("body", B, x, .532, .043, back=.058)
    c.brow("body", B, .02, .96, 6.36)
    c.splitter(F, B)
    # tail
    for a, q in zip((.330, .485, .640), TL):
        B.opening("body", q, (0, 0, -.045), "Gloss", "Gloss", .98, start=.004); B.lens("body", q)
        c.light_bar("body", B, B.rear([(a + .016, .688, .008), (a + .112, .688, .008), (a + .134, .790, .008), (a + .038, .790, .008)]), back=.018)
    PL = B.rear([(0, .440), (.285, .440, .012), (.285, .568, .012), (0, .568)])
    DIF = B.rear([(0, .20), (.44, .20), (.40, .375, .03), (0, .375)]).union(rect(c.UB - .30, c.UB, 0, 2.2)).intersection(rect(0, c.UB, 0, 9))
    B.panel(R, c.BR.difference(DIF), holes=[PL]); B.panel(R, biggest(DIF), "Trim")
    c.plate_rear(R, B, PL, .504)
    c.exhausts(R, .52, .225, 2.40, .044)
    c.lights((.66, .532), (.56, .74))
    # furniture
    c.door_handle("pull", .45, .60, .742); c.wipers(); c.mirrors((.930, 1.010, -.330), (.775, .945, -.360), kind="bullet", shell="Chrome")
    for i in range(6):                                                    # louvres over the rear screen
        z = 1.20 + .140 * i; x = np.linspace(0, .50 - .022 * i, 9); w = c.cab
        u = lambda z_: np.stack([x, np.full(9, z_)], 1)
        y = lambda z_: np.array([glass_y(c, a, z_) for a in x])
        a, b = y(z), y(z + .11)
        c.G.add("body", "Gloss", grid(np.stack([np.stack([x, a + h, np.full(9, z + d)], 1) for h, d in ((.014, 0), (.024, .003))] + [np.stack([x, b + h, np.full(9, z + d)], 1) for h, d in ((.034, .11), (.026, .113))]), angle=30))
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.25, .880), seat=.28); c.linings()
    return c


def glass_y(c, x, z):
    """height of the rear screen above (x, z)"""
    t = np.linspace(.2, 2.3, 60); p = c.cab.raw(np.full(60, c.cab.U - max(x, .001)), t)
    return float(np.interp(-z, -p[:, 2], p[:, 1]))
