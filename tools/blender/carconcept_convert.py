"""UNUSED ALTERNATIVE – first aventis version, kept for reference (writes only $NEON_SCRATCH/raw/aventis_concept.glb).
The shipped aventis is cars/aventis.py. Adapted from the Khronos "Car Concept" (CC-BY 4.0, logos removed)."""
import os, sys
import numpy as np
from neon import glb, finish
from neon.mesh import Mesh, simplify, join, unit
from neon.glb import Asset

SRC = os.environ.get("CARCONCEPT", finish.SCRATCH + "/../ext/gsa/Models/CarConcept/GLB/CarConcept.glb")
SX = 0.89
MAT = {"Mechanical": "Underbody", "Glass": "Glass", None: "Trim", "Interior 1": "Interior", "Floormat": "Interior", "Hardware": "Chrome",
       "Interior 3 Carmine": "InteriorAccent", "Interior 2": "Interior", "Dashboard": "GlassDark", "License": "Plate", "Paint 2 Carmine": "PaintSecondary",
       "Paint 1 Carmine": "Paint", "Signallight": "SignalEmit", "Brakelight": "TailEmit", "Headlight": "HeadlightEmit", "Mirror": "Chrome", "Panel Sides": "Interior"}
DROP = ("License Plate", "InteriorSteeringEmblem", "Engine", "InteriorPedal")
ERR = {"BodyWindshieldWipers": 0.0012, "InteriorDoorL06": 0.004, "InteriorDoorR06": 0.004}

src = glb.flatten(SRC)
g, _ = glb.load(SRC)
wh = {}


def node_world(name):
    def walk(i, P):
        n = g["nodes"][i]
        M = P @ glb.node_matrix(n)
        if n.get("name") == name:
            return M[:3, 3]
        for c in n.get("children", []):
            r = walk(c, M)
            if r is not None:
                return r
    for r in g["scenes"][0]["nodes"]:
        q = walk(r, np.eye(4))
        if q is not None:
            return q


W = {k: node_world(n) for k, n in dict(FL="WheelFrontL", FR="WheelFrontR", RL="WheelRearL", RR="WheelRearR").items()}
print({k: np.round(v, 3) for k, v in W.items()})

from neon.parts import *
from neon.prims import *

ZC = (W["FL"][2] + W["RL"][2]) / 2
YG = 0.384 - 0.36
RA = 0.36


def conv(m):
    return m.transform(np.diag([-SX, 1, -1]), [0, -YG, ZC])


A = Asset()
paint, bumper_front, topgrill = [], {}, None
for nm, anc, mi, m in src:
    nm = nm or ""
    if any("Wheel" in (a or "") for a in anc + [nm]) or nm.startswith(DROP):
        continue
    mat = MAT[g["materials"][mi].get("name")]
    m = conv(m)
    m.uv = None
    if nm in ("BodyWindshieldGasket", "BodyTaillightsPanels"):
        mat = "Gloss"
    if nm == "InteriorCage":
        mat = "Interior"
    if nm.startswith("Interior") and mat in ("Trim", "Underbody"):
        mat = "Interior"
    if nm in ("InteriorFloor", "BodyUnderside", "Axles", "BodyHoodInterior01", "BodyHoodInterior02", "BodyHoodUnder", "InteriorRearHatch"):
        mat = "Underbody"
    if "WindowGasket" in nm:
        mat = "Gloss"
    node = "body"
    m = simplify(m, error=ERR.get(nm, 0.0009 if nm.startswith("Interior") else 0.0003), nweight=0.05 if nm.startswith("Interior") else 0.3)
    if nm == "BodyHoodTopgrill":
        node = "part_hood_0"
    if nm == "BodyPanelsColor2":
        c = m.v[m.f].mean(1)
        fr = c[:, 2] < -1.4 - 0.05
        rr = c[:, 2] > 1.40 + 0.05
        for n in range(3):
            A.add(f"part_bumperF_{n}", mat, m.faces(fr))
        for n in range(2):
            A.add(f"part_bumperR_{n}", mat, m.faces(rr))
        m = m.faces(~fr & ~rr)
    A.add(node, mat, m)
A.merged()
for k in sorted(A.nodes["body"]):
    print(k, A.nodes["body"][k][0].tris)
