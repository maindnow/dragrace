"""Small numpy mesh kernel: triangle soups with shared vertices and explicit normals."""
import numpy as np


class Mesh:
    __slots__ = ("v", "n", "f", "uv", "ao")

    def __init__(self, v=None, f=None, n=None, uv=None, ao=None):
        self.v = np.zeros((0, 3)) if v is None else np.asarray(v, float).reshape(-1, 3)
        self.f = np.zeros((0, 3), int) if f is None else np.asarray(f, int).reshape(-1, 3)
        self.n = None if n is None else np.asarray(n, float).reshape(-1, 3)
        self.uv = None if uv is None else np.asarray(uv, float).reshape(-1, 2)
        self.ao = None if ao is None else np.asarray(ao, float).reshape(-1)

    def copy(self):
        c = lambda a: None if a is None else a.copy()
        return Mesh(self.v.copy(), self.f.copy(), c(self.n), c(self.uv), c(self.ao))

    @property
    def tris(self):
        return len(self.f)

    def normals(self, angle=None):
        """fills self.n; with an angle (deg) vertices are split along sharp edges"""
        if angle is None:
            self.n = vertex_normals(self.v, self.f)
            return self
        return split_sharp(self, angle)

    def transform(self, R=None, t=None):
        m = self.copy()
        if R is not None:
            R = np.asarray(R, float)
            m.v = m.v @ R.T
            if m.n is not None:
                m.n = unit(m.n @ np.linalg.inv(R))
            if np.linalg.det(R) < 0:
                m.f = m.f[:, ::-1]
        if t is not None:
            m.v = m.v + np.asarray(t, float)
        return m

    def mirror(self):
        return self.transform(np.diag([-1.0, 1, 1]))

    def flip(self):
        m = self.copy()
        m.f = m.f[:, ::-1]
        if m.n is not None:
            m.n = -m.n
        return m

    def faces(self, mask):
        """sub mesh of the selected faces"""
        m = Mesh(self.v, self.f[mask], self.n, self.uv, self.ao)
        return m.compact()

    def compact(self):
        used = np.zeros(len(self.v), bool)
        used[self.f.ravel()] = True
        idx = np.cumsum(used) - 1
        g = lambda a: None if a is None else a[used]
        return Mesh(self.v[used], idx[self.f], g(self.n), g(self.uv), g(self.ao))


def unit(a):
    l = np.linalg.norm(a, axis=-1, keepdims=True)
    return a / np.maximum(l, 1e-12)


def face_cross(v, f):
    return np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])


def vertex_normals(v, f):
    fn = unit(face_cross(v, f))
    n = np.zeros_like(v)
    for k in range(3):
        a = v[f[:, (k + 1) % 3]] - v[f[:, k]]
        b = v[f[:, (k + 2) % 3]] - v[f[:, k]]
        ang = np.arccos(np.clip((unit(a) * unit(b)).sum(1), -1, 1))
        np.add.at(n, f[:, k], fn * ang[:, None])
    return unit(n)


