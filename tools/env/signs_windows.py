"""Own-work neon signs (invented Swiss brands), night window atlases and a glass curtain wall set.

Fonts: @fontsource packages (SIL OFL 1.1). Point NEON_NODE at a node_modules dir containing
@fontsource/{monoton,tilt-neon,audiowide,bungee,yellowtail,russo-one} and wawoff2 (woff2 -> ttf).
"""
import os
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from common import ENV, CACHE, record, entry_file
from fx import fnoise, u8, smooth

NODE = Path(os.environ.get("NEON_NODE", CACHE / "node" / "node_modules"))
S = 2  # supersampling


def font(name, size):
    ttf = CACHE / "fonts" / f"{name}.ttf"
    if not ttf.exists():
        ttf.parent.mkdir(parents=True, exist_ok=True)
        src = NODE / "@fontsource" / name / "files" / f"{name}-latin-400-normal.woff2"
        js = "require(process.argv[1]).decompress(require('fs').readFileSync(process.argv[2]))" \
             ".then(b=>require('fs').writeFileSync(process.argv[3],b))"
        subprocess.run(["node", "-e", js, str(NODE / "wawoff2"), str(src), str(ttf)], check=True)
    return ImageFont.truetype(str(ttf), int(size))


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


class Sign:
    def __init__(self, seed, board="#07070c", w=1024, h=512):
        self.w, self.h = w, h
        n = fnoise((h, w), 0.9, seed)
        self.img = np.ones((h, w, 3), np.float32) * hexrgb(board) * (0.7 + 0.6 * n[..., None])

    def layer(self):
        m = Image.new("L", (self.w * S, self.h * S), 0)
        return m, ImageDraw.Draw(m)

    def neon(self, mask, color, glow=1.0):
        c = hexrgb(color)
        m = mask.resize((self.w, self.h), Image.LANCZOS)
        core = np.asarray(m, np.float32) / 255
        halo = sum(np.asarray(m.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255 * k
                   for r, k in ((4, 0.9), (14, 0.8), (40, 0.7)))
        self.img += halo[..., None] * c * 0.75 * glow
        tube = c * 0.55 + 0.45  # hot, slightly white core
        self.img = self.img * (1 - core[..., None]) + core[..., None] * tube

    def text(self, xy, txt, fname, size, color, outline=0, maxw=None, glow=1.0, shear=0.0):
        m, d = self.layer()
        f = font(fname, size * S)
        limit = (maxw or self.w - 90) * S
        while d.textlength(txt, font=f) > limit:
            size *= 0.95
            f = font(fname, size * S)
        pos = (xy[0] * S, xy[1] * S)
        if outline:
            d.text(pos, txt, font=f, anchor="mm", fill=0, stroke_width=outline * S, stroke_fill=255)
            d.text(pos, txt, font=f, anchor="mm", fill=0)
        else:
            d.text(pos, txt, font=f, anchor="mm", fill=255)
        self.neon(m, color, glow)

    def lit(self, xy, txt, fname, size, color, maxw=None):
        """Back-lit lettering without halo (printed light box)."""
        f = font(fname, size)
        d = ImageDraw.Draw(Image.new("L", (1, 1)))
        while d.textlength(txt, font=f) > (maxw or self.w - 90):
            size *= 0.95
            f = font(fname, size)
        m = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(m).text(xy, txt, font=f, anchor="mm", fill=255)
        a = (np.asarray(m, np.float32) / 255)[..., None]
        self.img = self.img * (1 - a) + a * hexrgb(color)

    def line(self, pts, color, width=7, glow=1.0, closed=False):
        m, d = self.layer()
        p = [(x * S, y * S) for x, y in pts]
        d.line(p + p[:1] if closed else p, fill=255, width=width * S, joint="curve")
        self.neon(m, color, glow)

    def rrect(self, box, color, r=36, width=7, glow=0.8):
        m, d = self.layer()
        d.rounded_rectangle([v * S for v in box], radius=r * S, outline=255, width=width * S)
        self.neon(m, color, glow)

    def arc(self, box, a0, a1, color, width=8):
        m, d = self.layer()
        d.arc([v * S for v in box], a0, a1, fill=255, width=width * S)
        self.neon(m, color)

    def fill(self, box, color):
        x0, y0, x1, y1 = box
        self.img[y0:y1, x0:x1] = hexrgb(color)

    def save(self, key, note, size_m):
        p = ENV / "signs" / f"{key}.webp"
        Image.fromarray(u8(self.img)).save(p, quality=84, method=6)
        record("signs", key, entry_file(p, dims=[self.w, self.h], size_m=size_m, emissive=True, colorSpace="srgb",
                                        source="own work (tools/env/signs_windows.py), fonts OFL", licence="CC0",
                                        note=note))
        print("sign", key, p.stat().st_size // 1024, "kB")


def signs():
    s = Sign(1)
    s.rrect((28, 28, 996, 484), "#ff2bd6")
    s.text((512, 200), "NEON 402", "monoton", 190, "#22e8ff")
    s.line([(150, 320), (874, 320)], "#ff2bd6", 6)
    s.text((512, 392), "TUNING · GARAGE · ZÜRICH", "audiowide", 52, "#ff2bd6", glow=0.8)
    s.save("neon402", "tuning shop", [6, 3])

    s = Sign(2, "#08070a")
    s.text((440, 135), "Garage", "yellowtail", 170, "#ffb020")
    s.text((512, 295), "DU LAC", "tilt-neon", 190, "#f4f6ff")
    s.text((512, 430), "PNEUS · TURBO · EXPERTISE", "audiowide", 48, "#22e8ff", glow=0.8)
    s.arc((720, 40, 920, 240), 135, 405, "#ff3b30")
    s.line([(820, 140), (876, 90)], "#ff3b30", 8)
    s.save("garage_du_lac", "French garage", [5, 2.5])

    s = Sign(3, "#0b0605")
    s.rrect((24, 24, 1000, 488), "#ff3b30")
    s.text((360, 150), "RAMEN", "tilt-neon", 180, "#ff3b30", maxw=600)
    s.text((360, 320), "& KEBAB", "tilt-neon", 130, "#ffd23a", maxw=600)
    s.text((512, 434), "NACHTKÜCHE BIS 04:00", "audiowide", 46, "#7dff6a", maxw=880, glow=0.8)
    s.arc((690, 90, 940, 340), 0, 180, "#f4f6ff", 10)
    s.line([(680, 215), (950, 215)], "#f4f6ff", 10)
    for x in (750, 815, 880):
        s.line([(x, 180), (x - 14, 150), (x + 12, 122), (x - 4, 92)], "#22e8ff", 7)
    s.save("ramen_kebab", "late-night food", [4, 2])

    s = Sign(4, "#06040c")
    for i, c in enumerate(("#3a4bff", "#8b3dff", "#ff2bd6")):
        r = 190 - i * 30
        s.arc((512 - r, 232 - r, 512 + r, 232 + r), 200 + i * 25, 340 + i * 25, c, 7)
        s.arc((512 - r, 232 - r, 512 + r, 232 + r), 20 + i * 25, 160 + i * 25, c, 7)
    s.text((512, 240), "KLUB FÖHN", "monoton", 140, "#c9a2ff")
    s.text((512, 458), "TECHNO · SOUS-SOL · SA 23H", "audiowide", 40, "#22e8ff", glow=0.7)
    s.save("klub_foehn", "club", [5, 2.5])

    s = Sign(5, "#0a0704")
    s.rrect((24, 24, 1000, 488), "#ffb020", r=200)
    s.text((512, 110), "Beiz", "yellowtail", 120, "#ffd9a0")
    s.text((512, 260), "ZUM STEINBOCK", "russo-one", 112, "#ffb020", outline=3, maxw=820)
    s.text((512, 390), "FONDUE · RÖSTI · BIER", "tilt-neon", 62, "#ff6a3c", glow=0.8)
    s.save("beiz_steinbock", "German-Swiss pub", [4, 2])

    s = Sign(6, "#05070a")
    s.fill((0, 0, 1024, 14), "#ffd200")
    s.fill((0, 498, 1024, 512), "#ffd200")
    s.text((512, 200), "TURBO BÄR", "bungee", 160, "#ffd200", outline=3)
    s.text((512, 355), "AUTOTEILE & FELGEN", "russo-one", 78, "#f4f6ff", glow=0.7)
    s.line([(130, 440), (894, 440)], "#ff3b30", 8)
    s.save("turbo_baer", "parts shop", [6, 3])

    s = Sign(7, "#04121c")
    yy = np.linspace(0, 1, 512)[:, None, None]
    s.img = hexrgb("#061a33") * (1 - yy) + hexrgb("#0b4a6b") * yy
    s.img = np.repeat(s.img, 1024, 1).astype(np.float32)
    m = Image.new("L", (1024, 512), 0)
    ImageDraw.Draw(m).polygon([(0, 512), (0, 420), (170, 250), (260, 330), (420, 150), (560, 320), (660, 230),
                               (840, 380), (1024, 290), (1024, 512)], fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(1)), np.float32)[..., None] / 255
    s.img = s.img * (1 - a) + a * hexrgb("#0a1420")
    s.lit((512, 110), "ALPENKICK", "bungee", 130, "#d8ff3a")
    s.lit((512, 225), "L'ÉNERGIE DES SOMMETS", "russo-one", 54, "#f4f6ff", maxw=800)
    s.lit((512, 430), "OHNE BREMSE. SANS FREIN.", "audiowide", 44, "#7fe6ff")
    s.save("alpenkick", "energy drink billboard (light box)", [8, 4])

    s = Sign(8, "#070508")
    s.rrect((24, 24, 1000, 488), "#7dff6a", r=20)
    s.text((512, 140), "MONTRES", "tilt-neon", 120, "#f4f6ff")
    s.text((512, 290), "Quartier 402", "yellowtail", 160, "#7dff6a")
    s.text((512, 425), "LAUSANNE · GENÈVE · BÂLE", "audiowide", 44, "#ff2bd6", glow=0.8)
    s.save("montres_quartier", "watch shop", [5, 2.5])


# ───────────── night windows ─────────────
WARM = ["#ffc37a", "#ffd9a0", "#ffad57", "#ffe7c2", "#fff1dc"]
COOL = ["#cfe4ff", "#a9ccff", "#e8f2ff", "#9fe8ff"]


class Atlas:
    def __init__(self, seed, w=1024, h=1024):
        self.rng = np.random.default_rng(seed)
        self.col = Image.new("RGBA", (w, h), (128, 124, 118, 0))
        self.em = Image.new("RGB", (w, h), (0, 0, 0))
        self.c = ImageDraw.Draw(self.col)
        self.e = ImageDraw.Draw(self.em)

    def rgb(self, h, k=1.0):
        return tuple(int(min(255, v * 255 * k)) for v in hexrgb(h))

    def paint(self, box, color):
        self.c.rectangle(box, fill=self.rgb(color) + (255,))

    def room(self, box, color, level, style):
        """Lit interior: vertical falloff, curtains or blinds, furniture silhouettes."""
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        rng = self.rng
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        fall = 1.05 - 0.5 * yy / h
        fall *= 0.85 + 0.3 * np.exp(-(((xx - w * rng.uniform(0.2, 0.8)) / (w * 0.5)) ** 2))
        room = hexrgb(color) * fall[..., None] * level
        if style == "curtain":
            for side in (0, 1):
                cw = w * rng.uniform(0.12, 0.34)
                d = xx if side == 0 else w - 1 - xx
                fold = 0.55 + 0.18 * np.sin(d * 0.55 + rng.uniform(0, 6))
                room = np.where((d < cw)[..., None], room * fold[..., None], room)
        elif style == "blind":
            cut = h * rng.uniform(0.25, 0.9)
            slat = np.where((yy % 9) < 2.5, 0.55, 0.14)
            room = np.where((yy < cut)[..., None], room * slat[..., None], room)
        elif style == "silhouette":
            top = h * rng.uniform(0.62, 0.8)
            bx = rng.uniform(0, w * 0.5)
            mask = (yy > top) & (xx > bx) & (xx < bx + w * rng.uniform(0.3, 0.6))
            px = rng.uniform(w * 0.15, w * 0.85)
            mask |= (xx - px) ** 2 / (w * 0.09) ** 2 + (yy - top + h * 0.06) ** 2 / (h * 0.1) ** 2 < 1
            room = np.where(mask[..., None], room * 0.25, room)
        self.em.paste(Image.fromarray(u8(room)), (x0, y0))
        self.c.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(28, 30, 36, 255))

    def dark(self, box):
        x0, y0, x1, y1 = box
        t = int(self.rng.uniform(14, 34))
        self.c.rectangle(box, fill=(t, t + 4, t + 10, 255))

    def frame(self, box, color, width, mullions=(1, 1)):
        x0, y0, x1, y1 = box
        rects = [(x0, y0, x1, y0 + width), (x0, y1 - width, x1, y1), (x0, y0, x0 + width, y1),
                 (x1 - width, y0, x1, y1)]
        for i in range(1, mullions[0] + 1):
            x = x0 + (x1 - x0) * i // (mullions[0] + 1)
            rects.append((x - width // 2, y0, x + width // 2, y1))
        for i in range(1, mullions[1] + 1):
            y = y0 + (y1 - y0) * i // (mullions[1] + 1)
            rects.append((x0, y - width // 2, x1, y + width // 2))
        for r in rects:
            self.c.rectangle(r, fill=self.rgb(color) + (255,))
            self.e.rectangle(r, fill=(0, 0, 0))

    def shade(self, box, color):
        """Opaque element in front of the window (shutter, balcony)."""
        self.paint(box, color)
        self.e.rectangle(box, fill=(0, 0, 0))

    def save(self, key, grid, tile_m, note):
        out = {}
        for name, img in (("color", self.col), ("emissive", self.em)):
            p = ENV / "textures" / f"{key}_{name}.webp"
            img.save(p, quality=82, method=6, alpha_quality=90)
            out[name] = entry_file(p, dims=list(img.size), colorSpace="srgb")
        record("windows", key, {"tile_m": tile_m, "grid": grid, "maps": out, "licence": "CC0",
                                "source": "own work (tools/env/signs_windows.py)", "note": note})
        print("atlas", key, {k: v["bytes"] // 1024 for k, v in out.items()})


def old_town():
    a = Atlas(101)
    rng = a.rng
    for row in range(4):
        shutter = ["#3f5c46", "#6e2b28", "#8d8f8a", "#2f4a63"][rng.integers(4)]
        for col in range(4):
            x, y = col * 256, row * 256
            box = (x + 78, y + 36, x + 178, y + 204)
            a.paint((x + 68, y + 24, x + 188, y + 214), "#b7a98d")  # sandstone surround
            a.paint((x + 62, y + 214, x + 194, y + 228), "#a3957b")  # sill
            if rng.random() < 0.55:
                a.room(box, WARM[rng.integers(len(WARM))], rng.uniform(0.55, 1.0),
                       ["curtain", "curtain", "silhouette", "none"][rng.integers(4)])
            else:
                a.dark(box)
            a.frame(box, "#d8d2c4", 6, (1, 2))
            mode = rng.random()
            sides = (x + 16, x + 188) if mode < 0.75 else ()
            for sx in sides:
                a.shade((sx, y + 30, sx + 52, y + 210), shutter)
                for ly in range(y + 40, y + 204, 9):
                    a.c.line([(sx + 6, ly), (sx + 46, ly)], fill=a.rgb(shutter, 0.55) + (255,), width=3)
            if mode >= 0.88:  # closed shutters, light through the slats
                a.shade((x + 78, y + 36, x + 178, y + 204), shutter)
                lit = rng.random() < 0.5
                for ly in range(y + 44, y + 200, 9):
                    a.c.line([(x + 84, ly), (x + 172, ly)], fill=a.rgb(shutter, 0.5) + (255,), width=3)
                    if lit:
                        a.e.line([(x + 84, ly), (x + 172, ly)], fill=a.rgb("#ffb869", 0.45), width=2)
                a.c.line([(x + 128, y + 36), (x + 128, y + 204)], fill=(20, 20, 20, 255), width=3)
    a.save("win_oldtown", [4, 4], [8.8, 12.0], "Swiss old town windows with shutters; alpha = window parts, "
           "wall is transparent")


def apartment():
    a = Atlas(202)
    rng = a.rng
    for row in range(4):
        for col in range(4):
            x, y = col * 256, row * 256
            box = (x + 34, y + 44, x + 222, y + 196)
            a.paint((x + 26, y + 30, x + 230, y + 204), "#8b8c8d")  # reveal + blind box
            r = rng.random()
            if r < 0.42:
                col_hex = (WARM if rng.random() < 0.75 else COOL)[rng.integers(4)]
                a.room(box, col_hex, rng.uniform(0.45, 1.0),
                       ["curtain", "blind", "silhouette", "none"][rng.integers(4)])
            elif r < 0.5:
                a.room(box, "#5f86ff", rng.uniform(0.35, 0.6), "silhouette")  # TV glow
            else:
                a.dark(box)
            a.frame(box, "#c9ccce" if col % 2 else "#4a4d52", 6, (1 + int(rng.integers(2)), 0))
            if rng.random() < 0.3:  # Rollladen / stores partly down
                drop = int(rng.uniform(40, 150))
                a.shade((x + 34, y + 44, x + 222, y + 44 + drop), "#9a9c9b")
                for ly in range(y + 50, y + 44 + drop, 8):
                    a.c.line([(x + 34, ly), (x + 222, ly)], fill=(110, 112, 112, 255), width=2)
            if row % 2 == 1 and col in (1, 2):  # balcony parapet
                a.shade((x + 4, y + 168, x + 252, y + 182), "#54575b")
                for bx in range(x + 8, x + 252, 14):
                    a.shade((bx, y + 180, bx + 3, y + 232), "#44474b")
                a.shade((x, y + 232, x + 256, y + 244), "#777a7d")
    a.save("win_apartment", [4, 4], [12.0, 11.6], "apartment block windows with blinds and balconies; "
           "alpha = window parts")


def office():
    """Emissive + curtain wall share one grid: 8 bays of 1.5 m, 4 floors of 3.6 m."""
    a = Atlas(303)
    rng = a.rng
    for row in range(4):
        y = row * 256
        floor_col = hexrgb(COOL[rng.integers(3)] if rng.random() < 0.75 else "#ffe2b8")
        x = 0
        while x < 8:
            run = int(rng.integers(1, 5))
            lit = rng.random() < 0.55
            level = rng.uniform(0.45, 0.95)
            for col in range(x, min(8, x + run)):
                box = (col * 128 + 5, y + 8, col * 128 + 123, y + 190)
                if lit:
                    a.room(box, "#%02x%02x%02x" % tuple(u8(floor_col)), level * rng.uniform(0.85, 1.0),
                           ["none", "none", "silhouette", "blind"][rng.integers(4)])
                    for ly, inset in ((y + 20, 16), (y + 40, 34)):  # ceiling luminaires in perspective
                        a.e.rectangle((col * 128 + inset, ly, col * 128 + 128 - inset, ly + 5), fill=(255, 255, 255))
                else:
                    a.dark(box)
            x += run
    a.save("win_office", [8, 4], [12.0, 14.4], "office tower floors at night; aligns with texture set curtain_wall")

    n = 1024
    yy, xx = np.mgrid[0:n, 0:n]
    mull = ((xx % 128 < 5) | (xx % 128 > 122) | (yy % 256 < 6) | (np.abs(yy % 256 - 192) < 3))
    spandrel = (yy % 256 > 194) & ~mull
    grime = fnoise((n, n), 1.6, 71)
    panes = np.random.default_rng(72).random((4, 8))
    pane = panes[yy // 256, xx // 128]
    color = hexrgb("#1b2a38") * (0.8 + 0.35 * pane[..., None] + 0.1 * grime[..., None])
    color[spandrel] = hexrgb("#10161e")
    color[mull] = hexrgb("#7d858c")
    rough = np.where(mull, 0.38, np.where(spandrel, 0.22, 0.04)) + grime * 0.08
    metal = np.where(mull, 1.0, 0.75)
    ao = np.where(mull, 1.0, 0.92)
    height = np.asarray(Image.fromarray(u8(mull * 1.0)).filter(ImageFilter.GaussianBlur(2)), np.float32) / 255
    tilt = np.random.default_rng(73).normal(0, 0.012, (2, 4, 8))  # panes never sit perfectly flat
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 2.0
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 2.0
    nx = -gx + tilt[0][yy // 256, xx // 128]
    ny = gy + tilt[1][yy // 256, xx // 128]
    nz = np.ones((n, n))
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    maps = {"color": color, "normal": np.dstack([nx / length, ny / length, nz / length]) * 0.5 + 0.5,
            "orm": np.dstack([ao, rough, metal])}
    entry = {"tile_m": [12.0, 14.4], "source": "own work (tools/env/signs_windows.py)", "licence": "CC0", "maps": {}}
    for m, arr in maps.items():
        p = ENV / "textures" / f"curtain_wall_{m}.webp"
        Image.fromarray(u8(arr)).save(p, quality=86, method=6)
        entry["maps"][m] = entry_file(p, dims=[n, n], colorSpace="srgb" if m == "color" else "linear")
    record("textures", "curtain_wall", entry)
    print("tex curtain_wall", {m: v["bytes"] // 1024 for m, v in entry["maps"].items()})


if __name__ == "__main__":
    signs()
    old_town()
    apartment()
    office()
