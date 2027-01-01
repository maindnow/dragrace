"""python3 build.py <city ...> – eroded terrain around the track → public/assets/env/terrain/<city>.bin + <city>.webp

 1 height field 1024² (5 m) from ranges in config.py + noise, hydraulic erosion in three passes (erosion.py)
 2 geometry clipmap: nested square rings around the track, cell size doubles per ring, vertices morph to the
   coarser grid towards the outer edge of a ring, so neighbours share every edge point (no cracks)
 3 the camera only moves along the straight, so triangles that no viewpoint can see are dropped for good
 4 per-pixel maps: normal x, normal z, erosion flow, moonlight with cast shadows (four grey tiles in one WebP)
The unpruned city GLB (tools/cities/build.py writes it to $CITY_SCRATCH) supplies the buildings that hide terrain."""
import json, math, os, struct, sys, time
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, minimum_filter
from PIL import Image
import erosion as E
from config import CITY
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../public/assets/env/terrain'); SCR = os.environ.get('CITY_SCRATCH', '/tmp/claude-0/s/299482807655/scratchpad/cities')
N, CELL, X0, S0 = 1024, 5., -2560., -1960.                         # domain 5.12 km, centre x = 0, s = 600
RINGS = [(20, 1760), (40, 2240), (80, 2560)]                       # cell size, half extent of the ring (m)
LOW = [(40, 1680), (80, 2560)]                                     # quality low and the mirror image in lake and puddles
EYES = [(x, y, s) for s in (-35, 0, 45, 100, 170, 250, 330, 410, 500, 620) for x, y in ((-4.5, 1.2), (0, 2.6), (4.5, 1.2))]

def envelope(ranges, X, S):
    """smooth maximum over all ranges; returns height, noise share and noise scale"""
    H = np.zeros_like(X); sh = np.zeros_like(X); W = np.full_like(X, 1e-6); sc = np.zeros_like(X)
    for r in ranges:
        d = np.full_like(X, 1e9); h = np.zeros_like(X)
        for (ax, as_, ah), (bx, bs, bh) in zip(r['crest'][:-1], r['crest'][1:]):
            L = (bx - ax) ** 2 + (bs - as_) ** 2; t = np.clip(((X - ax) * (bx - ax) + (S - as_) * (bs - as_)) / L, 0, 1); q = np.hypot(X - ax - t * (bx - ax), S - as_ - t * (bs - as_)); m = q < d; d = np.where(m, q, d); h = np.where(m, ah + (bh - ah) * t, h)
        u = np.clip(d / r['w'], 0, 1.6); e = h * np.where(u < 1.6, (1 - u / 1.6) ** 1.7 * (1 + .35 * u), 0)
        w = (e + .1) ** 4; sh += r['sharp'] * w; sc += r['scale'] * w; W += w; H = np.maximum(H, e)
    return H, sh / W, sc / W
def heightfield(c, name):
    f = f'{SCR}/{name}_height.npz'; key = json.dumps([c['seed'], c['ranges'], c.get('pin'), 6])
    if os.path.exists(f) and str(np.load(f)['key']) == key: d = np.load(f); return d['h'], d['flow']
    s, x = np.mgrid[0:N, 0:N] * CELL; x = x + X0 + CELL / 2; s = s + S0 + CELL / 2; sd = c['seed'] * 101
    wx, ws = x + 190 * E.fbm(x / 620, s / 620, sd + 1, 4), s + 190 * E.fbm(x / 620, s / 620, sd + 2, 4)
    env, sharp, sc = envelope(c['ranges'], x + .45 * (wx - x), s + .45 * (ws - s))
    # two fixed noise scales, blended: a varying scale would tear the pattern
    big, small = E.ridged(wx / 900, ws / 900, sd + 5, 5), E.ridged(wx / 620, ws / 620, sd + 7, 5); k = np.clip((sc - 600) / 250, 0, 1); rid = small * (1 - k) + big * k
    h = env * ((1 - sharp) * (.86 + .28 * E.fbm(wx / 420, ws / 420, sd + 9, 4)) + sharp * (.30 + 1.25 * rid))
    r2 = np.clip(sharp - .35, 0, 1) * 2.2; cr = [env * r2 * a * (E.ridged(wx / l, ws / l, sd + k, 3) - .45) for a, l, k in ((.34, 210, 41), (.13, 80, 43))]
    h, flow, _ = E.erode(h, CELL, c['seed'], rain=(.4, .3, .4), mask=(env > 6).astype(float) + .02, talus=1.5, crags=cr)
    for px, ps, ph, r in c.get('pin', []):                           # a landmark stands here: bring the summit to its height
        d = np.hypot(x - px, s - ps); h0 = h[int((ps - S0) / CELL), int((px - X0) / CELL)]; h = h + (ph - h0) * np.exp(-(d / r) ** 2)
    # the city itself is flat and lies on its own ground planes: keep the terrain below them
    e = np.maximum(np.maximum(np.abs(x) - 620, 0) * 1., np.maximum(np.maximum(-150 - s, s - 1480), 0)); h = h * np.clip(e / 260, 0, 1) ** 1.5 - 4 * np.exp(-e / 60) - .6 + 5 * np.clip(e / 200, 0, 1)
    np.savez_compressed(f, h=h, flow=flow, key=key); return h, flow

