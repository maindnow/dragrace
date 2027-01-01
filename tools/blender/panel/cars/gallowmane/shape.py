"""gallowmane – 1967 long-bonnet fastback racer. The nose leans forward over a deep mouth, the cabin sits far back, haunches with real
air scoops, boot edge kicked up hard. Front = -z, metres. Own design."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form, CABIN

LEAN = .30
SCOOP = (.790, .370, .665)                          # z of the scoop mouth, y from, y to


class Shark(Form):
    def deform(s, P, u, t, inn):
        """haunch that starts with a step in front of the rear wheel: the mouth of the side scoop is cut into its face"""
        P = super().deform(P, u, t, inn); x, y, z = P.T; z0, a, b = SCOOP; zz = z - LEAN * (y - .5)
        d = .056 * smooth(zz, z0, z0 + .055) * (1 - smooth(z, 1.08, 1.75)) * smooth(y, a - .06, a + .03) * (1 - smooth(y, b - .02, b + .12)) * (x > .6)
        d = d * smooth(np.hypot(z - s.ZR, y - s.R), s.RA - .03, s.RA + .09) ** .5
        return P + np.stack([-inn[:, 0] * d, 0 * d, -inn[:, 1] * d], 1)


XP = L([(-2.4, .820), (-2.0, .880), (-1.37, .912), (-.6, .884), (.1, .874), (.8, .900), (1.37, .934), (1.9, .910), (2.5, .846)])
S = Shark(wb=2.74, R=.345, RA=.376, tyre=.270, XP=XP, zn=(-2.00, 2.16), flare=(.020, .026), crest=(.044, .078), crest_len=(.48, .70, .75, .60), shelf=(.016, .034), rise=.022, haunch=.018,
          kick=.070, wedge=.7, drop=.040, rake=1.06, tuck=(.030, .050),
          bow=L([(0, 0), (.25, .008), (.55, .045), (.80, .105), (1.0, .185)]), bowr=L([(0, 0), (.4, .006), (.7, .030), (1.0, .09)]))

# ── top ──
YSH = S.hips(S.wedged(L([(-2.40, .712), (-2.1, .748), (-1.6, .822), (-1.2, .852), (-.6, .866), (.4, .880), (1.2, .906), (1.7, .908), (2.1, .892), (2.5, .874)])))
Y0 = S.kicked(YSH, 2.38, run=.30)
XSH = lambda z: S.XP(z) - .050
X1 = L([(-2.4, .235), (-1.9, .25), (-1.2, .27), (-.6, .30), (.6, .34), (2.5, .36)])                       # long flat-topped bulge
X1B = lambda z: X1(z) + .035
X2 = L([(-2.4, .690), (-1.9, .720), (-.6, .735), (.6, .735), (1.6, .705), (2.5, .670)])
D0 = L([(-2.4, .028), (-2.0, .050), (-1.5, .062), (-.9, .060), (-.5, .050), (0, .03), (1.6, .016), (2.5, .010)])
D2 = L([(-2.4, .008), (-1.6, .010), (-.9, .012), (0, .010), (1.6, .008), (2.5, .006)])
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D0(z) * .94), (X1B, lambda z: Y0(z) + D2(z) + (D0(z) * .94 - D2(z)) * .30), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(.002), K(.002)], [0, .007, .009, .012, 0])
S.creases = [(X1, .007, -2.28, -.62), (X1B, .009, -2.28, -.62)]
S.X2, S.YSH = X2, Y0

# ── rings: nose leans forward from the chin (ring 1) to the lip (ring 7); tail panel hollow under the kicked edge ──
y3 = S.yl(.310, [(-1.95, .335), (-.9, .360), (.9, .395), (2.0, .420)], .440)
y4, y5, _ = S.belt(.392, .598, (.440, .470, .480, .590))
LINE = 0                                            # smooth flank: the scoop is the only event on it
y6 = S.yl(.640, [(-1.95, .690), (-1.37, .782), (-.6, .790), (.6, .808), (1.37, .836), (2.0, .842)], .792)
BULGE = .016
rings = [
    S.ring(-2.120, S.off(-.075), 2.230, S.yl(.150, [(-1.9, .150), (0, .152), (2.1, .190)], .225)),
    S.ring(-2.200, S.off(-.020), 2.310, S.yl(.186, [(-1.9, .192), (-.9, .218), (.9, .224), (2.1, .262)], .290)),
    S.ring(-2.192, S.off(-.036), 2.300, S.yl(.194, [(-1.9, .200), (-.9, .230), (.9, .236), (2.1, .272)], .300)),
    S.ring(-2.232, S.off(-.008), 2.362, y3),
    S.ring(-2.256, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.384, y4),
    S.ring(-2.250, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.352, y5),
    S.ring(-2.345, S.off(-.008), 2.336, y6),
    S.ring(-2.352, XSH, 2.410, None),
]
crown = [K(.002), K(0), K(.002), S.crown(y3, y4, y3, y6, BULGE, .003), K(0), S.crown(y5, y6, y3, y6, BULGE, 0), K(.0015)]
hh = [K(0), K(.004), K(.004), K(.007), K(.0030), K(.0022), K(.007)]
S.arches("lip")
S.body(rings, crown, hh, top, lambda u: .014 + .006 * smooth(u, .62, 1.0) * (1 - smooth(u, 4.6, 5.0)))

# ── cabin: far back, one arc from the windscreen to the boot ──
F = dict(CABIN["fastback"]); F.update(zw=(-.520, 1.62), zb=(2.02, 2.05), ys=(.840, 1.045, 1.200), zn=(-.46, 1.25),
                                      YR=L([(-.4, 1.238), (.02, 1.292), (.38, 1.306), (.75, 1.292), (1.15, 1.252), (1.8, 1.145)]))
S.cabin(**F, XB=L([(-1.0, .715), (-.4, .745), (.2, .760), (.8, .752), (1.5, .705), (2.1, .615)]), XT=L([(-.4, .530), (.05, .556), (.45, .562), (1.0, .535), (1.7, .455)]))
S.MOCK_DLO = .90
