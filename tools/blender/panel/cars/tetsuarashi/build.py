"""tetsuarashi: cut lines, panels, lamps, furniture"""
import numpy as np
from panel.car import *
from panel.tuning import strakes
from . import shape
from .extra import clean_ao, two_tone, poly_tip, light_line, slats
from .tuning import tuning

S = shape.S
INSTALLED = True
FINISH = dict(limit=76300, ao_floor=[("body", "Chrome", .30), ("body", "Gloss", .30)] + [(f"part_bumperF_{i}", m, v) for i in range(3) for m, v in (("Gloss", .45), ("Trim", .25))])


def build(parts="all"):
    c = PanelCar("tetsuarashi", S)
    B, BC = c.B, c.BC
    # ── cut lines: the bonnet runs down to the jaw between the lamps ──
    c.cut_lines(hood=dict(z0=-2.085, rear=lambda x: -.795 + .17 * x * x, t=6.40, low=[(0, 5.0), (.470, 5.0), (.496, 5.46), (.800, 6.26)], xr=.775),
                lid=dict(front=lambda x: 1.965 - .07 * x * x, z1=2.20, t=6.55, xr=.735, shelf=.12), foot=dict(dlo_r=1.44))
    T = c.T_
    c.doors(lambda y: -.560 + .05 * (y - .5), lambda y: .640 + .12 * (y - .5) - .02 * np.sin(np.clip((y - .25) / .6, 0, 1) * np.pi))
    HL = poly(rpoly([(.470, 5.0), (.93, 5.0), (1.25, 5.82, .03), (1.430, 6.46, .01), (1.12, 6.44, .04), (c.uh, 6.40), (.80, 6.26), (.496, 5.46)], step=.03))
    c.BF, c.BR = rect(0, c.uF, 0, 5.0), rect(c.uR, c.UB, 0, 5.0)
    c.side_panels(front=[c.BF, HL], rear=[c.BR])
    BAND = B.rear([(0, .806), (.440, .796, .004), (.449, .930, .004), (0, .930)])
    TAIL = B.rear([(.446, .7958, .004), (.772, .756, .026), (.808, .905, .026), (.782, .958, .026), (.455, .930, .004)])
    VENT = B.side([(-.915, .470, .010), (-.800, .470, .010), (-.700, .712, .012), (-.880, .712, .020)], 5, .02)
    FUEL = B.side([(1.640, .750, .022), (1.780, .750, .022), (1.780, .860, .022), (1.640, .860, .022)], 5, .02)
    # ── panels ──
    B.panel("body", c.WING, holes=[VENT])
    B.opening("body", VENT, (-.055, 0, -.030), "Gloss", "Underbody", .92); slats(B, "body", VENT, 3, h=.7)
    B.panel("body", c.DOORS[0].difference(c.door_handle("flush", .385, .565, .760, h=.022)))
    B.panel("body", c.QUART, holes=[TAIL, BAND], sym=False, flip=True)
    B.panel("body", c.QUART.difference(FUEL), holes=[TAIL, BAND], sym=False); B.panel("body", FUEL, sym=False)
    B.panel("body", BAND, "Gloss", gap=.003, bevel=.001, flange=.004, skirt=0, depth=.004, open_=lambda a, b: np.ones(len(a), bool))
    B.panel("part_skirt_0", c.SILL)
    BC.panel("part_hood_0", c.HOOD); BC.panel("body", c.LID); c.cowl()
    fin = poly([(float(c.cz(.86)), 1.86), (float(c.cz(1.04)), 2.10), (c.UBL + .02, 2.10), (c.UBL + .02, -1), (float(c.cz(.86)), -1)])      # painted blade of the rear pillar
    with two_tone(c, rect(0, c.cab.U, -1, 4).difference(fin)):
        c.glasshouse(dlo=[(1.16, 1.52, .18), (.98, 1.885, .03)], pillars=[(.600, .046, .018, "Gloss")])
    # ── nose ──
    nose(c, B, "part_bumperF_0")
    c.splitter("part_bumperF_0", B)
    c.intercooler(x=.40, y0=.255, y1=.450, z=-2.165, n=8)
    B.opening("body", HL, (-.03, 0, .100), "Gloss", "Underbody", .985, start=.004)
    B.lens("body", HL)
    UP = lambda q: np.interp(q, [.496, .80, 1.12, 1.43], [5.46, 6.26, 6.40, 6.45])
    c.brow("body", B, .52, 1.36, UP, inner=.016, outer=.5, t_len=.060)
    for u, t in ((.640, 5.48), (.755, 5.60), (.870, 5.72)):                         # three small square-set projectors in a row
        p = B.shell.raw([u], [t])[0]; c.projector("body", B, p[0], p[1], r=.0125, back=.050, bezel=.9)
    u = np.linspace(.495, .965, 24); lo = np.interp(u, [.495, .965], [5.10, 5.16])   # lower blade that climbs along the lower edge to the tip
    row = lambda q, v: np.stack([q, v + 0 * q], 1)
    B.ribbon("body", row(u, lo), row(u, lo + .12), .012, "HeadlightEmit")
    u2 = np.linspace(.965, 1.335, 18); l2 = np.interp(u2, [.965, 1.25, 1.335], [5.16, 5.90, 6.20])
    B.ribbon("body", row(u2, l2), row(u2, l2 + np.linspace(.12, .08, 18)), .012, "HeadlightEmit")
    v = np.linspace(1.00, 1.20, 9); B.ribbon("body", row(v, np.interp(v, [1.0, 1.2], [5.56, 5.98])), row(v, np.interp(v, [1.0, 1.2], [5.67, 6.07])), .016, "SignalEmit")
    # ── tail: a bracket a side in a black mask ──
    B.opening("body", TAIL, (0, 0, -.060), "Gloss", "Gloss", .985, start=.004); B.lens("body", TAIL)
    br = lambda d, e=0: [(.500 + e, .806 + d - e * .12, .003), (.756 - d * .9, .776 + d, .014), (.786 - d * 1.15, .902, .012), (.766 - d, .938 - d, .012), (.500 + e, .917 - d + e * .08, .003)]
    o, i = B.rear(br(0)), B.rear(br(.019, -.05)); c.light_bar("body", B, o.difference(i), back=.012)
    c.light_bar("body", B, B.rear([(.540, .852, .003), (.700, .847, .003), (.704, .862, .003), (.540, .867, .003)]), "SignalEmit", back=.022)
    rear_bumper(c, B, "part_bumperR_0")
    c.lights((.66, .60), (.64, .86))
    # ── furniture ──
    c.wipers(); c.mirrors((.988, 1.000, -.380), (.806, .935, -.440), kind="aero", w=.20, h=.098)
    c.wheelhouses(); c.floor(); c.cabin(dash=(-.28, .868), seat=.28); c.linings()
    clean_ao(c)
    c.log("stock car")
    if parts != "none":
        tuning(c, nose, rear_bumper); c.log("tuning parts")
    return c