def sample(H, x, s): return map_coordinates(H, [(np.asarray(s) - S0) / CELL - .5, (np.asarray(x) - X0) / CELL - .5], order=1, mode='nearest')
def clipmap(H, rings):
    """nested rings, returns vertices (x, h, s) and triangles"""
    V = []; T = []; off = 0; inner = 0; sm = {c: gaussian_filter(H, c / CELL * .28) for c, _ in rings}; sm[rings[-1][0] * 2] = sm[rings[-1][0]]
    def grid_h(c, x, s):
        """height of the level with cell size c at any point of its own grid edges (bilinear)"""
        gx, gs = (x - X0) / c, (s - S0) / c; i, j = np.floor(gx + 1e-6), np.floor(gs + 1e-6); u, v = gx - i, gs - j; q = lambda a, b: sample(sm[c], np.clip(X0 + (i + a) * c, X0, X0 + N * CELL), np.clip(S0 + (j + b) * c, S0, S0 + N * CELL))
        return (q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - v) + (q(0, 1) * (1 - u) + q(1, 1) * u) * v
    for lv, (c, R) in enumerate(rings):
        n = int(2 * R / c); g = np.arange(n + 1) * c - R; x, s = np.meshgrid(g, g + S0 + N * CELL / 2); r = np.maximum(np.abs(x), np.abs(s - S0 - N * CELL / 2)); h = grid_h(c, x, s)
        if lv < len(rings) - 1:                                      # geomorph: over the last five cells the height moves to the coarser level
            t = np.clip((r - (R - 5 * c)) / (4 * c), 0, 1); h = h * (1 - t) + grid_h(rings[lv + 1][0], x, s) * t
        rc = np.maximum(r[:-1, :-1], np.maximum(r[1:, 1:], np.maximum(r[:-1, 1:], r[1:, :-1]))); keep = rc > inner + 1e-3; j, i = np.nonzero(keep); a = j * (n + 1) + i
        # diagonal along the smaller height step: ridges stay sharp
        hv = h.ravel(); d1 = np.abs(hv[a] - hv[a + n + 2]) < np.abs(hv[a + 1] - hv[a + n + 1]); A, B, C, D = a, a + 1, a + n + 2, a + n + 1
        T.append(np.where(d1[:, None], np.stack([A, C, B, A, D, C], 1), np.stack([A, D, B, B, D, C], 1)).reshape(-1, 3) + off); V.append(np.stack([x.ravel(), hv, s.ravel()], 1)); off += V[-1].shape[0]; inner = R
    return np.concatenate(V), np.concatenate(T)

def city_bvh(name):
    """triangles of all buildings from the unpruned city GLB"""
    import bpy                                                       # provides mathutils
    from mathutils.bvhtree import BVHTree
    f = f'{SCR}/{name}_occluders.glb'
    if not os.path.exists(f): raise SystemExit(f'{f} missing: run tools/cities/build.py {name} first')
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); bin_ = b[28 + n:]; P = []; F = []; o = 0
    def acc(i): a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC3': 3}[a['type']]; return np.frombuffer(bin_, {5126: '<f4', 5125: '<u4'}[a['componentType']], a['count'] * k, v['byteOffset']).reshape(-1, k)
    for m in g['meshes']:
        for p in m['primitives']:
            mt = g['materials'][p['material']]['name']
            if mt in ('Foliage', 'Water', 'Metal', 'LightWarm'): continue
            v = acc(p['attributes']['POSITION']).astype(float).copy(); v[:, 2] *= -1; P.append(v); F.append(acc(p['indices']).reshape(-1, 3).astype(int) + o); o += len(v)
    return BVHTree.FromPolygons(np.concatenate(P).tolist(), np.concatenate(F).tolist())
