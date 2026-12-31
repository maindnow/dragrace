"""Second-fast previews by ray casting (embree): python3 quick.py raw.glb out.jpg view[,view] mode[,mode] [cols] [WxH]"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon import glb
from neon.mesh import Mesh, join, unit
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from panel.views import VIEWS

GL = {"Glass": .45, "HeadlightGlass": .15, "TailGlass": .5}


PARTS = {k: int(v) for k, v in (q.split("=") for q in os.environ.get("PARTS", "").split(",") if q)}     # PARTS=bumperF=2,wide=1


def env(R):
    """dark studio with long tubes along the car, like the garage of the game"""
    y = R[:, 1]
    c = np.where(y < 0, .05, .10 + .22 * np.exp(-((y - .05) / .18) ** 2))
    with np.errstate(all="ignore"):
        t = 3.0 / np.maximum(y, 1e-3)
        X, Z = R[:, 0] * t, R[:, 2] * t
        for x0 in (-2.2, 2.2):
            c = c + 2.4 * (1 / (1 + np.exp((np.abs(X - x0) - .13) * 40))) * (np.abs(Z) < 6) * (y > .02)
        X2 = np.abs(R[:, 0]); s = 6 / np.maximum(X2, 1e-3)
        for z0 in (-4, -1.3, 1.3, 4):
            c = c + 1.5 * (np.abs(R[:, 2] * s - z0) < .10) * (np.abs(y * s) < 3) * (y > 0)
    return c


def main():
    a = sys.argv[1:]          # LOW=1: fully lowered
    src, out, views, modes = a[0], a[1], a[2].split(","), a[3].split(",")
    cols = int(a[4]) if len(a) > 4 else 2
    W, H = map(int, (a[5] if len(a) > 5 else "1100x520").split("x"))
    g, _ = glb.load(src)
    names = [m["name"] for m in g["materials"]]
    ms = [(names[mi], m) for n, _x, mi, m in glb.flatten(src) if not n.startswith("part_") or int(n[-1]) == PARTS.get(n.split("_")[1], 0)]
    if os.environ.get("WHEELS"):
        gw, _ = glb.load(os.environ["WHEELS"]); wn = [m["name"] for m in gw["materials"]]
        for nd in g["nodes"]:
            if nd["name"].startswith("wheel_"):
                r, w, sx = nd["extras"]["radius"], nd["extras"]["width"], -1 if nd["name"].endswith("L") else 1
                e = next((q.get("extras", {}) for q in g["nodes"] if q["name"] == "part_wide_1"), {}) if PARTS.get("wide") else {}
                w *= e.get("tireScale", 1); nd["translation"][0] += sx * e.get("trackOffsetRear" if nd["name"][6] == "R" else "trackOffset", 0)
                nd["translation"][1] += float(os.environ.get("LOW", 0)) * .075
                ms += [(wn[mi], m.transform(np.diag([sx * w / .7, r, r * (sx if n == "caliper" else 1)]), nd["translation"])) for n, _x, mi, m in glb.flatten(os.environ["WHEELS"]) if n in ("rim_0", "tire", "disc", "caliper")]
    fl = Mesh([[-20, 0, -20], [20, 0, -20], [20, 0, 20], [-20, 0, 20]], [[0, 2, 1], [0, 3, 2]], [[0, 1, 0]] * 4)
    ms.append(("Floor", fl))
    keys = sorted({k for k, _ in ms}); mid = np.concatenate([np.full(m.tris, keys.index(k)) for k, m in ms])
    M = join([m for _, m in ms])
    S = rtcs.EmbreeScene(); TriangleMesh(S, M.v.astype(np.float32), M.f.astype(np.int32))
    col = np.array([[.05, .05, .055] if k == "Floor" else glb.MATERIALS[k][0][:3] for k in keys]); rough = np.array([.5 if k == "Floor" else glb.MATERIALS[k][2] for k in keys])
    em = np.array([glb.EMIT.get(k, [0, 0, 0]) for k in keys], float); al = np.array([GL.get(k, 1.0) for k in keys]); ip = keys.index("Paint")
    ims = []
    for v in views:
        p, t, f = (np.array(VIEWS[v][0], float), np.array(VIEWS[v][1], float), VIEWS[v][2])
        fw = unit(t - p); rt = unit(np.cross(fw, [0, 1, 0])); up = np.cross(rt, fw)
        k = np.tan(np.radians(f) / 2); s = 2
        x = (np.arange(W * s) + .5) / (W * s) * 2 - 1; y = (1 - (np.arange(H * s) + .5) / (H * s) * 2) * H / W
        X, Y = np.meshgrid(x * k, y * k)
        D0 = unit(fw + X.ravel()[:, None] * rt + Y.ravel()[:, None] * up)
        hits = []
        for mode in modes:
            C = np.zeros((len(D0), 3)); T = np.ones(len(D0)); O = np.tile(p, (len(D0), 1)); act = np.arange(len(D0))
            for _ in range(4):
                h = S.run(O[act].astype(np.float32), D0[act].astype(np.float32), query="INTERSECT", output=1)
                pid = h["primID"]; ok = pid >= 0
                C[act[~ok]] += T[act[~ok], None] * .14
                act, pid, uu, vv = act[ok], pid[ok], h["u"][ok], h["v"][ok]
                if not len(act):
                    break
                F = M.f[pid]; b0 = (1 - uu - vv)[:, None]
                N = unit(M.n[F[:, 0]] * b0 + M.n[F[:, 1]] * uu[:, None] + M.n[F[:, 2]] * vv[:, None]); P = M.v[F[:, 0]] * b0 + M.v[F[:, 1]] * uu[:, None] + M.v[F[:, 2]] * vv[:, None]
                D = D0[act]; fa = (N * D).sum(1) > 0
                back = fa.copy(); N[fa] *= -1
                R = D - 2 * (D * N).sum(1)[:, None] * N; nv = np.abs((D * N).sum(1)); i = mid[pid]
                c = col[i].copy()
                if mode == "clay":
                    c[i == ip] = .34
                elif mode == "paint":
                    c[i == ip] = (.02, .06, .42)
                fr = .045 + .955 * (1 - nv) ** 5
                e = env(R)
                gl = np.where(rough[i] < .3, 1.0, .25)
                L = c * (.35 + .75 * np.clip(N[:, 1], 0, 1) + .25 * np.clip(-N[:, 2] * .5 - N[:, 0] * .5, 0, 1))[:, None] + ((fr + (.18 if mode == "clay" else .10) * (i == ip)) * e * np.where(i == ip, 1, gl))[:, None] + em[i]
                ch = rough[i] < .15; metal = np.array([glb.MATERIALS[q][1] if q != "Floor" else 0 for q in keys])[i]
                L = L + c * (e * metal)[:, None]
                if mode == "zebra":
                    z = (np.sin(24 * np.arctan2(R[:, 1], np.hypot(R[:, 0], R[:, 2]))) > 0) * .9 + .03
                    q = np.isin(i, [keys.index(n) for n in ("Paint", "Glass", "Gloss", "GlassDark") if n in keys]); L = np.where(q[:, None], z[:, None], L)
                if mode == "back":
                    L = np.where((back & (i == ip))[:, None], [1, 0, 1.], L)
                aa = np.ones(len(i)) if mode in ("zebra",) else np.maximum(al[i], np.where(al[i] < 1, fr, 0))
                C[act] += (T[act] * aa)[:, None] * L; T[act] *= 1 - aa
                O[act] = P + D * 1e-4
                act = act[T[act] > .02]
            im = np.clip(C, 0, None); im = im / (1 + im * .35)
            im = (np.clip(im, 0, 1) ** (1 / 2.2) * 255).reshape(H * s, W * s, 3).reshape(H, s, W, s, 3).mean((1, 3)).astype(np.uint8)
            ims.append(im)
    r = (len(ims) + cols - 1) // cols
    sheet = np.zeros((H * r, W * cols, 3), np.uint8)
    for i, im in enumerate(ims):
        sheet[(i // cols) * H:(i // cols + 1) * H, (i % cols) * W:(i % cols + 1) * W] = im
    Image.fromarray(sheet).save(out, quality=92)


main()