def split_sharp(m, angle=30.0):
    """smooth normals inside smoothing groups, hard edges above `angle`"""
    v, f = m.v, m.f
    _, inv = np.unique(np.round(v * 2e5).astype(np.int64), axis=0, return_inverse=True)
    fw = inv.ravel()[f]
    fn = unit(face_cross(v, f))
    ca = np.cos(np.radians(angle))
    nf = len(f)
    corner_v = fw.ravel()
    order = np.argsort(corner_v, kind="stable")
    cv = corner_v[order]
    starts = np.r_[0, np.flatnonzero(np.diff(cv)) + 1, len(cv)]
    e1 = unit(np.concatenate([v[f[:, (k + 1) % 3]] - v[f[:, k]] for k in range(3)], 1).reshape(-1, 3))
    e2 = unit(np.concatenate([v[f[:, (k + 2) % 3]] - v[f[:, k]] for k in range(3)], 1).reshape(-1, 3))
    ang = np.arccos(np.clip((e1 * e2).sum(1), -1, 1))
    cn = np.zeros((nf * 3, 3))
    for a, b in zip(starts[:-1], starts[1:]):
        c = order[a:b]
        N = fn[c // 3]
        w = (N @ N.T) > ca
        cn[c] = (w * ang[c][None, :]) @ N
    cn = unit(cn)
    return weld(Mesh(v[f.ravel()], np.arange(nf * 3).reshape(-1, 3), cn, None if m.uv is None else m.uv[f.ravel()]))


def weld(m, ptol=1e-6, ntol=2e-3):
    k = [np.round(m.v / ptol).astype(np.int64)]
    if m.n is not None:
        k.append(np.round(m.n / ntol).astype(np.int64))
    if m.uv is not None:
        k.append(np.round(m.uv / 1e-5).astype(np.int64))
    _, first, inv = np.unique(np.concatenate(k, 1), axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    g = lambda a: None if a is None else a[first]
    f = inv[m.f]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    return Mesh(m.v[first], f[ok], g(m.n), g(m.uv), g(m.ao)).compact()


def join(ms):
    ms = [m for m in ms if m is not None and len(m.f)]
    if not ms:
        return Mesh(n=np.zeros((0, 3)))
    o = np.cumsum([0] + [len(m.v) for m in ms])
    for m in ms:
        if m.n is None:
            m.n = vertex_normals(m.v, m.f)
    uv = ao = None
    if any(m.uv is not None for m in ms):
        uv = np.concatenate([np.zeros((len(m.v), 2)) if m.uv is None else m.uv for m in ms])
    if any(m.ao is not None for m in ms):
        ao = np.concatenate([np.ones(len(m.v)) if m.ao is None else m.ao for m in ms])
    return Mesh(np.concatenate([m.v for m in ms]), np.concatenate([m.f + k for m, k in zip(ms, o)]),
                np.concatenate([m.n for m in ms]), uv, ao)


SIMPLIFY_ABS = 4  # meshopt_SimplifyErrorAbsolute
_L = None


def _lib():
    """meshoptimizer C library with explicit argument types"""
    global _L
    if _L is None:
        import ctypes as c
        from meshoptimizer._loader import lib
        z, p, f, u = c.c_size_t, c.c_void_p, c.c_float, c.c_uint
        lib.meshopt_simplifyWithAttributes.argtypes = [p, p, z, p, z, z, p, z, p, z, p, z, f, u, p]
        lib.meshopt_simplifyWithAttributes.restype = z
        lib.meshopt_simplifySloppy.argtypes = [p, p, z, p, z, z, z, f, p]
        lib.meshopt_simplifySloppy.restype = z
        _L = lib
    return _L


def simplify(m, ratio=None, target=None, error=0.0006, nweight=0.35, lock=None, sloppy=False):
    """quadric edge collapse that keeps a subset of the original vertices, so analytic normals stay valid.
    `error` is absolute (metres)."""
    if m.tris < 12:
        return m
    m = weld(m)
    if m.tris < 12:
        return m
    idx = m.f.astype(np.uint32).ravel().copy()
    pos = m.v.astype(np.float32).copy(order="C")
    dst = np.zeros(len(idx), np.uint32)
    tgt = 0
    if target is not None:
        tgt = int(target) * 3
    elif ratio is not None:
        tgt = int(m.tris * ratio) * 3
    at = m.n.astype(np.float32).copy(order="C")
    w = np.full(3, nweight, np.float32)
    L, P = _lib(), lambda a: a.ctypes.data
    k = L.meshopt_simplifyWithAttributes(P(dst), P(idx), len(idx), P(pos), len(pos), 12, P(at), 12, P(w), 3,
                                         None if lock is None else P(lock), tgt, float(error), SIMPLIFY_ABS, None)
    if sloppy and k > tgt * 1.15:
        k = L.meshopt_simplifySloppy(P(dst), P(idx), len(idx), P(pos), len(pos), 12, tgt, 1.0, None)
    return Mesh(m.v, dst[:k].reshape(-1, 3).astype(int), m.n, m.uv, m.ao).compact()


# ── splitting along implicit curves ───────────────────────────────────────────
def split(v, f, g, eps=1e-5, mask=None):
    """inserts vertices where the per-vertex value g changes sign (only on edges touching faces in `mask`).
    returns v2, f2, parent-face index, (edge a, edge b, t) of the new vertices"""
    g = g.copy()
    g[np.abs(g) < eps] = 0
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    es = np.sort(e, 1)
    ue, inv = np.unique(es[:, 0].astype(np.int64) * len(v) + es[:, 1], return_inverse=True)
    inv = inv.ravel().reshape(3, -1).T  # face -> edge ids (01,12,20)
    a, b = ue // len(v), ue % len(v)
    cross = g[a] * g[b] < 0
    if mask is not None:
        fm = np.zeros(len(ue), bool)
        fm[inv[mask].ravel()] = True
        cross &= fm
    ids = np.full(len(ue), -1)
    ids[cross] = np.arange(cross.sum()) + len(v)
    ea, eb = a[cross], b[cross]
    t = g[ea] / (g[ea] - g[eb])
    v2 = np.concatenate([v, v[ea] + (v[eb] - v[ea]) * t[:, None]])
    m = ids[inv]
    cnt = (m >= 0).sum(1)
    out, par = [f[cnt == 0]], [np.flatnonzero(cnt == 0)]
    for c in (1, 2, 3):
        fi = np.flatnonzero(cnt == c)
        if not len(fi):
            continue
        F, K = f[fi], m[fi]
        # rotate so the split pattern is canonical
        r = np.argmax(K >= 0, 1) if c == 1 else (np.argmax(K < 0, 1) + 1) % 3 if c == 2 else np.zeros(len(fi), int)
        ii = (np.arange(3)[None] + r[:, None]) % 3
        A, B, C = np.take_along_axis(F, ii, 1).T
        ab, bc, ca = np.take_along_axis(K, ii, 1).T
        S = lambda *q: np.stack(q, 1)
        if c == 1:
            T = [S(A, ab, C), S(ab, B, C)]
        elif c == 2:  # ab and bc are cut -> corner B, quad A ab bc C
            alt = (np.linalg.norm(v2[ab] - v2[C], axis=1) < np.linalg.norm(v2[A] - v2[bc], axis=1))[:, None]
            T = [S(ab, B, bc), np.where(alt, S(A, ab, C), S(A, ab, bc)), np.where(alt, S(ab, bc, C), S(A, bc, C))]
        else:
            T = [S(A, ab, ca), S(ab, B, bc), S(ca, bc, C), S(ab, bc, ca)]
        out += T
        par += [fi] * len(T)
    return v2, np.concatenate(out), np.concatenate(par), (ea, eb, t)


def boundary_edges(f):
    """directed edges that have no opposite partner"""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    N = int(f.max()) + 1 if len(f) else 1
    k = e[:, 0].astype(np.int64) * N + e[:, 1]
    r = e[:, 1].astype(np.int64) * N + e[:, 0]
    return e[~np.isin(k, r)]


def wall(p0, p1, edges, flip=False):
    """quad strip along directed edges between the position arrays p0 (rim) and p1 (other end); smooth along the strip"""
    if not len(edges):
        return Mesh(n=np.zeros((0, 3)))
    ids, inv = np.unique(edges.ravel(), return_inverse=True)
    a, b = inv.reshape(-1, 2).T
    p0, p1 = p0[ids], p1[ids]
    fu = unit(np.cross(p0[b] - p0[a], (p1[a] + p1[b] - p0[a] - p0[b])))
    n = np.zeros_like(p0)
    np.add.at(n, a, fu)
    np.add.at(n, b, fu)
    n = unit(n)
    # keep corners sharper than ~40 degrees hard
    va = np.where(((n[a] * fu).sum(1) > 0.8)[:, None], n[a], fu)
    vb = np.where(((n[b] * fu).sum(1) > 0.8)[:, None], n[b], fu)
    m = len(a)
    i = np.arange(m)
    M = Mesh(np.concatenate([p0[a], p0[b], p1[b], p1[a]]),
             np.concatenate([np.stack([i, i + m, i + 2 * m], 1), np.stack([i, i + 2 * m, i + 3 * m], 1)]),
             np.concatenate([va, vb, vb, va]))
    # drop zero-height quads
    A = np.linalg.norm(face_cross(M.v, M.f), axis=1)
    M.f = M.f[A > 1e-10]
    return weld(M.flip() if flip else M)
