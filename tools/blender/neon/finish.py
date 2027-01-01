"""AO bake, triangle budgets, LOD and compression."""
import os, subprocess
import numpy as np
from .mesh import Mesh, simplify, join, unit
from .glb import Asset

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
OUT = os.path.join(ROOT, "public/assets/cars")
SCRATCH = os.environ.get("NEON_SCRATCH", "/tmp/claude-0/s/299482807655/scratchpad/cars")
SLOTS = {"bumperF": 3, "bumperR": 2, "skirt": 2, "hood": 3, "spoiler": 4, "wide": 2}
TRANSPARENT = {"Glass", "HeadlightGlass", "TailGlass"}


def ground():
    s = 6.0
    return Mesh([[-s, 0, -s], [s, 0, -s], [s, 0, s], [-s, 0, s]], [[0, 2, 1], [0, 3, 2]], [[0, 1, 0]] * 4)


def ao_for(mesh, scene, rays=64, dmax=1.1, seed=1, gamma=1.0):
    """cosine weighted ambient occlusion with distance fall-off"""
    from embreex import rtcore_scene as rtcs
    rng = np.random.default_rng(seed)
    v, n = mesh.v, unit(mesh.n)
    k = np.arange(rays) + 0.5
    r = np.sqrt(k / rays)
    ph = k * 2.399963 + 0.3
    L = np.stack([r * np.cos(ph), r * np.sin(ph), np.sqrt(np.maximum(0, 1 - r * r))], 1)
    a = np.where(np.abs(n[:, :1]) > 0.9, [[0, 1.0, 0]], [[1.0, 0, 0]])
    t = unit(np.cross(a, n))
    b = np.cross(n, t)
    acc = np.zeros(len(v))
    org = (v + n * 0.0025).astype(np.float32)
    for i in range(rays):
        d = (t * L[i, 0] + b * L[i, 1] + n * L[i, 2]).astype(np.float32)
        dist = scene.run(org, d, query="DISTANCE")
        acc += np.clip(1 - dist / dmax, 0, 1) ** 0.7
    return np.clip(1 - acc / rays, 0, 1) ** gamma


def make_scene(meshes):
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    m = join(meshes)
    s = rtcs.EmbreeScene()
    TriangleMesh(s, m.v.astype(np.float32), m.f.astype(np.int32))
    return s


def bake_ao(asset, wheels, rays=64):
    """each swap part is baked against the stock car with that slot replaced"""
    asset.merged()
    solid = {}
    for nd, ms in asset.nodes.items():
        solid[nd] = [m[0] for k, m in ms.items() if k not in TRANSPARENT and m]
    # through-glass light: glass counts as open
    def scene(replace=None):
        L = [ground()] + wheels
        for nd, l in solid.items():
            if nd.startswith("part_"):
                _, slot, n = nd.split("_")
                want = replace[1] if replace and replace[0] == slot else "0"
                if n != want:
                    continue
            L += l
        return make_scene(L)
    base = scene()
    for nd, ms in asset.nodes.items():
        sc = base
        if nd.startswith("part_") and not nd.endswith("_0"):
            _, slot, n = nd.split("_")
            sc = scene((slot, n))
        for l in ms.values():
            for m in l:
                m.ao = ao_for(m, sc, rays)
    return asset


def budget(asset, limit, skip=(), error=0.0004, verbose=True, floor_error=None):
    """raise the simplification error until the whole asset fits the triangle budget"""
    asset.merged()
    src = {nd: {k: l[0] for k, l in ms.items() if l} for nd, ms in asset.nodes.items()}
    e = error
    for _ in range(14):
        tot = 0
        for nd, ms in src.items():
            for k, m in ms.items():
                nw = 0.18 if k in ("Paint", "PaintSecondary", "Gloss", "Glass", "GlassDark", "Carbon") else 0.06
                w = 1.0 if k in ("Paint", "Glass") else 1.6 if k in ("Interior", "InteriorAccent", "Underbody", "Grille") else 1.2
                r = simplify(m, error=e * w, nweight=nw * (0.0004 / e) ** 0.35)
                asset.nodes[nd][k] = [r]
                tot += r.tris
        if tot <= limit:
            break
        e *= 1.22 if tot < limit * 1.4 else 1.5
    if verbose:
        print(f"  budget: {sum(m.tris for a in src.values() for m in a.values())} -> {tot} tris (error {e*1000:.2f} mm)")
    return asset


LOD_DROP = {"HeadlightGlass": 0, }


def lod(asset, limit=11500):
    """one mesh per node and material with a much larger error"""
    L = Asset()
    L.empties, L.extras = dict(asset.empties), dict(asset.extras)
    src = {nd: {k: l[0] for k, l in ms.items() if l and l[0].tris} for nd, ms in asset.nodes.items()}
    share = {}
    for nd, ms in src.items():
        for k, m in ms.items():
            w = {"Paint": 3.0, "Glass": 2.0, "GlassDark": 1.2, "TailEmit": 1.5, "HeadlightEmit": 1.5, "TailGlass": 1.2, "Gloss": 1.0,
                 "Interior": 0.35, "Underbody": 0.35, "InteriorAccent": 0.3, "Grille": 0.6, "Trim": 0.5}.get(k, 0.8)
            if nd != "body":
                w *= 0.75
            share[nd, k] = w * m.tris ** 0.55
    tot = sum(share.values())
    scale = 1.0
    for _ in range(8):
        n = 0
        for nd, ms in src.items():
            L.nodes[nd] = {}
            for k, m in ms.items():
                t = max(10, int(limit * scale * share[nd, k] / tot))
                r = simplify(m, target=min(t, m.tris), error=0.05, nweight=0.02, sloppy=True) if m.tris > t and k != "Plate" else m
                n += r.tris
                L.nodes[nd][k] = [r]
        if n <= limit:
            break
        scale *= limit / n * 0.97
    return L


def export(asset, name, meta=None, with_lod=True):
    from panel import panel_built
    if name in panel_built() and (meta or {}).get("extras", {}).get("builder") != "panel":
        raise SystemExit(f"{name} is built with the panel kit: python3 panel/build.py {name}. The old cars/{name}.py would overwrite it, nothing written.")
    os.makedirs(OUT, exist_ok=True)
    raw = os.path.join(SCRATCH, "raw")
    os.makedirs(raw, exist_ok=True)
    jobs = []
    asset.write(f"{raw}/{name}.glb", meta)
    jobs += [f"{raw}/{name}.glb", f"{OUT}/{name}.glb"]
    msg = f"{name}: {asset.tris()} tris"
    if with_lod:
        l = lod(asset)
        l.write(f"{raw}/{name}_lod.glb", meta)
        jobs += [f"{raw}/{name}_lod.glb", f"{OUT}/{name}_lod.glb"]
        msg += f", lod {l.tris()}"
    subprocess.run(["node", os.path.join(HERE, "../compress.mjs"), *jobs], check=True, env={**os.environ, "NEON_NODE": f"{SCRATCH}/node"})
    print(msg, f"{os.path.getsize(f'{OUT}/{name}.glb')/1e6:.2f} MB")


def wheel_proxies(asset):
    """tyre-sized cylinders for the occlusion bake"""
    from .prims import revolve
    out = []
    for w in ("FL", "FR", "RL", "RR"):
        p, e = asset.empties[f"wheel_{w}"]
        r, h = e["radius"], e["width"] / 2
        out.append(revolve([(0, -h), (r * 0.94, -h), (r, -h * 0.8), (r, h * 0.8), (r * 0.94, h), (0, h)], 28, center=p))
    return out
