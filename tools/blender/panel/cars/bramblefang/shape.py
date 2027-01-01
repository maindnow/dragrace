"""bramblefang – 1969 short-deck coupe: pinched waist, huge rear haunches, keel nose with dark blades from edge to edge. Front = -z, metres. Own design."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form, CABIN

XP = L([(-2.4, .845), (-2.0, .902), (-1.37, .926), (-.7, .880), (-.05, .858), (.6, .884), (1.37, .968), (1.85, .946), (2.3, .872)])
S = Form(wb=2.74, R=.345, RA=.377, tyre=.280, XP=XP, zn=(-2.00, 1.92), flare=(.022, .030), crest=(.060, .108), crest_len=(.50, .62, .66, .62), shelf=(.022, .058), rise=.036, haunch=.022,
         kick=.034, wedge=1.1, drop=.040, rake=1.06, tuck=(.030, .055),
         bow=L([(0, 0), (.22, .030), (.5, .070), (.78, .116), (1.0, .175)]), bowr=L([(0, 0), (.4, .012), (.7, .045), (1.0, .12)]))

# ── top: high shoulder blades over the wheels, the waist falls between them ──
YSH = S.hips(S.wedged(L([(-2.40, .716), (-2.1, .748), (-1.65, .822), (-1.3, .850), (-.7, .842), (0, .846), (.7, .884), (1.3, .926), (1.7, .926), (2.0, .906), (2.3, .892)])))
Y0 = S.kicked(YSH, 2.13, run=.26)
XSH = lambda z: S.XP(z) - .046
X1 = L([(-2.4, .070), (-2.0, .15), (-1.4, .27), (-.7, .40), (.6, .44), (2.3, .42)])                     # keel opens into a V over the bonnet
X1B = lambda z: X1(z) + .042
X2 = L([(-2.4, .705), (-1.9, .735), (-.7, .735), (.6, .735), (1.5, .715), (2.3, .680)])
D0 = L([(-2.4, .036), (-2.0, .060), (-1.5, .074), (-1.0, .078), (-.7, .070), (0, .03), (1.4, .012), (2.3, .006)])
D2 = L([(-2.4, .004), (-1.6, .002), (-.9, .006), (0, .008), (1.4, -.004), (2.3, .002)])
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D0(z) * .90), (X1B, lambda z: Y0(z) + D2(z) + (D0(z) * .90 - D2(z)) * .40), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(-.004), K(.001)], [0, .008, .010, .010, 0])
S.creases = [(X1, .008, -2.24, -.70), (X1B, .010, -2.24, -.70)]
S.X2, S.YSH = X2, Y0

# ── rings ──
y3 = S.yl(.345, [(-1.95, .350), (-.9, .380), (.9, .395), (1.85, .400)], .405)
y4, y5, LINE = S.belt(.474, .512, (.500, .485, .500, .528))         # low line, so that the tail lamps can be tall
y6 = S.yl(.640, [(-1.95, .688), (-1.37, .778), (-.6, .764), (.5, .796), (1.37, .838), (1.85, .842)], .850)
BULGE = .018
rings = [
    S.ring(-2.190, S.off(-.070), 2.010, S.yl(.150, [(-1.9, .150), (0, .156), (1.85, .195)], .240)),
    S.ring(-2.270, S.off(-.018), 2.085, S.yl(.190, [(-1.9, .196), (-.9, .224), (.9, .230), (1.85, .270)], .308)),
    S.ring(-2.258, S.off(-.034), 2.075, S.yl(.198, [(-1.9, .204), (-.9, .236), (.9, .242), (1.85, .280)], .318)),
    S.ring(-2.318, S.off(-.008), 2.138, y3),
    S.ring(-2.346, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.156, y4),
    S.ring(-2.326, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.116, y5),
    S.ring(-2.318, S.off(-.006), 2.126, y6),
    S.ring(-2.300, XSH, 2.158, None),
]
crown = [K(.002), K(0), K(.002), S.crown(y3, y4, y3, y6, BULGE, .003), K(0), S.crown(y5, y6, y3, y6, BULGE, 0), K(.001)]
hh = [K(0), K(.004), K(.004), K(.007), K(.0030), K(.0022), K(.005)]
S.arches("square")
S.body(rings, crown, hh, top, lambda u: .013 + .005 * smooth(u, .62, 1.0) * (1 - smooth(u, 4.5, 4.9)))
S.TRACK = [S.TRACK[0] - .007, S.TRACK[1] - .010]                              # square arches close in at the lower corners

# ── cabin: low notchback with a fast rear screen, small and tucked in between the haunches ──
F = dict(CABIN["notch"]); F.update(zw=(-.640, 1.80), zb=(1.455, 1.34), ys=(.840, 1.045, 1.225), YR=L([(-.5, 1.180), (-.08, 1.246), (.22, 1.268), (.55, 1.264), (.90, 1.236), (1.4, 1.17)]))
S.cabin(**F, XB=L([(-1.0, .712), (-.5, .738), (.2, .744), (.8, .722), (1.6, .650)]), XT=L([(-.4, .530), (0, .552), (.45, .556), (.9, .535), (1.3, .50)]))
S.MOCK_DLO = .98
