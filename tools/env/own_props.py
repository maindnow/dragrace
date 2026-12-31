"""Own-work Swiss street furniture and drag strip hardware. Blender Z-up, front = -Y (glTF +Z)."""
import math
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont
import blender_util as bu
from common import CACHE

SRC = "own work (tools/env/own_props.py)"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MATS = {}


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def mat(name, color="#808080", rough=0.6, metal=0.0, emit=None, strength=1.0, image=None, emissive_image=False,
        alpha=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = srgb(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = srgb(emit)
        p.inputs["Emission Strength"].default_value = strength
    if image:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(image))
        m.node_tree.links.new(t.outputs["Color"], p.inputs["Base Color"])
        if emissive_image:
            m.node_tree.links.new(t.outputs["Color"], p.inputs["Emission Color"])
            p.inputs["Emission Strength"].default_value = strength
    if alpha < 1:
        p.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    MATS[name] = m
    return m


def obj(name, verts, faces, material, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(material)
    if uvs:
        layer = me.uv_layers.new()
        for poly, puv in zip(me.polygons, uvs):
            for li, uv in zip(poly.loop_indices, puv):
                layer.data[li].uv = uv
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def box(size, center, material):
    sx, sy, sz = (s / 2 for s in size)
    c = Vector(center)
    v = [c + Vector((x * sx, y * sy, z * sz)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return obj("box", v, f, material)


def tube(a, b, r, material, seg=10, r2=None):
    """Capped cylinder / cone from a to b."""
    a, b = Vector(a), Vector(b)
    r2 = r if r2 is None else r2
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    w = d.cross(u)
    ring = [u * math.cos(2 * math.pi * i / seg) + w * math.sin(2 * math.pi * i / seg) for i in range(seg)]
    v = [a + p * r for p in ring] + [b + p * r2 for p in ring]
    f = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
    f += [tuple(range(seg - 1, -1, -1)), tuple(range(seg, 2 * seg))]
    return obj("tube", v, f, material)


def panel(w, h, center, material, uv=(0, 0, 1, 1), name="panel"):
    """Vertical quad facing -Y (front) with UVs."""
    x, y, z = center
    v = [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)]
    u0, v0, u1, v1 = uv
    return obj(name, v, [(0, 1, 2, 3)], material, [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])


def node(name, parts, origin=(0, 0, 0)):
    """Join parts into one mesh object whose origin sits at `origin`."""
    o = bu.join(parts, name)
    o.data.transform(Matrix.Translation(-Vector(origin)))
    o.location = origin
    return o


def recalc(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


def label(key, size, draw):
    p = CACHE / "labels" / f"{key}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGB", size, (0, 0, 0))
    draw(ImageDraw.Draw(im), *size)
    im.save(p)
    return p


def text(d, xy, s, size, fill):
    d.text(xy, s, font=ImageFont.truetype(BOLD, size), fill=fill, anchor="mm")


def start():
    bu.reset()
    MATS.clear()


def finish(key, objs, note="", **kw):
    for o in objs:
        recalc(o)
    bu.export(key, objs, source=SRC, note=note, recentre=False, **kw)


# ───────────── drag strip ─────────────
def start_tree():
    start()
    black = mat("TreeBody", "#15161a", 0.45, 0.3)
    steel = mat("TreeSteel", "#8c9299", 0.35, 1.0)
    parts = [box((0.55, 0.42, 0.06), (0, 0, 0.03), black), tube((0, 0, 0.06), (0, 0, 1.0), 0.045, steel),
             box((0.09, 0.09, 1.42), (0, 0, 1.70), black), box((0.34, 0.11, 0.06), (0, 0, 2.43), black)]
    bulbs = []
    rows = [("prestage", 2.33, "#ffd070", 0.032), ("stage", 2.21, "#ffd070", 0.032), ("amber1", 2.02, "#ffa000", 0.07),
            ("amber2", 1.82, "#ffa000", 0.07), ("amber3", 1.62, "#ffa000", 0.07), ("green", 1.42, "#20ff60", 0.07),
            ("red", 1.22, "#ff1818", 0.07)]
    for name, z, color, r in rows:
        small = r < 0.05
        for side, sx in (("L", -1), ("R", 1)):
            x = sx * 0.15
            parts.append(box((0.2, 0.1, 0.1 if small else 0.18), (x, 0, z), black))
            hood = 0.05 if small else 0.085
            parts.append(box((0.19, 0.11, 0.012), (x, -0.09, z + hood), black))
            dim = "#%02x%02x%02x" % tuple(int(color[i:i + 2], 16) // 4 for i in (1, 3, 5))
            m = mat(f"bulb_{name}_{side}", dim, 0.15)
            offs = (-0.042, 0.042) if small else (0.0,)
            lens = [tube((x + o, -0.05, z), (x + o, -0.068, z), r, m, 16, r * 0.82) for o in offs]
            b = node(f"{name}_{side}", lens, (x, -0.068, z))
            b["color"] = color
            bulbs.append(b)
    body = node("start_tree_body", parts)
    finish("start_tree", [body, *bulbs], "14 bulb nodes <prestage|stage|amber1..3|green|red>_<L|R>, each with its "
           "own material; userData.color = lamp colour, set material.emissive to it to switch on. L = -X",
           compress=False)


def finish_gantry():
    start()
    steel = mat("GantrySteel", "#5b626c", 0.4, 0.9)
    dark = mat("GantryDark", "#101114", 0.5, 0.2)

    def banner(d, w, h):
        d.rectangle((0, 0, w, h), fill=(8, 8, 12))
        d.rectangle((6, 6, w - 7, h - 7), outline=(255, 43, 214), width=6)
        text(d, (w / 2, h / 2), "ZIEL · ARRIVÉE   402 m", 74, (240, 250, 255))

    def checker(d, w, h):
        for i in range(w // 32):
            for j in range(2):
                d.rectangle((i * 32, j * 32, i * 32 + 31, j * 32 + 31), fill=(235,) * 3 if (i + j) % 2 else (12,) * 3)

    ban = mat("Banner", image=label("banner", (1024, 128), banner), emissive_image=True, strength=1.2, rough=0.5)
    chk = mat("Checker", image=label("checker", (1024, 64), checker), rough=0.6)
    parts = []
    for sx in (-7.4, 7.4):
        parts += [box((0.7, 0.7, 0.12), (sx, 0, 0.06), dark)]
        for dx in (-0.18, 0.18):
            for dy in (-0.18, 0.18):
                parts.append(tube((sx + dx, dy, 0.1), (sx + dx, dy, 6.7), 0.045, steel, 6))
        for k in range(8):
            z0, z1, s = 0.2 + k * 0.8, 1.0 + k * 0.8, 1 if k % 2 else -1
            for dy in (-0.18, 0.18):
                parts.append(tube((sx - 0.18 * s, dy, z0), (sx + 0.18 * s, dy, z1), 0.018, steel, 4))
    for z in (5.65, 6.65):
        for dy in (-0.18, 0.18):
            parts.append(tube((-7.6, dy, z), (7.6, dy, z), 0.055, steel, 8))
    for k in range(18):
        x0 = -7.2 + k * 0.8
        for dy in (-0.18, 0.18):
            parts.append(tube((x0, dy, 5.65 if k % 2 else 6.65), (x0 + 0.8, dy, 6.65 if k % 2 else 5.65), 0.022,
                              steel, 4))
    parts += [panel(8.0, 0.92, (0, -0.25, 6.15), ban), panel(14.4, 0.2, (0, -0.25, 5.57), chk)]
    screens = []
    for side, x in (("L", -2.2), ("R", 2.2)):
        parts.append(box((3.16, 0.2, 1.36), (x, -0.08, 4.82), dark))
        for dx in (-1.2, 1.2):
            parts.append(tube((x + dx, -0.08, 5.45), (x + dx, -0.08, 5.65), 0.03, steel, 6))
        s = panel(3.0, 1.2, (x, -0.19, 4.82), mat(f"Screen{side}", "#06080c", 0.25), name=f"screen_{side}")
        s.data.transform(Matrix.Translation((-x, 0.19, -4.82)))
        s.location = (x, -0.19, 4.82)
        screens.append(s)
    body = node("finish_gantry_body", parts)
    bu.export("finish_gantry", [body, *screens], source=SRC, recentre=False, max_tex=1024, compress=False,
              note="span 14.8 m, clearance 4.1 m; screen_L/screen_R are 3.0 x 1.2 m quads with UV 0..1 "
                   "(CanvasTexture with flipY=false as emissiveMap)")


# ───────────── Swiss street furniture ─────────────
def shipping_container():
    start()
    paint = mat("ContainerPaint", "#8e2f24", 0.55, 0.35)
    frame = mat("ContainerFrame", "#66231c", 0.6, 0.35)
    steel = mat("ContainerSteel", "#777d84", 0.45, 0.9)
    L, W, H = 12.19, 2.44, 2.59

    def corrugated(length, z0, z1, place):
        n = round(length / 0.278)
        p = length / n
        pts = [(-length / 2, 0.0)]
        for i in range(n):
            s = -length / 2 + i * p
            pts += [(s + p * 0.25, 0.0), (s + p * 0.5, 0.036), (s + p * 0.75, 0.036), (s + p, 0.0)]
        v, f = [], []
        for s, depth in pts:
            v += [place(s, depth, z0), place(s, depth, z1)]
        for i in range(len(pts) - 1):
            a = i * 2
            f.append((a, a + 2, a + 3, a + 1))
        return obj("wall", v, f, paint)

    z0, z1 = 0.16, H - 0.12
    parts = [corrugated(L - 0.2, z0, z1, lambda s, d, z: (s, -W / 2 + d, z)),
             corrugated(L - 0.2, z0, z1, lambda s, d, z: (-s, W / 2 - d, z)),
             corrugated(W - 0.2, z0, z1, lambda s, d, z: (-L / 2 + d, -s, z)),
             box((L - 0.1, W - 0.1, 0.04), (0, 0, H - 0.06), paint), box((L - 0.1, W - 0.1, 0.1), (0, 0, 0.1), frame)]
    for x in (-L / 2 + 0.07, L / 2 - 0.07):
        for y in (-W / 2 + 0.07, W / 2 - 0.07):
            parts.append(box((0.12, 0.12, H), (x, y, H / 2), frame))
            for z in (0.06, H - 0.06):
                parts.append(box((0.18, 0.165, 0.12), (x + (0.02 if x > 0 else -0.02), y, z), steel))
        parts += [box((0.12, W, 0.16), (x, 0, 0.08), frame), box((0.12, W, 0.14), (x, 0, H - 0.07), frame)]
    for y in (-W / 2 + 0.07, W / 2 - 0.07):
        parts += [box((L, 0.1, 0.16), (0, y, 0.08), frame), box((L, 0.1, 0.12), (0, y, H - 0.06), frame)]
    for y in (-0.57, 0.57):  # door leaves on the +X end with locking rods
        parts.append(box((0.05, 1.1, z1 - z0), (L / 2 - 0.08, y, (z0 + z1) / 2), paint))
        for dy in (-0.25, 0.25):
            parts.append(tube((L / 2 - 0.03, y + dy, z0), (L / 2 - 0.03, y + dy, z1), 0.022, steel, 6))
            parts.append(box((0.03, 0.22, 0.04), (L / 2 - 0.02, y + dy - 0.08, 1.15), steel))
    body = node("shipping_container_mesh", parts)
    finish("shipping_container", [body], "40 ft, long side faces front, doors on +X; tint material ContainerPaint")


def pole_and_plate(parts, tex_key, draw, height, size=0.7):
    grey = mat("SignMetal", "#9aa0a6", 0.4, 0.9)
    face = mat(f"Face_{tex_key}", image=label(tex_key, (512, 512), draw), rough=0.35, emissive_image=True,
               strength=0.25)
    zc = height - size / 2
    parts += [tube((0, 0, 0), (0, 0, height - 0.05), 0.03, grey, 8), box((size, 0.015, size), (0, -0.04, zc), grey),
              panel(size, size, (0, -0.049, zc), face)]


def parking_sign():
    start()

    def p(d, w, h):
        d.rectangle((0, 0, w, h), fill=(255, 255, 255))
        d.rectangle((18, 18, w - 19, h - 19), fill=(0, 82, 165))
        text(d, (w / 2, h / 2 + 8), "P", 390, (255, 255, 255))

    def zone(d, w, h):
        d.rectangle((0, 0, w, h), fill=(244, 244, 240))
        d.rectangle((8, 8, w - 9, h - 9), outline=(20, 20, 20), width=5)
        text(d, (w / 2, h * 0.32), "BLAUE ZONE", 60, (0, 82, 165))
        text(d, (w / 2, h * 0.72), "ZONE BLEUE", 54, (20, 20, 20))

    parts = []
    pole_and_plate(parts, "parking", p, 2.9)
    z = mat("Face_zone", image=label("zone", (512, 192), zone), rough=0.4)
    parts += [box((0.7, 0.015, 0.26), (0, -0.04, 2.02), MATS["SignMetal"]), panel(0.7, 0.26, (0, -0.049, 2.02), z)]
    finish("parking_sign", [node("parking_sign_mesh", parts)], "blue P sign with blue-zone plate", max_tex=512)


def crossing_sign():
    start()

    def c(d, w, h):
        d.rectangle((0, 0, w, h), fill=(245, 200, 0))  # fluorescent yellow surround
        d.rectangle((40, 40, w - 41, h - 41), fill=(0, 82, 165), outline=(255, 255, 255), width=8)
        d.polygon([(256, 78), (448, 420), (64, 420)], fill=(255, 255, 255))
        k = (12, 12, 12)
        d.ellipse((252, 160, 292, 200), fill=k)
        for pts, wd in (([(264, 210), (240, 290)], 40), ([(240, 290), (196, 372)], 26),
                        ([(240, 290), (286, 326), (300, 376)], 26), ([(262, 220), (212, 250), (202, 288)], 17),
                        ([(262, 220), (298, 262), (330, 274)], 17)):
            d.line(pts, fill=k, width=wd, joint="curve")
        for x in (128, 188, 248, 308, 368):
            d.polygon([(x, 384), (x + 26, 384), (x + 14, 412), (x - 16, 412)], fill=k)

    parts = []
    pole_and_plate(parts, "crossing", c, 3.0, 0.8)
    finish("crossing_sign", [node("crossing_sign_mesh", parts)], "pedestrian crossing sign, yellow surround")


def tram_stop():
    start()
    frame = mat("ShelterFrame", "#3a3f46", 0.4, 0.8)
    glass = mat("ShelterGlass", "#9fc4d8", 0.05, 0.0, alpha=0.22)
    wood = mat("ShelterWood", "#8a5a33", 0.6)
    lamp = mat("ShelterLight", "#f4f8ff", 0.4, emit="#eef5ff", strength=3.0)

    def stop(d, w, h):
        d.rectangle((0, 0, w, h), fill=(0, 61, 165))
        d.rounded_rectangle((28, 46, 112, 140), 18, outline=(255, 255, 255), width=8)
        d.line([(48, 40), (70, 18), (92, 40)], fill=(255, 255, 255), width=6)
        d.rectangle((44, 62, 96, 96), fill=(255, 255, 255))
        for x in (52, 88):
            d.ellipse((x - 8, 116, x + 8, 132), fill=(255, 255, 255))
        text(d, (318, 68), "Quartier 402", 52, (255, 255, 255))
        text(d, (318, 138), "Tram 4 · 11 · 15", 34, (190, 215, 255))

    def plan(d, w, h):
        d.rectangle((0, 0, w, h), fill=(236, 240, 244))
        d.rectangle((0, 0, w, 64), fill=(0, 61, 165))
        text(d, (w / 2, 32), "Fahrplan · Horaire", 32, (255, 255, 255))
        for i, c in enumerate(((220, 0, 24), (0, 140, 70), (126, 30, 140))):
            d.line([(30, 120 + i * 60), (170 + i * 40, 120 + i * 60), (240 + i * 40, 200 + i * 60), (354, 200 + i * 60)],
                   fill=c, width=10)
            for x in (30, 100, 170 + i * 40, 354):
                y = 120 + i * 60 if x <= 170 + i * 40 else 200 + i * 60
                d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 255, 255), outline=(20, 20, 20), width=3)
        for row in range(7):
            y = 380 + row * 28
            text(d, (50, y), f"{19 + row}", 22, (0, 0, 0))
            text(d, (220, y), "03  11  18  26  33  41  48", 18, (50, 55, 65))

    sign = mat("Face_stop", image=label("stop", (512, 192), stop), emissive_image=True, strength=0.9, rough=0.3)
    box_plan = mat("Face_plan", image=label("plan", (384, 576), plan), emissive_image=True, strength=1.1, rough=0.2)
    parts = [box((4.3, 1.75, 0.09), (0, 0.02, 2.62), frame), box((3.6, 0.18, 0.025), (0, -0.1, 2.562), lamp)]
    for x in (-2.0, -0.67, 0.67, 2.0):
        parts.append(box((0.07, 0.07, 2.58), (x, 0.72, 1.29), frame))
    for x in (-1.335, 0.0, 1.335):
        parts.append(box((1.24, 0.012, 2.0), (x, 0.72, 1.3), glass))
    parts += [box((0.012, 0.7, 2.0), (-2.0, 0.34, 1.3), glass), box((0.07, 0.07, 2.58), (-2.0, -0.02, 1.29), frame),
              box((0.11, 1.0, 1.55), (2.0, 0.2, 1.35), frame), box((0.07, 0.07, 0.6), (2.0, 0.2, 0.3), frame),
              panel(0.86, 1.4, (0, 0, 0), box_plan)]
    ad = parts[-1]  # light box on the inner face of the end wall
    ad.data.transform(Matrix.Translation((1.944, 0.2, 1.35)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))
    for y in (0.42, 0.55):
        parts.append(box((2.2, 0.11, 0.035), (-0.55, y, 0.47), wood))
    for x in (-1.5, 0.4):
        parts.append(box((0.05, 0.3, 0.05), (x, 0.56, 0.43), frame))
        parts.append(box((0.05, 0.05, 0.45), (x, 0.68, 0.22), frame))
    parts += [tube((2.55, -0.55, 0), (2.55, -0.55, 3.0), 0.035, frame, 8),
              box((1.02, 0.04, 0.4), (2.55, -0.55, 3.0), frame), panel(1.0, 0.375, (2.55, -0.572, 3.0), sign)]
    finish("tram_stop", [node("tram_stop_mesh", parts)], "open side faces front (+Z), stop flag on +X end")


def tram_pole():
    start()
    galv = mat("PoleSteel", "#6f767d", 0.45, 0.85)
    ins = mat("Insulator", "#4a2a20", 0.3)
    wire = mat("Wire", "#222427", 0.4, 0.9)
    parts = [tube((0, 0, 0), (0, 0, 0.35), 0.2, galv, 10), tube((0, 0, 0.3), (0, 0, 7.6), 0.14, galv, 10, 0.095),
             tube((0, 0, 6.2), (0, -5.6, 6.2), 0.04, galv, 8), tube((0, 0, 7.45), (0, -4.3, 6.22), 0.012, wire, 5),
             tube((0, -5.3, 6.2), (0, -5.3, 5.82), 0.012, wire, 5),
             tube((0, -0.25, 6.2), (0, -0.45, 6.2), 0.07, ins, 8), tube((0, -5.3, 5.98), (0, -5.3, 5.9), 0.06, ins, 8)]
    finish("tram_pole", [node("tram_pole_mesh", parts)], "origin at pole base; cantilever points front (+Z), "
           "contact wire point at y=5.82 m, z=+5.3 m")


def traffic_light():
    start()
    pole = mat("LightPole", "#6a7077", 0.5, 0.7)
    head = mat("LightHead", "#121315", 0.5, 0.2)
    yellow = mat("PushBox", "#e8b400", 0.45)
    parts = [tube((0, 0, 0), (0, 0, 2.75), 0.05, pole, 10), box((0.3, 0.22, 0.86), (0, -0.04, 3.1), head),
             box((0.12, 0.09, 0.2), (0, -0.09, 1.1), yellow)]
    lamps = []
    for name, z, color in (("lamp_red", 3.36, "#ff2020"), ("lamp_yellow", 3.1, "#ffb000"),
                           ("lamp_green", 2.84, "#20ff80")):
        parts.append(box((0.23, 0.14, 0.015), (0, -0.21, z + 0.112), head))
        dim = "#%02x%02x%02x" % tuple(int(color[i:i + 2], 16) // 4 for i in (1, 3, 5))
        o = node(name, [tube((0, -0.14, z), (0, -0.165, z), 0.095, mat(name, dim, 0.2), 16, 0.08)], (0, -0.165, z))
        o["color"] = color
        lamps.append(o)
    finish("traffic_light", [node("traffic_light_body", parts), *lamps], "nodes lamp_red/lamp_yellow/lamp_green "
           "(userData.color), switch via material.emissive", compress=False)


def recycling_container():
    start()
    rim = mat("BinRim", "#2b2e33", 0.5, 0.7)
    hole = mat("BinHole", "#050505", 0.9)
    parts = []
    for x, name, color, words in ((-0.66, "glas", "#1f6e3d", ("GLAS", "VERRE")),
                                  (0.66, "alu", "#8d9399", ("ALU · BLECH", "ALU · FER"))):
        body = mat(f"Bin_{name}", color, 0.4, 0.5)
        parts += [tube((x, 0, 0), (x, 0, 0.08), 0.6, rim, 16), tube((x, 0, 0.08), (x, 0, 1.38), 0.56, body, 16),
                  tube((x, 0, 1.38), (x, 0, 1.45), 0.59, rim, 16), tube((x, 0, 1.45), (x, 0, 1.68), 0.56, body, 16, 0.2),
                  tube((x, 0, 1.66), (x, 0, 1.82), 0.05, rim, 8),
                  tube((x, -0.5, 1.12), (x, -0.575, 1.12), 0.13, rim, 14),
                  tube((x, -0.53, 1.12), (x, -0.578, 1.12), 0.1, hole, 14)]

        def plate(d, w, h, words=words, color=color):
            d.rectangle((0, 0, w, h), fill=(244, 244, 238))
            text(d, (w / 2, h * 0.3), words[0], 46, (10, 10, 10))
            text(d, (w / 2, h * 0.72), words[1], 46, tuple(int(color[i:i + 2], 16) // 2 for i in (1, 3, 5)))

        parts.append(panel(0.46, 0.23, (x, -0.566, 0.68), mat(f"Face_{name}", image=label(name, (384, 192), plate))))
    finish("recycling_container", [node("recycling_container_mesh", parts)], "two Swiss collection bins")


ALL = [start_tree, finish_gantry, shipping_container, parking_sign, crossing_sign, tram_stop, tram_pole,
       traffic_light, recycling_container]

if __name__ == "__main__":
    for fn in ALL:
        if not sys.argv[1:] or fn.__name__ in sys.argv[1:]:
            fn()
