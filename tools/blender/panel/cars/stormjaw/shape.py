"""stormjaw – 1969 compact street coupe: short, upright, peaked wings, a frown over single lamps and a toothed lower jaw. Front = -z, metres. Own design."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form, CABIN

XP = L([(-2.4, .852), (-2.0, .892), (-1.37, .912), (-.7, .890), (-.05, .878), (.6, .892), (1.37, .932), (1.95, .916), (2.4, .862)])
S = Form(wb=2.74, R=.345, RA=.377, tyre=.265, XP=XP, zn=(-1.96, 2.04), flare=(.020, .026), crest=(.048, .078), crest_len=(.58, .72, .74, .72), shelf=(.016, .040), rise=.030, haunch=.016,
         kick=.030, wedge=1.2, drop=.022, rake=.98, tuck=(.026, .048),
         bow=L([(0, 0), (.30, .010), (.60, .034), (.85, .078), (1.0, .140)]), bowr=L([(0, 0), (.45, .008), (.75, .032), (1.0, .09)]))

# ── top: wings end in a peak above the lamps, the bonnet lies lower between them and carries one narrow spine ──
YSH = S.hips(S.wedged(L([(-2.40, .772), (-2.1, .800), (-1.7, .846), (-1.3, .866), (-.7, .872), (.3, .884), (1.2, .922), (1.7, .926), (2.1, .910), (2.4, .898)])))
Y0 = S.kicked(YSH, 2.28, run=.22)
XSH = lambda z: S.XP(z) - .046
X1 = L([(-2.4, .165), (-2.0, .19), (-1.3, .25), (-.7, .32), (.6, .42), (2.4, .44)])
X1B = lambda z: X1(z) + .034
X2 = L([(-2.4, .712), (-1.9, .722), (-.7, .726), (.6, .735), (1.5, .725), (2.4, .700)])
D0 = L([(-2.4, -.012), (-2.1, .014), (-1.6, .044), (-1.0, .056), (-.7, .050), (0, .03), (1.5, .010), (2.4, .004)])
D2 = L([(-2.4, -.020), (-1.9, -.016), (-1.2, -.006), (-.7, .004), (0, .008), (1.5, .002), (2.4, .002)])
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D0(z) * .94), (X1B, lambda z: Y0(z) + D2(z) + (D0(z) * .94 - D2(z)) * .35), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(-.003), K(.002)], [0, .007, .009, .012, 0])
S.creases = [(X1, .007, -2.20, -.78), (X1B, .009, -2.20, -.78)]
S.X2, S.YSH = X2, Y0

# ── rings: face leans forward at the top (frown), jaw pushed out below the bumper ──
y3 = S.yl(.330, [(-1.9, .345), (-.9, .382), (.9, .405), (1.95, .415)], .425)
y4, y5, LINE = S.belt(.452, .560, (.505, .560, .590, .580))
y6 = S.yl(.690, [(-1.95, .722), (-1.37, .790), (-.65, .800), (.5, .810), (1.37, .846), (1.95, .856)], .860)
BULGE = .016
rings = [
    S.ring(-2.090, S.off(-.070), 2.175, S.yl(.160, [(-1.9, .160), (0, .160), (1.95, .200)], .245)),
    S.ring(-2.190, S.off(-.018), 2.255, S.yl(.200, [(-1.9, .204), (-.9, .228), (.9, .234), (1.95, .276)], .315)),
    S.ring(-2.180, S.off(-.034), 2.245, S.yl(.208, [(-1.9, .212), (-.9, .240), (.9, .246), (1.95, .286)], .325)),
    S.ring(-2.246, S.off(-.008), 2.300, y3),
    S.ring(-2.250, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.318, y4),
    S.ring(-2.206, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.286, y5),
    S.ring(-2.248, S.off(-.006), 2.300, y6),
    S.ring(-2.246, XSH, 2.330, None),
]
crown = [K(.002), K(0), K(.003), S.crown(y3, y4, y3, y6, BULGE, .003), K(0), S.crown(y5, y6, y3, y6, BULGE, 0), K(.001)]
hh = [K(0), K(.004), K(.004), K(.007), K(.0030), K(.0022), K(.005)]
S.arches("lip")
S.body(rings, crown, hh, top, lambda u: .013 + .006 * smooth(u, .62, 1.0) * (1 - smooth(u, 4.6, 5.0)))

# ── cabin: upright and tall, short roof, rear screen between notch and fastback ──
F = dict(CABIN["notch"]); F.update(zw=(-.660, 1.62), zb=(1.640, 1.60), ys=(.850, 1.085, 1.285), YR=L([(-.5, 1.258), (-.10, 1.322), (.22, 1.345), (.60, 1.342), (.98, 1.312), (1.5, 1.24)]))
S.cabin(**F, XB=L([(-1.0, .722), (-.5, .752), (.2, .762), (.8, .748), (1.7, .665)]), XT=L([(-.4, .555), (0, .578), (.45, .584), (.9, .566), (1.4, .53)]))
S.MOCK_DLO = .98
