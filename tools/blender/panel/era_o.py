"""Additions for the old cars (1930–1967): wheels. Data and rims are described in src/render/car.ts (interface Era) and tools/blender/wheels.py (rims 13–18)"""


import numpy as np


def era_wheels(c, front=None, rear=None, **era):
    """Own wheels of an old car. front, rear: dict(r=, w=, x=) tyre radius, tyre width, half track (each optional, default from the Form).
    era: rim, rimK, white=(from, to), tall, drum, enamel, open, neon=(x, y, z0, z1) -> written as `extras.era` of wheel_FL. Call before finish()"""
    asset, dz = c.G.asset, -(c.ZF + c.ZR) / 2
    if "neon" in era:
        era["neon"] = tuple(era["neon"][:2]) + tuple(q + dz for q in era["neon"][2:])

    def patched(*a, **k):
        A = asset(*a, **k); put = A.empty

        def empty(name, pos, extras=None):
            if name.startswith("wheel_"):
                q = (front if name[6] == "F" else rear) or {}; e = dict(extras or {})
                e["radius"], e["width"] = q.get("r", e.get("radius")), q.get("w", e.get("width"))
                sx = 1 if name[7] == "R" else -1
                pos = (sx * q.get("x", abs(pos[0])), e["radius"], pos[2] + dz)
                if name == "wheel_FL":
                    e["era"] = {k_: list(v) if isinstance(v, tuple) else v for k_, v in era.items()}
                extras = e
            put(name, pos, extras)
        A.empty = empty
        if dz:                                                          # the game wants the origin midway between the axles
            for ms in A.nodes.values():
                for l in ms.values():
                    for m in l:
                        m.v = m.v + [0, 0, dz]
            A.empties = {n: ((p[0], p[1], p[2] + dz), x) for n, (p, x) in A.empties.items()}
        return A
    c.G.asset = patched


