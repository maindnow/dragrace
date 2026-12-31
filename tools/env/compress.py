"""GPU texture compression (KTX2 / Basis Universal). Called by compress.sh; can be run again at any time, finished files are skipped.

compress.py sets              masters of pbr.py → env/textures/*.ktx2
compress.py images            fx, signs and window atlases named in PLAN: webp → ktx2, manifest updated
compress.py glb [file...]     webp/png images inside GLBs → KHR_texture_basisu (default: all props, trees and cities)
Every encoded image prints its size, PSNR and GPU memory before and after.

Codec by content: ETC1S (BasisLZ) for colour and ORM = ETC2 with 4 bit/px on the phone; UASTC + zstd for normals, soft glows,
threshold masks and cut-outs = ASTC 4x4 with 8 bit/px. Files used by TextureLoader-style code are stored bottom up (flipY does
not exist for compressed textures), images inside GLBs stay top down.
"""
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ENV = ROOT / "public/assets/env"
CACHE = Path(os.environ.get("NEON_ENV_CACHE", "/tmp/neon402-env-cache"))
KTX = os.environ.get("KTX", "ktx")
THREADS = os.environ.get("KTX_THREADS", "2")
# manifest section → {key: codec}; everything not named here stays webp
PLAN = {
    "fx": {"puddle_mask": "uastc", "rubber_streaks": "etc1s", "water_ripple_normal": "uastc", "lens_dirt": "uastc"},
    "signs": {"*": "uastc"},
    "windows": {"*": "etc1s"},
    "textures": {"curtain_wall": "etc1s"},   # own drawing (signs_windows.py), no Poly Haven master
}
LOG = []


def encode(im: Image.Image, codec: str, srgb: bool, flip: bool, clamp=False, q=None) -> bytes:
    alpha = im.mode in ("RGBA", "LA", "PA") and np.asarray(im.convert("RGBA"))[..., 3].min() < 250
    im = im.convert("RGBA" if alpha else "RGB")
    if flip:
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
    with tempfile.TemporaryDirectory() as t:
        im.save(t + "/a.png", compress_level=1)
        c = [KTX, "create", "--format", f"R8G8B8{'A8' if alpha else ''}_{'SRGB' if srgb else 'UNORM'}",
             "--assign-tf", "srgb" if srgb else "linear", "--assign-primaries", "bt709", "--generate-mipmap",
             "--mipmap-wrap", "clamp" if clamp else "wrap", "--threads", THREADS]
        if codec == "etc1s":
            c += ["--encode", "basis-lz", "--clevel", "3", "--qlevel", str(q or 220)]
        else:
            c += ["--encode", "uastc", "--uastc-quality", "1", "--uastc-rdo", "--uastc-rdo-l", str(q or .5), "--zstd", "19"]
        subprocess.run(c + [t + "/a.png", t + "/a.ktx2"], check=True, stderr=subprocess.DEVNULL)
        data = Path(t + "/a.ktx2").read_bytes()
        subprocess.run([KTX, "extract", "--transcode", "rgba8", "--level", "0", t + "/a.ktx2", t + "/b.png"], check=True, stderr=subprocess.DEVNULL)
        a, b = [np.asarray(x.convert("RGBA"), np.float32) for x in (im, Image.open(t + "/b.png"))]
        psnr = [round(float(10 * np.log10(255 ** 2 / max(((a[..., i] - b[..., i]) ** 2).mean(), 1e-3))), 1) for i in range(4 if alpha else 3)]
    px = im.width * im.height * 4 / 3
    LOG.append((codec + ("+a" if alpha else ""), len(data), psnr, px * 4, px * (.5 if codec == "etc1s" and not alpha else 1)))
    return data


def show(name):
    c, n, p, a, b = LOG[-1]
    print(f"{name:44} {c:8} {n // 1024:5} kB  PSNR {'/'.join(map(str, p)):24} GPU {a / 1e6:5.1f} → {b / 1e6:4.1f} MB", flush=True)


def manifest(change):
    """read, change, replace: other tools edit the same file"""
    f = ENV / "manifest.json"
    m = json.loads(f.read_text())
    change(m)
    t = f.with_suffix(".part")
    t.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
    t.rename(f)


def store(old: str, data: bytes, dims, srgb):
    """write env/<old>.ktx2 next to the webp, repoint the manifest, drop the webp"""
    new = str(Path(old).with_suffix(".ktx2"))
    (ENV / new).write_bytes(data)

    def ch(m):
        def walk(o):
            if isinstance(o, dict):
                if o.get("path") in (old, new):
                    o.update(path=new, bytes=len(data), dims=list(dims), colorSpace="srgb" if srgb else "linear")
                for v in o.values():
                    walk(v)
        walk(m)
    manifest(ch)
    if new != old:
        (ENV / old).unlink(missing_ok=True)


def sets(keys):
    man = json.loads((ENV / "manifest.json").read_text())["textures"]
    for f in sorted((CACHE / "masters").glob("*.png")):
        key, m = f.stem.rsplit("_", 1)
        if keys and key not in keys or key not in man:
            continue
        old = man[key]["maps"][m]["path"]
        dst = ENV / Path(old).with_suffix(".ktx2")
        if dst.exists() and dst.stat().st_mtime > f.stat().st_mtime:
            if not old.endswith(".ktx2"):  # fresh manifest, file already converted
                with Image.open(f) as im:
                    store(old, dst.read_bytes(), im.size, m == "color")
            continue
        im = Image.open(f)
        hero = key == "road"
        q = {"color": 255 if hero else 200, "orm": 255 if hero else 160, "normal": .35 if hero else .5}[m]
        data = encode(im, "uastc" if m == "normal" else "etc1s", m == "color", True, q=q)
        store(old, data, im.size, m == "color")
        show(f.stem)


