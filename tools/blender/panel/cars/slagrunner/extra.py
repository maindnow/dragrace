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
    c.G.put(node, remap(scoop(ground(lambda x, z: c.S.top(x, z) - sink), z0, z1, half, h + sink, **k), Paint=mat), sym=False)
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
    A(node, "Chrome", bowl(p, r, r * .55, (0, 0, -1), 30, .2))
    A(node, "SignalEmit" if amber else "HeadlightEmit", dome(p + [0, 0, r * .36], r * .44, r * .34, (0, 0, -1), 14, 3, .01))
    if halo:
        A(node, "HeadlightEmit", facing(revolve([(r * .97, .002), (r * .96, -.002), (r * .84, .001), (r * .83, .006)], 36, axis=ax, center=p), (0, 0, -1)))
    A(node, bezel, revolve([(r * 1.14, .030), (r * 1.14, -.004), (r * 1.08, -.009), (r * .99, -.003), (r * .97, .004)], 36, axis=ax, center=p))
    A(node, "HeadlightGlass", dome(p, r * .98, r * .16, (0, 0, -1), 26, 2, .0))


def front_plate(c, node, skin, y, w=.34, h=.072, fwd=.006):
    """front plate that clears a pointed nose everywhere (the kit only looks at four corners)"""
    from neon.parts import plate
    z = min(skin.zf([[x, y + d] for x in np.linspace(0, w / 2, 4) for d in np.linspace(-h / 2, h / 2, 5)])) - fwd
    for k, m in plate((0, 0, 0), 0, w, h).items():
        c.G.add(node, k, m.transform(np.diag([-1., 1, -1]), (0, y, z)), sym=False)


def feats(c, kind, pts):
    """mesh line along a run of points in a projection; stops at the crease rows like the kit's own lines"""
    q = c.body.inv(pts, kind); z = (np.min(np.abs(q[:, 1][:, None] - np.arange(1, 8)), 1) < .13) | ((q[:, 1] > 4) & (q[:, 1] < 5))
    for i in np.split(np.arange(len(q)), np.flatnonzero(np.diff(z.astype(int))) + 1):
        if len(i) > 3 and not z[i[0]]:
            c.B.cut.feats.append(q[i])


def stacks(c, node, zc, half=.100, pitch=.115, h=.165, r=.040):
    """eight open intake trumpets standing in a hole of the bonnet -> the hole"""
    V = c.BC.top([(0, zc - 2.15 * pitch), (half + r + .025, zc - 2.15 * pitch, .04), (half + r + .025, zc + 2.15 * pitch, .04), (0, zc + 2.15 * pitch)], ur=(0, .85), tr=(7.9, 12.5))
    c.BC.opening(node, V, (0, -.07, 0), "Gloss", "Underbody", 1.0); A = c.G.add
    for i in range(4):
        z = zc + (i - 1.5) * pitch; x = half; y = float(c.S.top(np.array([x]), np.array([z]))[0]); ax = unit(np.array([.16, 1.0, 0])); p = (x - .01, y - .050, z); H = h + .050
        A(node, "Chrome", revolve([(r * .62, 0), (r * .64, H * .55), (r * .76, H * .84), (r * .97, H * .97), (r, H), (r * .94, H + .002), (r * .72, H * .90), (r * .58, H * .70)], 20, axis=tuple(ax), center=p, angle=50))
        A(node, "Underbody", facing(revolve([(r * .60, H * .72), (0, H * .72)], 14, axis=tuple(ax), center=p), (0, 1, 0)))
    y = float(c.S.top(np.array([0.]), np.array([zc]))[0])
    A(node, "Gloss", box((half * .8, y - .020, zc), (half * 1.6 + .02, .035, 4 * pitch), .008)); A(node, "Chrome", tube([(.012, y + .01, zc - 1.9 * pitch), (.012, y + .01, zc + 1.9 * pitch)], .009, 7))
    return V


