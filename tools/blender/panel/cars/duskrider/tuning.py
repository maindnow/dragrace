"""duskrider: tuning parts. Names in src/sim/styling.ts"""
import numpy as np
from panel.car import *
from panel.details import tip
from panel.tuning import *


def tuning(c, nose, rear_bumper, bonnet, FUEL):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = long chin; attack = shovel jaw with big corner ducts, carbon blade swept up at the ends ──
    k = c.variant(push(c, lambda t, x: .050 * fade(t, 2.2, 4.4), down=lambda t, x: .028 * fade(t, .2, 2.8)))
    n = "part_bumperF_1"
    nose(c, k, n, y0=.200, y1=.412, half=.520, duct=(.640, .800), dy=(.215, .450))
    G.add(n, "Gloss", edge_blade(k, 0, c.uF - .42, lambda w: .046 + .044 * (1 - smooth(w, 0, .55)), th=.014))
    k = c.variant(push(c, lambda t, x: .088 * fade(t, 2.6, 4.9), down=lambda t, x: .034 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"
    nose(c, k, n, y0=.190, y1=.418, half=.500, lean=-.040, duct=(.590, .805), dy=(.200, .475), pitch=.064)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .40, lambda w: .070 + .050 * smooth(w, .3, .75), th=.013, inset=.10, kick=lambda w: .085 * smooth(w, .62, 1) ** 1.5))
    G.add(n, "Carbon", canard(k, .330, -2.170, -1.870, .075, .085))
    # ── rear: carbon field, big slash-cut tips, blade lip ──
    k = c.variant(push(c, lambda t, x: .038 * fade(t, 2.6, 4.6), down=lambda t, x: .020 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"
    rear_bumper(c, k, n, wide=True, r=.064)
    G.add(n, "Carbon", strakes((.060, .175, .290), 1.86, 2.290, .120, .450, th=.009, sweep=.140))
    # ── sills: side pipes in front of the rear wheels ──
    k = c.variant(push(c, lambda t, x: .030 * fade(t, 1.0, 1.95), down=lambda t, x: .014 * fade(t, .1, 1.0), end="side"))
    n = "part_skirt_1"
    k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .05))
    z = np.linspace(S.ZF + S.RA + .14, S.ZR - S.RA - .10, 14); u = c.uz(z)
    p = k.shell.raw(u, np.full(len(u), .45))
    for dy, dx in ((.0, .024),):
        q = p + np.array([dx, -.012 + dy, 0]); q[0] = q[1] + [-.07, 0, -.05]
        G.add(n, "Chrome", tube(q, .033, 12))
        e = q[-1]
        end = tip((0, 0, 0), .039, L=.10)
        for m_, me in end.items():
            G.add(n, m_, me.transform(np.eye(3), e + [0, 0, .045]))
    G.add(n, "Gloss", edge_blade(k, a, b, .018, th=.010))
    for i in (4, 8, 12):
        G.add(n, "Gloss", box(tuple(p[i] + [.018, -.012, 0]), (.060, .050, .020), .004))
    # ── bonnets: shaker intake standing through the bonnet; carbon with a long cowl scoop ──
    bonnet(c, "part_hood_1", vents=False)
    sc = scoop(BC, -1.50, -1.00, .205, .105, tail=.62, r=.050, lean=.045, ribs=1)
    G.put("part_hood_1", sc)
    x = np.linspace(0, .235, 12); zz = np.linspace(-1.56, -.95, 10)                          # black gap plate round the shaker
    y = lambda q: S.top(q[:, 0], q[:, 1])
    Q = np.array([[a_, b_] for a_ in x for b_ in zz]); m = grid(np.stack([Q[:, 0], y(Q) + .0015, Q[:, 1]], 1).reshape(12, 10, 3), angle=60)
    G.add("part_hood_1", "Trim", m if m.n[:, 1].mean() > 0 else m.flip())
    NOSE = rect(0, 1, 5, 7.40)
    c.LINES["lip"] = np.array([[0, 7.40], [1, 7.40]])
    full, n = c.HOOD, "part_hood_2"
    c.HOOD = full.difference(NOSE); bonnet(c, n, "Carbon"); c.HOOD = full
    BC.panel(n, full.intersection(NOSE), "Gloss", seam=c.near("lip"))
    sc = scoop(BC, -1.86, -.78, .165, .085, tail=1.30, r=.026, lean=.035, ribs=0)
    sc["Gloss"] = sc.pop("Paint"); G.put(n, sc)
    # ── spoilers: lip that follows the fastback; low three-post wing in body colour; tall carbon wing ──
    ducktail(c, "part_spoiler_1", 2.060, lambda x: 2.238 - .145 * (x / .66) ** 2, .655, .066, over=.050, r=.20)
    wing(c, "part_spoiler_2", 2.040, 1.085, .760, .215, .520, attack=10, plate=(.030, .006), mat="Paint", stand="Paint", droop=.050, sweep=.050, foot_z=2.145)
    wing(c, "part_spoiler_3", 2.010, 1.345, .840, .280, .330, flap=.36, attack=8, plate=(.110, .070), post="blade", stand="Carbon", foot_z=2.14, sweep=.0, droop=.0)
    # ── wide body ──
    flares(c, front=.046, rear=.054, offset=(.025, .033), W=.160, low=.50)
