"""The common frame of all bodies: eight rings, wheel blisters and the cabin. A car's shape.py fills it with curves.

rings: 0 underside edge | 1, 2 lip and sill edge (outer, inner) | 3 lower crease | 4, 5 bumper shelf = character line on the doors (outer, inner)
       | 6 waist crease | 7 shoulder (its height comes from `top`)
The kit relies on these numbers (door bottom t = 2, bumper top t = 5, bonnet and boot above 6). A car that does not want one of the
lines keeps the ring and gives it the offset of the plain surface."""
import numpy as np
from .surf import Line, K, Ring, Shell, Top, smooth

L = Line


def boxed(zc, y0, pw):
    """super-ellipse distance from a wheel centre; pw 2 = round arch, 2.7 = square blister, 4 = box"""
    return lambda z, y: (np.abs(z - zc) ** pw + np.abs(np.maximum(y - y0, (y - y0) * .75)) ** pw) ** (1 / pw)


def softmax0(e, h):
    """max(e, 0) with a radius h; stays C1, a plain blend would leave a step that ruins the normals"""
    return np.where(np.abs(e) < h, (e + h) ** 2 / (4 * h), np.maximum(e, 0))


# The attitude of a car: added on top of the plain curves in its shape.py, so every car gets the same family of aggression and can turn it up
STANCE = dict(
    drop=.040,                             # roof lower by (m)
    rake=1.10,                             # windscreen and rear screen flatter by this factor
    wedge=.9,                              # degrees: nose down, tail up, turning about the middle of the car
    haunch=.020,                           # hips wider over the rear wheels (m); half of it is taken out of the doors
    flare=(.034, .046),                    # how far the arches stand out, front and rear (m)
    flush=.004,                            # tyre inside the arch edge by (m); smaller = wheels further out
    splitter=.030, brow=.020)              # blade under the stock nose (m), dark band over the lamps at its inner end (m)