if len(sys.argv) > 1 and sys.argv[1] == "raw":
    for w, p in W.items():
        q = conv(Mesh(p[None], np.zeros((0, 3), int))).v[0]
        A.empty(f"wheel_{w}", [np.sign(q[0]) * (1.0 - 0.135 + 0.01), RA, q[2]], {"radius": RA, "width": 0.265})
    A.write(finish.SCRATCH + "/raw/aventis_base.glb")

# ── NSX flavour and tuning parts ─────────────────────────────────────────────
one = lambda n, *mats: [A.nodes[n][k][0] for k in mats if k in A.nodes[n] and A.nodes[n][k]]
S = Surf(one("body", "Paint", "PaintSecondary", "Glass", "Gloss") + one("part_bumperF_0", "PaintSecondary") + one("part_bumperR_0", "PaintSecondary") + one("part_hood_0", "PaintSecondary"))
P = lambda node, d, mirror=False: [A.add(node, k, both(m) if mirror else m) for k, m in d.items()]
ZF, ZR = -1.4, 1.4


def led_blocks(x0, x1, n, y0, y1, d=0.012):
    """row of jewel LED modules following the nose, just below the slim daytime light"""
    gl, em, hs = [], [], []
    xs = np.linspace(x0, x1, n + 1)
    for i in range(n):
        a, b_ = xs[i] + 0.004, xs[i + 1] - 0.004
        t = (i + 0.5) / n
        yc = y0 + (y1 - y0) * t
        h = 0.017
        q = np.array([[a, yc - h], [b_, yc - h * 0.8], [b_, yc + h * 0.8], [a, yc + h]])
        z = S.end(q[:, 0], q[:, 1])
        p = np.stack([q[:, 0], q[:, 1], z - 0.0025], 1)
        hs.append(Mesh(p + (p - p.mean(0)) * [0.35, 0.45, 0], [[0, 2, 1], [0, 3, 2]]))
        c = p.mean(0)
        r = 0.0125
        em.append(revolve([(0, 0.004), (r * 0.6, 0.0035), (r, 0.001), (r * 1.12, -0.001)], 12, axis=(0, 0, -1), center=c))
    return {"Gloss": join(hs), "HeadlightEmit": join(em)}


# rear: slim diffuser, plate, twin centre exhaust
yd = 0.125
for n in range(2):
    nd = f"part_bumperR_{n}"
    xs = [-0.45, -0.27, -0.09, 0.09, 0.27, 0.45] if n == 0 else [-0.6, -0.45, -0.3, -0.15, 0.15, 0.3, 0.45, 0.6]
    zb = float(np.nanmax(S.end([0.0, 0.3], [0.24, 0.24], front=False)))
    zz = np.linspace(-1, 1, 21) * 0.78
    ztop = S.end(zz, 0 * zz + 0.235, front=False)
    ztop = fill(np.where(ztop > 1.5, ztop, np.nan))
    ext = 0.0 if n == 0 else 0.05
    G = [np.stack([zz, 0 * zz + 0.225, ztop - 0.012], 1), np.stack([zz, 0 * zz + 0.215, ztop - 0.03 + ext], 1), np.stack([zz, 0 * zz + 0.17, ztop - 0.12 + ext], 1),
         np.stack([zz, 0 * zz + 0.125, ztop - 0.30], 1), np.stack([zz, 0 * zz + 0.105, 0 * zz + 1.33], 1)]
    m = grid(np.stack(G), angle=40)
    m = m if m.n[:, 1].sum() < 0 else m.flip()
    A.add(nd, "Underbody" if n == 0 else "Carbon", m)
    A.add(nd, "Trim" if n == 0 else "Carbon", fins(S, xs, 0.085, 0.215, zb - 0.32, zb - 0.03 + ext))
    if n == 1:
        A.add(nd, "Carbon", both(canard(S, 0.36, 1.62, 1.80, 0.05, 0.05)))
    for s in (-1, 1):
        r, x = (0.042, 0.055) if n == 0 else (0.055, 0.068)
        P(nd, exhaust((s * x, 0.245, zb + 0.022), r))
zp = float(S.end([0.0], [0.52], front=False)[0])
sl = float(S.end([0.0], [0.565], front=False)[0] - S.end([0.0], [0.475], front=False)[0]) / 0.09
tilt = np.arctan(sl)
P("body", plate((0, 0.52, zp + 0.008), tilt))
A.empty("plate_R", (0, 0.52, zp + 0.016))

