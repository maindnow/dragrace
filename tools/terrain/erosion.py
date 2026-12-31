"""Heightmap synthesis and hydraulic erosion, plain numpy, seeded and reproducible.
Grid convention: H[j, i] = height in m at x = x0 + i*cell, s = s0 + j*cell (s = forward along the street)."""
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter, zoom

# ───────── noise ─────────
def _grad(seed, n):
    a = np.random.default_rng(seed).uniform(0, 2 * np.pi, (n, n)); return np.cos(a), np.sin(a)
def perlin(x, y, seed, n=256):
    """gradient noise, about -1..1; x, y in lattice units"""
    gx, gy = _grad(seed, n); i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - i, y - j
    u, v = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    d = lambda a, b: gx[(j + b) % n, (i + a) % n] * (fx - a) + gy[(j + b) % n, (i + a) % n] * (fy - b)
    return 1.5 * ((d(0, 0) * (1 - u) + d(1, 0) * u) * (1 - v) + (d(0, 1) * (1 - u) + d(1, 1) * u) * v)
def fbm(x, y, seed, octaves=5, gain=.5):
    s = 0; a = 1; t = 0
    for o in range(octaves): s = s + a * perlin(x * 2 ** o + 13.7 * o, y * 2 ** o - 7.1 * o, seed + o); t += a; a *= gain
    return s / t
def ridged(x, y, seed, octaves=5, gain=.5):
    """ridged multifractal, 0..1: sharp crests, detail only near them"""
    s = 0; a = 1; t = 0; w = 1
    for o in range(octaves):
        n = 1 - np.abs(perlin(x * 2 ** o + 5.3 * o, y * 2 ** o + 9.2 * o, seed + 31 * o)); n = n * n * w; w = np.clip(n * 1.8, 0, 1); s = s + a * n; t += a; a *= gain
    return s / t

