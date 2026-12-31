"""python3 textures.py – splat layers for the terrain → public/assets/env/terrain/splat.webp
Four tileable 512² grey layers in one 1024² file: rock | grass / forest | snow. Grey only: colours are material constants,
so one RGBA lookup gives all four layers. Rock, grass and snow are Poly Haven aerial scans (CC0), the forest canopy is procedural."""
import io, json, os, sys, urllib.request
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/assets/env/terrain'); CACHE = os.environ.get('TERRAIN_CACHE', '/tmp/claude-0/s/299482807655/scratchpad/terrain/ph')
SRC = dict(rock='aerial_rocks_02', grass='aerial_rocks_04', snow='snow_field_aerial'); n = 512
def get(a):
    f = f'{CACHE}/{a}.jpg'; q = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'asset-tool/1.0'})).read()
    if not os.path.exists(f): os.makedirs(CACHE, exist_ok=True); open(f, 'wb').write(q(json.loads(q('https://api.polyhaven.com/files/' + a))['Diffuse']['1k']['jpg']['url']))
    return np.asarray(Image.open(f).convert('L').resize((n, n), Image.LANCZOS), float) / 255
def level(a, lo=.12, contrast=1.):
    """remove large brightness patches (they would show the tiling), centre on 0.5"""
    a = a - gaussian_filter(a, 70, mode='wrap'); a = a / (a.std() + 1e-6) * .17 * contrast; return np.clip(.5 + a, lo, 1)
def forest(seed=4):
    """tree crowns from above: jittered cells, every crown a shaded dome, conifers and broadleaf"""
    R = np.random.default_rng(seed); m = 46; k = n / m; z = np.zeros((n, n)); y, x = np.mgrid[0:n, 0:n]
    for j in range(m):
        for i in range(m):
            cx, cy = (i + R.uniform(.1, .9)) * k, (j + R.uniform(.1, .9)) * k; r = k * R.uniform(.55, .95); h = R.uniform(.55, 1); dx, dy = (x[0] - cx + n / 2) % n - n / 2, (y[:, 0] - cy + n / 2) % n - n / 2; a, b = np.abs(dx) < r, np.abs(dy) < r
            q = (dx[a][None] ** 2 + dy[b][:, None] ** 2) / r ** 2; ix = np.ix_(b, a); z[ix] = np.maximum(z[ix], np.where(q < 1, h * np.maximum(1 - q, 0) ** (.5 if R.random() < .5 else .9), 0))
    gx = np.roll(z, -1, 1) - np.roll(z, 1, 1); return level(z * .9 + gx * .9 + R.normal(0, .03, z.shape), .05)
if __name__ == '__main__':
    a = np.block([[level(get(SRC['rock']), contrast=1.15), level(get(SRC['grass']))], [forest(), level(get(SRC['snow']), contrast=.9)]]); os.makedirs(OUT, exist_ok=True)
    Image.fromarray((a * 255 + .5).astype(np.uint8)).save(OUT + '/splat.webp', quality=80, method=6); print('splat', os.path.getsize(OUT + '/splat.webp') // 1024, 'KB')
