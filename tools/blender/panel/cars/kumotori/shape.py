"""kumotori – feature lines. Low, wide, boxy late-90s Japanese coupe; own design. Metres, front = -z.
The curves are the plain car; wedge, roof drop, hips, arches and track come from the stance (panel/form.py)."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form

# ── plan: widest line of the body side, nose and tail bow ──
XP = L([(-2.35, .800), (-1.95, .850), (-1.33, .876), (-.65, .868), (0, .866), (.7, .872), (1.33, .884), (1.9, .866), (2.35, .806)])
S = Form(wb=2.67, R=.342, RA=.372, tyre=.262, XP=XP, zn=(-2.0, 2.03),
         bow=L([(0, 0), (.25, 0), (.55, .035), (.85, .105), (1.0, .16)]), bowr=L([(0, 0), (.25, 0), (.55, .022), (.85, .070), (1.0, .11)]))

# ── top: shoulder height and bonnet / boot feature lines ──
YSH = S.wedged(L([(-2.35, .672), (-2.05, .708), (-1.6, .792), (-1.2, .834), (-.6, .852), (0, .872), (.7, .892), (1.4, .908), (1.9, .914), (2.4, .914)]))
XSH = lambda z: S.XP(z) - .040
X1 = L([(-2.35, .27), (-1.6, .33), (-.9, .45), (-.4, .52), (.6, .52), (1.5, .44), (2.4, .42)])      # bonnet power crease, fades under the cabin
X1B = lambda z: X1(z) + .050
X2 = L([(-2.35, .715), (-1.9, .732), (-.9, .738), (0, .720), (1.4, .712), (2.4, .695)])                  # bonnet edge
D0 = L([(-2.35, .030), (-1.9, .046), (-1.3, .062), (-.85, .062), (0, .03), (1.4, .018), (2.4, .012)])
D1 = L([(-2.35, .027), (-1.9, .040), (-1.3, .052), (-.85, .052), (0, .028), (1.4, .016), (2.4, .010)])
D2 = L([(-2.35, .012), (-1.6, .014), (-.9, .016), (0, .012), (1.5, .010), (2.4, .006)])
Y0 = lambda z: YSH(z) + .012 * np.clip((z - 2.06) / .13, 0, 1.3) ** 2                                    # crisp little tail kick
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D1(z)), (X1B, lambda z: Y0(z) + D2(z) + (D1(z) - D2(z)) * .60), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(.002), K(.002)], [0, .008, .010, .010, 0])
S.creases = [(X1, .008, -2.105, -.78), (X1B, .010, -2.105, -.78)]
S.X2, S.YSH = X2, YSH

# ── rings ──
y3 = S.yl(.400, [(-1.9, .400), (-.9, .385), (.9, .415), (1.9, .430)], .440)
y4 = S.yl(.562, [(-1.9, .565), (-.9, .588), (.9, .608), (1.9, .612)], .612)
y5 = S.yl(.576, [(-1.9, .579), (-.9, .5985), (.9, .6185), (1.9, .626)], .626)
y6 = S.yl(.630, [(-1.95, .640), (-1.33, .752), (-.65, .785), (.6, .812), (1.33, .832), (1.95, .845)], .872)
BULGE = .010                                                    # crown of the flank between lower and waist crease
LINE = .0055                                                    # half depth of the character line on the doors
rings = [
    S.ring(-2.120, S.off(-.060), 2.145, S.yl(.150, [(-1.9, .150), (-.9, .150), (.9, .155), (1.9, .185)], .225)),
    S.ring(-2.190, S.off(-.012), 2.220, S.yl(.192, [(-1.9, .195), (-.9, .222), (.9, .226), (1.9, .262)], .290)),
    S.ring(-2.176, S.off(-.030), 2.208, S.yl(.200, [(-1.9, .203), (-.9, .234), (.9, .238), (1.9, .272)], .300)),
    S.ring(-2.196, S.off(-.006), 2.252, y3),
    S.ring(-2.192, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.254, y4),
    S.ring(-2.170, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.222, y5),
    S.ring(-2.158, S.off(-.007), 2.218, y6),
    S.ring(-2.130, XSH, 2.202, None),
]
crown = [K(.002), K(0), K(.002), S.crown(y3, y4, y3, y6, BULGE, .005), K(0), S.crown(y5, y6, y3, y6, BULGE, .001), K(.0015)]
hh = [K(0), K(.004), K(.004), K(.007), K(.0028), K(.0016), K(.005)]
hs = lambda u: .015 + .007 * smooth(u, .62, 1.0) * (1 - smooth(u, 4.9, 5.28)) - .004 * smooth(u, 4.9, 5.28)
S.arches()
S.body(rings, crown, hh, top, hs)

# ── cabin ──
S.cabin(zw=(-.680, 2.05), zb=(1.400, 1.50), YR=L([(-.5, 1.200), (-.12, 1.252), (.20, 1.283), (.55, 1.288), (.95, 1.262), (1.4, 1.19)]),
        XB=L([(-1.0, .748), (-.5, .764), (.2, .772), (.8, .764), (1.6, .722)]), XT=L([(-.4, .560), (0, .582), (.45, .592), (.9, .580), (1.3, .552)]))