def visible(P, H, bvh, eyes=EYES):
    """per vertex: seen from at least one eye, past the terrain and past the buildings"""
    if bvh is not None: from mathutils import Vector
    ok = np.zeros(len(P), bool); T = 1 - np.linspace(1, 0, 90)[:-1] ** 1.3; T = T[T > .3]
    for e in eyes:
        e = np.array(e, float); idx = np.nonzero(~ok)[0]; idx = idx[P[idx, 1] > -.4]; clear = np.ones(len(idx), bool); d = P[idx] - e
        for t in T:
            q = e + d * t; clear &= sample(H, q[:, 0], q[:, 2]) < q[:, 1] + 1.5 + 4 * (1 - t)
        for k in idx[clear]:
            if bvh is None: ok[k] = True; continue
            v = Vector(P[k] + (0, 1.5, 0)) - Vector(e); L = v.length
            if bvh.ray_cast(Vector(e), v / L, L - 1)[0] is None: ok[k] = True
    return ok
def compact(V, T): u, inv = np.unique(T, return_inverse=True); return V[u], inv.reshape(-1, 3), u

def villages(c, H, flow, R, bvh):
    """lit windows and lanterns: clusters on gentle ground, strings along roads that climb with a constant grade"""
    n, roads = c['lights']; gs, gx = np.gradient(gaussian_filter(H, 2), CELL); sl = np.hypot(gx, gs); s, x = np.mgrid[0:N, 0:N] * CELL; x = x + X0; s = s + S0
    az = np.degrees(np.arctan2(x, s - 100)); w = np.exp(-H / 120) * (sl < .95) * (H > 12) * np.exp(-sl * 1.2) * (.3 + flow) * np.where(np.abs(az) < 45, 1, .06); w[:4] = w[-4:] = 0; w[:, :4] = w[:, -4:] = 0; L = []; cen = []
    q = np.searchsorted(np.cumsum(w.ravel()) / w.sum(), R.random(6000)); q = q[visible(np.stack([x.flat[q], H.flat[q] + 5, s.flat[q]], 1), H, bvh, EYES[::3])]   # only places the driver can see
    for _ in range(n):
        k = q[R.integers(len(q))]; cx, cs = x.flat[k], s.flat[k]; cen.append((cx, cs)); r = R.uniform(25, 75)
        for _ in range(int(R.uniform(14, 46))): L.append((cx + R.normal(0, r * 1.5), cs + R.normal(0, r), R.uniform(.25, 1), R.choice(3, p=[.6, .28, .12])))
    for i in range(roads * 3):
        px, ps = cen[i % len(cen)]; side = R.choice([-1, 1]); ln = 0; L0 = []
        for q in range(150):
            j, i_ = int((ps - S0) / CELL), int((px - X0) / CELL)
            if not (4 < j < N - 4 and 4 < i_ < N - 4) or sl[j, i_] > 1.3: break
            g = np.array([gx[j, i_], gs[j, i_]]); m = np.linalg.norm(g) + 1e-6; g /= m; up = min(1, .16 / m); t = np.array([-g[1], g[0]]) * side; d = g * up + t * math.sqrt(1 - up * up); px += d[0] * 6; ps += d[1] * 6; ln += 1
            if ln % 3 == 0: L0.append((px + R.normal(0, 1), ps + R.normal(0, 1), .55, 0))
            if R.random() < .035: side = -side
        if len(L0) > 14: L += L0
    L = np.array(L); y = sample(H, L[:, 0], L[:, 1]) + 5; P = np.stack([L[:, 0], y, L[:, 1]], 1); ok = visible(P, H, bvh, EYES[::3]) & (y > 6) & (P[:, 2] < 3100); return P[ok], L[ok, 2], L[ok, 3].astype(int)

