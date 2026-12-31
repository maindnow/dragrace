"""Clean the Poly Haven sets for the engine → lossless masters. Usage: pbr.py [key...]

Reads $NEON_ENV_CACHE/tex (see hdri_textures.py), writes $NEON_ENV_CACHE/masters/<key>_<map>.png; compress.py encodes those.
  colour  directional light that follows the slope of the normal map and tile-sized blotches are taken out,
          range limited to physical albedo, optional median and tint
  normal  OpenGL, tile-sized tilt removed, unit length, blue = 1 (all shaders rebuild z from rg)
  orm     R occlusion, G roughness, B metalness (road: B = fine crack and scratch mask, asphalt has no metal)
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

from common import CACHE
from hdri_textures import TEXTURES

OUT = CACHE / "masters"
LUM = np.array([.2126, .7152, .0722], np.float32)
# keep = share of the tile-sized blotches that stays (default 5 %), median = target albedo, sat = colourfulness, dx = source has green down,
# rough = range of the 5th .. 95th percentile where the scan is implausibly smooth or flat, metal = the scan shows bare metal
FIX = {
    "road": dict(median=.10, sat=.45, orm=1024),
    "asphalt_city": dict(rough=(.76, .92)),
    "concrete_wall": dict(sat=.8, rough=(.74, .90)),
    "garage_floor": dict(dx=True),
    "brick": dict(rough=(.72, .92)),
    "corrugated": dict(metal=True),
    "shutter": dict(),
    "sandstone": dict(rough=(.72, .90)),
    "plaster": dict(median=.44, size=512),
    "cobblestone": dict(median=.24, rough=(.50, .85)),
    "pavers": dict(rough=(.78, .92)),
    "roof_tiles": dict(),
    "tunnel_tiles": dict(),
}


def lin(a):
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)


def blur(a, s):
    return gaussian_filter(a, (s, s, 0) if a.ndim == 3 else s, mode="wrap")


def read(aid, m, res):
    for e in ("png", "jpg"):
        f = CACHE / "tex" / f"{aid}_{m}_{res}.{e}"
        if f.exists():
            im = Image.open(f)
            if im.mode.startswith("I"):
                return np.repeat(np.asarray(im, np.float32)[..., None], 3, 2) / 65535
            return np.asarray(im.convert("RGB"), np.float32) / 255
    raise FileNotFoundError(f"{aid}_{m}_{res}: run hdri_textures.py first")


def heal(a, w):
    """hide a hard step at the wrap edge: the step is spread over w pixels on both sides"""
    for ax in (0, 1):
        a = np.moveaxis(a, ax, 0).copy()
        step = blur1(a[0] - a[-1])
        r = np.clip(1 - np.arange(w) / w, 0, 1).reshape(-1, *[1] * (a.ndim - 1)) ** 2 * .5
        a[:w] -= r * step
        a[-w:] += r[::-1] * step
        a = np.moveaxis(a, 0, ax)
    return a


def blur1(d):
    return gaussian_filter(d, (6, 0) if d.ndim == 2 else 6, mode="wrap")


def cracks(n, seed):
    """fine stress cracks and drag scratches, tileable: ridges of a warped periodic noise, only where a mask allows them"""
    from fx import fnoise, smooth
    wx, wy = [(fnoise((n, n), 1.8, seed + i, lo=3) - .5) * n * .10 for i in (0, 1)]
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    h = map_coordinates(fnoise((n, n), 2.4, seed + 2, lo=2), [y + wy, x + wx], order=1, mode="wrap")
    gy, gx = [(np.roll(h, -1, a) - np.roll(h, 1, a)) * .5 for a in (0, 1)]
    d = np.abs(h - np.median(h)) / np.maximum(np.hypot(gx, gy), 1e-5)  # distance to the contour in pixels
    line = np.clip(1.7 - d, 0, 1) * smooth(.42, .60, fnoise((n, n), 1.6, seed + 3, lo=2))
    s = np.zeros((n, n), np.float32)
    rng = np.random.default_rng(seed)
    for _ in range(26):  # scratches run mostly along the lane (v)
        x0, y0, l, a = rng.random() * n, rng.random() * n, n * rng.uniform(.04, .22), rng.normal(0, .12)
        t = np.arange(int(l))
        k = np.sin(t / l * np.pi) * rng.uniform(.25, .6)
        px, py = (x0 + np.sin(a) * t), (y0 + np.cos(a) * t).astype(int) % n
        f = px - np.floor(px)
        np.maximum.at(s, (py, px.astype(int) % n), k * (1 - f))
        np.maximum.at(s, (py, (px.astype(int) + 1) % n), k * f)
    return np.maximum(line, s)


def build(key):
    aid, size, _, mul = TEXTURES[key]
    f = FIX.get(key, {})
    res = "2k" if size == 2048 else "1k"
    c, n, o = lin(read(aid, "color", res)), read(aid, "normal", res) * 2 - 1, read(aid, "orm", res)
    if f.get("dx"):
        n[..., 1] *= -1
    s = c.shape[0]
    # normal: no tile-sized tilt, unit length
    z = np.maximum(n[..., 2:], .15)
    p = n[..., :2] / z
    p = heal(p - blur(p, s / 14) * .85, s // 64)
    n = np.dstack([p, np.ones(p.shape[:2])]) / np.sqrt(1 + (p ** 2).sum(2, keepdims=True))
    # colour
    if mul:
        c = c * lin(np.array(mul) * .5) / lin(.5)
    l = c @ LUM
    A = np.stack([blur(n[..., i], 1).ravel() for i in (0, 1)], 1)
    ref = blur(l, s / 32)
    w = np.linalg.lstsq(A, (l / ref - 1).ravel(), rcond=None)[0]
    c /= np.clip(1 + (A @ w).reshape(l.shape), .55, 1.8)[..., None]
    for r in (9, 9, 8):  # repeated: one pass leaves 6 % in sets made of single stones
        low = blur(c, s / r)
        c *= (low.mean((0, 1)) / low) ** (1 - f.get("keep", .05))
    l = (c @ LUM)[..., None]
    c = l + (c - l) * f.get("sat", 1)
    if "median" in f:
        c *= f["median"] / np.median(c @ LUM)
    c = heal(c, s // 64)
    l = np.maximum(c @ LUM, 1e-4)[..., None]
    c = np.maximum(c, 0) * np.sqrt(1 + (.02 / l) ** 2)  # nothing outside is darker than soot (.02)
    c = np.where(c > .6, .6 + .22 * (1 - np.exp(-(c - .6) / .22)), c)
    # orm
    if o.shape[0] == s:
        if key == "road":
            stone = np.clip((blur(c @ LUM, .8) - .07) / .22, 0, 1)      # traffic polishes the exposed stones
            o[..., 1] = .92 - .17 * stone + (o[..., 1] - o[..., 1].mean())
        elif "rough" in f:
            r, (a, b) = blur(o[..., 1], .7), f["rough"]
            p, q = np.quantile(r, [.05, .95])
            o[..., 1] = np.clip(a + (r - p) / max(q - p, .02) * (b - a), a - .08, b + .04)
    o = heal(o - (blur(o, s / 10) - o.mean((0, 1))) * (.6 if key != "corrugated" else 0), s // 64)
    if not f.get("metal"):
        o[..., 2] = 0
    size_o = f.get("orm", f.get("size", size))
    size = f.get("size", size)
    OUT.mkdir(parents=True, exist_ok=True)
    put(key, "color", srgb(shrink(c, size)))
    m = shrink(n, size)
    m /= np.linalg.norm(m, axis=2, keepdims=True)
    m = m * .5 + .5
    m[..., 2] = 1
    put(key, "normal", m)
    o = shrink(o, size_o)
    if key == "road":
        o[..., 2] = cracks(size_o, 400)
    put(key, "orm", o)


def shrink(a, n):
    k = a.shape[0] // n
    return a if k <= 1 else a.reshape(n, k, n, k, -1).mean((1, 3))


def put(key, m, a):
    r = np.random.default_rng(1).random(a.shape[:2] + (1,)) - .5 if m == "color" else 0  # dither before 8 bit
    Image.fromarray((np.clip(a * 255 + .5 + r * .6, 0, 255)).astype(np.uint8)).save(OUT / f"{key}_{m}.png", compress_level=2)


if __name__ == "__main__":
    for k in sys.argv[1:] or TEXTURES:
        build(k)
        print("master", k)