def fspath(p, n=40):
    """smooth run through 3D points"""
    from scipy.interpolate import PchipInterpolator as PI
    p = np.asarray(p, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.linspace(0, L[-1], n)
    return np.stack([PI(L, p[:, k])(q) for k in range(3)], 1)


def facing(m, d):
    return m if (m.n * np.asarray(d, float)).sum() >= 0 else m.flip()


def frenched(c, x, y, r, back=.050, tilt=(.10, .03, -1)):
    """deep set round lamp behind a hole that was cut as region `lens`: reflector, bulb, inner ring"""
    from neon.car import bowl, dome, lamp_ring
    z = float(c.front([x], [y])[0, 2]); q = np.array([x, y, z])
    c.add("Chrome", bowl(q + [0, 0, back], r * .97, r * .62, tilt, 32, .12)); c.add("HeadlightEmit", dome(q + [0, 0, back + r * .2], r * .30, r * .34, tilt, 18, 4, .01))
    c.add("Chrome", lamp_ring(tuple(q + [0, 0, back + .004]), r * .40, r * .52, tilt, 26, .012, .003))
    return z


def tub(c, half, y0, y1, z0, z1, mat="Interior", gap=.030):
    """era_d.tub with `half` as number or function of z, so that the trims can step in beside the rear wheels"""
    from neon.prims import grid
    f = half if callable(half) else (lambda z: np.full(np.shape(z), float(half)))
    z = np.linspace(z0, z1, 29); y = np.linspace(y0, y1, 7); Z, Y = np.meshgrid(z, y, indexing="ij")
    hw = np.minimum(c.side(Z, np.maximum(Y, .30))[:, 0].reshape(Z.shape) - gap, f(Z))
    c.add(mat, facing(grid(np.stack([hw, Y, Z], 2)), (-1, 0, 0)))
    c.add(mat, facing(grid(np.stack([np.stack([-hw[:, 0], np.full(29, y0), z], 1), np.stack([hw[:, 0], np.full(29, y0), z], 1)])), (0, 1, 0)), sym=False)
    for i, k in ((0, 1), (-1, -1)):
        c.add(mat, facing(grid(np.stack([np.stack([s * hw[i], y, np.full(7, z[i])], 1) for s in (-1, 1)])), (0, 0, k)), sym=False)


def build_calm(c, back=.012):
    """instead of c.build(): the inner skin (Region back=…) keeps `back` metres distance, only its rim follows the outer skin. With 2 mm it came
    through the paint after the reduction. Also gives the paint a larger share of the triangles than chrome and glass"""
    from neon.car import assemble
    from neon.mesh import Mesh
    sh, B = c.sh, {n: r.back for n, r in c.regions.items()}
    for r in c.regions.values():
        r.back = None
    for nd, mat, m in assemble(sh, c.regions):
        c.add(mat, m, nd)
    for nm, mat in B.items():
        if not mat or nm not in sh.names:
            continue
        on = sh.lab == sh.names.index(nm); f = sh.t[on]; rim = np.zeros(len(sh.v), bool); rim[np.intersect1d(f, sh.t[~on])] = True; r = c.regions[nm]
        near = rim.copy()
        d = np.where(near, .003, back) + r.depth
        m = Mesh(sh.v - sh.n * d[:, None], f, sh.n).compact().flip(); c.add(mat, m, r.node or "body")
        r.back = mat
    c.G.ERR = {**c.G.ERR, "Chrome": (2.6, .06), "Glass": (.9, .30), "Trim": (3.0, .05), "Underbody": (8.0, .01), "TailEmit": (2.5, .08), "HeadlightGlass": (2.0, .10)}


def crest(c, P, r=.006, mat="Chrome", taper=None):
    """round moulding on a sharp edge, where rays from above or beside find no steady ground"""
    from neon.prims import tube
    P = np.asarray(P, float); c.add(mat, tube(P, r * (np.ones(len(P)) if taper is None else np.maximum(taper, .1)), 8))


def lod_pieces(c, budget=2500, tail=0., small=.035):
    """LOD in which every chrome piece is reduced on its own: as one lump, grille teeth and mouldings melt together.
    tail: moves the rear lamps out, because the coarse paint closes their recess"""
    from neon.mesh import Mesh, join, simplify
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from .kit import lod

    def pieces(m):
        _, i = np.unique(np.round(m.v * 1e4).astype(int), axis=0, return_inverse=True); f = i.ravel()[m.f]; n = f.max() + 1
        l = connected_components(coo_matrix((np.ones(2 * len(f)), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n)), False)[1][f[:, 0]]
        return [m.faces(l == k) for k in np.unique(l)]

    def run(A, base):
        from neon.glb import Asset
        B = Asset(); B.empties, B.extras, B.nodes = A.empties, A.extras, {n: dict(ms) for n, ms in A.nodes.items()}
        P = [p.compact() for p in pieces(join(B.nodes["body"].pop("Chrome")))]; size = np.array([np.linalg.norm(np.ptp(p.v, axis=0)) for p in P])
        P, size = [p for p, d in zip(P, size) if d > small], size[size > small]; w = np.sqrt([p.tris for p in P]) * (.3 + np.minimum(size, 1.5)); out, k = [], 1.
        for _ in range(10):
            out = [p if p.tris <= t else simplify(p, target=t, error=.03, nweight=.02, sloppy=True) for p, t in zip(P, np.maximum(10, budget * k * w / w.sum()).astype(int))]
            n = sum(p.tris for p in out)
            if n <= budget * 1.05:
                break
            k *= .85
        L = lod(B, base, 11850 - n); L.nodes["body"]["Chrome"] = [join([p for p in out if p.tris])]
        for m in L.nodes["body"].get("Interior", []):       # the lining must not come through the coarse roof
            m.v = m.v * [.955, 1, 1] - [0, .035, 0]
        if tail:
            for m in L.nodes["body"]["TailEmit"]:
                m.v = m.v + np.where(m.v[:, 2:] > 0, [[0, 0, tail]], 0.)
        print(f"  chrome in the LOD: {len(P)} pieces, {n} tris")
        return L
    c.lod = run
