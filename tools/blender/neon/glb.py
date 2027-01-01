"""Minimal GLB reader / writer (float positions, no node scale) – everything the asset contract needs."""
import json, struct
import numpy as np
from .mesh import Mesh, join, weld, unit

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

# neutral preview values, the game renderer replaces every material by name
MATERIALS = {
    "Paint": ([0.45, 0.02, 0.02, 1], 0.35, 0.28), "PaintSecondary": ([0.03, 0.03, 0.035, 1], 0.3, 0.3),
    "Glass": ([0.02, 0.025, 0.03, 0.35], 0, 0.02), "GlassDark": ([0.004, 0.004, 0.005, 1], 0, 0.04),
    "Trim": ([0.012, 0.012, 0.013, 1], 0, 0.6), "Gloss": ([0.005, 0.005, 0.006, 1], 0, 0.08),
    "Chrome": ([0.75, 0.76, 0.78, 1], 1, 0.1), "Carbon": ([0.02, 0.02, 0.022, 1], 0.2, 0.25),
    "HeadlightGlass": ([0.9, 0.93, 0.95, 0.12], 0, 0.02), "HeadlightEmit": ([1, 0.98, 0.92, 1], 0, 0.3),
    "TailGlass": ([0.35, 0.004, 0.006, 0.55], 0, 0.05), "TailEmit": ([0.7, 0.01, 0.01, 1], 0, 0.3),
    "SignalEmit": ([0.9, 0.32, 0.02, 1], 0, 0.3), "Interior": ([0.018, 0.018, 0.02, 1], 0, 0.7),
    "InteriorAccent": ([0.09, 0.09, 0.1, 1], 0, 0.6), "Underbody": ([0.006, 0.006, 0.006, 1], 0, 0.85),
    "Plate": ([0.8, 0.8, 0.78, 1], 0, 0.4), "Grille": ([0.008, 0.008, 0.009, 1], 0.2, 0.45),
    "Rim": ([0.6, 0.61, 0.63, 1], 1, 0.25), "RimDark": ([0.03, 0.03, 0.033, 1], 0.6, 0.4),
    "Tire": ([0.012, 0.012, 0.012, 1], 0, 0.85), "Disc": ([0.35, 0.35, 0.36, 1], 1, 0.35),
    "Caliper": ([0.6, 0.03, 0.02, 1], 0.1, 0.3),
}
EMIT = {"HeadlightEmit": [1, 0.97, 0.9], "TailEmit": [0.8, 0.01, 0.01], "SignalEmit": [0.7, 0.2, 0.0]}
UV_MATS = {"Plate", "Carbon", "Grille", "Tire", "Interior", "InteriorAccent"}


def read_accessor(g, buf, i):
    a = g["accessors"][i]
    bv = g["bufferViews"][a["bufferView"]]
    dt, nc = CT[a["componentType"]], NC[a["type"]]
    o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    st = bv.get("byteStride", 0)
    sz = np.dtype(dt).itemsize * nc
    if st and st != sz:
        r = np.frombuffer(buf, np.uint8, count=st * (a["count"] - 1) + sz, offset=o)
        ix = np.arange(a["count"])[:, None] * st + np.arange(sz)[None]
        arr = r[ix].copy().view(dt).reshape(-1, nc)
    else:
        arr = np.frombuffer(buf, dt, count=a["count"] * nc, offset=o).reshape(-1, nc)
    if a.get("normalized"):
        arr = arr / np.iinfo(dt).max
    return arr


def load(path):
    d = open(path, "rb").read()
    jl = struct.unpack_from("<I", d, 12)[0]
    return json.loads(d[20:20 + jl]), d[20 + jl + 8:]


def node_matrix(n):
    if "matrix" in n:
        return np.array(n["matrix"], float).reshape(4, 4).T
    M = np.eye(4)
    x, y, z, w = n.get("rotation", [0, 0, 0, 1])
    M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) @ np.diag(n.get("scale", [1, 1, 1]))
    M[:3, 3] = n.get("translation", [0, 0, 0])
    return M


def flatten(path):
    """list of (node name, ancestors, material index, Mesh in world space)"""
    g, buf = load(path)
    out = []

    def walk(i, P, anc):
        n = g["nodes"][i]
        M = P @ node_matrix(n)
        nm = n.get("name") or ""
        if "mesh" in n:
            for p in g["meshes"][n["mesh"]]["primitives"]:
                at = p["attributes"]
                m = Mesh(read_accessor(g, buf, at["POSITION"]), read_accessor(g, buf, p["indices"]).reshape(-1, 3).astype(int),
                         read_accessor(g, buf, at["NORMAL"]) if "NORMAL" in at else None,
                         read_accessor(g, buf, at["TEXCOORD_0"])[:, :2] if "TEXCOORD_0" in at else None)
                out.append((nm, anc, p.get("material"), m.transform(M[:3, :3], M[:3, 3])))
        for c in n.get("children", []):
            walk(c, M, anc + [nm])

    for r in g["scenes"][0]["nodes"]:
        walk(r, np.eye(4), [])
    return out