def main(name):
    t = time.time(); c = CITY[name]; H, flow = heightfield(c, name); print(name, 'height %.0f..%.0f m' % (H.min(), H.max()), '%.0fs' % (time.time() - t)); bvh = None if c.get('open') else city_bvh(name); m = np.array(c['moon']); m = m / np.linalg.norm(m)
    ao = E.ambient(H, CELL); parts = []; allV = []; allT = []; off = 0; seen = None
    for lod, rings in (('hi', RINGS), ('lo', LOW)):
        V, T = clipmap(H, rings); full = len(T); b_ = bvh if lod == 'hi' else None; Ho = minimum_filter(H, 5 if lod == 'hi' else 17)     # a coarse mesh cuts the crests off: test against the lowest it can be, or gaps open behind saddles
        k = visible(V, Ho, b_)[T].any(1); w = np.nonzero(~k)[0]; k[w] = visible(V[T[w]].mean(1), Ho, b_)     # the mirror image leaves out far buildings, so they hide nothing there
        near = np.zeros(len(V), bool); near[T[k]] = True; k = near[T].sum(1) >= 2     # one more row around everything that is seen
        V, T, _ = compact(V, T[k]); print(f'  {lod}: {full} → {len(T)} triangles, {len(V)} vertices')
        if lod == 'hi': seen = V
        C = V[T].mean(1); az = np.degrees(np.arctan2(C[:, 0], C[:, 2] - 200)); sec = np.floor((az + 180) / 45).astype(int) if lod == 'hi' else np.zeros(len(T), int)
        for q in np.unique(sec): I = T[sec == q]; parts.append(dict(lod=lod, start=sum(len(a) for a in allT) * 3, count=len(I) * 3)); allT.append(I + off)
        allV.append(V); off += len(V)
    V = np.concatenate(allV); T = np.concatenate(allT)
    # maps: detail only where it can be seen, flat elsewhere (small files)
    nx, ny, ns = E.normals(H, CELL); lit = E.sun_shadow(H, CELL, m); vis = np.zeros((N, N), bool); vis[np.clip(((seen[:, 2] - S0) / CELL).astype(int), 0, N - 1), np.clip(((seen[:, 0] - X0) / CELL).astype(int), 0, N - 1)] = True
    fade = np.clip(1.6 - distance_transform_edt(~vis) * CELL / 60, 0, 1); q = lambda a, d: ((d + (a - d) * fade) * 255 + .5).clip(0, 255).astype(np.uint8); fl = np.clip((flow - np.percentile(flow, 5)) / (np.percentile(flow, 99.6) - np.percentile(flow, 5)), 0, 1)
    os.makedirs(OUT, exist_ok=True); Image.fromarray(np.block([[q(nx * .5 + .5, .5), q(ns * .5 + .5, .5)], [q(fl, .3), q(lit, 0.)]])).save(f'{OUT}/{name}.webp', quality=82, method=6)
    P, k, col = villages(c, H, flow, np.random.default_rng(c['seed'] + 77), bvh); a = np.clip(map_coordinates(ao, [(V[:, 2] - S0) / CELL - .5, (V[:, 0] - X0) / CELL - .5], order=1, mode='nearest'), 0, 1)
    head = dict(vertices=len(V), indices=T.size, lights=len(P), unit=.1, parts=parts, origin=[X0, S0], size=N * CELL, moon=[round(float(m[0]), 4), round(float(m[1]), 4), round(float(-m[2]), 4)], snow=c['snow'] or 9999, tree=c['tree'], rock=c['rock'])
    j = json.dumps(head, separators=(',', ':')).encode(); j += b' ' * (-(len(j) + 8) % 4); pos = lambda A: np.rint(np.stack([A[:, 0], A[:, 1], -A[:, 2]], 1) * 10).astype('<i2')
    # winding: seen from above (x, y, -s)
    e1, e2 = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]; down = e1[:, 0] * e2[:, 2] - e1[:, 2] * e2[:, 0] < 0; T[down] = T[down][:, ::-1]
    b = b'NTR1' + struct.pack('<I', len(j)) + j + T.astype('<u4').tobytes() if len(V) > 65535 else b'NTR1' + struct.pack('<I', len(j)) + j + T.astype('<u2').tobytes()
    vb = np.zeros(len(V), dtype=[('p', '<i2', 3), ('a', '<u2')]); vb['p'] = pos(V); vb['a'] = (a * 65535).astype(int); b += b'\0' * (-len(b) % 4) + vb.tobytes()
    lb = np.zeros(len(P), dtype=[('p', '<i2', 3), ('k', 'u1'), ('c', 'u1')]); lb['p'] = pos(P); lb['k'] = (k * 255).astype(int); lb['c'] = col; b += lb.tobytes()
    open(f'{OUT}/{name}.bin', 'wb').write(b); print(f'  parts {[(p["lod"], p["count"] // 3) for p in parts]} lights {len(P)}  {len(b) // 1024} KB + {os.path.getsize(f"{OUT}/{name}.webp") // 1024} KB maps, {time.time() - t:.0f}s')
if __name__ == '__main__':
    for n in sys.argv[1:]: main(n)
