"""Pieces shared by the classic long-bonnet cars (slagrunner, gallowmane, bramblefang, gravelhorn, stormjaw)"""
import numpy as np
from neon.mesh import Mesh, join, unit
from neon.prims import grid, loft, airfoil, extrude, revolve, disc_fan, box, tube
from panel.surf import smooth
from panel.sheet import rpoly, orient
from panel.details import facing, rect_sec, tip


def slab(pts, z, normal=(0, 0, -1), th=.010, seg=3):
    """flat plate from an outline in the front view; z: number or f(x, y) of its face, th towards the other side"""
    q = rpoly(pts, seg, .05); f = (lambda p: np.array([z(a, b) for a, b in p], float)) if callable(z) else (lambda p: np.full(len(p), float(z)))
    P = np.concatenate([q, f(q)[:, None]], 1); n = np.asarray(normal, float)
    face = facing(disc_fan(P), n)
    side = grid(np.stack([P, P - n * th]), close_v=True, angle=30)
    c = P.mean(0); v = side.v - c; v[:, 2] = 0
    return join([face, side if (side.n * v).sum() > 0 else side.flip()])


def eyelid(c, node, skin, u, t_low, t_up, mat="Paint", dep=.004, lip=.035):
    """slanted lid over the lamps: closes the opening from the upper edge t_up down to t_low(u), its edge runs inwards by lip"""
    lo = np.array([t_low(q) for q in u]); up = np.full(len(u), float(t_up)) if not callable(t_up) else np.array([t_up(q) for q in u])
    rows = []
    for w in np.linspace(0, 1, 4):
        P, _, _, N = skin.cut.frame(np.stack([u, up + (lo - up) * w], 1)); rows.append(P - N * dep)
    inn = rows[-1] - N * lip
    g = grid(np.stack(rows + [rows[-1] - N * .002 + [0, -.0015, 0], inn], 1), angle=40)
    c.G.add(node, mat, facing(g, -np.asarray([0, 0, 1.0]) if skin.shell.inward(np.array([u.mean()]))[0, 1] > 0 else (0, 0, 1)))


def claw(c, node, skin, quad, back=.012, mat="TailEmit", frame="Chrome", r=.006, w=.006):
    """slanted lamp with a thin bright frame; quad in the rear view"""
    R = skin.rear([(a, b, r) for a, b in quad], 3, .03)
    skin.opening(node, R, (0, 0, -.030), frame, None, 1.0, start=.0035)
    c.light_bar(node, skin, skin.cut.inset(R, .002), mat, back=back)
    return R


def pedestal_wing(c, node, z, y, half, chord, foot, attack=6, sweep=.06, gull=0.0, mat="Paint", stand="Paint", foot_z=None, foot_w=.20, lean=.05, tipdrop=.0, th=.11, n=8):
    """one-piece wing of the muscle era: broad blade on two streamlined pedestals, tips may drop. gull: rise in the middle"""
    A = c.G.add; x = np.r_[np.linspace(0, half * .84, 9), np.linspace(half * .84, half, 6)[1:]]
    q = airfoil(chord, th, .05, n); a = np.radians(attack); ca, sa = np.cos(a), np.sin(a)
    zz, yy = q[:, 0] * ca - q[:, 1] * sa, q[:, 0] * sa + q[:, 1] * ca
    S = []
    for v in x:
        w = v / half; d = tipdrop * smooth(w, .84, 1.0) ** 1.2; k = 1 - .25 * smooth(w, .86, 1)
        S.append(np.stack([np.full(len(q), v), y + yy * k + gull * (1 - w * w) - d, z + zz * k + sweep * w * w + chord * (1 - k) * .6], 1))
    m = loft(S, cap=False, angle=40); ce = np.array([0, y, z + chord / 2])
    A(node, mat, m if ((m.v - ce) * m.n * [0, 1, .2]).sum() > 0 else m.flip())
    e = S[-1]; A(node, mat, facing(disc_fan(e), (1, 0, 0)))
    f = foot_z if foot_z is not None else z + chord * .35
    sec = airfoil(1.0, .16, 0, 7); sec = sec - [.5, 0]; rows = []
    wy = y + gull * (1 - (foot / half) ** 2)
    for w in np.linspace(0, 1, 6):
        l = foot_w * (1 - w) + chord * .62 * w; z0 = f * (1 - w) + (z + chord * .46) * w; xx = foot - lean * w
        yb = c.S.top(np.full(len(sec), xx), z0 + sec[:, 0] * l) - .004; yt = wy + (sec[:, 0] + .5) * l * sa * 1.0 + chord * .03
        rows.append(np.stack([xx + sec[:, 1] * l * (.95 if w < 1 else .9), yb * (1 - w) + yt * w, z0 + sec[:, 0] * l], 1))
    m = loft(rows, cap=False, angle=50); cx = np.concatenate(rows).mean(0)
    A(node, stand, m if ((m.v - cx) * m.n * [1, 0, 1]).sum() > 0 else m.flip())


