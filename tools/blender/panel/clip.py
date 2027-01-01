"""Do the tyres come through the body? python3 panel/clip.py raw.glb   (WHEELS = raw wheels.glb)
Every combination of wide body, bumpers and sills, standing high and fully lowered (body 75 mm down, as in src/render/car.ts). For every
tyre point outside the wheel opening the painted skin is searched on the same line across the car; what stands out is reported in mm.
Classics (tools/blender/classics.json) have no parts. For them nothing of the body may enter the space of the turning wheel: own rim and all
rims on sale, stock and +1 inch, standing high to fully lowered, without and with full camber. Cars with open wheels get only this second test."""
import itertools, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon import glb
from neon.mesh import join
from neon.finish import make_scene


CLASSICS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../classics.json")))["cars"]


def space(era, rim, size, W):
    """outer and inner face of the turning wheel over the radius (unit wheel): bins of 0.01; inside the rim only the spokes count, not the air behind them"""
    k = (era.get("rimK", .745) if rim > 12 else .745) + .035 * size
    hi, lo = np.full(101, -9.0), np.full(101, 9.0)
    for m in W[rim]:                                                     # triangles sampled finely enough for the bins
        t = m.v[m.f]; a = np.linspace(0, 1, 9); u, v = [q.ravel() for q in np.meshgrid(a, a)]; ok = u + v <= 1; u, v = u[ok], v[ok]
        P = (t[:, None, 0] + (t[:, 1] - t[:, 0])[:, None] * u[None, :, None] + (t[:, 2] - t[:, 0])[:, None] * v[None, :, None]).reshape(-1, 3)
        r = np.hypot(P[:, 1], P[:, 2]) * k / .70; b = np.clip((r * 100).astype(int), 0, 100); s = P[:, 0] / .7
        np.maximum.at(hi, b, s); f = s > -.02; np.minimum.at(lo, b[f], s[f])
    q = np.arange(101) / 100; t = q >= k
    hi[t], lo[t] = .5, -.5
    e = np.clip((q - .93) / .07, 0, 1) * .12 * t                         # rounded shoulders of the tyre
    return k, hi - e, lo + e


def classic(F, nodes, tyres):
    """points of the body inside the wheels"""
    era, bad = nodes["wheel_FL"]["extras"]["era"], 0
    L = [(n, k, m) for n, k, m in F if (not n.startswith("part_") or n.endswith("_0")) and k != "Glass"]
    for w in ("wheel_FR", "wheel_RR"):
        q = nodes[w]; r, b = q["extras"]["radius"], q["extras"]["width"]; c = np.array(q["translation"], float); P, K = [], []
        for n, k, m in L:
            t = m.v[m.f]; ce = t.mean(1); near = (ce[:, 0] > .2) & (np.hypot(ce[:, 1] - c[1], ce[:, 2] - c[2]) < r + .35); t = t[near]
            if not len(t): continue
            a = np.linspace(0, 1, 13); u, v = [x.ravel() for x in np.meshgrid(a, a)]; ok = u + v <= 1; u, v = u[ok], v[ok]
            p = (t[:, None, 0] + (t[:, 1] - t[:, 0])[:, None] * u[None, :, None] + (t[:, 2] - t[:, 0])[:, None] * v[None, :, None]).reshape(-1, 3); P.append(p); K += [k] * len(p)
        P, K = np.concatenate(P) - c, np.array(K)
        for rim, size, low, cam in itertools.product(tyres, (0, 1), (0, .025, .05, .075), (0, 1)):
            k, hi, lo = tyres[rim][size]; a = -(.005 + .09 * cam); x, y = P[:, 0], P[:, 1] - low
            X, Y = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a); R = np.hypot(Y, P[:, 2]) / r; i = np.clip((R * 100).astype(int), 0, 100)
            s = X / b; hub = R < .56
            if low: R = np.where(K == "Underbody", 9, R)                     # lowered, the tyre dips into the dark wheel house as in the other cars; standing high nothing may touch
            i = np.clip((R * 100).astype(int), 0, 100)
            d = np.minimum(np.minimum(hi[i] - s, s - lo[i]) * b, (1 - R) * r); d[(R >= 1) | (hi[i] < lo[i])] = -1; d[hub & (s < .13)] = -1     # brakes and axle live behind the spokes
            j = d.argmax()
            if d[j] > .002:
                bad += 1; print(f"  {w} rim {rim} +{size} lowered {low*1000:.0f} mm camber {cam}: {K[j]} {d[j]*1000:.0f} mm inside the wheel at {np.round(P[j] + c, 3)}")
    return bad


def main(src):
    g, _ = glb.load(src); names = [m["name"] for m in g["materials"]]
    F = [(n, names[mi], m) for n, _x, mi, m in glb.flatten(src)]
    gw, _ = glb.load(os.environ["WHEELS"])
    tyre = join([m for n, _x, mi, m in glb.flatten(os.environ["WHEELS"]) if n == "tire"])
    nodes = {q["name"]: q for q in g["nodes"]}
    ex = nodes["part_wide_1"].get("extras", {})
    bad = 0; id_ = os.path.basename(src)[:-4]; old = CLASSICS.get(id_)
    if old is not None:
        era = nodes["wheel_FL"]["extras"]["era"]; W = {}
        for n, _x, mi, m in glb.flatten(os.environ["WHEELS"]):
            if n.startswith("rim_") and (int(n[4:]) < 8 or int(n[4:]) == era["rim"]): W.setdefault(int(n[4:]), []).append(m)
        bad = classic(F, nodes, {i: [space(era, i, s, W)[:3] for s in (0, 1)] for i in sorted(W)})
    for wide, bf, br, sk in [] if old and old.get("open") else [(0, 0, 0, 0)] if old is not None else itertools.product((0, 1), (0, 1, 2), (0, 1), (0, 1)):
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
