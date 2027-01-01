"""wheels.glb – rims 0–7 for sale, 8–12 stock wheels, 13–18 old cars, tyre, brake disc and caliper. Axis X, outside +X, tyre radius 1.0, width 0.7, rim radius 0.70"""
import numpy as np
from neon import finish
from neon.glb import Asset
from neon.mesh import Mesh, join, unit
from neon.prims import revolve, grid, loft, extrude, disc_fan, box, tube

A = Asset()
pi = np.pi


def pol(r, a, x):
    r, a, x = np.broadcast_arrays(r, a, x)
    return np.stack([x, r * np.cos(a), r * np.sin(a)], -1)


def ring(prof, segs=48, angle=32):
    """prof [(r, x)]"""
    return revolve(prof, segs, axis=(1, 0, 0), angle=angle)


def arcs(cx, cr, r, a0, a1, n):
    t = np.radians(np.linspace(a0, a1, n))
    return [(cr + r * np.sin(q), cx + r * np.cos(q)) for q in t]


def barrel(face=0.20, lip_x=0.315, step=0.60, lipmat="Rim", dish="RimDark", lipw=0.0, segs=56):
    """outer lip, optional stepped dish and the inner barrel (visible through the spokes)"""
    out = {}
    lip = [(0.695, lip_x - 0.055), (0.715, lip_x - 0.03), (0.72, lip_x - 0.008), (0.712, lip_x), (0.697, lip_x + 0.002), (0.684, lip_x - 0.006), (0.676, lip_x - 0.03)]
    lip += [(0.668, lip_x - 0.06 - lipw * 0.5), (0.652, face + 0.02), (0.640, face)]
    out.setdefault(lipmat, []).append(ring(lip, segs))
    inn = [(0.640, face), (0.628, face - 0.05), (0.622, 0.0), (0.622, -0.24), (0.66, -0.29), (0.70, -0.31), (0.705, -0.325), (0.695, -0.33), (0.64, -0.30)]
    out.setdefault(dish, []).append(ring(inn, segs // 2 + 8))
    return out


def spoke(n, r, w, x, t, a0=0.0, twist=None, conc=0.0, edge=0.016, back=0.75, angle=33):
    """n lofted spokes. arrays over stations r: width w, front face x, thickness t, twist angle"""
    r, w, x, t = [np.asarray(q, float) for q in np.broadcast_arrays(r, w, x, t)]
    tw = np.zeros(len(r)) if twist is None else np.asarray(twist, float)
    ms = []
    e = np.minimum(edge, w * 0.22)
    S = []
    for i in range(len(r)):
        h = w[i] / 2
        s = np.array([-h * back, -h, -h, -h + e[i] * 0.35, -h + e[i], 0, h - e[i], h - e[i] * 0.35, h, h, h * back])
        d = np.array([-t[i], -t[i] * 0.55, -e[i], -e[i] * 0.3, 0, -conc, 0, -e[i] * 0.3, -e[i], -t[i] * 0.55, -t[i]])
        an = tw[i] + np.arctan2(s, r[i])
        rr = np.hypot(r[i], s) * 0 + r[i] / np.cos(np.arctan2(s, r[i]) * 0)
        S.append(pol(rr, an, x[i] + d))
    m = loft(S, cap=False, angle=angle)
    for k in range(n):
        a = a0 + 2 * pi * k / n
        c, s_ = np.cos(a), np.sin(a)
        ms.append(m.transform([[1, 0, 0], [0, c, -s_], [0, s_, c]]))
    q = join(ms)
    return orient(q)


def orient(m):
    """front faces must look along +x: flip if the majority of the forward surface looks back"""
    f = m.f
    c = np.cross(m.v[f[:, 1]] - m.v[f[:, 0]], m.v[f[:, 2]] - m.v[f[:, 0]])
    g = (c * m.n[f].sum(1)).sum(1)
    m.f = np.where((g < 0)[:, None], f[:, ::-1], f)
    return m


def loft_fix(m):
    return m


def hub(x, r=0.15, lugs=5, depth=0.10, cap="Rim", face="Rim", nutr=0.092, dome=0.012, capr=0.055, segs=30):
    out = {face: [ring([(r * 1.02, x - depth), (r, x - 0.012), (r * 0.96, x - 0.002), (r * 0.9, x), (capr + 0.012, x), (capr + 0.008, x - 0.006)], segs)],
           cap: [ring([(capr + 0.008, x - 0.006), (capr + 0.002, x + 0.012), (capr * 0.86, x + 0.018), (capr * 0.8, x + 0.013), (capr * 0.5, x + 0.013 + dome * .6), (0.0, x + 0.013 + dome)], 20)]}
    if cap == face:
        out = {cap: [ring([(r * 1.02, x - depth), (r, x - 0.012), (r * 0.96, x - 0.002), (r * 0.9, x), (capr + 0.012, x), (capr + 0.008, x - 0.006)], segs),
                     ring([(capr + 0.008, x - 0.006), (capr + 0.002, x + 0.012), (capr * 0.86, x + 0.018), (capr * 0.8, x + 0.013), (capr * 0.5, x + 0.013 + dome * .6), (0.0, x + 0.013 + dome)], 20)]}
    nuts, wells = [], []
    for k in range(lugs):
        a = 2 * pi * k / lugs + pi / lugs
        c = pol(nutr, a, 0.0)
        nuts.append(ring([(0.0145, x - 0.01), (0.0145, x + 0.016), (0.011, x + 0.024), (0, x + 0.025)], 6, 25).transform(t=c))
        wells.append(disc_fan(pol(0.022, np.linspace(0, 2 * pi, 10, endpoint=False), x + 0.0015) + c, False))
    for w in wells:
        if w.n[:, 0].sum() < 0:
            w.f = w.f[:, ::-1]; w.n = -w.n
    out.setdefault("Chrome", []).extend(nuts)
    out.setdefault("RimDark", []).extend(wells)
    return out


def put(i, *parts):
    for p in parts:
        for k, l in p.items():
            for m in (l if isinstance(l, list) else [l]):
                A.add(f"rim_{i}", k, m)
    A.nodes.setdefault(f"rim_{i}", {})


R = np.array([0.10, 0.17, 0.27, 0.40, 0.52, 0.60, 0.652])
lerp = lambda a, b, p=1.0: a + (b - a) * ((R - R[0]) / (R[-1] - R[0])) ** p

# 0 – forged six spoke
put(0, barrel(0.22), {"Rim": [spoke(6, R, [0.15, 0.135, 0.115, 0.110, 0.122, 0.155, 0.21], [0.175, 0.178, 0.19, 0.212, 0.232, 0.238, 0.236], 0.075, conc=0.012)]}, hub(0.185, 0.165, 6))
# 1 – five twin spokes
tw = lerp(0.20, 0.155)
tws = np.array([0.36, 0.30, 0.235, 0.205, 0.195, 0.195, 0.20])
put(1, barrel(0.22), {"Rim": [spoke(5, R, [0.05, 0.05, 0.05, 0.052, 0.058, 0.068, 0.09], lerp(0.165, 0.245, 0.8), 0.07, twist=s * tws, edge=0.012) for s in (-1, 1)]}, hub(0.182, 0.16, 5))
# 2 – cross-spoke mesh with stepped polished lip
q = {"Rim": []}
Rm = np.array([0.13, 0.22, 0.33, 0.44, 0.53, 0.575])
for s in (-1, 1):
    q["Rim"].append(spoke(16, Rm, [0.026, 0.024, 0.024, 0.026, 0.03, 0.042], [0.165, 0.17, 0.176, 0.184, 0.19, 0.19], 0.045, twist=s * np.linspace(-0.02, 0.36, 6), edge=0.008))
bolts = [ring([(0.0085, 0.19), (0.0085, 0.203), (0.005, 0.207), (0, 0.207)], 6, 25).transform(t=pol(0.598, 2 * pi * k / 32, 0.0)) for k in range(32)]
q["Rim"].append(ring([(0.560, 0.15), (0.560, 0.186), (0.566, 0.192), (0.618, 0.192), (0.624, 0.186), (0.63, 0.17)], 56))
q["Chrome"] = bolts
put(2, barrel(0.17, lipmat="Chrome", lipw=0.02), q, hub(0.178, 0.15, 5, cap="Chrome", capr=0.075, dome=0.02))
# 3 – deep dish five spoke
q = {"RimDark": [spoke(5, np.array([0.10, 0.19, 0.30, 0.42, 0.52, 0.57]), [0.16, 0.16, 0.165, 0.18, 0.205, 0.24], [0.125, 0.125, 0.12, 0.115, 0.112, 0.11], 0.05, conc=0.010)]}
q["RimDark"].append(ring([(0.545, 0.06), (0.545, 0.108), (0.55, 0.113), (0.602, 0.113), (0.61, 0.10)], 56))
q["Chrome"] = [ring([(0.0085, 0.11), (0.0085, 0.122), (0.005, 0.126), (0, 0.126)], 6, 25).transform(t=pol(0.578, 2 * pi * k / 30, 0.0)) for k in range(30)]
put(3, barrel(0.09, lipmat="Rim", lipw=0.13), q, hub(0.135, 0.15, 5, cap="Chrome", face="RimDark"))
# 4 – turbine
q = {"Rim": [spoke(15, np.array([0.17, 0.24, 0.33, 0.43, 0.53, 0.61, 0.652]), [0.035, 0.040, 0.05, 0.062, 0.078, 0.092, 0.105], [0.17, 0.185, 0.20, 0.212, 0.222, 0.228, 0.226], 0.085, twist=0.42 * np.linspace(0, 1, 7) ** 1.3, edge=0.010, back=0.5)]}
put(4, barrel(0.21), q, hub(0.185, 0.20, 5, capr=0.07))
# 5 – ten slim spokes, motorsport style
put(5, barrel(0.23), {"Rim": [spoke(10, R, [0.064, 0.05, 0.043, 0.042, 0.048, 0.062, 0.095], lerp(0.155, 0.246, 0.7), 0.075, edge=0.012)]}, hub(0.172, 0.155, 5))
# 6 – classic muscle five spoke with dark centre and polished lip
Rt = np.array([0.10, 0.18, 0.28, 0.40, 0.50, 0.58, 0.635])
q = {"Rim": [spoke(5, Rt, [0.12, 0.112, 0.10, 0.094, 0.10, 0.122, 0.17], [0.205, 0.215, 0.212, 0.196, 0.176, 0.160, 0.150], 0.07, conc=-0.016, edge=0.03, back=0.8)],
     "RimDark": [ring([(0.10, 0.10), (0.24, 0.12), (0.30, 0.09), (0.33, 0.03)], 40)]}
put(6, barrel(0.13, lipmat="Chrome", lipw=0.08), q, hub(0.21, 0.13, 5, cap="Chrome", capr=0.06, dome=0.03, nutr=0.098))
# 7 – drag beadlock
q = {"RimDark": [spoke(5, R, [0.17, 0.15, 0.125, 0.115, 0.13, 0.16, 0.20], [0.15, 0.155, 0.165, 0.18, 0.19, 0.195, 0.195], 0.055, conc=0.014),
                 spoke(5, R[2:], [0.045, 0.035, 0.035, 0.042, 0.06], [0.14, 0.155, 0.17, 0.18, 0.182], 0.04, a0=pi / 5, edge=0.008)],
     "Rim": [ring([(0.625, 0.255), (0.622, 0.320), (0.628, 0.330), (0.708, 0.330), (0.716, 0.322), (0.716, 0.28)], 56)],
     "Chrome": [ring([(0.0125, 0.325), (0.0125, 0.343), (0.008, 0.349), (0, 0.349)], 6, 25).transform(t=pol(0.668, 2 * pi * k / 24, 0.0)) for k in range(24)]}
put(7, barrel(0.18, lipw=0.02), q, hub(0.165, 0.17, 5, cap="Chrome", face="RimDark"))
# ── stock wheels, one family per kind of car (not for sale, see STOCK_RIM in src/render/car.ts) ──
# 8 – seven flat spokes, small tuner cars
put(8, barrel(0.22), {"Rim": [spoke(7, R, [0.13, 0.10, 0.084, 0.080, 0.092, 0.118, 0.165], lerp(0.170, 0.240, .8), 0.07, conc=0.006, edge=0.012)]}, hub(0.182, 0.155, 5))
# 9 – eighties star: eight short spokes in a stepped bright dish
Rs = np.array([0.12, 0.20, 0.30, 0.40, 0.48, 0.545])
put(9, barrel(0.13, lipw=0.08), {"Rim": [spoke(8, Rs, [0.075, 0.072, 0.078, 0.092, 0.118, 0.160], [0.150, 0.155, 0.158, 0.156, 0.150, 0.142], 0.06, edge=0.014, conc=0.004), ring([(0.530, 0.09), (0.532, 0.140), (0.540, 0.146), (0.612, 0.140), (0.622, 0.12)], 56)]}, hub(0.160, 0.16, 5, capr=0.07))
# 10 – steel wheel with five windows, bright trim ring and cap
Rl = np.array([0.12, 0.20, 0.30, 0.42, 0.50, 0.57, 0.63])
put(10, barrel(0.15, lipmat="Chrome", lipw=0.05), {"Rim": [spoke(5, Rl, [0.16, 0.24, 0.335, 0.40, 0.45, 0.56, 0.74], [0.165, 0.185, 0.200, 0.196, 0.178, 0.160, 0.150], 0.05, edge=0.02, conc=-0.01, back=0.9)]}, hub(0.180, 0.17, 5, cap="Chrome", face="Rim", capr=0.10, dome=0.03, nutr=0.128))
# 11 – modern split spokes, dark sides with a bright face
for s, w0 in ((-1, 0), (1, 0)):
    put(11, {"RimDark": [spoke(5, R, [0.075, 0.066, 0.058, 0.056, 0.060, 0.074, 0.10], lerp(0.160, 0.236, .7), 0.085, twist=s * np.array([0.10, 0.10, 0.125, 0.165, 0.20, 0.225, 0.24]), edge=0.010)],
             "Rim": [spoke(5, R[1:], [0.040, 0.034, 0.032, 0.035, 0.044, 0.06], lerp(0.160, 0.236, .7)[1:] + 0.006, 0.012, twist=s * np.array([0.10, 0.125, 0.165, 0.20, 0.225, 0.24]), edge=0.005)]})
put(11, barrel(0.23, lipmat="RimDark"), hub(0.178, 0.15, 5, face="RimDark"))
# 12 – wide concave five spoke, modern muscle
put(12, barrel(0.22), {"Rim": [spoke(5, R, [0.17, 0.165, 0.160, 0.165, 0.185, 0.225, 0.29], lerp(0.120, 0.245, 1.3), 0.09, conc=0.022, edge=0.014)]}, hub(0.140, 0.16, 5, face="RimDark"))

# ── wheels of the old cars (13 and up; tall tyres, whitewalls and drums come from `extras.era` of the car, see src/render/car.ts) ──
def slots(n, r, x, w, h, out=.0015, k=10, a0=0.0):
    """dark oval windows lying on a disc: r, x centre, w along the circle, h radial, x may be a function of r"""
    L = []
    for i in range(n):
        a = a0 + 2 * pi * i / n; q = np.linspace(0, 2 * pi, k, endpoint=False)
        rr = r + h * np.sin(q); m_ = disc_fan(pol(rr, a + w * np.cos(q) / r, (x(rr) if callable(x) else x) + out), False)
        L.append(m_ if m_.n[:, 0].sum() > 0 else m_.flip())
    return L


prof_x = lambda P: (lambda r: np.interp(r, [q[0] for q in P[::-1]], [q[1] for q in P[::-1]]))
# 13 – hot rod: enamelled steel, narrow bright ring, small cap with a step
D13 = [(0.645, 0.118), (0.615, 0.104), (0.575, 0.104), (0.520, 0.130), (0.465, 0.162), (0.425, 0.168), (0.385, 0.160), (0.345, 0.150), (0.300, 0.146)]
put(13, barrel(0.12, lipmat="Chrome", lipw=0.0, dish="Rim"), {"Rim": [ring(D13, 64)], "RimDark": slots(16, 0.548, prof_x(D13), 0.034, 0.014),
    "Chrome": [ring([(0.335, 0.140), (0.340, 0.168), (0.334, 0.184), (0.318, 0.194), (0.290, 0.198), (0.272, 0.198), (0.262, 0.206), (0.235, 0.222), (0.170, 0.243), (0.090, 0.254), (0, 0.257)], 48)]})
# 14 – custom: spun full disc with one deep groove and a three-armed spinner
put(14, barrel(0.16, lipmat="Chrome"), {"Chrome": [ring([(0.664, 0.235), (0.662, 0.262), (0.650, 0.274), (0.600, 0.276), (0.520, 0.262), (0.455, 0.238), (0.440, 0.226), (0.428, 0.226), (0.418, 0.240), (0.360, 0.268), (0.260, 0.296), (0.140, 0.312), (0.115, 0.313)], 64),
    ring([(0.115, 0.305), (0.112, 0.345), (0.095, 0.366), (0.050, 0.380), (0, 0.384)], 30),
    spoke(3, np.array([0.06, 0.13, 0.22, 0.30, 0.355, 0.375]), [0.11, 0.095, 0.072, 0.052, 0.034, 0.012], [0.362, 0.356, 0.342, 0.322, 0.305, 0.296], 0.03, conc=-0.014, edge=0.02)],
    "Rim": [ring([(0.668, 0.232), (0.664, 0.240), (0.655, 0.238)], 48)]})
# 15 – fifties cruiser: bright cap with thirty fins round an enamel field and a pointed centre
q = {"Chrome": [ring([(0.664, 0.225), (0.664, 0.262), (0.650, 0.274), (0.622, 0.272), (0.606, 0.250)], 64), ring([(0.606, 0.236), (0.380, 0.262), (0.372, 0.276), (0.345, 0.286), (0.325, 0.280), (0.318, 0.262)], 60),
    spoke(30, np.array([0.380, 0.45, 0.53, 0.606]), [0.020, 0.022, 0.026, 0.030], [0.282, 0.280, 0.274, 0.264], 0.03, conc=-0.004, edge=0.008, back=.9),
    ring([(0.150, 0.262), (0.146, 0.290), (0.120, 0.318), (0.070, 0.352), (0.030, 0.376), (0, 0.384)], 30)], "Rim": [ring([(0.322, 0.262), (0.240, 0.276), (0.148, 0.284)], 48)]}
put(15, barrel(0.16, lipmat="Chrome"), q)
# 16 – wire wheel: two crossed fans of spokes, knock-off nut with two ears
wires = []
for rows, r0, x0, x1, sp, n in ((0, 0.105, 0.225, 0.095, 0.30, 24), (1, 0.118, 0.040, 0.075, 0.42, 24)):
    for i in range(n):
        for sgn in (-1, 1):
            a = 2 * pi * (i + .25 * sgn + .5 * rows) / n
            wires.append(tube([pol(r0, a, x0)[()], pol(0.630, a + sgn * sp, x1)[()]], 0.0088, 5, cap=False))
ears = spoke(2, np.array([0.02, 0.07, 0.12, 0.155, 0.170]), [0.070, 0.062, 0.060, 0.050, 0.020], [0.322, 0.328, 0.338, 0.345, 0.345], 0.022, a0=.5, conc=-0.006, edge=0.01)
put(16, {"Chrome": [ring([(0.695, 0.262), (0.715, 0.288), (0.720, 0.310), (0.712, 0.318), (0.697, 0.319), (0.684, 0.312), (0.676, 0.285), (0.668, 0.240), (0.650, 0.190), (0.640, 0.130), (0.632, 0.085), (0.632, 0.0)], 64), *wires,
    ring([(0.125, -0.02), (0.125, 0.05), (0.096, 0.07), (0.092, 0.19), (0.112, 0.215), (0.114, 0.240), (0.100, 0.262), (0.075, 0.270)], 32), ring([(0.085, 0.262), (0.082, 0.300), (0.060, 0.326), (0.030, 0.336), (0, 0.338)], 8, 25), ears],
    "Rim": [ring([(0.632, 0.0), (0.632, -0.24), (0.66, -0.29), (0.70, -0.31), (0.705, -0.325), (0.695, -0.33), (0.64, -0.30)], 40)]})
# 17 – streamline: closed, gently domed enamel disc with three fine ridges and a small bright boss
put(17, barrel(0.18, lipmat="Chrome"), {"Rim": [ring([(0.662, 0.240), (0.655, 0.262), (0.630, 0.272), (0.585, 0.279), (0.580, 0.286), (0.572, 0.286), (0.567, 0.282), (0.505, 0.291), (0.500, 0.298), (0.492, 0.298), (0.487, 0.294), (0.425, 0.301), (0.420, 0.308), (0.412, 0.308), (0.407, 0.304), (0.300, 0.314), (0.180, 0.321), (0.130, 0.322)], 64)],
    "Chrome": [ring([(0.150, 0.315), (0.147, 0.334), (0.130, 0.344), (0.080, 0.354), (0, 0.358)], 36)]})
# 18 – small steel wheel of the sixties: ten round holes, flat cap
D18 = [(0.645, 0.150), (0.610, 0.140), (0.560, 0.150), (0.500, 0.176), (0.430, 0.196), (0.360, 0.196), (0.300, 0.180), (0.250, 0.176)]
put(18, barrel(0.15, lipmat="Rim", dish="Rim"), {"Rim": [ring(D18, 64)], "RimDark": slots(10, 0.478, prof_x(D18), 0.046, 0.040, k=14),
    "Chrome": [ring([(0.262, 0.170), (0.262, 0.196), (0.250, 0.210), (0.200, 0.220), (0.185, 0.214), (0.120, 0.224), (0, 0.232)], 40)]})
# drum brake with fins and back plate, in place of disc and caliper
A.add("drum", "RimDark", ring([(0.0, 0.085), (0.20, 0.085), (0.30, 0.060), (0.50, 0.050), (0.525, 0.035)] + [(r, x) for k in range(6) for r, x in ((0.525, .030 - k * .028), (0.545, .028 - k * .028), (0.545, .018 - k * .028), (0.525, .016 - k * .028))] + [(0.530, -0.150), (0.515, -0.165), (0.30, -0.175), (0.12, -0.200), (0.0, -0.205)], 48))

# ── tyre ─────────────────────────────────────────────────────────────────────
half = []
half += [(0.700, 0.268), (0.712, 0.300), (0.730, 0.322), (0.748, 0.330), (0.752, 0.338), (0.768, 0.341), (0.772, 0.336), (0.820, 0.3475), (0.850, 0.350), (0.854, 0.3455), (0.880, 0.344),
         (0.915, 0.334), (0.945, 0.318), (0.968, 0.296), (0.984, 0.268), (0.9925, 0.236)]
g = lambda c, w, d, r0, r1: [(r0, c + w), (r0 - d, c + w - 0.004), (r1 - d, c - w + 0.004), (r1, c - w)]
half += g(0.180, 0.012, 0.020, 0.9965, 0.9975) + g(0.066, 0.013, 0.021, 0.9995, 1.0)
half += [(1.0, 0.0)]
prof = np.array(half + [(r, -x) for r, x in half[::-1][1:]])
N = 48
an = np.linspace(0, 2 * pi, N + 1)
P = pol(prof[:, 0][None], an[:, None], prof[:, 1][None])
seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
m = grid(P, angle=38)
if (m.n * (m.v * [0, 1, 1])).sum() < 0:
    m = m.flip()
# uv: u = 24 pitches round the tyre, v = 0..1 across the section (outside -> inside)
from scipy.spatial import cKDTree
key = np.stack([np.arctan2(m.v[:, 2], m.v[:, 1]) % (2 * pi), np.hypot(m.v[:, 1], m.v[:, 2]) * 3, m.v[:, 0] * 3], 1)
gi, gj = np.meshgrid(np.arange(N), np.arange(len(prof)), indexing="ij")
t = cKDTree(np.stack([an[gi.ravel()], prof[gj.ravel(), 0] * 3, prof[gj.ravel(), 1] * 3], 1))
_, ix = t.query(key)
u = gi.ravel()[ix].astype(float)
v = seg[gj.ravel()[ix]] / seg[-1]
fu = u[m.f]
wrap = (fu.max(1) - fu.min(1)) > N / 2
vv, ff, nn, uu, vv2 = [m.v], m.f.copy(), [m.n], [u], [v]
c = len(m.v)
for fi in np.flatnonzero(wrap):
    for k in range(3):
        if u[m.f[fi, k]] < N / 2:
            j = m.f[fi, k]
            vv.append(m.v[j][None]); nn.append(m.n[j][None]); uu.append([u[j] + N]); vv2.append([v[j]])
            ff[fi, k] = c; c += 1
uv = np.stack([np.concatenate(uu) / N * 24, np.concatenate(vv2)], 1)
tire = Mesh(np.concatenate(vv), ff, np.concatenate(nn), uv)
A.add("tire", "Tire", tire)

# ── brake disc (ventilated, drilled) ─────────────────────────────────────────
xo, xi = 0.030, -0.030
f = [(0.27, xo), (0.505, xo), (0.51, xo - 0.003), (0.51, xo - 0.018), (0.49, xo - 0.018)]
b = [(0.49, xi + 0.018), (0.51, xi + 0.018), (0.51, xi + 0.003), (0.505, xi), (0.27, xi)]
A.add("disc", "Disc", ring(f, 56)); A.add("disc", "Disc", ring(b, 56))
A.add("disc", "RimDark", ring([(0.488, xo - 0.018), (0.488, xi + 0.018)], 40))
vanes = [box((0, 0.497, 0), (0.026, 0.024, 0.006), 0).transform([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]) for a in np.arange(40) * 2 * pi / 40]
A.add("disc", "Disc", join(vanes))
A.add("disc", "RimDark", ring([(0.12, 0.092), (0.21, 0.092), (0.225, 0.086), (0.232, 0.03), (0.275, 0.0305)], 36))
holes = []
hx = lambda n: np.linspace(0, 2 * pi, n, endpoint=False)
for k in range(14):
    for j, r in enumerate((0.32, 0.375, 0.43, 0.475)):
        a = 2 * pi * k / 14 + j * 0.115
        h = disc_fan(pol(0.0105, hx(7), xo + 0.0025) + pol(r, a, 0.0))
        holes.append(h if h.n[0, 0] > 0 else h.flip())
A.add("disc", "RimDark", join(holes))

# ── caliper: sits behind the axle, 6 pistons ─────────────────────────────────
S = []
arc = np.radians(np.linspace(-34, 34, 13)) + pi  # -Y side is turned below
for a in arc:
    k = abs(a - pi) / np.radians(34)
    hi = 0.585 - 0.018 * k ** 4 - 0.03 * (k > .99)
    lo = 0.335 + 0.03 * k ** 4 + 0.03 * (k > .99)
    xo_, xi_ = 0.098 - 0.012 * k ** 3 - .02 * (k > .99), -0.105 + .02 * (k > .99)
    # closed section straddling the disc
    sec = [(lo, 0.042), (lo, xo_ - 0.014), (lo + 0.014, xo_), (0.475, xo_), (0.545, xo_ - 0.012), (hi, xo_ - 0.045), (hi, xi_ + 0.045), (0.545, xi_ + 0.010), (0.475, xi_), (lo + 0.014, xi_), (lo, xi_ + 0.014), (lo, -0.042), (0.525, -0.042), (0.525, 0.042)]
    sec = np.array(sec)
    S.append(pol(sec[:, 0], a, sec[:, 1]))
cal = loft(S, angle=35)
det = []
for d in (-20, 0, 20):  # piston covers
    a = np.radians(d) + pi
    det.append(ring([(0.044, 0.094), (0.042, 0.104), (0.034, 0.107), (0.030, 0.102), (0, 0.102)], 14, 30).transform(t=pol(0.418, a, 0.0)))
for d in (-10, 10):  # bridge bolts
    a = np.radians(d) + pi
    det.append(ring([(0.014, 0.09), (0.014, 0.104), (0.009, 0.108), (0, 0.108)], 6, 25).transform(t=pol(0.515, a, 0.0)))
# rotate so that it sits at the rear upper quadrant (+z is backwards)
al = np.radians(-68)
Rr = [[1, 0, 0], [0, np.cos(al), -np.sin(al)], [0, np.sin(al), np.cos(al)]]
whole = join([cal] + det).transform([[1, 0, 0], [0, -1, 0], [0, 0, -1]])
A.add("caliper", "Caliper", whole.transform(Rr))
pads = join([box((s * 0.036, 0.43, 0), (0.012, 0.13, 0.34), 0.004) for s in (-1, 1)])
A.add("caliper", "Trim", pads.transform(Rr))

if __name__ == "__main__":
    A.merged()
    # AO: rims against themselves + tyre, disc and caliper without the rim
    from neon.finish import make_scene, ao_for
    get = lambda n: [l[0] for l in A.nodes[n].values()]
    for n in list(A.nodes):
        others = get("tire") + (get(n) if n != "tire" else get("rim_5")) + (get("drum" if n.startswith("rim") and int(n[4:]) >= 13 else "disc") if n.startswith("rim") else [])
        sc = make_scene(others)
        for l in A.nodes[n].values():
            l[0].ao = ao_for(l[0], sc, 48, dmax=0.6)
    for n in A.nodes:
        bb = np.concatenate([l[0].v for l in A.nodes[n].values()])
        print(n, A.tris(n), np.round(bb.min(0), 3), np.round(bb.max(0), 3))
    finish.export(A, "wheels", with_lod=False)
