"""coldharrow: tuning parts. Names in src/sim/styling.ts"""
import numpy as np
from panel.car import *
from panel.tuning import *


def tuning(c, nose, rear_bumper, bonnet, strip):
    S, B, BC, G = c.S, c.B, c.BC, c.G
    # ── front: street = deep square air dam; attack = box jaw, open face, flat carbon shovel on stays ──
    k = c.variant(push(c, lambda t, x: .020 * fade(t, 2.4, 3.4), down=lambda t, x: .050 * fade(t, .2, 2.9)))
    n = "part_bumperF_1"
    nose(c, k, n, y0=.180, y1=.404, half=.610)
    G.add(n, "Trim", edge_blade(k, 0, c.uF - .42, .034, th=.022))
    k = c.variant(push(c, lambda t, x: .078 * fade(t, 2.9, 4.5), down=lambda t, x: .040 * fade(t, .2, 2.8)))
    n = "part_bumperF_2"
    nose(c, k, n, y0=.188, y1=.412, half=.662, pitch=.074)
    G.add(n, "Carbon", edge_blade(k, 0, c.uF - .46, .105, th=.014, inset=.10, taper=.05))
    for x in (.20, .58):
        z = float(k.zf([[x, .24]])[0])
        G.add(n, "Chrome", tube([(x, .112, z - .080), (x - .008, .240, z + .010)], .0055, 7))
    # ── rear: carbon field over the full width, fat tips ──
    k = c.variant(push(c, lambda t, x: .036 * fade(t, 2.6, 4.4), down=lambda t, x: .018 * fade(t, .2, 2.8), end="rear"))
    n = "part_bumperR_1"
    rear_bumper(c, k, n, wide=True, r=.050)
    G.add(n, "Carbon", strakes((.120, .290, .460), 1.90, 2.370, .130, .400, th=.010, sweep=.050))
    # ── sills: square box sill with a rubber edge ──
    k = c.variant(push(c, lambda t, x: .044 * fade(t, 1.45, 1.98), down=lambda t, x: .030 * fade(t, .1, 1.0), end="side", ))
    n = "part_skirt_1"
    k.panel(n, c.SILL)
    a, b = float(c.uz(S.ZF + S.RA + .05)), float(c.uz(S.ZR - S.RA - .05))
    G.add(n, "Trim", edge_blade(k, a, b, .020, th=.020))
    # ── bonnets: square ram box on the bulge; carbon with a tall rear-facing cowl ──
    bonnet(c, "part_hood_1")
    sc = scoop(BC, -1.72, -.96, .262, .095, tail=.98, r=.016, lean=.012, ribs=2)
    G.put("part_hood_1", sc)
    NOSE = rect(0, 1, 5, 7.40)
    c.LINES["lip"] = np.array([[0, 7.40], [1, 7.40]])
    full, n = c.HOOD, "part_hood_2"
    c.HOOD = full.difference(NOSE); bonnet(c, n, "Carbon"); c.HOOD = full
    BC.panel(n, full.intersection(NOSE), "Gloss", seam=c.near("lip"))
    cowl_scoop(c, n, -1.95, -.800, .300, .115)
    # ── spoilers: square lip over the whole boot; flat pedestal wing; drag wing with tall plates ──
    ducktail(c, "part_spoiler_1", 2.090, lambda x: 2.296 - .012 * (x / .75) ** 2, .770, .062, over=.018, r=.05)
    wing(c, "part_spoiler_2", 2.060, 1.120, .775, .250, .700, attack=3, plate=(.010, .012), mat="Paint", stand="Paint", droop=0, sweep=0, th=.13, camber=.02)
    wing(c, "part_spoiler_3", 1.960, 1.330, .800, .360, .400, flap=.30, attack=12, plate=(.210, .060), mat="Gloss", plate_mat="Paint", stand="Gloss", droop=0, sweep=0, foot_z=2.10)
    # ── wide body ──
    flares(c, front=.046, rear=.054, offset=(.025, .033), W=.170, low=.72, band=.46)


def cowl_scoop(c, node, z0, z1, half, h, n=22, m=25):
    """wedge that rises from the nose and is open towards the windscreen"""
    y = c.S.top; w = np.linspace(0, 1, n); z = z0 + (z1 - z0) * w
    a = np.linspace(0, 1, m); W = half * (.72 + .28 * smooth(w, 0, 1)); H = h * smooth(w, -.15, 1.0) * np.clip(w * 6, 0, 1)
    X = np.where(a < .72, a / .72 * .86, .86 + .14 * np.sin(np.clip((a - .72) / .28, 0, 1) * np.pi / 2)); g = np.where(a < .72, 1.0, np.cos(np.clip((a - .72) / .28, 0, 1) * np.pi / 2) ** .55)
    P = np.stack([np.stack([X * W[i], y(X * W[i], np.full(m, z[i])) - .002 + (H[i] + .002) * g, np.full(m, z[i])], 1) for i in range(n)])
    s = grid(P, angle=40); s = s if s.n[:, 1].sum() > 0 else s.flip()
    c.G.add(node, "Gloss", s)
    o = P[-1]; i_ = o * [.965, 1, 1]; i_[:, 1] = np.maximum(y(i_[:, 0], i_[:, 2]) + .001, o[:, 1] - .010); bk = i_ - [0, 0, .12]
    c.G.add(node, "Gloss", facing(grid(np.stack([o, i_]), angle=60), (0, 0, 1)))
    d = grid(np.stack([i_, bk]), angle=50); d = d if d.n[:m // 2, 1].mean() < 0 else d.flip()
    fl = bk.copy(); fl[:, 1] = y(bk[:, 0], bk[:, 2])
    c.G.add(node, "Grille", join([d, facing(grid(np.stack([bk, fl]), angle=60), (0, 0, 1))]))


from panel.details import facing  # noqa: E402
