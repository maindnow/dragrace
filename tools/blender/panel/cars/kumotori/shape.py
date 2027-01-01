"""kumotori – feature lines. Low, wide, boxy late-90s Japanese coupe; own design. Metres, front = -z.
The curves are the plain car; wedge, roof drop, hips, arches and track come from the stance (panel/form.py)."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form, CABIN

# ── plan: widest line of the body side, nose and tail bow ──
XP = L([(-2.35, .800), (-1.95, .850), (-1.33, .876), (-.65, .868), (0, .866), (.7, .872), (1.33, .884), (1.75, .868), (2.25, .775)])
S = Form(wb=2.67, R=.342, RA=.372, tyre=.262, XP=XP, zn=(-2.0, 1.95),
         bow=L([(0, 0), (.25, 0), (.55, .035), (.85, .105), (1.0, .16)]), bowr=L([(0, 0), (.25, .002), (.55, .034), (.85, .105), (1.0, .16)]))

# ── top: shoulder height and bonnet / boot feature lines ──
YSH = S.hips(S.wedged(L([(-2.35, .672), (-2.05, .708), (-1.6, .806), (-1.25, .852), (-.7, .854), (0, .868), (.7, .888), (1.4, .906), (1.9, .912), (2.4, .914)])))
XSH = lambda z: S.XP(z) - .046
X1 = L([(-2.35, .27), (-1.6, .33), (-.9, .45), (-.4, .52), (.6, .52), (1.5, .44), (2.4, .42)])      # bonnet power crease, fades under the cabin
X1B = lambda z: X1(z) + .050
X2 = L([(-2.35, .715), (-1.9, .732), (-.9, .738), (0, .720), (1.4, .712), (2.4, .695)])                  # bonnet edge
D0 = L([(-2.35, .010), (-2.06, .013), (-1.72, .048), (-1.3, .062), (-.85, .062), (0, .03), (1.4, .018), (2.4, .012)])
D1 = L([(-2.35, .0095), (-2.06, .0125), (-1.72, .041), (-1.3, .052), (-.85, .052), (0, .028), (1.4, .016), (2.4, .010)])
D2 = L([(-2.35, .009), (-2.06, .012), (-1.6, .014), (-.9, .016), (0, .012), (1.5, .010), (2.4, .006)])
Y0 = S.kicked(YSH, 2.16)                                        # boot edge kicked up
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D1(z)), (X1B, lambda z: Y0(z) + D2(z) + (D1(z) - D2(z)) * .60), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(.002), K(.002)], [0, .008, .010, .010, 0])
S.creases = [(X1, .008, -2.105, -.78), (X1B, .010, -2.105, -.78)]
S.X2, S.YSH = X2, Y0

# ── rings ──
y3 = S.yl(.400, [(-1.9, .400), (-.9, .385), (.9, .415), (1.9, .430)], .440)
y4, y5, LINE = S.belt(.562, .622, "mid")                        # bumper shelf and character line
y6 = S.yl(.630, [(-1.95, .660), (-1.33, .782), (-.65, .785), (.6, .812), (1.33, .832), (1.95, .850)], .880)
BULGE = .010                                                    # crown of the flank between lower and waist crease
rings = [
    S.ring(-2.120, S.off(-.060), 2.030, S.yl(.150, [(-1.9, .150), (-.9, .150), (.9, .155), (1.9, .185)], .225)),
    S.ring(-2.190, S.off(-.012), 2.100, S.yl(.192, [(-1.9, .195), (-.9, .222), (.9, .226), (1.9, .262)], .290)),
    S.ring(-2.176, S.off(-.030), 2.088, S.yl(.200, [(-1.9, .203), (-.9, .234), (.9, .238), (1.9, .272)], .300)),
    S.ring(-2.196, S.off(-.006), 2.158, y3),
    S.ring(-2.192, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.172, y4),
    S.ring(-2.170, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.136, y5),
    S.ring(-2.158, S.off(-.007), 2.150, y6),
    S.ring(-2.130, XSH, 2.176, None),
]
crown = [K(.002), K(0), K(.002), S.crown(y3, y4, y3, y6, BULGE, .005), K(0), S.crown(y5, y6, y3, y6, BULGE, .001), K(.0015)]
hh = [K(0), K(.004), K(.004), K(.007), K(.0028), K(.0016), K(.005)]
hs = lambda u: .015 + .007 * smooth(u, .62, 1.0) * (1 - smooth(u, 4.9, 5.28)) - .004 * smooth(u, 4.9, 5.28)
S.arches("lip")
S.body(rings, crown, hh, top, hs)

# ── cabin ──
S.cabin(**CABIN["notch"],
        XB=L([(-1.0, .748), (-.5, .764), (.2, .772), (.8, .764), (1.6, .722)]), XT=L([(-.4, .560), (0, .582), (.45, .592), (.9, .580), (1.3, .552)]))