class Asset:
    """nodes: name -> {mat: [Mesh, ...]}; empties: name -> (translation, extras)"""

    def __init__(self):
        self.nodes, self.empties, self.extras = {}, {}, {}
        self.grid = 2.0 ** -14                        # of the positions
        self.nq = 0                                   # step of the 16-bit normals (panel cars: 16); empty low bits pack far better

    def add(self, node, mat=None, mesh=None):
        self.nodes.setdefault(node, {})
        if mesh is not None and len(mesh.f):
            if mesh.n is None:
                mesh.normals()
            self.nodes[node].setdefault(mat, []).append(mesh)

    def empty(self, name, pos, extras=None):
        self.empties[name] = (list(map(float, pos)), extras)

    def merged(self):
        for ms in self.nodes.values():
            for k in ms:
                if len(ms[k]) > 1:
                    ms[k] = [join(ms[k])]
        return self

    def tris(self, node=None):
        return sum(m.tris for nd, ms in self.nodes.items() if node in (None, nd) for l in ms.values() for m in l)

    def write(self, path, meta=None):
        self.merged()
        bin_ = bytearray()
        g = {"asset": {"version": "2.0", "generator": "NEON 402 car builder", **(meta or {})}, "scene": 0,
             "scenes": [{"nodes": []}], "nodes": [], "meshes": [], "materials": [], "accessors": [], "bufferViews": [], "buffers": []}
        mats = {}

        def mat(n):
            if n not in mats:
                c, m, r = MATERIALS[n]
                d = {"name": n, "pbrMetallicRoughness": {"baseColorFactor": c, "metallicFactor": m, "roughnessFactor": r}}
                if c[3] < 1:
                    d["alphaMode"] = "BLEND"
                if n in EMIT:
                    d["emissiveFactor"] = EMIT[n]
                mats[n] = len(g["materials"])
                g["materials"].append(d)
            return mats[n]

        def acc(a, ct, ty, target, mm=False):
            while len(bin_) % 4:
                bin_.append(0)
            g["bufferViews"].append({"buffer": 0, "byteOffset": len(bin_), "byteLength": a.nbytes, "target": target})
            bin_.extend(a.tobytes())
            d = {"bufferView": len(g["bufferViews"]) - 1, "componentType": ct, "count": a.size if ty == "SCALAR" else a.shape[0], "type": ty}
            if mm:
                d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
            g["accessors"].append(d)
            return len(g["accessors"]) - 1

        for name in dict.fromkeys(list(self.nodes) + list(self.empties)):
            nd = {"name": name}
            if name in self.empties:
                p, ex = self.empties[name]
                if any(p):
                    nd["translation"] = p
                if ex:
                    nd["extras"] = ex
            if name in self.extras:
                nd["extras"] = self.extras[name]
            ms = self.nodes.get(name) or {}
            prims = []
            for k in sorted(ms):
                m = weld(ms[k][0])
                if not m.tris:
                    continue
                q = self.grid  # 0.06 mm grid: compresses well, still float positions
                v = (np.round(m.v / q) * q).astype(np.float32)
                m.n = fixn(m)
                at = {"POSITION": acc(v, 5126, "VEC3", 34962, True), "NORMAL": acc((unit(m.n) if not self.nq else np.round(unit(m.n) * 32767 / self.nq) * self.nq / 32767).astype(np.float32), 5126, "VEC3", 34962)}
                if k in UV_MATS:
                    uv = m.uv if m.uv is not None else boxuv(m)
                    at["TEXCOORD_0"] = acc((np.round(uv * 4096) / 4096).astype(np.float32), 5126, "VEC2", 34962)
                ao = np.ones(len(v)) if m.ao is None else m.ao
                at["_AO"] = acc((np.round(np.clip(ao, 0, 1) * (64 if self.nq else 256)) / (64 if self.nq else 256)).astype(np.float32), 5126, "SCALAR", 34962)
                ix = m.f.ravel()
                ix = ix.astype(np.uint16) if len(v) < 65535 else ix.astype(np.uint32)
                prims.append({"attributes": at, "indices": acc(ix, 5123 if ix.dtype == np.uint16 else 5125, "SCALAR", 34963), "material": mat(k)})
            if prims:
                g["meshes"].append({"name": name, "primitives": prims})
                nd["mesh"] = len(g["meshes"]) - 1
            g["nodes"].append(nd)
            g["scenes"][0]["nodes"].append(len(g["nodes"]) - 1)
        while len(bin_) % 4:
            bin_.append(0)
        g["buffers"] = [{"byteLength": len(bin_)}]
        j = json.dumps(g, separators=(",", ":")).encode()
        j += b" " * (-len(j) % 4)
        with open(path, "wb") as fh:
            fh.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(bin_)) + struct.pack("<II", len(j), 0x4E4F534A) + j
                     + struct.pack("<II", len(bin_), 0x004E4942) + bytes(bin_))


def fixn(m):
    n = unit(m.n)
    bad = ~(np.linalg.norm(n, axis=1) > 0.5)
    if bad.any():
        n[bad] = [0, 1.0, 0]
    return n


def boxuv(m, scale=1.0):
    a = np.abs(m.n).argmax(1)
    uv = np.where((a == 0)[:, None], m.v[:, [2, 1]], np.where((a == 1)[:, None], m.v[:, [0, 2]], m.v[:, [0, 1]]))
    return uv * scale