# ───────── particle erosion ─────────
def droplets(H, cell, n, seed, steps=64, batch=12000, inertia=.06, capacity=5., erode=.32, deposit=.25, evaporate=.018, brush=.8, mask=None):
    """Rain: every droplet runs downhill, picks up material while it is fast, drops it where it slows down.
    All droplets of a batch move at the same time; their changes are summed per cell.
    Returns the new height, the water flux per cell and the deposited material."""
    R = np.random.default_rng(seed); N, M = H.shape; h = H / cell; flux = np.zeros(N * M); sedi = np.zeros(N * M)
    p = None if mask is None else np.cumsum(mask.ravel().astype(float))
    def sample(x, y):
        i, j = x.astype(int), y.astype(int); u, v = x - i, y - j; k = j * M + i; f = h.ravel(); a, b, c, d = f[k], f[k + 1], f[k + M], f[k + M + 1]
        return k, u, v, (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v, (b - a) * (1 - v) + (d - c) * v, (c - a) * (1 - u) + (d - b) * u
    buf = []                                                          # (cells, u, v, deposit, erosion) of the last steps
    def settle(h):
        """write the collected changes; a cell never leaves the range of its neighbours, so no pits or spikes appear"""
        nonlocal sedi
        k, u, v, put, take = (np.concatenate(q) for q in zip(*buf)); buf.clear(); K = np.concatenate([k, k + 1, k + M, k + M + 1]); W = np.concatenate([(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v])
        de = np.bincount(K, W * np.tile(put, 4), N * M); er = np.bincount(K, W * np.tile(take, 4), N * M).reshape(N, M)
        if brush: er = gaussian_filter(er, brush, mode='nearest', truncate=2)
        lo, hi = minimum_filter(h, 3), maximum_filter(h, 3); q = np.clip(h + np.minimum(de.reshape(N, M), .15) - np.minimum(er, .15), lo, np.maximum(hi, h)); sedi += np.maximum(q - h, 0).ravel(); return q
    for _ in range(max(1, n // batch)):
        if p is None: x, y = R.uniform(1, M - 2, batch), R.uniform(1, N - 2, batch)
        else: k = np.searchsorted(p, R.uniform(0, p[-1], batch)); x, y = np.clip(k % M + R.random(batch), 1, M - 2.01), np.clip(k // M + R.random(batch), 1, N - 2.01)
        dx = np.zeros(batch); dy = np.zeros(batch); vel = np.ones(batch); water = np.ones(batch); sed = np.zeros(batch)
        k, u, v, z, gx, gy = sample(x, y); fk, fw = [], []
        for st in range(steps):
            dx = dx * inertia - gx * (1 - inertia); dy = dy * inertia - gy * (1 - inertia); l = np.hypot(dx, dy); ok = l > 1e-7; dx = dx / np.maximum(l, 1e-7); dy = dy / np.maximum(l, 1e-7)
            x2, y2 = x + dx, y + dy; ok &= (x2 > 1) & (x2 < M - 2) & (y2 > 1) & (y2 < N - 2)
            if ok.sum() < batch * .05: break
            k, u, v, z, x2, y2, dx, dy, vel, water, sed = (q[ok] for q in (k, u, v, z, x2, y2, dx, dy, vel, water, sed))
            k2, u2, v2, z2, gx, gy = sample(x2, y2); dz = z2 - z
            cap = np.maximum(-dz, .008) * vel * water * capacity; over = sed - cap
            up = dz > 0; put = np.where(up, np.minimum(dz, sed), np.where(over > 0, over * deposit, 0)); take = np.where(~up & (over <= 0), np.minimum(-over * erode, -dz), 0)
            buf.append((k, u, v, put, take)); fk.append(k); fw.append(water.copy()); sed = sed + take - put
            vel = np.minimum(np.sqrt(np.maximum(vel * vel - dz * 4, .01)), 6); water *= 1 - evaporate; x, y = x2, y2
            if st % 3 == 2: h = settle(h); k, u, v, z, gx, gy = sample(x, y)
            else: k, u, v, z = k2, u2, v2, z2
        if buf: h = settle(h)
        flux += np.bincount(np.concatenate(fk), np.concatenate(fw), N * M)
    return h * cell, flux.reshape(N, M), sedi.reshape(N, M) * cell

def thermal(H, cell, talus=1.0, iters=20, rate=.2):
    """scree: material above the angle of repose slides to the lower neighbours"""
    h = H.copy(); lim = talus * cell
    for _ in range(iters):
        d = np.zeros_like(h)
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
            q = np.roll(h, s, ax); df = h - q; m = np.where(df > lim, (df - lim) * rate, 0)
            sl = [slice(None)] * 2; sl[ax] = 0 if s == 1 else -1; m[tuple(sl)] = 0
            d -= m; d += np.roll(m, -s, ax)
        h += d
    return h

def erode(H, cell, seed, rain=(3.0, 2.0, 1.0), mask=None, talus=1.15, crags=None):
    """coarse to fine: big valleys on a quarter grid, side gullies on a half grid, rills on the full grid.
    rain = droplets per cell on every level; crags = rock relief added before the finer passes, which then carve it"""
    N = H.shape[0]; h = H; flux = np.zeros_like(H); sed = np.zeros_like(H)
    for lv, r in zip((4, 2, 1), rain):
        if crags is not None and lv < 4: h = h + crags[2 - lv]
        n = N // lv; lo = gaussian_filter(h, lv * .5)[lv // 2::lv, lv // 2::lv] if lv > 1 else h
        mk = None if mask is None else mask[lv // 2::lv, lv // 2::lv]
        q, f, d = droplets(lo, cell * lv, int(r * n * n * (1 if mk is None else mk.mean())), seed + lv, steps=(96, 80, 64)[int(np.log2(4 / lv))], batch=max(800, n * n // 45), mask=mk)
        q = thermal(q, cell * lv, talus)
        up = lambda a: zoom(a, lv, order=1, mode='nearest', grid_mode=True) if lv > 1 else a
        h = h + up(q - lo); flux += up(np.log1p(f / max(r, .1)) * (1.0, .8, .6)[int(np.log2(4 / lv))]); sed += up(d)
    return h, flux / flux.max(), sed

# ───────── derived maps ─────────
def normals(H, cell):
    gy, gx = np.gradient(H, cell); l = np.sqrt(gx * gx + gy * gy + 1); return -gx / l, 1 / l, -gy / l
def sun_shadow(H, cell, d, soft=.03):
    """1 = lit. d = direction to the light (x, y, s); marches the whole grid towards the light"""
    N = H.shape[0]; hz = np.hypot(d[0], d[2]); ux, uy, k = d[0] / hz, d[2] / hz, d[1] / hz; lit = np.ones_like(H); J, I = np.mgrid[0:N, 0:N]; t = 1.5; top = H.max()
    while True:
        i, j = np.rint(I + ux * t).astype(int), np.rint(J + uy * t).astype(int); ok = (i >= 0) & (i < N) & (j >= 0) & (j < N)
        if not ok.any() or t * cell * k > top: break
        q = np.where(ok, H[np.clip(j, 0, N - 1), np.clip(i, 0, N - 1)], -1e3); clear = (H + t * cell * k - q) / (t * cell); lit = np.minimum(lit, np.clip(clear / soft + .5, 0, 1)); t *= 1.045; t += .6
    return lit
def ambient(H, cell, dirs=12, reach=60):
    """openness of the sky, 0..1 (horizon scan)"""
    N = H.shape[0]; J, I = np.mgrid[0:N, 0:N]; o = np.zeros_like(H)
    for a in np.arange(dirs) * 2 * np.pi / dirs:
        m = np.zeros_like(H); t = 1.5
        while t < reach:
            i, j = np.clip(np.rint(I + np.cos(a) * t).astype(int), 0, N - 1), np.clip(np.rint(J + np.sin(a) * t).astype(int), 0, N - 1); m = np.maximum(m, (H[j, i] - H) / (t * cell)); t *= 1.35
        o += 1 - m / np.sqrt(1 + m * m)
    return o / dirs
