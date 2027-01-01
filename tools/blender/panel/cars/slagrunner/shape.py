"""slagrunner – ROUGH proof body (clay only, not installed): 1971 long wedge fastback. Front = -z, metres."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form, CABIN

XP = L([(-2.6, .850), (-2.1, .905), (-1.435, .930), (-.6, .912), (.2, .912), (.9, .928), (1.435, .944), (2.0, .925), (2.6, .860)])
S = Form(wb=2.87, R=.345, RA=.376, tyre=.265, XP=XP, zn=(-2.24, 2.30), flare=(.014, .018), crest=(.040, .085), crest_len=(.50, .80, .95, .70), kick=.022, wedge=1.0, drop=.045,
         bow=L([(0, 0), (.30, .008), (.60, .045), (.85, .110), (1.0, .17)]), bowr=L([(0, 0), (.4, .010), (.7, .035), (1.0, .09)]))

# ── top ──
YSH = S.hips(S.wedged(L([(-2.55, .668), (-2.2, .716), (-1.7, .800), (-1.3, .838), (-.6, .862), (.4, .880), (1.2, .910), (1.8, .922), (2.3, .910), (2.65, .892)])))
Y0 = S.kicked(YSH, 2.50)
XSH = lambda z: S.XP(z) - .050
X1 = L([(-2.55, .20), (-1.9, .26), (-.8, .38), (.6, .40), (2.6, .40)])                                       # raised centre of the bonnet
X1B = lambda z: X1(z) + .045
X2 = L([(-2.55, .735), (-1.9, .755), (-.7, .760), (.6, .760), (1.6, .735), (2.65, .700)])
D0 = L([(-2.55, .026), (-1.9, .050), (-1.3, .062), (-.75, .058), (0, .03), (1.6, .018), (2.65, .014)])
D2 = L([(-2.55, .012), (-1.6, .014), (-.9, .016), (0, .012), (1.6, .010), (2.65, .008)])
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D0(z) * .90), (X1B, lambda z: Y0(z) + D2(z) + (D0(z) * .90 - D2(z)) * .55), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(.002), K(.003)], [0, .010, .012, .014, 0])
S.creases = [(X1, .010, -2.36, -.80), (X1B, .012, -2.36, -.80)]
S.X2, S.YSH = X2, Y0

# ── rings: ring 5 is the lower edge of the slot at the nose and the bumper shelf at the tail ──
y3 = S.yl(.360, [(-2.1, .370), (-.9, .385), (.9, .415), (2.2, .440)], .450)
y4, y5, LINE = S.belt(.480, .614, "none")                        # smooth flank, no character line
y6 = S.yl(.618, [(-2.1, .655), (-1.435, .770), (-.65, .792), (.6, .812), (1.435, .835), (2.2, .845)], .855)
BULGE = .016                                                     # rounder flank
rings = [
    S.ring(-2.345, S.off(-.070), 2.375, S.yl(.150, [(-2.1, .150), (0, .152), (2.2, .190)], .235)),
    S.ring(-2.440, S.off(-.018), 2.470, S.yl(.196, [(-2.1, .198), (-.9, .220), (.9, .224), (2.2, .262)], .300)),
    S.ring(-2.428, S.off(-.034), 2.460, S.yl(.204, [(-2.1, .206), (-.9, .232), (.9, .236), (2.2, .272)], .310)),
    S.ring(-2.468, S.off(-.008), 2.515, y3),
    S.ring(-2.486, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.520, y4),
    S.ring(-2.470, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.494, y5),
    S.ring(-2.462, S.off(-.009), 2.528, y6),
    S.ring(-2.420, XSH, 2.520, None),
]
crown = [K(.002), K(0), K(.002), S.crown(y3, y4, y3, y6, BULGE, .005), K(0), S.crown(y5, y6, y3, y6, BULGE, .001), K(.002)]
hh = [K(0), K(.004), K(.004), K(.008), K(.0030), K(.0022), K(.008)]
S.arches("round")
S.body(rings, crown, hh, top, lambda u: .018 + .004 * smooth(u, .62, 1.0))

# ── cabin: fast windscreen, roof line runs out to the tail ──
S.cabin(**CABIN["fastback"],
        XB=L([(-1.0, .745), (-.5, .772), (.2, .788), (.8, .778), (1.5, .730), (2.1, .640)]), XT=L([(-.4, .560), (0, .585), (.45, .594), (1.0, .570), (1.7, .500)]))
