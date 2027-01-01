"""coldharrow – feature lines. 1987 turbo coupe: straight edges, three boxes, upright rear screen, knife-edge wings, box arches, bonnet bulge; own design.
Metres, front = -z. Plain curves, the stance (panel/form.py) adds wedge, hips, arches and track."""
import numpy as np
from panel.surf import Line as L, K, Top, smooth
from panel.form import Form, CABIN

XP = L([(-2.5, .852), (-2.0, .872), (-1.37, .880), (-.5, .876), (.5, .876), (1.37, .884), (2.0, .874), (2.5, .850)])
S = Form(wb=2.74, R=.345, RA=.375, tyre=.270, XP=XP, zn=(-2.150, 2.130), drop=.052, wedge=.6, rake=1.0, crest=(.016, .030), crest_len=(.60, .70, .80, .70), shelf=(.003, .008), rise=.006,
         haunch=.004, tuck=(.006, .014), kick=.014, flare=(.040, .050), splitter=.056, brow=.022,
         bow=L([(0, 0), (.4, .003), (.75, .022), (1.0, .050)]), bowr=L([(0, 0), (.4, .003), (.75, .018), (1.0, .040)]))

# ── top: flat bonnet between raised wing edges, hard-edged bulge down the middle ──
YSH = S.hips(S.wedged(L([(-2.5, .768), (-2.1, .792), (-1.5, .822), (-.8, .852), (.3, .868), (1.2, .882), (1.9, .888), (2.5, .886)])))
Y0 = S.kicked(YSH, 2.30, run=.14)
XSH = lambda z: S.XP(z) - .022
X1 = L([(-2.5, .235), (-1.6, .260), (-.8, .275), (.4, .30), (2.5, .30)])
X1B = lambda z: X1(z) + .030
X2 = L([(-2.5, .765), (-.8, .775), (.5, .775), (1.5, .765), (2.5, .750)])
D0 = L([(-2.5, .004), (-2.16, .005), (-1.96, .046), (-1.55, .060), (-.80, .060), (-.4, .03), (.6, .010), (1.6, .006), (2.5, .004)])
D2 = L([(-2.5, .002), (-2.16, .003), (-1.6, .003), (-.8, .004), (0, .006), (1.6, .002), (2.5, .002)])
D1 = lambda z: D2(z) + (D0(z) - D2(z)) * .92
top = Top([(X1, lambda z: Y0(z) + D0(z)), (X1, lambda z: Y0(z) + D1(z)), (X1B, lambda z: Y0(z) + D2(z) + (D1(z) - D2(z)) * .06), (X2, lambda z: Y0(z) + D2(z)), (XSH, Y0)],
          [K(0), K(0), K(.001), K(.001)], [0, .006, .006, .006, 0])
S.creases = [(X1, .006, -2.20, -.80), (X1B, .006, -2.20, -.80)]
S.X2, S.YSH = X2, Y0

# ── rings: upright nose and tail, bumpers stand out like shelves ──
y3 = S.yl(.395, [(-2.05, .395), (-.9, .385), (.9, .395), (2.05, .430)], .430)
y4, y5, LINE = S.belt(.562, .610, (.545, .548, .552, .590), shelf=(.014, .0105, .0105, .014), depth=.0045)
y6 = S.yl(.745, [(-2.05, .752), (-1.37, .778), (-.5, .792), (.6, .808), (1.37, .818), (2.05, .826)], .828)
BULGE = .010
R_ = dict(hf=.085, hr=.080)
rings = [
    S.ring(-2.255, S.off(-.050), 2.240, S.yl(.155, [(-2.05, .155), (-.9, .158), (.9, .162), (2.05, .190)], .225), **R_),
    S.ring(-2.325, S.off(-.012), 2.300, S.yl(.200, [(-2.05, .204), (-.9, .232), (.9, .236), (2.05, .262)], .290), **R_),
    S.ring(-2.312, S.off(-.028), 2.289, S.yl(.209, [(-2.05, .213), (-.9, .243), (.9, .247), (2.05, .272)], .300), **R_),
    S.ring(-2.336, S.off(-.005), 2.322, y3, **R_),
    S.ring(-2.340, S.off(S.arc(y4, y3, y6, BULGE, more=LINE)), 2.330, y4, **R_),
    S.ring(-2.298, S.off(S.arc(y5, y3, y6, BULGE, more=-LINE)), 2.286, y5, **R_),
    S.ring(-2.292, S.off(-.006), 2.290, y6, **R_),
    S.ring(-2.262, XSH, 2.300, None, **R_),
]
crown = [K(.001), K(0), K(.001), S.crown(y3, y4, y3, y6, BULGE, .002), K(0), S.crown(y5, y6, y3, y6, BULGE, .001), K(.0008)]
hh = [K(0), K(.004), K(.004), K(.006), K(.0030), K(.0018), K(.005)]
S.arches("box")
S.body(rings, crown, hh, top, lambda u: .011 + .003 * smooth(u, .62, 1.0) * (1 - smooth(u, S.U1, S.U1 + .28)))

# ── cabin: upright, flat roof, rear screen nearly vertical ──
S.cabin(zw=(-.660, 1.68), zb=(1.270, .62), y0=.900, ys=(.845, 1.065, 1.290), crown=.014,
        YR=L([(-.5, 1.262), (-.10, 1.318), (.25, 1.336), (.60, 1.336), (.95, 1.322), (1.3, 1.29)]),
        XB=L([(-1.0, .745), (-.5, .758), (.2, .764), (.8, .760), (1.5, .735)]), XT=L([(-.4, .600), (0, .618), (.45, .624), (.9, .616), (1.2, .605)]),
        bow=(.10, .08, .07), bowr=(.05, .04, .035), hf=(.10, .095, .09), hr=(.085, .08, .075), edge=(.36, .625, .018), zn=(-.56, .95))
