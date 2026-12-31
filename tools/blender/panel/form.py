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


class Form:
    def __init__(s, wb, R, RA, tyre, track, XP, bow, bowr, zn=(-2.0, 2.1)):
        """wb wheelbase, R tyre radius, RA radius of the wheel opening, tyre width, track (front, rear) = x of the wheel centres,
        XP(z) widest line of the body side, bow/bowr(x) how far nose and tail curve back, zn: z where the flank ends in the corners"""
        s.WB, s.R, s.RA, s.TYRE, s.TRACK = wb, R, RA, tyre, track
        s.ZF, s.ZR = -wb / 2, wb / 2
        s.XP, s.bow, s.bowr, s.zn = XP, bow, bowr, zn
        s.U0 = .62 + .28; s.U1 = s.U0 + zn[1] - zn[0]
        s.blisters = []                    # (zc, amount, r1, r2, pw): full height up to r1, gone at r2
        s.creases = []                     # (X(z), half width, z0, z1): lines on bonnet and boot that need mesh lines

    # rings ---------------------------------------------------------------------
    def yl(s, nose, side, tail):
        """height along a ring: value at the nose, [(z, y)] along the flank, value at the tail"""
        return L([(0, nose), (.45, nose)] + [(s.U0 + z - s.zn[0], y) for z, y in side] + [(s.U1 + .45, tail), (s.U1 + .9, tail)])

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
        return s.shell

    # cabin ---------------------------------------------------------------------
    def cabin(s, ZW, ZB, XB, XT, roof, ys=(.840, 1.060, 1.262), kx=None, bow=(.17, .13, .10), bowr=(.13, .11, .09), hf=(.125, .115, .105), hr=(.13, .12, .11),
              crown=(.011, .006), h=.095, brow=(.052, .034), zn=(-.60, 1.0)):
        """ZW(y), ZB(y): centre line of windscreen and rear screen; XB, XT(z): half width at the belt and at the roof edge"""
        a, b = kx or (ys[0] + .06, ys[2] - .027)
        w = lambda q: (lambda x: q * (np.abs(x) / .7) ** 2.2)

        def cr(y, bf, br, f, r):
            k = (y - a) / (b - a)
            return Ring(lambda x: ZW(y) + w(bf)(x), lambda z: XB(z) + (XT(z) - XB(z)) * k, lambda x: ZB(y) - w(br)(x), f, r, K(y))
        rings = [cr(*q) for q in zip(ys, bow, bowr, hf, hr)]
        c = Shell(rings, [K(crown[0]), K(crown[1])], [K(0), K(h)], roof, lambda u: brow[0] - (brow[0] - brow[1]) * smooth(u, .55, .9) * (1 - smooth(u, c_[0].br[3], c_[0].br[4])), zn=zn, reach=.35)
        c_ = [c]
        s.cab, s.roof = c, roof
        return c
