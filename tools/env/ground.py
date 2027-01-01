"""Own-work surfaces for the tracks outside the cities: broken rock and mown grass → env/textures/<key>_<map>.ktx2 and the manifest.

python3 ground.py [preview.png]   (KTX = path of the ktx tool, see compress.py)

rock    angular blocks on four scales: every Voronoi cell is a tilted plane, cracks run along the cell borders, dust lies on ledges
grass   short blades in tufts, dry patches
Both tile; numpy only, seeded."""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

import compress as C


def noise(n, beta, seed, lo=1.):
    """periodic 1/f^beta noise, 0..1"""
    f = np.fft.fftfreq(n) * n
    r = np.hypot(*np.meshgrid(f, f, indexing="ij"))
    a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).standard_normal((n, n))) * np.where(r >= lo, np.maximum(r, 1e-6) ** -beta, 0)).real
    a -= a.mean()
    return np.clip(.5 + a / (a.std() * 5), 0, 1)


def blocks(n, cells, seed, warp, tilt):
    """height of tilted facets, distance to the next crack (both periodic), random value per block"""
    R = np.random.default_rng(seed)
    p = R.random((cells, 2)) * n
    g = R.normal(0, tilt, (cells, 2))
    o, k = R.random(cells), R.random(cells)
    at = np.array([(a, b) for a in (-n, 0, n) for b in (-n, 0, n)])
    P = (p[None] + at[:, None]).reshape(-1, 2)
    y, x = np.mgrid[0:n, 0:n].astype(float)
    y, x = y + warp * (noise(n, 2, seed + 1) - .5), x + warp * (noise(n, 2, seed + 2) - .5)
    # layers: blocks are wider than high
    d, i = cKDTree(P * (1.5, 1)).query(np.stack([y.ravel() * 1.5, x.ravel()], 1), k=2, workers=-1)
    j = i[:, 0] % cells
    q = np.stack([y.ravel(), x.ravel()], 1) - P[i[:, 0]]
    return (o[j] + (q * g[j]).sum(1) / n).reshape(n, n), (d[:, 1] - d[:, 0]).reshape(n, n), k[j].reshape(n, n)


def normal(h, strength):
    dx, dy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0)
    v = np.dstack([-dx * strength, dy * strength, np.ones_like(h)])      # image rows run down, +Y up
    return v / np.linalg.norm(v, axis=2, keepdims=True)


def rgb(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def rock(n=1024):
    h, dust, tint = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
    crack = np.ones((n, n))
    for cells, amp, seed, warp, tilt in ((11, 1., 3, 260, 1.9), (55, .5, 13, 160, 4.), (300, .24, 23, 90, 9.), (1700, .09, 33, 40, 18.)):
        f, d, k = blocks(n, cells, seed, warp, tilt)
        h += amp * f
        tint += amp * (k - .5)
        w = n / np.sqrt(cells) * .045
        open_ = np.clip((noise(n, 1.5, seed + 5) - .46) * 6, 0, 1)                 # a crack gapes only here and there
        crack *= 1 - (.75 if cells < 100 else .35 if cells < 300 else 0) * open_ * np.exp(-(d / w) ** 2)
    grain = noise(n, .7, 50)
    h = h + .05 * grain + .10 * noise(n, 1.6, 51)
    h -= .22 * (1 - crack)
    N = normal(h, n / 1024 * 26)
    cav = np.clip(.5 + (h - gaussian_filter(h, 14, mode="wrap")) * 1.9, 0, 1)
    ledge = np.clip(N[..., 1] * 1.6 - .15, 0, 1)
    shade = np.clip(.5 + .55 * N[..., 1] + .2 * N[..., 0], 0, 1)                     # a little sky light is painted in: at night the lamps alone leave it flat
    v = (.16 + .26 * cav + .20 * shade + .15 * tint + .18 * (grain - .5) + .15 * (noise(n, 1.8, 52) - .5)) * (.35 + .65 * crack)
    warm = noise(n, 1.9, 53)[..., None]
    c = v[..., None] * (np.array([1.02, 1., .97]) * (1 - warm) + np.array([1.13, 1., .84]) * warm)
    moss = np.clip((noise(n, 1.7, 54) - .52) * 5, 0, 1) * ledge
    c = c * (1 - .55 * moss[..., None]) + np.array([.16, .20, .09]) * .55 * moss[..., None]
    streak = gaussian_filter(np.random.default_rng(6).standard_normal((n, n)), (70, 3), mode="wrap")     # water marks
    c *= 1 - .22 * np.clip(streak / streak.std() - .6, 0, 1)[..., None]
    return rgb(c), rgb(N * .5 + .5)


def grass(n=512):
    R = np.random.default_rng(9)
    v, h = np.zeros((n, n)), np.zeros((n, n))
    for layer in range(5):
        m = 9000
        x, y, a, l = R.random(m) * n, R.random(m) * n, R.uniform(-.9, .9, m) - np.pi / 2, R.uniform(6, 17, m)
        for t in np.linspace(0, 1, 14):
            i, j = (y + np.sin(a) * l * t).astype(int) % n, (x + np.cos(a) * l * t + 3 * t * t * np.sign(a + np.pi / 2)).astype(int) % n
            v[i, j] = (.35 + .65 * t) * (.45 + .11 * layer)
            h[i, j] = layer + 2 * t
    v = gaussian_filter(v, .55, mode="wrap")
    dry = np.clip((noise(n, 1.8, 60) - .45) * 3, 0, 1)[..., None]
    c = v[..., None] * (np.array([.58, .74, .34]) * (1 - dry) + np.array([.80, .72, .42]) * dry) * (.7 + .6 * noise(n, 1.5, 61)[..., None])
    return rgb(c), rgb(normal(gaussian_filter(h, .8, mode="wrap"), .55) * .5 + .5)


if __name__ == "__main__":
    OUT = {"rock": (rock(), 9., 190), "grass": (grass(), 2.4, 150)}
    if len(sys.argv) > 1:
        S = Image.new("RGB", (2048, 2048))
        for k, ((a, b), _, _) in enumerate(OUT.values()):
            for j, im in enumerate((a, b)):
                for t in range(4):
                    S.paste(im.resize((512, 512)), (j * 1024 + t % 2 * 512, k * 1024 + t // 2 * 512))
        S.save(sys.argv[1])
        sys.exit()
    for key, ((col, nor), tile, q) in OUT.items():
        maps = {}
        for name, im, codec, srgb in (("color", col, "etc1s", True), ("normal", nor if key == "grass" else nor.resize((512, 512), Image.LANCZOS), "uastc", False)):
            data = C.encode(im, codec, srgb, True, q=q if codec == "etc1s" else 1.5)
            p = f"textures/{key}_{name}.ktx2"
            (C.ENV / p).write_bytes(data)
            C.show(p)
            maps[name] = dict(path=p, bytes=len(data), dims=list(im.size), colorSpace="srgb" if srgb else "linear")
        entry = dict(tile_m=tile, maps=maps, source="own work (tools/env/ground.py)", licence="CC0")

        def put(m, key=key, entry=entry):
            m["textures"][key] = entry
            m["totalBytes"] = sum(f.stat().st_size for f in C.ENV.rglob("*") if f.is_file() and f.name != "manifest.json" and "cities" not in f.parts)
        C.manifest(put)