def side_pipes(c, node, z0, z1, x, y, r=.036, n=1, cover=True):
    """long pipe along the sill with a slotted heat shield; ends in a trumpet that turns outwards"""
    P = [(x - .22, y + .045, z0 - .05), (x - .05, y + .012, z0 + .01), (x, y, z0 + .12), (x, y, z1 - .16), (x + .010, y, z1 - .08), (x + .045, y - .002, z1)]
    from panel.kit import bez
    p = np.array(P); w = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=1)].cumsum(); q = np.stack([np.interp(np.linspace(0, w[-1], 24), w, p[:, i]) for i in range(3)], 1)
    q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    c.G.add(node, "Chrome", tube([tuple(a) for a in q], r, 14, cap=False))
    e = unit(q[-1] - q[-2])
    c.G.add(node, "Chrome", revolve([(r, -.01), (r * 1.12, .020), (r * 1.20, .034), (r * 1.10, .036), (r * .95, .010)], 20, axis=tuple(e), center=tuple(q[-1]), angle=50))
    c.G.add(node, "Underbody", facing(revolve([(r * .99, .002), (0, .002)], 16, axis=tuple(e), center=tuple(q[-1])), e))
    if cover:
        a = np.radians(np.linspace(-62, 74, 7)); R = r + .010; zz = np.linspace(z0 + .14, z1 - .22, 2)
        G = np.stack([np.stack([x + R * np.cos(a), y + R * np.sin(a), np.full(7, z)], 1) for z in zz]); m = grid(G, angle=50)
        c.G.add(node, "Gloss", m if m.n[:, 0].sum() > 0 else m.flip())
        for z in np.arange(zz[0] + .07, zz[1] - .03, .085):                        # bright slots
            b = np.radians(np.linspace(-20, 42, 5)); G = np.stack([np.stack([x + (R + .0012) * np.cos(b), y + (R + .0012) * np.sin(b), np.full(5, z + d)], 1) for d in (0, .018)]); m = grid(G, angle=50)
            c.G.add(node, "Chrome", m if m.n[:, 0].sum() > 0 else m.flip())


def snorkel(c, node, x0, z0, z1, half, h, mat="Paint", **k):
    """scoop beside the centre line, one on each side"""
    from panel.tuning import scoop
    d = scoop(ground(lambda x, z: c.S.top(np.asarray(x) + x0, z)), z0, z1, half, h, **k)
    c.G.put(node, remap({q: Mesh(m.v + [x0, 0, 0], m.f, m.n) for q, m in d.items()}, Paint=mat))


def trumpet(c, node, x, y, z, r=.05, L=.20):
    """wide flared pipe that faces straight back"""
    c.G.add(node, "Chrome", revolve([(r * .72, -L), (r * .74, -.07), (r * .86, -.025), (r, 0), (r * .98, .004), (r * .92, .002), (r * .80, -.022), (r * .68, -.06)], 28, axis=(0, 0, 1), center=(x, y, z), angle=50))
    c.G.add(node, "Underbody", facing(revolve([(r * .70, -.055), (0, -.055)], 18, axis=(0, 0, 1), center=(x, y, z)), (0, 0, 1)))


def biplane(c, node, z, y0, y1, half, chord, foot, mat="Carbon", plate_mat="Paint"):
    """two wings one above the other between tall plates"""
    A = c.G.add
    for y, ch, dz, at in ((y0, chord, 0, 6), (y1, chord * .72, .085, 14)):
        q = airfoil(ch, .10, .07, 8); a = np.radians(at); zz, yy = q[:, 0] * np.cos(a) - q[:, 1] * np.sin(a), q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)
        m = loft([np.stack([np.full(len(q), v), y + yy, z + dz + zz], 1) for v in np.linspace(0, half, 6)], cap=False, angle=40); ce = np.array([0, y + .02, z + dz + ch / 2])
        A(node, mat, m if ((m.v - ce) * m.n * [0, 1, .2]).sum() > 0 else m.flip())
    p = rpoly([(z - .03, y0 - .055, .02), (z + chord + .02, y0 - .045, .02), (z + chord + .075, y1 + .09, .03), (z + .10, y1 + .06, .05), (z - .05, y0 + .03, .03)], 4, 1.0)
    A(node, plate_mat, extrude(p, half - .002, half + .008, "zy"))
    b = lambda q_: float(c.S.top(np.array([foot]), np.array([q_]))[0]) - .006
    f0, f1 = z + chord * .10, z + chord * .80
    q = np.array([[f0 - .06, b(f0 - .06)], [f1 + .02, b(f1 + .02)], [f1, y0 + .012], [f0 + .03, y0 + .002]])
    A(node, "Gloss", extrude(q, foot - .007, foot + .007, "zy"))


def polish(c):
    """call right after PanelCar(): calm side glass for this car"""
    glaze = c.glaze

    def calm_glaze(skin, region, frit=.022, **k):
        if frit:
            return glaze(skin, region, frit, **k)
        add = c.G.add
        c.G.add = lambda node, mat, m, sym=True: add(node, mat, calm(m) if mat == "Glass" else m, sym)
        try:
            return glaze(skin, region, frit, **k)
        finally:
            c.G.add = add
    c.glaze = calm_glaze


def calm(m, ky=.10, kz=.05):
    """normals of a pane that is almost flat: one direction that turns evenly, ky per metre upwards and kz along the car. The cabin shell bends
    unevenly there, straight tubes of light came back as rings"""
    if m is None or not len(m.v):
        return m
    v = m.v; n0 = m.n.mean(0); n0 = n0 / np.linalg.norm(n0); d = v - v.mean(0)
    n = n0 + np.stack([0 * d[:, 0], ky * d[:, 1], kz * d[:, 2]], 1)
    return Mesh(v, m.f, n / np.linalg.norm(n, axis=1)[:, None])
