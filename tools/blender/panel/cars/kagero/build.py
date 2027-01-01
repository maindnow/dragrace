"""kagero: cut lines, panels, lamps, furniture"""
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
EX = (.405, .268, .050)


def build(parts="all"):
    c = PanelCar("kagero", S)
    B, BC = c.B, c.BC
    F, R = "part_bumperF_0", "part_bumperR_0"
    z = np.linspace(-.35, .80, 40)                  # mesh lines along the crisp edge of the door scoop
    for d in (.002, -.010, -.022):
        B.cut.feats.append(B.shell.inv(np.stack([z, .600 - .085 * np.clip(.75 - z, 0, 1.5) + d], 1), "side"))
    front = lambda x: 1.575 - .09 * x * x
    c.cut_lines(hood=dict(z0=-1.778, rear=lambda x: -.800 + .18 * x * x, t=5.0, low=[(0, 5.0)], xr=.680, cowl=.17), lid=dict(front=front, z1=1.915, t=6.60, xr=.602, shelf=.20), foot=dict(dlo_r=.98))
    c.doors(lambda y: -.610 + .05 * (y - .5), lambda y: .480 + .14 * (y - .5) - .03 * np.sin(np.clip((y - .25) / .6, 0, 1) * np.pi))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, rect(0, c.uh, 5.0, 7.5)], rear=[c.BR])
    BOOM = B.rear([(.215, .742, .012), (.545, .742, .03), (.580, .640, .018), (.690, .655, .025), (.690, .806, .045), (.215, .794, .012)], 6, .02)
    c.POP = lid_hole(c)
    B.panel("body", c.WING); B.panel("body", c.DOORS[0]); B.panel("body", c.QUART, holes=[BOOM])
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD, holes=[c.POP]); BC.opening("body", c.POP, (0, -.045, 0), "Gloss", "Underbody", .96); lids(c)
    BC.panel("body", c.LID)
    shelf(c, front, .602, .62, "Gloss")
    c.cowl(shelf="Gloss")
    visor(c, dlo=[(.86, 1.50, .32), (.60, 1.885, .04)], pillars=[(.470, .040, .020, "Gloss")])
    calm_glass(c)
    c.over_handle = B.over(B.side([(.300, .722, .008), (.405, .728, .008), (.405, .742, .006), (.300, .736, .006)], 3, .02), "Gloss")      # finger slot under the belt
    # ── nose ──
    nose(c, B, F)
    c.splitter(F, B)
    # ── tail: short bar that hooks down at the outer end ──
    B.opening("body", BOOM, (0, 0, -.050), "Gloss", "Gloss", .985, start=.004); B.lens("body", BOOM)
    c.light_bar("body", B, B.rear([(.235, .775, .004), (.600, .776, .03), (.632, .662, .006), (.668, .667, .006), (.668, .792, .035), (.235, .786, .004)], 6, .015), back=.012)
    c.light_bar("body", B, B.rear([(.240, .752, .004), (.430, .752, .004), (.430, .765, .004), (.240, .765, .004)], 3, .015), "SignalEmit", back=.014)
    c.light_bar("body", B, B.rear([(.452, .752, .004), (.560, .752, .004), (.556, .765, .004), (.452, .765, .004)], 3, .015), back=.014)
    rear(c, B, R)
    c.lights((.50, .600), (.60, .765))
    # ── furniture ──
    c.wipers(runs=((-.56, -.06, -.02), (-.02, .48, .52))); c.mirrors((.868, .930, -.400), (.735, .865, -.450), kind="bullet", w=.150, h=.108, d=.135)
    c.wheelhouses(xi=.46); c.floor(x=.75); c.cabin(dash=(-.32, .800), seat=.19, rear=None, floor=.145, scale=.86, half=.63); c.linings(z0=-.80, z1=.90)
    c.log("stock car")
    if parts != "none":
        tune(c); c.log("tuning parts")
    return c


def tune(c):
    tuning(c, nose, rear)


def nose(c, k, node, lvl=0):
    """mouth whose corners climb, slim light pills under the bumper edge, one slot each side"""
    a, y0, y1 = [(.330, .202, .345), (.370, .190, .352), (.440, .176, .366)][lvl]
    M = k.front([(0, y0), (a, y0 + .006, .05), (a + .100, y1 - .030, .025), (a - .050, y1, .05), (0, y1)], 6)
    D = k.front([(.590 + .03 * lvl, y0 + .030, .018), (.700 + .03 * lvl, y0 + .050, .025), (.735 + .015 * lvl, .335 + .015 * lvl, .025), (.640 + .02 * lvl, .345 + .015 * lvl, .02)], 5)
    P = k.front([(.455, .384, .014), (.715, .398, .014), (.720, .432, .014), (.460, .416, .014)], 5)
    k.panel(node, c.BF, holes=[M, D, P])
    k.opening(node, M, (0, 0, .14), "Gloss", "Underbody", .97, flat=-1.86)
    c.honeycomb(node, k, M, .060)
    k.opening(node, D, (-.02, 0, .09), "Gloss", "Grille", .84)
    k.opening(node, P, (0, 0, .028), "Gloss", "Gloss", .97, start=.004); k.lens(node, P)
    pill = lambda a_, b_, m: c.light_bar(node, k, k.front([(a_, .392 + (a_ - .455) * .054, .006), (b_, .392 + (b_ - .455) * .054, .006), (b_, .409 + (b_ - .455) * .054, .006), (a_, .409 + (a_ - .455) * .054, .006)], 4), m, back=.010)
    pill(.470, .625, "HeadlightEmit"); pill(.645, .705, "SignalEmit")
    if lvl:
        x1 = float(k.xy(M).bounds[2]) - .06
        for y in np.linspace(y0 + .04, y1 - .03, 5):
            c.G.add(node, "Chrome", box((x1 * .40, y, -1.885), (x1 * .80, .009, .030), 0))
    c.plate_front(node, k, y=.394, w=.30, h=.058)


def rear(c, k, node, tuned=False):
    U = c.UB; x, y, r = EX; r = .058 if tuned else r
    PLATE = k.rear([(0, .458), (.262, .458, .014), (.262, .576, .014), (0, .576)])
    top = .400 if tuned else .385; w = .640 if tuned else .610
    D = biggest(k.rear([(0, .19), (w + .05, .19), (w, top - .02, .05), (w - .16, top, .05), (.24, top - .045, .04), (0, top - .045)], 6).union(rect(U - .34, U, 0, 2.0)).intersection(rect(0, U, 0, 9)))
    E = k.rear([(x - r - .016, y - r - .012, .03), (x + r + .016, y - r - .012, .03), (x + r + .016, y + r + .014, .03), (x - r - .016, y + r + .014, .03)], 5)
    k.panel(node, c.BR.difference(D), holes=[PLATE])
    k.panel(node, D, "Carbon" if tuned else "Trim", holes=[E])
    k.opening(node, E, (0, 0, -.12), "Gloss", "Underbody", .96)
    c.plate_rear(node, k, PLATE, .517, w=.48, h=.102)
    c.exhausts(node, x, y, float(k.zr([[x, y]])[0]) + .018, r, slash=.12)
    if not tuned:
        c.G.add(node, "Trim", strakes((.09, .22), 1.66, 1.960, .125, top - .05, sweep=.06))
    k.pad(node, k.rear([(.540, .452, .007), (.655, .464, .007), (.655, .479, .007), (.540, .467, .007)], 3, .02), "TailGlass")