# front: stock LED jewels, variants with splitters and dive planes
# P("body", led_blocks(0.50, 0.78, 4, 0.585, 0.628), True)
A.add("part_bumperF_1", "Carbon", splitter(S, 0.095, -1.7, 0.055, amax=1.25))
A.add("part_bumperF_1", "Gloss", both(canard(S, 0.30, -2.05, -1.86, 0.055, 0.05)))
A.add("part_bumperF_2", "Carbon", splitter(S, 0.090, -1.7, 0.105, amax=1.30, th=0.012))
A.add("part_bumperF_2", "Carbon", both(join([canard(S, 0.24, -2.08, -1.84, 0.085, 0.07), canard(S, 0.36, -2.06, -1.84, 0.07, 0.07)])))
for s in (-1, 1):
    A.add("part_bumperF_2", "Chrome", tube([(s * 0.38, 0.085, -2.36), (s * 0.36, 0.24, float(S.end([s * 0.36], [0.24])[0]) + 0.01)], 0.005, 6))
# skirts
A.add("part_skirt_0")
A.add("part_skirt_1", "Carbon", both(blade(S, -0.98, 0.95, 0.085, 0.075, th=0.010, flick=0.05)))
# bonnet
hood = one("part_hood_0", "PaintSecondary")[0]
A.add("part_hood_1", "Carbon", hood.copy())
lv, bed = louvres(S, 0.10, 0.38, -1.88, -1.62, 5, 0.016, skew=0.12)
A.add("part_hood_1", "Carbon", both(lv)); A.add("part_hood_1", "Grille", both(bed))
A.add("part_hood_2", "PaintSecondary", hood.copy())
sc_ = scoop(S, -1.93, -1.56, 0.24, 0.055, taper=0.9)
A.add("part_hood_2", "Carbon", sc_["Paint"]); A.add("part_hood_2", "Grille", sc_["Grille"])
# spoilers
A.add("part_spoiler_0")
zt = lambda x: 1.90 - 0.36 * (x / 0.8) ** 2
A.add("part_spoiler_1", "Paint", decklip(S, lambda x: zt(x) - 0.16, zt, 0.075, 0.76, over=0.03, tip=0.5))
P("part_spoiler_2", gt_wing(S, 1.52, 1.10, 1.50, 0.24, foot_x=0.52, foot_z=1.60, plate_h=0.12, sweep=0.05, attack=7, mat="PaintSecondary"))
P("part_spoiler_3", gt_wing(S, 1.50, 1.24, 1.78, 0.30, foot_x=0.44, foot_z=1.58, two=True, plate_h=0.22, swan=True, attack=8))
# wide body
A.add("part_wide_0")
for z, R, a1 in ((ZF, 0.43, np.pi + 0.45), (ZR, 0.44, np.pi + 0.2)):
    sh, bo = flare(S, z, RA, R, 0.105, 0.052, a0=-0.42 if z < 0 else -0.5, a1=a1, rivets=11, ymin=0.11)
    A.add("part_wide_1", "Paint", both(sh)); A.add("part_wide_1", "Chrome", both(bo))
A.extras["part_wide_1"] = {"trackOffset": 0.045, "tireScale": 1.2}

# ── contract nodes ───────────────────────────────────────────────────────────
for w, p in W.items():
    q = conv(Mesh(p[None], np.zeros((0, 3), int))).v[0]
    A.empty(f"wheel_{w}", [np.sign(q[0]) * 0.865, RA, q[2]], {"radius": RA, "width": 0.265})
for s, n in ((-1, "L"), (1, "R")):
    A.empty(f"exhaust_{n}", (s * 0.055, 0.245, zb + 0.03))
    A.empty(f"headlight_{n}", (s * 0.62, 0.63, float(np.nanmin(S.end(np.full(5, s * 0.62), np.linspace(0.55, 0.72, 5)))) + 0.06))
    A.empty(f"taillight_{n}", (s * 0.5, 0.95, 1.70))
A.empty("driver_head", (0, 0.95, -0.35))

if __name__ == "__main__":
    A.write(finish.SCRATCH + "/raw/aventis_concept.glb")
    print({n: A.tris(n) for n in A.nodes})