def chin(c, node, skin, u1, out, drop, mat="Trim", n=41, fwd=.35):
    """chin spoiler: a wall that hangs below the bumper and leans forward, pulled in to nothing at its end"""
    u = np.linspace(0, u1, n); w = np.linspace(0, 1, n); p = skin.shell.raw(u, np.zeros(n)); i = skin.shell.inward(u)
    o = np.stack([-i[:, 0], 0 * u, -i[:, 1]], 1); k = np.sqrt(np.clip((1 - w) / .22, 0, 1))[:, None]; dn = np.array([0, -1.0, 0])
    R = [p - o * .020 + [0, .004, 0], p - o * .004 + [0, .004, 0], p + o * out * .25 * k + dn * drop * .45 * k, p + o * out * k + dn * drop * k, p + o * (out * k - .004) + dn * (drop * k + .005), p + o * (out * k - .012) + dn * (drop * k + .003), p + o * (out * .25 * k - .012) + dn * drop * .45 * k, p - o * .030 + [0, .002, 0]]
    P = np.stack(R, 1); P[0, :, 0] = 0
    m = grid(P, angle=40); f = (m.v[:, None] - 0)
    q = np.cross(P[1:, 3] - P[:-1, 3], P[:-1, 2] - P[:-1, 3]); s = (q * o[:-1]).sum()
    idx = np.abs(m.v[:, 2] - m.v[:, 2].min()).argmin()
    c.G.add(node, mat, m if m.n[idx, 2] < 0 else m.flip())


def oval_tip(c, node, x, y, z, r=.05, squash=.62, L=.17, slash=.25, empties=True):
    """flat oval tail pipe"""
    c.exhausts(node, x, y, z, r, empties=empties, squash=squash, slash=slash, L=L)


# ── bonnet parts ─────────────────────────────────────────────────────────────
def ground(f):
    """stand-in for a Skin: scoop() only asks for the height of the bonnet"""
    from types import SimpleNamespace as N
    return N(car=N(S=N(top=f)))


def remap(d, **m):
    """materials of a part renamed: remap(scoop(...), Paint="Gloss")"""
    out = {}
    for k, v in d.items():
        out.setdefault(m.get(k, k), []).extend(v if isinstance(v, list) else [v])
    return {k: join(v) for k, v in out.items()}


def zflip(d):
    return {k: Mesh(m.v * [1, 1, -1], m.f[:, ::-1], m.n * [1, 1, -1]) for k, m in d.items()}


def cowl_scoop(c, z_mouth, z_run, half, h, **k):
    """scoop that is open towards the windscreen"""
    from panel.tuning import scoop
    return zflip(scoop(ground(lambda x, z: c.S.top(x, -np.asarray(z))), -z_mouth, -z_run, half, h, **k))


def shaker(c, node, z0, z1, half, h, sink=.045, gap=.022, mat="Gloss", **k):
    """scoop that sits on the engine and comes through a hole in the bonnet -> the hole"""
    from panel.tuning import scoop
    V = c.BC.top([(0, z0 - gap), (half + gap, z0 - gap, .05), (half * .80 + gap, z1 + gap, .05), (0, z1 + gap)], ur=(0, .85), tr=(7.9, 12.5))
    c.BC.opening(node, V, (0, -sink * 1.5, 0), "Gloss", "Underbody", 1.0)
    c.G.put(node, remap(scoop(ground(lambda x, z: c.S.top(x, z) - sink), z0, z1, half, h + sink, **k), Paint=mat))
    return V


def blower(c, node, zc, half=.155, length=.46, top=.20, mat="Chrome"):
    """roots blower with a three-hole injector hat standing in a hole of the bonnet -> the hole"""
    from panel.tuning import scoop
    z0, z1 = zc - length / 2, zc + length / 2
    V = c.BC.top([(0, z0 - .03), (half + .035, z0 - .03, .04), (half + .035, z1 + .03, .04), (0, z1 + .03)], ur=(0, .85), tr=(7.9, 12.5))
    c.BC.opening(node, V, (0, -.07, 0), "Gloss", "Underbody", 1.0)
    A = c.G.add; y = float(c.S.top(np.array([0.]), np.array([zc]))[0])
    A(node, mat, box((half * .5, y + .010, zc), (half, .13, length), .012))
    for z in np.linspace(z0 + .03, z1 - .03, 8):                                  # ribs of the case
        A(node, mat, box((half * .5 + .006, y + .012, z), (half + .014, .118, .013), .003))
    A(node, "Gloss", box((half * .46, y + .088, zc - .01), (half * .92, .026, length * .92), .006))
    hz, hb = z0 + .02, y + .100                                                    # injector hat: wedge that opens to the front
    a = np.array([[hz, hb], [hz + .035, hb + top * .62], [hz + .18, hb + top * .60], [z1 - .03, hb + .035], [z1 - .03, hb]])
    A(node, "Gloss", extrude(a, 0, half * .96, "zy"))
    A(node, "Underbody", facing(box((half * .47, hb + top * .31, hz + .008), (half * .86, top * .50, .020), .004), (0, 0, -1)))
    for x in (0, half * .62):
        A(node, mat, revolve([(.030, -.014), (.036, -.016), (.038, -.010), (.034, 0)], 18, axis=(0, 0, 1), center=(x, hb + top * .32, hz + .002 + top * .05)), sym=x > 0)
        A(node, "Chrome", box((x, hb + top * .32, hz - .002), (.055, .006, .004), 0), sym=x > 0)
    A(node, "Trim", box((half * .32, y - .01, z0 - .022), (half * .5, .11, .030), .008))          # belt
    return V


