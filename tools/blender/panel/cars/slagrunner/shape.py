"""slagrunner – 1971, five metres of flat wedge. Arrow-shaped prow with one slot, bonnet lip over it, roof line that runs out to the tail,
narrow waist and heavy hips. Front = -z, metres. Own design."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form, CABIN

XP = L([(-2.6, .840), (-2.1, .895), (-1.435, .934), (-.6, .902), (.15, .892), (.85, .922), (1.435, .956), (2.0, .938), (2.6, .880)])
S = Form(wb=2.87, R=.350, RA=.380, tyre=.275, XP=XP, zn=(-2.20, 2.28), flare=(.014, .018), crest=(.050, .100), crest_len=(.55, .85, 1.0, .85), shelf=(.014, .040), rise=.024, haunch=.016,
         kick=.040, wedge=1.15, drop=.072, rake=1.12, tuck=(.030, .050),
         bow=L([(0, 0), (.25, .022), (.55, .078), (.80, .150), (1.0, .235)]), bowr=L([(0, 0), (.4, .006), (.7, .024), (1.0, .07)]))

# ── top ──
YSH = S.hips(S.wedged(L([(-2.60, .622), (-2.3, .664), (-1.8, .774), (-1.35, .844), (-.6, .856), (.4, .868), (1.2, .900), (1.8, .912), (2.3, .900), (2.65, .886)])))
Y0 = S.kicked(YSH, 2.53, run=.34)
XSH = lambda z: S.XP(z) - .050
X1 = L([(-2.6, .10), (-2.2, .17), (-1.6, .27), (-.8, .40), (.6, .42), (2.6, .42)])                         # raised centre of the bonnet, an arrow that opens to the windscreen
X1B = lambda z: X1(z) + .040
X2 = L([(-2.6, .720), (-1.9, .750), (-.7, .758), (.6, .758), (1.6, .735), (2.65, .705)])
D0 = L([(-2.6, .024), (-2.1, .046), (-1.5, .070), (-1.0, .074), (-.75, .066), (0, .03), (1.6, .016), (2.65, .010)])
D2 = L([(-2.6, .010), (-1.6, .008), (-.9, .010), (0, .010), (1.6, .008), (2.65, .006)])
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D0(z) * .92), (X1B, lambda z: Y0(z) + D2(z) + (D0(z) * .92 - D2(z)) * .45), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(0), K(.002)], [0, .008, .010, .012, 0])
S.creases = [(X1, .008, -2.44, -.80), (X1B, .010, -2.44, -.80)]
S.X2, S.YSH = X2, Y0

# ── rings: 4/5 = the prow, lower edge of the slot; 7 = bonnet lip. Tail leans out to the top ──
y3 = S.yl(.345, [(-2.1, .352), (-.9, .372), (.9, .405), (2.2, .430)], .440)
y4, y5, LINE = S.belt(.470, .600, "none")
y6 = S.yl(.590, [(-2.1, .640), (-1.435, .776), (-.65, .782), (.6, .798), (1.435, .826), (2.2, .846)], .862)
BULGE = .012
rings = [
    S.ring(-2.360, S.off(-.080), 2.330, S.yl(.140, [(-2.1, .145), (0, .150), (2.2, .195)], .245)),
    S.ring(-2.440, S.off(-.024), 2.420, S.yl(.182, [(-2.1, .190), (-.9, .216), (.9, .222), (2.2, .268)], .315)),
    S.ring(-2.430, S.off(-.040), 2.410, S.yl(.190, [(-2.1, .198), (-.9, .228), (.9, .234), (2.2, .278)], .325)),
    S.ring(-2.505, S.off(-.010), 2.478, y3),
    S.ring(-2.548, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.506, y4),
    S.ring(-2.534, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.470, y5),
    S.ring(-2.515, S.off(-.006), 2.535, y6),
    S.ring(-2.500, XSH, 2.560, None),
]
crown = [K(.002), K(0), K(.002), S.crown(y3, y4, y3, y6, BULGE, .003), K(0), S.crown(y5, y6, y3, y6, BULGE, 0), K(.001)]
hh = [K(0), K(.004), K(.004), K(.007), K(.0030), K(.0022), K(.005)]
S.arches("round")
S.body(rings, crown, hh, top, lambda u: .013 + .005 * smooth(u, .62, 1.0) * (1 - smooth(u, 4.9, 5.28)))

# ── cabin: fast windscreen, roof line runs out to the tail ──
S.cabin(**CABIN["fastback"],
        XB=L([(-1.0, .735), (-.5, .764), (.2, .778), (.8, .768), (1.5, .715), (2.1, .620)]), XT=L([(-.4, .535), (0, .562), (.45, .570), (1.0, .545), (1.7, .470)]))
S.MOCK_DLO = 1.28
