"""gravelhorn: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *
from panel.cars.slagrunner.extra import *


def tuning(c, bumper, rear):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = tall air dam; attack = shovel: jaw pushed out with one toothed mouth, carbon shelf on stays ──
    k = c.variant(push(c, lambda t, x: .022 * fade(t, 2.6, 4.6), down=lambda t, x: .010 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; bumper(c, k, n, 1)
    chin(c, n, k, c.uF - .42, .035, .085, mat="Gloss")
    k = c.variant(push(c, lambda t, x: .072 * fade(t, 2.9, 4.8), down=lambda t, x: .030 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; bumper(c, k, n, 2)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .40, lambda w: .095 - .025 * smooth(w, .7, .95), th=.014, inset=.10))
    for x in (.20, .58):
        z = float(k.zf([[x, .19]])[0]); G.add(n, "Chrome", tube([(x, .108, z - .065), (x, .218, z + .020)], .0065, 8))
    for x in (.46,):                                                                    # tow eye
        z = float(k.zf([[x, .375]])[0]); G.add(n, "TailEmit" if False else "Chrome", tube([(x, .352, z + .02), (x, .352, z - .035), (x, .366, z - .050), (x, .380, z - .035), (x, .380, z + .02)], .0075, 8))
    # ── rear ──
    k = c.variant(push(c, lambda t, x: .034 * fade(t, 2.6, 4.6), down=lambda t, x: .016 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear(c, k, n, True)
    G.add(n, "Carbon", strakes((.07, .190, .310), 2.28, 2.700, .118, .395, th=.010, sweep=.10))
    G.add(n, "Carbon", edge_blade(k, c.uR + .46, c.UB - .78, .046, th=.013, kick=lambda w: .020 * w))
    # ── sills: straight black running board on three brackets ──
    k = c.variant(push(c, lambda t, x: .026 * fade(t, 1.0, 1.95), down=lambda t, x: .020 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL, "Gloss")
    a, b = float(c.uz(S.ZF + S.RA + .06)), float(c.uz(S.ZR - S.RA - .05))
    G.add(n, "Carbon", edge_blade(k, a, b, .078, th=.016, taper=.05))
    for w in (.12, .5, .88):
        p = k.shell.raw(np.array([a + (b - a) * w]), np.array([.05]))[0]; G.add(n, "Chrome", tube([(p[0] + .060, p[1] - .004, p[2]), (p[0] - .008, p[1] + .075, p[2])], .006, 7))
    # ── bonnets: wide black box scoop / carbon with the blower through it ──
    n = "part_hood_1"; BC.panel(n, c.HOOD, holes=[c.VENT]); BC.opening(n, c.VENT, (0, -.045, .03), "Gloss", "Grille", .95)
    G.put(n, remap(scoop(BC, -1.78, -.88, .330, .088, tail=.98, r=.040, lean=.055, ribs=3), Paint="Gloss"), sym=False)
    n = "part_hood_2"; NOSE = rect(0, 1, 5, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    V = blower(c, n, -1.36)
    BC.panel(n, c.HOOD.difference(NOSE), "Carbon", holes=[V, c.VENT], seam=c.near("lip")); BC.panel(n, c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    BC.opening(n, c.VENT, (0, -.045, .03), "Gloss", "Grille", .95)
    # ── spoilers: square lip / arched wing whose tips come down / blade between two tall fins ──
    ducktail(c, "part_spoiler_1", 2.50, lambda x: 2.742 - .050 * (x / .7) ** 2, .705, .070, over=.020, r=.04)
    pedestal_wing(c, "part_spoiler_2", 2.430, 1.150, .830, .270, .40, attack=8, sweep=.02, gull=.020, tipdrop=.105, mat="Gloss", stand="Gloss", foot_z=2.50, lean=-.04)
    drag_wing(c, "part_spoiler_3", 2.360, 1.290, .810, .400, .42, plate=(.13, .20), attack=9)
    flares(c, front=.045, rear=.055, offset=(.024, .034))
