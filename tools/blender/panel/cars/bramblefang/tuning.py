"""bramblefang: tuning parts"""
import numpy as np
from panel.car import *
from panel.tuning import *
from panel.cars.slagrunner.extra import *


def tuning(c, bumper, rear):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = black chin with end fins; attack = jaw and fangs pushed out, carbon shelf ──
    k = c.variant(push(c, lambda t, x: .022 * fade(t, 2.6, 4.6), down=lambda t, x: .016 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"; bumper(c, k, n, 1)
    G.add(n, "Gloss", edge_blade(k, 0, c.uF - .40, lambda w: .050 + .022 * smooth(w, .55, .85), th=.016))
    fence(G, n, k, c.uF - .52, .075, .15, .085, "Gloss")
    fang = lambda t, x: np.exp(-((x - .33) / .060) ** 2)
    k = c.variant(push(c, lambda t, x: (.056 + .040 * fang(t, x)) * fade(t, 2.8, 4.7), down=lambda t, x: .030 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"; bumper(c, k, n, 2)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .38, lambda w: .070 + .050 * smooth(w, .30, .75), th=.013, inset=.10))
    fence(G, n, k, c.uF - .50, .115, .22, .13, "Carbon")
    for y, z0, z1 in ((.262, -2.150, -1.880), (.350, -2.135, -1.900)):
        G.add(n, "Carbon", canard(k, y, z0, z1, .075, .070))
    # ── rear ──
    k = c.variant(push(c, lambda t, x: .034 * fade(t, 2.6, 4.6), down=lambda t, x: .016 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"; rear(c, k, n, True)
    G.add(n, "Carbon", strakes((.300, .405, .510), 1.78, 2.180, .115, .338, th=.009, sweep=.09))
    G.add(n, "Carbon", edge_blade(k, c.uR + .44, c.UB - .66, .046, th=.012, kick=lambda w: .035 * w))
    # ── sills: carbon blade with a fin in front of the rear wheel ──
    k = c.variant(push(c, lambda t, x: .036 * fade(t, 1.0, 1.95), down=lambda t, x: .020 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"; k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .05))
    G.add(n, "Carbon", edge_blade(k, a, b, lambda w: .046 + .030 * smooth(w, .6, .95), th=.011))
    u = b - .04; p = k.shell.raw(np.array([u]), np.array([0.]))[0]
    G.add(n, "Carbon", end_plate(p + [.062, -.008, .02], None, w=.26, h=.125))
    # ── bonnets: twin snorkels / carbon with one tall drag scoop ──
    n = "part_hood_1"; BC.panel(n, c.HOOD); snorkel(c, n, .235, -1.66, -.98, .105, .082, tail=.80, r=.026, ribs=0)
    n = "part_hood_2"; NOSE = rect(0, 1, 5, 7.30); c.LINES["lip"] = np.array([[0, 7.30], [1, 7.30]])
    BC.panel(n, c.HOOD.difference(NOSE), "Carbon", holes=[c.VENT], seam=c.near("lip")); BC.panel(n, c.HOOD.intersection(NOSE), "Gloss", seam=c.near("lip"))
    BC.opening(n, c.VENT, (0, -.035, .02), "Gloss", "Grille", .95)
    G.put(n, remap(scoop(BC, -1.50, -.80, .190, .150, tail=.80, r=.045, lean=-.03, ribs=2), Paint="Paint"), sym=False)
    # ── spoilers: sharp lip / low one-piece wing / biplane ──
    ducktail(c, "part_spoiler_1", 1.90, lambda x: 2.150 - .100 * (x / .65) ** 2, .670, .080, over=.050)
    pedestal_wing(c, "part_spoiler_2", 1.890, 1.105, .780, .285, .47, attack=9, sweep=.03, gull=.030, foot_z=1.97, lean=.03)
    biplane(c, "part_spoiler_3", 1.860, 1.170, 1.330, .790, .300, .40)
    flares(c, front=.045, rear=.055, offset=(.024, .034))


def fence(G, n, k, u, out, w, h, mat):
    p = k.shell.raw(np.array([u]), np.array([0.]))[0]; i = k.shell.inward(np.array([u]))[0]
    G.add(n, mat, end_plate(p + [-i[0] * out, -.014, -i[1] * out + .07], None, w=w, h=h))