def images():
    man = json.loads((ENV / "manifest.json").read_text())
    for sec, plan in PLAN.items():
        for key, e in man.get(sec, {}).items():
            codec = plan.get(key) or plan.get("*")
            for m, x in (e.get("maps") or {"": e}).items():
                if not codec or not x["path"].endswith(".webp"):
                    continue
                im = Image.open(ENV / x["path"])
                srgb = x.get("colorSpace") == "srgb"
                data = encode(im, "uastc" if m == "normal" else codec, srgb, True, clamp=sec == "signs" or key == "lens_dirt")
                store(x["path"], data, im.size, srgb)
                show(f"{sec}/{key} {m}")


def glb(files):
    files = [Path(f) for f in files] or sorted([*(ENV / "props").glob("*.glb"), *(ENV / "cities").glob("*.glb")])
    for f in files:
        b = f.read_bytes()
        n = struct.unpack("<I", b[12:16])[0]
        j = json.loads(b[20:20 + n])
        bin_ = b[28 + n:28 + n + struct.unpack("<I", b[20 + n:24 + n])[0]]
        ims, todo = j.get("images", []), []
        for i, im in enumerate(ims):
            if im.get("mimeType") in ("image/webp", "image/png", "image/jpeg") and "bufferView" in im:
                todo.append(i)
        if not todo:
            continue
        views = [bytearray(bin_[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]) if v.get("buffer", 0) == 0 else None
                 for v in j["bufferViews"]]
        # role of every image
        role = {}
        for m in j.get("materials", []):
            p = m.get("pbrMetallicRoughness", {})
            cut = m.get("alphaMode", "OPAQUE") != "OPAQUE"
            for t, r in ((p.get("baseColorTexture"), "cut" if cut else "color"), (m.get("emissiveTexture"), "color"),
                         (p.get("metallicRoughnessTexture"), "orm"), (m.get("occlusionTexture"), "orm"), (m.get("normalTexture"), "normal")):
                if t:
                    tex = j["textures"][t["index"]]
                    s = next((x["source"] for x in (tex.get("extensions") or {}).values() if "source" in x), tex.get("source"))
                    role[s] = r
        kept = 0
        for i in todo:
            im = Image.open(io.BytesIO(bytes(views[ims[i]["bufferView"]])))
            r = role.get(i, "color")
            if min(im.size) < 64 or im.width % 4 or im.height % 4:   # tiny swatches: nothing to win
                kept += 1
                continue
            views[ims[i]["bufferView"]] = bytearray(encode(im, "uastc" if r in ("normal", "cut") else "etc1s", r in ("color", "cut"), False, q=None if r != "orm" else 160))
            ims[i]["mimeType"] = "image/ktx2"
            show(f"{f.stem} {ims[i].get('name', i)} [{r}]")
        for t in j.get("textures", []):
            ext = t.setdefault("extensions", {})
            s = ext.get("EXT_texture_webp", {}).get("source", t.get("source"))
            if s is not None and ims[s]["mimeType"] == "image/ktx2":
                ext.pop("EXT_texture_webp", None)
                t.pop("source", None)
                ext["KHR_texture_basisu"] = {"source": s}
            if not ext:
                del t["extensions"]
        used = {e for t in j.get("textures", []) for e in t.get("extensions", {})}
        for k in ("extensionsUsed", "extensionsRequired"):
            j[k] = [e for e in j.get(k, []) if e not in ("EXT_texture_webp", "KHR_texture_basisu")] + sorted(used)
            if not j[k]:
                del j[k]
        out = bytearray()
        for v, d in zip(j["bufferViews"], views):
            if d is None:
                continue
            out += b"\0" * (-len(out) % 8)
            v["byteOffset"], v["byteLength"] = len(out), len(d)
            # meshopt views keep their own length; the compressed bytes sit in the extension
            out += d
        # EXT_meshopt_compression points into buffer 0 while the fallback view uses another buffer
        for v in j["bufferViews"]:
            x = v.get("extensions", {}).get("EXT_meshopt_compression") or v.get("extensions", {}).get("KHR_meshopt_compression")
            if x and x.get("buffer", 0) == 0:
                d = bin_[x.get("byteOffset", 0):x.get("byteOffset", 0) + x["byteLength"]]
                out += b"\0" * (-len(out) % 8)
                x["byteOffset"] = len(out)
                out += d
        out += b"\0" * (-len(out) % 4)
        j["buffers"][0]["byteLength"] = len(out)
        s = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode()
        s += b" " * (-len(s) % 4)
        new = struct.pack("<4sII", b"glTF", 2, 28 + len(s) + len(out)) + struct.pack("<I4s", len(s), b"JSON") + s + struct.pack("<I4s", len(out), b"BIN\0") + out
        t = f.with_suffix(".part")
        t.write_bytes(new)
        t.rename(f)
        print(f"{f.name}: {len(b) // 1024} → {len(new) // 1024} kB" + (f", {kept} small images kept" if kept else ""), flush=True)

        def ch(m):
            for e in m.get("props", {}).values():
                if e.get("path") == str(f.relative_to(ENV)) if f.is_relative_to(ENV) else False:
                    e["bytes"] = len(new)
        if f.is_relative_to(ENV):
            manifest(ch)


def main():
    cmd, *rest = sys.argv[1:] or ["all"]
    if cmd in ("sets", "all"):
        sets(rest)
    if cmd in ("images", "all"):
        images()
    if cmd in ("glb", "all"):
        glb(rest if cmd == "glb" else [])
    if LOG:
        print(f"{len(LOG)} images, {sum(x[1] for x in LOG) / 1e6:.1f} MB on disk, GPU {sum(x[3] for x in LOG) / 1e6:.0f} → {sum(x[4] for x in LOG) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
