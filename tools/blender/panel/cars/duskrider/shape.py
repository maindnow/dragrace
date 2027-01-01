"""duskrider – feature lines. 2020 fastback with a very long bonnet: forward-leaning nose, round hips, roof line that runs out to the tail; own design.
Metres, front = -z. Plain curves, the stance (panel/form.py) adds wedge, hips, arches and track."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form, CABIN

XP = L([(-2.45, .740), (-1.95, .838), (-1.36, .882), (-.6, .858), (.2, .852), (.9, .880), (1.36, .908), (1.9, .872), (2.5, .760)])
S = Form(wb=2.72, R=.350, RA=.380, tyre=.275, XP=XP, zn=(-2.02, 1.96), drop=.040, wedge=.8, rake=1.08, crest=(.050, .090), crest_len=(.60, .85, 1.00, .80), shelf=(.014, .030), rise=.024,
         haunch=.026, tuck=(.016, .046), kick=.040, flare=(.014, .020), splitter=.050, brow=.026,
         bow=L([(0, 0), (.25, .012), (.50, .055), (.75, .135), (1.0, .250)]), bowr=L([(0, 0), (.3, .006), (.6, .040), (.85, .100), (1.0, .150)]))

# ── top: long raised centre that narrows to the nose, wings roll over softly ──
YSH = S.hips(S.wedged(L([(-2.5, .670), (-2.1, .716), (-1.7, .792), (-1.3, .832), (-.5, .852), (.4, .872), (1.1, .898), (1.6, .908), (2.1, .892), (2.5, .874)])))
Y0 = S.kicked(YSH, 2.20, run=.26)
XSH = lambda z: S.XP(z) - .060
X1 = L([(-2.5, .16), (-2.0, .22), (-1.4, .31), (-.7, .40), (.5, .42), (1.6, .40), (2.5, .38)])
X1B = lambda z: X1(z) + .060
X2 = L([(-2.5, .650), (-1.9, .690), (-.8, .712), (.5, .712), (1.5, .695), (2.5, .645)])
D0 = L([(-2.5, .008), (-2.22, .010), (-1.9, .044), (-1.3, .070), (-.65, .066), (0, .03), (1.6, .016), (2.5, .010)])
D2 = L([(-2.5, .008), (-2.2, .0095), (-1.6, .020), (-.8, .022), (0, .014), (1.6, .012), (2.5, .008)])
D1 = lambda z: D2(z) + (D0(z) - D2(z)) * .84
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D1(z)), (X1B, lambda z: Y0(z) + D2(z) + (D1(z) - D2(z)) * .50), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(.004), K(.004)], [0, .012, .014, .016, 0])
S.creases = [(X1, .012, -2.19, -.70), (X1B, .014, -2.19, -.70)]
S.X2, S.YSH = X2, Y0

# ── rings: the nose leans forward, its foremost line is the bonnet edge ──
y3 = S.yl(.380, [(-1.95, .385), (-.9, .360), (.9, .400), (1.9, .440)], .440)
y4, y5, LINE = S.belt(.500, .640, (.540, .600, .690, .665), depth=.006)
y6 = S.yl(.668, [(-1.95, .690), (-1.36, .768), (-.6, .778), (.6, .806), (1.36, .822), (1.9, .828)], .835)
BULGE = .020
R_ = dict(hf=.170, hr=.140)
rings = [
    S.ring(-2.165, S.off(-.070), 2.125, S.yl(.150, [(-1.95, .150), (-.9, .150), (.9, .156), (1.9, .190)], .240), **R_),
    S.ring(-2.235, S.off(-.018), 2.190, S.yl(.192, [(-1.95, .196), (-.9, .222), (.9, .228), (1.9, .270)], .305), **R_),
    S.ring(-2.220, S.off(-.036), 2.178, S.yl(.201, [(-1.95, .205), (-.9, .234), (.9, .240), (1.9, .280)], .315), **R_),
    S.ring(-2.238, S.off(-.008), 2.232, y3, **R_),
    S.ring(-2.250, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.246, y4, **R_),
    S.ring(-2.246, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.206, y5, **R_),
    S.ring(-2.292, S.off(-.010), 2.216, y6, **R_),
    S.ring(-2.250, XSH, 2.250, None, **R_),
]
crown = [K(.002), K(0), K(.002), S.crown(y3, y4, y3, y6, BULGE, .005), K(0), S.crown(y5, y6, y3, y6, BULGE, .002), K(.002)]
hh = [K(0), K(.004), K(.004), K(.010), K(.0034), K(.0022), K(.009)]
S.arches("round")
S.body(rings, crown, hh, top, lambda u: .020 + .008 * smooth(u, .62, 1.0) * (1 - smooth(u, S.U1, S.U1 + .28)))

# ── cabin far back, fastback ──
S.cabin(zw=(-.560, 1.90), zb=(2.020, 2.80), y0=.920, ys=(.850, 1.060, 1.232),
        YR=L([(-.4, 1.225), (.02, 1.288), (.36, 1.310), (.75, 1.300), (1.20, 1.262), (1.8, 1.16)]), hr=(.16, .15, .14), zn=(-.50, 1.20),
        XB=L([(-.9, .700), (-.4, .730), (.3, .742), (.9, .728), (1.5, .676), (2.0, .590)]), XT=L([(-.3, .545), (.1, .566), (.5, .574), (1.0, .548), (1.6, .480)]))