def nose(c, k, node, jaw=(.205, .440, .575, .545, .470), duct=(.640, .815), flat=-2.10, pitch=.066, marker=True, drl=True):
    """one six-sided jaw (low edge, its half width, widest half width, top edge, half width there), a slanted tusk duct at the corner with an upright light"""
    y0, a, b, y1, d = jaw; f, g = duct
    MOUTH = k.front([(0, y0), (a, y0, .02), (b, y0 + .42 * (y1 - y0), .03), (d, y1, .02), (0, y1)])
    DUCT = k.front([(f + .015, y0 + .030, .010), (g, y0 + .042, .020), (g - .008, y1 - .090, .02), (f + .100, y1 - .030, .010), (f + .060, y0 + .45 * (y1 - y0), .03)])
    k.panel(node, c.BF, holes=[MOUTH, DUCT])
    k.opening(node, MOUTH, (0, -.01, .16), "Gloss", "Underbody", flat=flat)
    c.honeycomb(node, k, MOUTH, pitch)
    k.opening(node, DUCT, (-.02, 0, .10), "Gloss", "Grille", .86)
    if drl:
        light_line(k, node, "front", [(g - .030, y0 + .075), (g - .034, y1 - .125)], .012, dep=.014)
    c.plate_front(node, k, y=.5 * y0 + .5 * y1 + .035)
    if marker:
        k.pad(node, k.side([(-1.945, .440, .006), (-1.850, .440, .006), (-1.850, .460, .006), (-1.945, .460, .006)], 3, .02), "SignalEmit")


def rear_bumper(c, k, node, wide=False):
    """plate recess, two wide angular tips, deep diffuser"""
    U = c.UB; XE, YE = .590, .372
    PLATE = k.rear([(0, .548), (.272, .548, .012), (.272, .674, .012), (0, .674)])
    w, h = (.090, .044) if wide else (.080, .038)
    E = k.rear([(XE - w - .030, .20), (XE + w + .012, .20), (XE + w + .016, YE + h + .016, .022), (XE - w - .012, YE + h + .016, .022)])
    a, b = E.bounds[0], E.bounds[2]
    EXH = biggest(unary_union([E, rect(a, b, -1, 1.2)]).intersection(rect(0, U, 0, 9)))
    D = k.rear([(0, .22), (.440, .22), (.395, .505 if wide else .490, .030), (0, .505 if wide else .490)]).union(rect(U - .40, U, 0, 2.2))
    if wide:
        D = D.union(rect(a - .02, U, 0, 2.2))
    DIFF = biggest(D.difference(EXH.buffer(.004)).intersection(rect(b - .001 if not wide else 0, U, 0, 9)))
    VENT = k.side([(2.060, .395, .010), (2.125, .410, .010), (2.150, .640, .010), (2.035, .640, .010)], 4, .03)
    k.panel(node, c.BR.difference(DIFF), holes=[PLATE, EXH, VENT])
    k.opening(node, VENT, (-.05, 0, .015), "Gloss", "Underbody", .90)
    k.panel(node, DIFF, "Carbon" if wide else "Trim")
    c.plate_rear(node, k, PLATE, .611)
    k.opening(node, EXH, (0, 0, -.16), "Underbody", None, start=.014, skip=lambda a_, b_: a_[:, 1] + b_[:, 1] < 1e-6)
    z = float(k.zr([[XE, YE + .05]])[0]) + (.010 if wide else -.012)
    c.G.put(node, poly_tip((XE, YE, z), [(-w - .012, -h), (w - .010, -h), (w + .004, h), (-w, h)], lean=.25, r=.014))
    if node.endswith("0"):
        for sx, n in ((-1, "L"), (1, "R")):
            c.G.full.empty(f"exhaust_{n}", (sx * XE, YE, z + .02))
        c.G.add("body", "Trim", box((XE - .02, .330, 1.95), (.22, .15, .34), .05))
        c.G.add(node, "Trim", strakes((.075, .195, .315), 1.95, 2.300, .150, .465, sweep=.07))
    k.pad(node, k.rear([(.560, .500, .006), (.740, .500, .006), (.740, .515, .006), (.560, .515, .006)], 3, .02), "TailGlass")