class Form:
    def __init__(s, wb, R, RA, tyre, XP, bow, bowr, zn=(-2.0, 2.1), **stance):
        """wb wheelbase, R tyre radius, RA radius of the wheel opening, tyre width, XP(z) widest line of the body side,
        bow/bowr(x) how far nose and tail curve back, zn: z where the flank ends in the corners; stance: overrides of STANCE.
        The track is not given: the wheels are pushed out until they sit flush in the arches (S.TRACK after body())"""
        s.st = {**STANCE, **stance}
        s.WB, s.R, s.RA, s.TYRE = wb, R, RA, tyre
        s.ZF, s.ZR = -wb / 2, wb / 2
        h = s.st["haunch"]
        s.XP = lambda z: XP(z) + h * np.exp(-((np.asarray(z, float) - s.ZR - .05) / .55) ** 2) - h * .5 * np.exp(-((np.asarray(z, float) - .05) / .60) ** 2)
        s.bow, s.bowr, s.zn = bow, bowr, zn
        s.U0 = .62 + .28; s.U1 = s.U0 + zn[1] - zn[0]
        s.blisters = []                    # (zc, amount, r1, r2, pw): full height up to r1, gone at r2
        s.creases = []                     # (X(z), half width, z0, z1): lines on bonnet and boot that need mesh lines

    # rings ---------------------------------------------------------------------
    def yl(s, nose, side, tail):
        """height along a ring: value at the nose, [(z, y)] along the flank, value at the tail"""
        a, b = nose + s.lift(s.zn[0] - .2, nose), tail + s.lift(s.zn[1] + .2, tail)
        return L([(0, a), (.45, a)] + [(s.U0 + z - s.zn[0], y + s.lift(z, y)) for z, y in side] + [(s.U1 + .45, b), (s.U1 + .9, b)])

    def lift(s, z, y=1.0):
        """wedge: height added at z; nothing at the sill, all of it from the waist up"""
        return np.tan(np.radians(s.st["wedge"])) * np.asarray(z, float) * smooth(y, .20, .62)

    def wedged(s, f):
        """a height line of the upper body (shoulder) with the wedge"""
        return lambda z: f(z) + s.lift(z)

    def arches(s, front=1.0, rear=1.0, pw=2.7, hold=.050, out=.210):
        """wheel blisters from the stance; pw 2 round, 2.7 square with soft corners, 4 box"""
        s.blisters = [(s.ZF, s.st["flare"][0] * front, s.RA + hold, s.RA + out, pw), (s.ZR, s.st["flare"][1] * rear, s.RA + hold, s.RA + out, pw)]

    def u(s, z):
        return s.U0 + (np.asarray(z, float) - s.zn[0])

    def off(s, f):
        return lambda z: s.XP(z) + (f(z) if callable(f) else f)

    def ring(s, zn, side, zt, y, hf=.150, hr=.125, b=1.0, br=1.0):
        """zn, zt: z of nose and tail on the centre line; side(z) -> x; hf, hr: size of the plan corners; b, br: share of the bow"""
        return Ring(lambda x: zn + b * s.bow(x), side, lambda x: zt - br * s.bowr(x), hf, hr, y)

    def arc(s, f, y0, y1, bulge, base=-.006, more=0.0):
        """side offset of a line at height f(u) that lies on a flank crowned by `bulge` between y0 and y1"""
        def g(z):
            u = s.u(z); w = (f(u) - y0(u)) / (y1(u) - y0(u))
            return base - .001 * w + bulge * 4 * w * (1 - w) + (more(z) if callable(more) else more)
        return g

    def flankwise(s, v, e=0.0):
        """v on the flank, e at nose and tail"""
        return lambda u: e + ((v(u) if callable(v) else v) - e) * smooth(u, .62, .95) * (1 - smooth(u, s.U1 - .05, s.U1 + .28))

    def crown(s, a, b, y0, y1, bulge, e=0.0):
        """crown of the part a..b of a flank that is crowned as a whole"""
        w = s.flankwise(1.0)
        return lambda u: w(u) * bulge * ((b(u) - a(u)) / (y1(u) - y0(u))) ** 2 + e * (1 - w(u))

    # body ----------------------------------------------------------------------
    def deform(s, P, u, t, inn):
        x, y, z = P.T
        d = np.zeros(len(x))
        side = smooth(u, .60, .92) * (1 - smooth(u, s.U1 - .02, s.U1 + .30))
        yw = s.rings[6].y(u)
        ys = s.top(x, z)
        # the blister lifts the waist crease and ends in the shoulder band
        up = (1 - smooth(y, yw, np.maximum(ys - .012, yw + .02))) * smooth(y, .20, .36)
        for zc, a, r1, r2, pw in s.blisters:
            e = boxed(zc, s.R, pw)(z, y) - r1
            q = softmax0(e, .005)
            d += a * (1 - np.clip(q / (r2 - r1), 0, 1)) ** 2.2 - (q - e) * .05
        d *= side * up
        return P + np.stack([-inn[:, 0] * d, 0 * d, -inn[:, 1] * d], 1)

    def body(s, rings, crown, h, top, hs, straight=.025):
        s.rings, s.top = rings, top
        s.shell = Shell(rings, crown, h, top, hs, zn=s.zn, deform=s.deform)
        s.shell.upright = True
        s.shellC = s.shell.centre(straight)
        # wheels flush with the narrowest point of the upper arch edge
        a = np.radians(np.linspace(50, 130, 17)); s.TRACK = []
        for zc in (s.ZF, s.ZR):
            q = s.shell.inv(np.stack([zc + (s.RA + .004) * np.cos(a), s.R + (s.RA + .004) * np.sin(a)], 1), "side")
            s.TRACK.append(round(float(s.shell.raw(*q.T)[:, 0].min()) - s.TYRE / 2 - .011 - s.st["flush"], 4))
        return s.shell

    # cabin ---------------------------------------------------------------------
    def cabin(s, zw, zb, XB, XT, YR, y0=.900, ys=(.840, 1.060, 1.262), kx=None, bow=(.17, .13, .10), bowr=(.13, .11, .09), hf=(.125, .115, .105), hr=(.13, .12, .11),
              crown=.020, h=None, brow=(.052, .034), edge=(.30, .60, .024), zn=(-.60, 1.0)):
        """zw = (z, slope): windscreen on the centre line at height y0 and dz/dy; zb the same for the rear screen (slope positive = running
        out to the rear); XB, XT(z): half width at the belt and at the roof edge; YR(z): roof line; edge: roof flat to x0, edge at x1, lower by d.
        ys: heights of the three cabin rings, the last one just below the roof edge. Roof drop and rake come from the stance"""
        d, r = s.st["drop"], s.st["rake"]
        ys = (ys[0], ys[1] - d * .5, ys[2] - d)
        ZW = lambda y: zw[0] + (y - y0) * zw[1] * r
        ZB = lambda y: zb[0] - (y - y0) * zb[1] * r
        x0, x1, dy = edge
        roof = Top([(K(x0), lambda z: YR(z) - d), (K(x0), lambda z: YR(z) - d - dy / 6), (K(x1), lambda z: YR(z) - d - dy)], [K(0), K(.004)], [0, .02, 0])
        a, b = kx or (ys[0] + .06, ys[2] - .027)
        w = lambda q: (lambda x: q * (np.abs(x) / .7) ** 2.2)

        # one arc of `crown` metres from belt to roof: the middle ring lies on it and both halves get their share, so the glass reflects without a bend
        H = ys[2] - ys[0]; m = (ys[1] - ys[0]) / H; h = h or .48 * min(m, 1 - m) * H
        bow = (bow[0], bow[0] + (bow[2] - bow[0]) * m, bow[2]); bowr = (bowr[0], bowr[0] + (bowr[2] - bowr[0]) * m, bowr[2])

        def cr(y, bf, br, f, r):
            k = (y - a) / (b - a); o = crown * 4 * m * (1 - m) if y == ys[1] else 0
            return Ring(lambda x: ZW(y) - o + w(bf)(x), lambda z: XB(z) + (XT(z) - XB(z)) * k + o, lambda x: ZB(y) + o - w(br)(x), f, r, K(y))
        rings = [cr(*q) for q in zip(ys, bow, bowr, hf, hr)]
        c = Shell(rings, [K(crown * m * m), K(crown * (1 - m) ** 2)], [K(0), K(h)], roof, lambda u: brow[0] - (brow[0] - brow[1]) * smooth(u, .55, .9) * (1 - smooth(u, c_[0].br[3], c_[0].br[4])), zn=zn, reach=.35)
        c_ = [c]
        s.cab, s.roof, s.ZW, s.ZB = c, roof, ZW, ZB
        # the roof has to lie above the last ring all the way round, otherwise pillars and glass shoot off into space (typical for fastbacks)
        q = np.array([(0, ZW(ys[2])), (0, ZB(ys[2]))] + [(float(XT(z)), z) for z in np.linspace(ZW(ys[2]) + .15, ZB(ys[2]) - .15, 9)])
        gap = roof(q[:, 0], q[:, 1]) - ys[2]
        if gap.min() < -.020:                       # down to there the edge radius still bridges it
            print(f"  !! roof only {gap.min() * 1000:.0f} mm above the top cabin ring at z {q[gap.argmin(), 1]:.2f}: lower ys[2] or raise YR there")
        return c
