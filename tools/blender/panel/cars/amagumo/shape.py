"""amagumo: feature lines. Mid-engine wedge, lowest body of the game; own design. Metres, front = -z."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form


class Mid(Form):
    """adds the channel in the door that feeds the side intake: crisp upper edge, rounded valley, lower side running out flush.
    The valley starts right under the edge and sinks to the middle at the intake: the surface twists from facing up to facing down,
    so its reflection runs from light to dark. In front the depth eases in from nothing"""
    DEPTH, FACE = .070, .300
    edge = staticmethod(lambda z: .566 + .150 * (np.asarray(z, float) + .55))                        # upper line, climbs to the rear
    run = staticmethod(lambda z: np.clip((np.asarray(z, float) + .55) / 1.17, 0, 1.05))             # 0 at the point, 1 at the intake
    valley = staticmethod(lambda r: .085 + .095 * r ** 1.5)

    def deform(s, P, u, t, inn):
        P = super().deform(P, u, t, inn)
        y, z = P[:, 1], P[:, 2]
        r = s.run(z); e = np.clip((s.edge(z) - y) / np.maximum(r, 1e-6), 0, s.FACE)                 # distance below the upper line, in units of the run
        p = s.valley(r)
        f = np.where(e < p, np.sin(.5 * np.pi * np.minimum(e / p, 1)), .5 + .5 * np.cos(np.pi * np.clip((e - p) / (s.FACE - p), 0, 1)))
        d = s.DEPTH * r ** 1.7 * f * (1 - smooth(z, .640, .765)) * (t < 6.9)
        return P + np.stack([inn[:, 0] * d, 0 * d, inn[:, 1] * d], 1)


XP = L([(-2.40, .800), (-2.0, .868), (-1.45, .908), (-1.15, .900), (-.55, .868), (0, .862), (.6, .884), (1.25, .922), (1.75, .918), (2.25, .850)])
S = Mid(wb=2.63, R=.340, RA=.370, tyre=.275, XP=XP, zn=(-1.96, 1.90),
        bow=L([(0, 0), (.20, .012), (.45, .070), (.70, .165), (.92, .30), (1.0, .36)]), bowr=L([(0, 0), (.30, .002), (.58, .022), (.85, .075), (1.0, .125)]),
        drop=.0, rake=1.0, wedge=1.0, crest=(.046, .066), crest_len=(.55, .60, .62, .62), shelf=(.002, .034), rise=.014, haunch=.010, tuck=(.016, .050), kick=.040, flare=(.014, .016), splitter=.060, brow=.016)

YSH = S.hips(S.wedged(L([(-2.45, .470), (-2.15, .530), (-1.75, .708), (-1.33, .858), (-.95, .796), (-.4, .790), (.3, .828), (.9, .872), (1.4, .890), (1.9, .888), (2.4, .880)])))
XSH = lambda z: S.XP(z) - .050
X1 = L([(-2.45, .20), (-1.7, .27), (-1.1, .40), (-.5, .50), (.6, .50), (1.3, .47), (2.4, .50)])      # valley between the wing crests in front, spines behind
X1B = lambda z: X1(z) + .085
X2 = L([(-2.45, .66), (-1.9, .700), (-1.1, .700), (0, .690), (1.2, .700), (2.4, .700)])
D0 = L([(-2.45, .012), (-2.10, .010), (-1.70, -.026), (-1.33, -.080), (-.95, .006), (0, .030), (1.0, .020), (1.5, -.006), (2.0, -.010), (2.4, -.008)])
D1 = L([(-2.45, .012), (-2.10, .009), (-1.70, -.036), (-1.33, -.096), (-.95, -.006), (0, .028), (1.0, .018), (1.5, -.006), (2.0, -.010), (2.4, -.008)])
D2 = L([(-2.45, .010), (-2.06, .012), (-1.6, .010), (-.9, .012), (0, .012), (1.0, .016), (1.6, .016), (2.4, .008)])
Y0 = S.kicked(YSH, 2.14, run=.34)
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D1(z)), (X1B, lambda z: Y0(z) + D2(z) + (D1(z) - D2(z)) * .35), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(.002), K(.002)], [0, .008, .010, .010, 0])
S.creases = [(X1, .008, -2.05, -1.13), (X1B, .010, -2.05, -1.13)]
S.X2, S.YSH = X2, Y0

y3 = S.yl(.285, [(-1.9, .315), (-.9, .350), (.9, .390), (1.9, .400)], .400)
y4, y5, _ = S.belt(.395, .560, (.455, .530, .600, .575), shelf=(.014, .0105, .0105, .014))
y6 = S.yl(.468, [(-1.96, .570), (-1.33, .742), (-.65, .712), (.3, .745), (.9, .800), (1.33, .818), (1.95, .822)], .838)
BULGE = .010
LINE = lambda z: .0055 * (1 - S.flankwise(1.0)(S.u(z)))            # the bumper shelf runs out on the flank: the doors carry the hollow instead of a line
rings = [
    S.ring(-2.235, S.off(-.060), 2.010, S.yl(.112, [(-1.9, .115), (-.9, .125), (.9, .130), (1.9, .175)], .230), b=.80),
    S.ring(-2.290, S.off(-.006), 2.060, S.yl(.150, [(-1.9, .160), (-.9, .200), (.9, .205), (1.9, .250)], .300), b=.86),
    S.ring(-2.276, S.off(-.030), 2.050, S.yl(.160, [(-1.9, .170), (-.9, .214), (.9, .218), (1.9, .262)], .312), b=.86),
    S.ring(-2.300, S.off(-.006), 2.110, y3, b=.94),
    S.ring(-2.285, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.132, y4),
    S.ring(-2.262, S.off(S.arc(y5, y3, y6, BULGE, more=lambda z: -LINE(z))), 2.100, y5),
    S.ring(-2.225, S.off(-.007), 2.128, y6),
    S.ring(-2.170, XSH, 2.168, None),
]
crown = [K(.002), K(0), K(.002), S.crown(y3, y4, y3, y6, BULGE, .003), K(0), S.crown(y5, y6, y3, y6, BULGE, .001), K(.0015)]
hh = [K(0), K(.004), K(.004), K(.007), K(.0028), K(.0016), K(.005)]
hs = lambda u: .016 + .006 * smooth(u, .62, 1.0) * (1 - smooth(u, 4.9, 5.28)) - .005 * smooth(u, 4.9, 5.28)
S.arches("lip", pw=2.6)
S.body(rings, crown, hh, top, hs)
S.TRACK[0] -= .007                                   # the low front wing leaves little room above a lowered tyre

# ── canopy: screen starts over the front axle, roof runs out like a drop over the engine ──
S.cabin(zw=(-1.050, 2.35), zb=(1.560, 2.75), y0=.820, ys=(.735, .915, 1.055), XB=L([(-1.2, .690), (-.6, .745), (0, .755), (.6, .715), (1.2, .630), (1.7, .55)]), XT=L([(-.6, .500), (-.1, .545), (.3, .535), (.8, .470), (1.2, .400)]),
        YR=L([(-.8, 1.020), (-.42, 1.090), (-.05, 1.118), (.25, 1.116), (.65, 1.085), (1.1, 1.020)]), bow=(.20, .15, .11), bowr=(.10, .09, .07), hr=(.15, .14, .13), zn=(-.85, .95))
S.MOCK_DLO = .62
