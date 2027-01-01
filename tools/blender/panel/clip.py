"""Do the tyres come through the body? python3 panel/clip.py raw.glb   (WHEELS = raw wheels.glb)
Every combination of wide body, bumpers and sills, standing high and fully lowered (body 75 mm down, as in src/render/car.ts). For every
tyre point outside the wheel opening the painted skin is searched on the same line across the car; what stands out is reported in mm."""
import itertools, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon import glb
from neon.mesh import join
from neon.finish import make_scene


def main(src):
    g, _ = glb.load(src); names = [m["name"] for m in g["materials"]]
    F = [(n, names[mi], m) for n, _x, mi, m in glb.flatten(src)]
    gw, _ = glb.load(os.environ["WHEELS"])
    tyre = join([m for n, _x, mi, m in glb.flatten(os.environ["WHEELS"]) if n == "tire"])
    nodes = {q["name"]: q for q in g["nodes"]}
    ex = nodes["part_wide_1"].get("extras", {})
    bad = 0
    for wide, bf, br, sk in itertools.product((0, 1), (0, 1, 2), (0, 1), (0, 1)):
        want = dict(wide=wide, bumperF=bf, bumperR=br, skirt=sk)
        ms = [m for n, k, m in F if k in ("Paint", "Carbon", "Trim") and (not n.startswith("part_") or (n.split("_")[1] in want and int(n[-1]) == want[n.split("_")[1]]))]
        sc = make_scene([join(ms)])
        for w, off in (("wheel_FR", "trackOffset"), ("wheel_RR", "trackOffsetRear")):
            q = nodes[w]; r, b = q["extras"]["radius"], q["extras"]["width"] * (ex.get("tireScale", 1) if wide else 1)
            c = np.array(q["translation"]) + [ex.get(off, 0) if wide else 0, 0, 0]
            for low in (0, 1):
                v = tyre.v * [b / .7, r, r] + c + [0, low * .075, 0]
                v = v[v[:, 0] > c[0]]
                # body skin on the same line: from outside inwards, and nothing between tyre point and the outside
                o = v.copy(); o[:, 0] = 2.0
                d = sc.run(o.astype(np.float32), np.tile(np.float32([-1, 0, 0]), (len(o), 1)), query="DISTANCE").astype(float)
                x = np.where(d > 1e5, np.nan, 2.0 - d)
                out = (v[:, 0] - x) * 1000
                # inside the wheel opening the line meets only the far side of the car or the wheel house
                out = out[np.isfinite(out) & (out < 90)]
                k = out.max() if len(out) else -99
                if k > 1:
                    bad += 1; print(f"  {want} {w} {'low' if low else 'high'}: {k:.0f} mm ({(out > 1).sum()} points)")
    print("tyres clear in every combination" if not bad else f"{bad} cases with contact")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
