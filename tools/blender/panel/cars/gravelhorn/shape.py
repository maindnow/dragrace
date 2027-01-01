"""gravelhorn – 1970 full-size big block: long straight slab with a blunt loop face, hardtop whose sail panels run far over the boot as
buttresses. Front = -z, metres. Own design."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form, CABIN

XP = L([(-2.6, .868), (-2.1, .920), (-1.485, .944), (-.6, .922), (.2, .916), (.9, .934), (1.485, .960), (2.1, .944), (2.8, .880)])
S = Form(wb=2.97, R=.345, RA=.377, tyre=.275, XP=XP, zn=(-2.20, 2.44), flare=(.014, .018), crest=(.050, .084), crest_len=(.60, .90, 1.0, .95), shelf=(.014, .036), rise=.020, haunch=.012,
         kick=.030, wedge=.9, drop=.045, rake=1.04, tuck=(.022, .045),
         bow=L([(0, 0), (.35, .004), (.65, .026), (.85, .066), (1.0, .125)]), bowr=L([(0, 0), (.5, .006), (.8, .030), (1.0, .08)]))

# ── top ──
YSH = S.hips(S.wedged(L([(-2.60, .768), (-2.3, .794), (-1.8, .840), (-1.45, .862), (-.7, .872), (.4, .884), (1.3, .918), (1.9, .928), (2.4, .916), (2.8, .900)])))
Y0 = S.kicked(YSH, 2.70, run=.30)
XSH = lambda z: S.XP(z) - .046
X1 = L([(-2.6, .30), (-2.0, .31), (-1.2, .33), (-.7, .36), (.6, .42), (2.8, .46)])                     # broad raised centre with parallel edges
X1B = lambda z: X1(z) + .040
X2 = L([(-2.6, .735), (-1.9, .755), (-.7, .765), (.6, .765), (1.6, .745), (2.8, .715)])
D0 = L([(-2.6, .010), (-2.3, .024), (-1.7, .046), (-1.1, .052), (-.75, .046), (0, .03), (1.6, .014), (2.8, .008)])
D2 = L([(-2.6, .002), (-1.6, .002), (-.9, .008), (0, .008), (1.6, .002), (2.8, .002)])
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D0(z) * .94), (X1B, lambda z: Y0(z) + D2(z) + (D0(z) * .94 - D2(z)) * .30), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(-.002), K(.002)], [0, .007, .009, .012, 0])
S.creases = [(X1, .007, -2.44, -.82), (X1B, .009, -2.44, -.82)]
S.X2, S.YSH = X2, Y0

# ── rings: upright face, the loop sits between ring 5 and the bonnet ──
y3 = S.yl(.320, [(-2.1, .345), (-.9, .385), (.9, .420), (2.3, .430)], .440)
y4, y5, LINE = S.belt(.408, .560, (.470, .548, .612, .600))
y6 = S.yl(.700, [(-2.1, .735), (-1.485, .792), (-.65, .800), (.6, .812), (1.485, .846), (2.3, .858)], .862)
BULGE = .012
rings = [
    S.ring(-2.360, S.off(-.072), 2.570, S.yl(.155, [(-2.1, .155), (0, .158), (2.3, .200)], .245)),
    S.ring(-2.440, S.off(-.018), 2.650, S.yl(.196, [(-2.1, .200), (-.9, .226), (.9, .232), (2.3, .276)], .315)),
    S.ring(-2.430, S.off(-.034), 2.640, S.yl(.204, [(-2.1, .208), (-.9, .238), (.9, .244), (2.3, .286)], .325)),
    S.ring(-2.488, S.off(-.008), 2.700, y3),
    S.ring(-2.508, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.716, y4),
    S.ring(-2.496, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.694, y5),
    S.ring(-2.540, S.off(-.006), 2.726, y6),
    S.ring(-2.536, XSH, 2.752, None),
]
crown = [K(.002), K(0), K(.002), S.crown(y3, y4, y3, y6, BULGE, .002), K(0), S.crown(y5, y6, y3, y6, BULGE, 0), K(.001)]
hh = [K(0), K(.004), K(.004), K(.007), K(.0030), K(.0022), K(.005)]
S.arches("round")
S.body(rings, crown, hh, top, lambda u: .013 + .006 * smooth(u, .62, 1.0) * (1 - smooth(u, 5.0, 5.4)))
S.TRACK = [S.TRACK[0] - .004, S.TRACK[1] - .002]

# ── cabin: flat hardtop roof, the rear pillars run on to the boot; the screen between them is sunk (build.py) ──
F = dict(CABIN["fastback"]); F.update(zw=(-.700, 1.62), zb=(2.160, 2.30), ys=(.860, 1.085, 1.262), zn=(-.60, 1.35),
                                      YR=L([(-.5, 1.262), (-.06, 1.322), (.30, 1.340), (.75, 1.332), (1.15, 1.306), (1.9, 1.20)]))
S.cabin(**F, XB=L([(-1.0, .745), (-.5, .775), (.2, .790), (.8, .782), (1.5, .738), (2.2, .655)]), XT=L([(-.4, .560), (0, .588), (.45, .598), (1.0, .585), (1.7, .540)]))
S.MOCK_DLO = .98