def drag_wing(c, node, z, y, half, chord, foot, plate=(.06, .17), mat="Carbon", attack=10, struts=True, plate_mat="Paint"):
    """tall wing of the strip: deep blade between two fins, upright struts with a diagonal brace"""
    A = c.G.add; q = airfoil(chord, .09, .07, 9); a = np.radians(attack); ca, sa = np.cos(a), np.sin(a)
    zz, yy = q[:, 0] * ca - q[:, 1] * sa, q[:, 0] * sa + q[:, 1] * ca
    S = [np.stack([np.full(len(q), v), y + yy, z + zz], 1) for v in np.linspace(0, half, 6)]
    m = loft(S, cap=False, angle=40); ce = np.array([0, y + .03, z + chord / 2])
    A(node, mat, m if ((m.v - ce) * m.n * [0, 1, .2]).sum() > 0 else m.flip())
    A(node, "Gloss", box((half / 2, y + chord * sa + .012, z + chord * ca - .004), (half, .026, .006), .001))       # gurney flap
    lo, hi = plate
    p = rpoly([(z - .05, y - lo * .3, .02), (z + chord * .35, y - lo, .03), (z + chord + .03, y - lo, .02), (z + chord + .05, y + hi, .03), (z + chord * .55, y + hi, .05)], 4, 1.0)
    A(node, plate_mat, extrude(p, half - .002, half + .007, "zy"))
    b = lambda zz_: float(c.S.top(np.array([foot]), np.array([zz_]))[0]) - .006
    f0, f1 = z + chord * .12, z + chord * .78
    yw = lambda zz_: y + (zz_ - z) * np.tan(a) - .004
    for zz_ in (f0, f1):
        A(node, "Chrome", tube([(foot, b(zz_), zz_), (foot, yw(zz_), zz_)], .0095, 8))
        A(node, "Gloss", revolve([(.026, 0), (.024, .008), (.012, .012), (0, .012)], 12, axis=(0, 1, 0), center=(foot, b(zz_) + .004, zz_)))
    A(node, "Chrome", tube([(foot, b(f1) + .01, f1), (foot, yw(f0) - .03, f0)], .0065, 7))
    A(node, "Chrome", tube([(foot, yw(f0) * .5 + b(f0) * .5, f0), (0, yw(f0) - .012, f0 + .01)], .0060, 7))


# ── lamps, plate ─────────────────────────────────────────────────────────────
def lamp(c, node, skin, x, y, r, back=.05, halo=True, z=None, bezel="Chrome", amber=False):
    """round lamp with a lit ring at its rim, readable from far away; z: fixed depth instead of `back` behind the skin"""
    from neon.car import bowl, dome
    p = np.array([x, y, z if z is not None else float(skin.zf([[x, y]])[0]) + back]); A = c.G.add; ax = (0, 0, 1)
    A(node, "Chrome", bowl(p, r, r * .55, (0, 0, -1), 24, .2))
    A(node, "SignalEmit" if amber else "HeadlightEmit", dome(p + [0, 0, r * .36], r * .44, r * .34, (0, 0, -1), 14, 3, .01))
    if halo:
        A(node, "HeadlightEmit", facing(revolve([(r * .97, .002), (r * .96, -.002), (r * .84, .001), (r * .83, .006)], 28, axis=ax, center=p), (0, 0, -1)))
    A(node, bezel, revolve([(r * 1.14, .030), (r * 1.14, -.004), (r * 1.08, -.009), (r * .99, -.003), (r * .97, .004)], 28, axis=ax, center=p))
    A(node, "HeadlightGlass", dome(p, r * .98, r * .16, (0, 0, -1), 18, 2, .0))


def front_plate(c, node, skin, y, w=.34, h=.072, fwd=.006):
    """front plate that clears a pointed nose everywhere (the kit only looks at four corners)"""
    from neon.parts import plate
    z = min(skin.zf([[x, y + d] for x in np.linspace(0, w / 2, 4) for d in np.linspace(-h / 2, h / 2, 5)])) - fwd
    for k, m in plate((0, 0, 0), 0, w, h).items():
        c.G.add(node, k, m.transform(np.diag([-1., 1, -1]), (0, y, z)), sym=False)
