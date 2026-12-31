"""HDRIs (1k .hdr for IBL, WebP backdrop where the skyline is usable) and PBR sets (colour, normal GL, ORM)."""
import numpy as np
from PIL import Image
from common import ENV, CACHE, fetch, api_files, record, entry_file

Image.MAX_IMAGE_PIXELS = None

# key: (polyhaven id, backdrop width or 0, note)
HDRIS = {
    "zurich": ("modern_buildings_night", 0, "cool city night: lit glass buildings over a river"),
    "basel": ("shark_rock_pier", 4096, "dark water with pier lamps, distant harbour lights"),
    "bern": ("cobblestone_street_night", 0, "warm old town lamps on cobblestone"),
    "geneva": ("golden_bay", 4096, "quay and water at blue hour, promenade lamps"),
    "lausanne": ("hansaplatz", 2048, "city square under artificial light, black sky"),
    "garage": ("autoshop_01", 0, "car workshop with fluorescent rows"),
}
# key: (polyhaven id, size, tile size in metres, colour multiplier or None)
TEXTURES = {
    "road": ("asphalt_pit_lane", 2048, 2.0, None),
    "asphalt_city": ("clean_asphalt", 1024, 2.09, None),
    "concrete_wall": ("concrete_wall_008", 1024, 2.71, None),
    "tunnel_tiles": ("long_white_tiles", 1024, 1.26, None),
    "garage_floor": ("concrete_floor_worn_001", 1024, 3.0, None),
    "brick": ("red_brick_03", 1024, 1.0, None),
    "corrugated": ("corrugated_iron_02", 1024, 2.7, None),
    "pavers": ("concrete_tiles_02", 1024, 1.82, None),
    "shutter": ("painted_metal_shutter", 1024, 2.0, None),
    "sandstone": ("sandstone_blocks_08", 1024, 3.0, (0.95, 1.0, 0.95)),
    "plaster": ("plastered_wall_04", 1024, 3.19, (1.3, 1.29, 1.25)),
    "cobblestone": ("cobblestone_floor_08", 1024, 2.0, None),
    "roof_tiles": ("clay_roof_tiles_03", 1024, 2.59, None),
}


def hdris():
    for key, (aid, bg_w, note) in HDRIS.items():
        f = api_files(aid)
        src = fetch(f["hdri"]["1k"]["hdr"]["url"], CACHE / "hdri" / f"{aid}_1k.hdr")
        dst = ENV / "hdri" / f"{key}_1k.hdr"
        dst.write_bytes(src.read_bytes())
        entry = entry_file(dst, type="hdr-rgbe", dims=[1024, 512], source=f"https://polyhaven.com/a/{aid}",
                           licence="CC0", note=note)
        if bg_w and False:  # backdrops are no longer shipped
            jpg = fetch(f["tonemapped"]["url"], CACHE / "hdri" / f"{aid}.jpg")
            bg = ENV / "hdri" / f"{key}_bg.webp"
            Image.open(jpg).convert("RGB").resize((bg_w, bg_w // 2), Image.LANCZOS).save(bg, quality=74, method=6)
            entry["backdrop"] = entry_file(bg, dims=[bg_w, bg_w // 2], projection="equirectangular", colorSpace="srgb")
        record("hdri", key, entry)
        print("hdri", key, aid, entry["bytes"] // 1024, entry.get("backdrop", {}).get("bytes", 0) // 1024)


def pick(files, *names):
    low = {k.lower(): k for k in files}
    for n in names:
        if n in low:
            return files[low[n]]
    raise KeyError(names)


def textures():
    for key, (aid, size, tile, mul) in TEXTURES.items():
        f = api_files(aid)
        res = "2k" if size == 2048 else "1k"
        maps = {"color": pick(f, "diffuse", "col_1", "color", "col_01", "col 01", "diff"),
                "normal": pick(f, "nor_gl"), "orm": pick(f, "arm")}
        entry = {"tile_m": tile, "source": f"https://polyhaven.com/a/{aid}", "licence": "CC0", "maps": {}}
        for m, d in maps.items():
            fmt = "png" if m == "normal" and size == 1024 else "jpg"
            src = fetch(d[res][fmt]["url"], CACHE / "tex" / f"{aid}_{m}_{res}.{fmt}")
            im = Image.open(src)
            if im.mode.startswith("I"):  # 16 bit PNG
                im = Image.fromarray((np.asarray(im) >> 8).astype(np.uint8))
            im = im.convert("RGB")
            if im.size != (size, size):
                im = im.resize((size, size), Image.LANCZOS)
            if m == "color" and mul:
                im = Image.fromarray(np.clip(np.asarray(im) * np.array(mul), 0, 255).astype(np.uint8))
            dst = ENV / "textures" / f"{key}_{m}.webp"
            q = {"color": 76, "normal": 82, "orm": 76}[m]
            if size == 2048:
                q -= 6
            im.save(dst, quality=q, method=6)
            entry["maps"][m] = entry_file(dst, dims=[size, size], colorSpace="srgb" if m == "color" else "linear")
        record("textures", key, entry)
        print("tex", key, aid, {m: v["bytes"] // 1024 for m, v in entry["maps"].items()})


if __name__ == "__main__":
    hdris()
    textures()
