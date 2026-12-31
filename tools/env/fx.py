"""Own-work tileable masks and sprites (numpy): puddles, rubber, ripples, blue noise, smoke, lens dirt, spark."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import ENV, record, entry_file

OUT = ENV / "fx"


def fnoise(shape, beta, seed, aniso=None, lo=1.0):
    """Periodic 1/f^beta noise, normalised to 0..1."""
    rng = np.random.default_rng(seed)
    freqs = np.meshgrid(*[np.fft.fftfreq(n) * n for n in shape], indexing="ij")
    if aniso:
        freqs = [f * a for f, a in zip(freqs, aniso)]
    r = np.sqrt(sum(f * f for f in freqs))
    amp = np.where(r >= lo, np.maximum(r, 1e-6) ** (-beta), 0)
    n = np.fft.ifftn(np.fft.fftn(rng.standard_normal(shape)) * amp).real
    n -= n.min()
    return (n / n.max()).astype(np.float32)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def u8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def save(key, img, note, lossless=False, q=85, **extra):
    p = OUT / f"{key}.webp"
    img.save(p, lossless=lossless, quality=100 if lossless else q, method=6, exact=True)
    record("fx", key, entry_file(p, dims=list(img.size), source="own work (tools/env/fx.py)", licence="CC0",
                                 note=note, **extra))
    print(key, p.stat().st_size // 1024, "kB")


def puddles():
    base = fnoise((1024, 1024), 1.9, 7, lo=2.0)
    base = base * 0.8 + fnoise((1024, 1024), 1.2, 8) * 0.2
    lo, hi = np.quantile(base, [0.60, 0.70])
    puddle = smooth(lo, hi, base)
    damp = smooth(np.quantile(base, 0.2), hi, base) * 0.7 + fnoise((1024, 1024), 0.8, 9) * 0.3
    grain = fnoise((1024, 1024), 0.3, 10, lo=40)
    save("puddle_mask", Image.fromarray(u8(np.dstack([puddle, damp, grain]))),
         "R puddle depth, G damp variation, B grain; tileable", q=82, tile_m=12.0, colorSpace="linear")


def rubber():
    h, w = 2048, 512
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    streak = fnoise((h, w), 1.1, 21, aniso=(14.0, 1.0))
    break_up = fnoise((h, w), 1.6, 22, aniso=(3.0, 1.0))
    wob = (fnoise((h, w), 2.4, 23, aniso=(4.0, 1.0)) - 0.5) * 24
    tracks = np.zeros((h, w), np.float32)
    for cx in (0.24 * w, 0.76 * w):  # two tyres, 3 m lane
        d = np.abs(x + wob - cx) / (0.085 * w)
        tracks = np.maximum(tracks, np.exp(-d ** 4))
    tracks *= smooth(0.15, 0.75, streak) * (0.55 + 0.45 * smooth(0.25, 0.7, break_up))
    scuffs = smooth(0.62, 0.95, fnoise((h, w), 1.0, 24, aniso=(22.0, 1.0))) * smooth(0.5, 0.8, break_up)
    save("rubber_streaks", Image.fromarray(u8(np.dstack([tracks, scuffs, tracks * 0 + break_up]))),
         "R twin tyre tracks, G loose scuffs, B variation; V runs along the track, tileable", q=80,
         tile_m=[3.0, 12.0], colorSpace="linear")


def ripples():
    n = 512
    h = fnoise((n, n), 2.2, 31, lo=6.0) * 0.7 + fnoise((n, n), 2.0, 32, lo=20.0) * 0.3
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    s = 0.14 / max(dx.std(), dy.std())
    nx, ny, nz = -dx * s, dy * s, np.ones_like(h)  # +Y up (GL convention)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    save("water_ripple_normal", Image.fromarray(u8(np.dstack([nx / l, ny / l, nz / l]) * 0.5 + 0.5)),
         "OpenGL normal map, tileable", q=90, tile_m=2.0, colorSpace="linear")


def blue_noise(n=128, sigma=1.9, seed=5):
    """Void-and-cluster."""
    rng = np.random.default_rng(seed)
    d = np.minimum(np.arange(n), n - np.arange(n)).astype(np.float64)
    kern = np.exp(-(d[None, :] ** 2 + d[:, None] ** 2) / (2 * sigma ** 2))

    def splat(E, i, s):
        r, c = divmod(int(i), n)
        E += s * np.roll(np.roll(kern, r, 0), c, 1)

    B = np.zeros(n * n, bool)
    ones = n * n // 10
    B[rng.choice(n * n, ones, replace=False)] = True
    E = np.zeros((n, n))
    for i in np.flatnonzero(B):
        splat(E, i, 1)
    ef = E.ravel()  # view
    while True:
        c = np.argmax(np.where(B, ef, -np.inf))
        B[c] = False
        splat(E, c, -1)
        v = np.argmin(np.where(B, np.inf, ef))
        B[v] = True
        splat(E, v, 1)
        if v == c:
            break
    rank = np.zeros(n * n, int)
    proto, Ep = B.copy(), E.copy()
    for k in range(ones - 1, -1, -1):
        c = np.argmax(np.where(B, ef, -np.inf))
        B[c] = False
        splat(E, c, -1)
        rank[c] = k
    B[:] = proto
    E[:] = Ep
    for k in range(ones, n * n):
        v = np.argmin(np.where(B, np.inf, ef))
        B[v] = True
        splat(E, v, 1)
        rank[v] = k
    img = (rank.reshape(n, n) * 256 // (n * n)).astype(np.uint8)
    save("blue_noise_128", Image.fromarray(img, "L"), "void-and-cluster, tileable, lossless", lossless=True,
         colorSpace="linear")


def smoke():
    f = 256
    vol = fnoise((16, f, f), 2.3, 41, aniso=(3.0, 1.0, 1.0), lo=2.0)
    warp_x = fnoise((16, f, f), 2.4, 42, aniso=(3.0, 1.0, 1.0)) - 0.5
    warp_y = fnoise((16, f, f), 2.4, 43, aniso=(3.0, 1.0, 1.0)) - 0.5
    fine = fnoise((16, f, f), 1.6, 44, aniso=(2.0, 1.0, 1.0), lo=6.0)
    yy, xx = np.mgrid[0:f, 0:f].astype(np.float32)
    sheet = Image.new("RGBA", (f * 4, f * 4))
    for i in range(16):
        t = i / 15
        radius = 0.27 + 0.19 * t ** 0.6
        wx = (xx + warp_x[i] * 70).astype(int) % f
        wy = (yy + warp_y[i] * 70).astype(int) % f
        n = vol[i][wy, wx] * 0.82 + fine[i][wy, wx] * 0.18
        n = (n - n.mean()) / n.std()
        px = (xx - f / 2) / f + warp_x[i] * 0.10
        py = (yy - f / 2) / f + warp_y[i] * 0.10
        r = np.sqrt(px * px + py * py) / radius
        dens = smooth(0.0, 1.0, 1.05 - r * r + n * (0.16 + 0.14 * t))
        border = smooth(0.5, 0.36, np.sqrt((xx - f / 2) ** 2 + (yy - f / 2) ** 2) / f)
        alpha = dens * border * np.clip(0.9 + n * 0.12, 0, 1) * (0.92 - 0.38 * t)
        light = np.clip(0.74 + n * 0.08 - py * 0.5, 0.4, 1.0)  # lit from above
        rgba = u8(np.dstack([light, light, light, alpha]))
        sheet.paste(Image.fromarray(rgba, "RGBA"), ((i % 4) * f, (i // 4) * f))
    save("smoke_4x4", sheet, "4x4 flipbook, frame 0 top-left, straight alpha", q=82, frames=16, grid=[4, 4],
         colorSpace="srgb")


def lens_dirt():
    w, h = 1024, 512
    rng = np.random.default_rng(51)
    acc = np.zeros((h, w), np.float32)

    def blob(cx, cy, r, a, sides, blur):
        nonlocal acc
        s = int(r * 2 + blur * 6 + 4)
        layer = Image.new("L", (s, s), 0)
        d = ImageDraw.Draw(layer)
        box = [s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r]
        if sides:
            d.regular_polygon((s / 2, s / 2, r), sides, rotation=15, fill=200, outline=255)
        else:
            d.ellipse(box, fill=150, outline=255, width=max(1, int(r / 8)))
        layer = np.asarray(layer.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255 * a
        x0, y0 = int(cx - s / 2), int(cy - s / 2)
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + s, w), min(y0 + s, h)
        if xb > xa and yb > ya:
            acc[ya:yb, xa:xb] += layer[ya - y0:yb - y0, xa - x0:xb - x0]

    for _ in range(90):
        blob(rng.uniform(0, w), rng.uniform(0, h), rng.uniform(8, 42), rng.uniform(0.05, 0.25),
             6 if rng.random() < 0.3 else 0, rng.uniform(1, 5))
    for _ in range(1400):
        blob(rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.8, 3.5), rng.uniform(0.15, 0.6), 0, 0.7)
    layer = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(layer)
    for _ in range(70):
        x, y, a, ln = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, np.pi), rng.uniform(20, 140)
        d.line([x, y, x + np.cos(a) * ln, y + np.sin(a) * ln], fill=int(rng.uniform(40, 140)), width=1)
    acc += np.asarray(layer.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255 * 0.6
    acc += smooth(0.55, 1.0, fnoise((h, w), 1.8, 52)) * 0.14
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    acc *= 0.35 + 0.65 * smooth(0.2, 1.1, edge)
    save("lens_dirt", Image.fromarray(u8(acc), "L"), "multiply with bloom; grayscale", q=82, colorSpace="linear")


def spark():
    w, h = 128, 32
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (xx + 0.5) / w
    v = (yy + 0.5) / h - 0.5
    width = 0.04 + 0.16 * u ** 2
    core = np.exp(-(v / width) ** 2) * smooth(0.0, 0.7, u) * smooth(1.0, 0.9, u)
    head = np.exp(-(((u - 0.86) * 4) ** 2 + v ** 2) / 0.05)
    a = np.clip(core + head, 0, 1)
    rgb = np.dstack([np.ones_like(a), 0.45 + 0.5 * a, 0.1 + 0.85 * a ** 3])
    save("spark", Image.fromarray(u8(np.dstack([rgb, a])), "RGBA"), "streak, head at +U, additive blend",
         lossless=True, colorSpace="srgb")


if __name__ == "__main__":
    for fn in (puddles, rubber, ripples, blue_noise, smoke, lens_dirt, spark):
        fn()
