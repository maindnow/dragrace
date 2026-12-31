"""Audit of the tiled PBR sets. Usage: audit.py [out dir] [--src DIR] [key...]

DIR holds <key>_<map>.png|webp (default: public/assets/env/textures; .ktx2 files are decoded with `ktx extract`,
see compress.mjs). Writes one 3x3 tiling sheet per map kind and audit.json, prints one line per set.

seam    step across the wrap edge above the median step, relative to the 99th percentile of all neighbouring lines
        (0 = like any other line, 1 = like the strongest joint inside the tile, > 1.5 = visible seam)
light   relative low-frequency brightness spread of the albedo, sigma of a tile/8 blur (baked light, stains)
grad    largest brightness difference across the tile after the same blur, relative to the mean (target < .05)
dir     correlation of albedo detail with the slope of the normal map (baked directional light; > .25 suspicious)
albedo  p1 / p50 / p99 of the linear luminance; plausible is .02 ... .8
GL      curl test: a normal map belongs to a height field only with the right sign of green. > 1 = OpenGL (Y+)
rep     share of the variance above 1/4 tile: the blotches the eye recognises when the tile repeats
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[2]
ENV = ROOT / "public/assets/env"
KTX = os.environ.get("KTX", "ktx")


def lin(a):
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def load(path: Path) -> np.ndarray:
    """RGB 0..1, row 0 = top of the image (v = 1)"""
    if path.suffix == ".ktx2":
        with tempfile.TemporaryDirectory() as t:
            subprocess.run([KTX, "extract", "--transcode", "rgba8", "--level", "0", str(path), t + "/a.png"], check=True)
            return np.asarray(Image.open(t + "/a.png").convert("RGB"), np.float32)[::-1] / 255  # stored bottom up
    return np.asarray(Image.open(path).convert("RGB"), np.float32) / 255


def find(folder: Path, key: str, m: str):
    for e in (".png", ".webp", ".ktx2"):
        if (folder / f"{key}_{m}{e}").exists():
            return folder / f"{key}_{m}{e}"
    return None


def seam(a):
    r = []
    for ax in (0, 1):
        d = np.abs(np.roll(a, -1, ax) - a).mean(axis=(1 - ax, 2))
        r.append((d[-1] - np.median(d[:-1])) / max(np.quantile(d[:-1], .99) - np.median(d[:-1]), 1 / 1020))
    return max(max(r), 0)


def repetition(l):
    f = np.abs(np.fft.fft2(l - l.mean())) ** 2
    k = np.hypot(*np.meshgrid(*[np.fft.fftfreq(n) * n for n in l.shape], indexing="ij"))
    return float(f[(k > 0) & (k <= 4)].sum() / f.sum())


def curl(n):
    """> 1: green points up in the image (OpenGL), < 1: DirectX"""
    z = np.maximum(n[..., 2], .1)
    p, q = [gaussian_filter(-n[..., i] / z, 1.5, mode="wrap") for i in (0, 1)]  # dh/dx, dh/d(up)
    py = -(np.roll(p, -1, 0) - np.roll(p, 1, 0))
    qx = np.roll(q, -1, 1) - np.roll(q, 1, 1)
    return float(np.sqrt(((py + qx) ** 2).mean() / max(((py - qx) ** 2).mean(), 1e-12)))


def height(n):
    """integrate the slope (Frankot-Chellappa), used for the sign test against the occlusion map"""
    z = np.maximum(n[..., 2], .1)
    gx, gy = np.fft.fft2(-n[..., 0] / z), np.fft.fft2(n[..., 1] / z)
    wy, wx = np.meshgrid(*[np.fft.fftfreq(s) * 2 * np.pi for s in n.shape[:2]], indexing="ij")
    d = wx ** 2 + wy ** 2
    d[0, 0] = 1
    h = (-1j * wx * gx - 1j * wy * gy) / d
    h[0, 0] = 0
    return np.fft.ifft2(h).real


def main():
    a = sys.argv[1:]
    src = ENV / "textures"
    if "--src" in a:
        i = a.index("--src")
        src = Path(a[i + 1])
        del a[i:i + 2]
    out = Path(a[0] if a else "/tmp/audit")
    out.mkdir(parents=True, exist_ok=True)
    man = json.loads((ENV / "manifest.json").read_text())["textures"]
    keys = a[1:] or list(man)
    T, res, sheets = 420, {}, {}
    for m in ("color", "normal", "orm"):
        cols = min(5, len(keys))
        sheets[m] = Image.new("RGB", (cols * T, -(-len(keys) // cols) * T))
    print(f"{'set':14}{'px/m':>6}  {'seam c/n/o':16}{'light':>6}{'grad':>6}{'dir':>6}  {'albedo p1/50/99':18}{'GL':>6}{'h~AO':>6}  "
          f"{'nz':>5}{'|n|':>6}  {'AO':10}{'rough p5/50/95':18}{'metal':>6}{'rep':>6}")
    for i, k in enumerate(keys):
        maps = {m: load(f) for m in sheets if (f := find(src, k, m))}
        tile = np.atleast_1d(man[k]["tile_m"])[0]
        for m, im in maps.items():
            t = Image.fromarray((im * 255).astype(np.uint8)).resize((T // 3, T // 3), Image.LANCZOS)
            x, y = i % (sheets[m].width // T) * T, i // (sheets[m].width // T) * T
            for u in range(3):
                for v in range(3):
                    sheets[m].paste(t, (x + u * T // 3, y + v * T // 3))
            ImageDraw.Draw(sheets[m]).text((x + 5, y + 4), k, fill=(255, 60, 120))
        r = {"px_per_m": round(maps["color"].shape[1] / tile), "seam": {m: round(float(seam(v)), 2) for m, v in maps.items()}}
        c = lin(maps["color"])
        lum = c @ np.array([.2126, .7152, .0722], np.float32)
        s = lum.shape[0]
        low = gaussian_filter(lum, s / 8, mode="wrap")
        r["light"] = round(float(low.std() / lum.mean()), 3)
        r["grad"] = round(float((low.max() - low.min()) / lum.mean()), 3)
        r["albedo"] = [round(float(np.quantile(lum, q)), 3) for q in (.01, .5, .99)]
        r["rep"] = round(repetition(lum), 3)
        if "normal" in maps:
            n = maps["normal"] * 2 - 1
            r["len"] = round(float(np.linalg.norm(n, axis=2).mean()), 3)
            r["nz"] = round(float(n[..., 2].mean()), 3)
            r["gl"] = round(curl(n), 2)
            if n.shape[:2] == lum.shape:
                hi = gaussian_filter(lum, 1, mode="wrap") - gaussian_filter(lum, s / 32, mode="wrap")
                A = np.stack([gaussian_filter(n[..., j], 1, mode="wrap").ravel() for j in (0, 1)], 1)
                A -= A.mean(0)
                w = np.linalg.lstsq(A, hi.ravel(), rcond=None)[0]
                r["dir"] = round(float(np.corrcoef(A @ w, hi.ravel())[0, 1]), 3)
                r["dir_vec"] = [round(float(v), 3) for v in w]
            if "orm" in maps and maps["orm"].shape == n.shape:
                h = height(n)
                ao = maps["orm"][..., 0]
                if ao.std() > .004:
                    bl = lambda z: (gaussian_filter(z, 2, mode="wrap") - gaussian_filter(z, 24, mode="wrap")).ravel()
                    r["h_ao"] = round(float(np.corrcoef(bl(h), bl(ao))[0, 1]), 2)
        if "orm" in maps:
            o = maps["orm"]
            r["ao"] = [round(float(np.quantile(o[..., 0], q)), 2) for q in (.01, .5)]
            r["rough"] = [round(float(np.quantile(o[..., 1], q)), 2) for q in (.05, .5, .95)]
            r["metal"] = round(float(o[..., 2].mean()), 3)
        res[k] = r
        f = lambda v: "/".join(f"{x:g}" for x in v)
        print(f"{k:14}{r['px_per_m']:>6}  {f(r['seam'].values()):16}{r['light']:>6}{r['grad']:>6}{r.get('dir', 0):>6}  {f(r['albedo']):18}{r.get('gl', 0):>6}"
              f"{r.get('h_ao', 0):>6}  {r.get('nz', 0):>5}{r.get('len', 0):>6}  {f(r.get('ao', [])):10}{f(r.get('rough', [])):18}{r.get('metal', 0):>6}{r['rep']:>6}")
    for m, s in sheets.items():
        s.save(out / f"tiling_{m}.png")
    (out / "audit.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
