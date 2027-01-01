"""stormjaw: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *
from panel.cars.slagrunner.extra import *


def tuning(c, bumper, rear):
    from .build import hood
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = black bar and black chin; attack = no bar, underbite: jaw far forward with a carbon tray ──
    k = c.variant(push(c, lambda t, x: .020 * fade(t, 2.6, 4.4), down=lambda t, x: .012 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; bumper(c, k, n, 1)
    chin(c, n, k, c.uF - .40, .055, .070, mat="Gloss", fwd=.6)
    k = c.variant(push(c, lambda t, x: .085 * fade(t, 2.2, 4.6), down=lambda t, x: .030 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; bumper(c, k, n, 2)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .38, lambda w: .060 + .030 * smooth(w, .45, .85), th=.013, inset=.10))
    G.add(n, "Carbon", canard(k, .300, -2.060, -1.840, .070, .060))
    for x in (.215, .560):
        z = float(k.zf([[x, .19]])[0]); G.add(n, "TailGlass", tube([(x, .100, z - .050), (x, .212, z + .020)], .0065, 8))
    # ── rear ──
    k = c.variant(push(c, lambda t, x: .032 * fade(t, 2.6, 4.6), down=lambda t, x: .016 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear(c, k, n, True)
    G.add(n, "Carbon", strakes((.08, .200, .320), 1.90, 2.300, .116, .385, th=.009, sweep=.08))
    G.add(n, "Carbon", edge_blade(k, c.uR + .44, c.UB - .76, .044, th=.012, kick=lambda w: .028 * w))
    # ── sills: deep painted sill with a black step ──
    k = c.variant(push(c, lambda t, x: .040 * fade(t, .8, 1.95), down=lambda t, x: .024 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .05))
    G.add(n, "Gloss", edge_blade(k, a, b, lambda w: .034 + .034 * smooth(w, .0, .9), th=.014, taper=.06))
    # ── bonnets: scoop open to the windscreen / carbon with a tall drag scoop ──
    n = "part_hood_1"; hood(c, n)
    G.put(n, cowl_scoop(c, -.800, -1.80, .245, .080, tail=.45, lean=.02), sym=False)
    n = "part_hood_2"; hood(c, n, True)
    G.put(n, remap(scoop(BC, -1.62, -.84, .225, .165, tail=.86, r=.040, lean=.050, ribs=1), Paint="Gloss"), sym=False)
    # ── spoilers: kicked lip / low hoop on two pedestals / strut wing ──
    ducktail(c, "part_spoiler_1", 2.07, lambda x: 2.326 - .060 * (x / .7) ** 2, .690, .088, over=.035)
    pedestal_wing(c, "part_spoiler_2", 2.040, 1.120, .760, .240, .52, attack=10, sweep=.04, tipdrop=.030, mat="Paint", stand="Gloss", foot_z=2.11, lean=.02)
    drag_wing(c, "part_spoiler_3", 2.000, 1.400, .745, .320, .40, plate=(.08, .16), attack=10)
    flares(c, front=.045, rear=.055, offset=(.024, .034))
