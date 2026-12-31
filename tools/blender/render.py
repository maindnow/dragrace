"""Cycles preview:  python3 render.py car.glb out.png --views f34,r34,side,front --set bumperF=1,spoiler=3 --rim 2 --color 0.5,0.02,0.02 --stripes"""
import argparse, math, os, sys
import bpy
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("glb"); ap.add_argument("out")
ap.add_argument("--views", default="f34,r34,side,front")
ap.add_argument("--set", default=""); ap.add_argument("--rim", type=int, default=0)
ap.add_argument("--color", default="0.42,0.015,0.02"); ap.add_argument("--sec", default="0.02,0.02,0.022")
ap.add_argument("--size", default="800x450"); ap.add_argument("--spp", type=int, default=24)
ap.add_argument("--stripes", action="store_true"); ap.add_argument("--clay", action="store_true")
ap.add_argument("--wheels", default=os.environ.get("NEON_SCRATCH", "/tmp/claude-0/s/299482807655/scratchpad/cars") + "/raw/wheels.glb")
ap.add_argument("--cols", type=int, default=2); ap.add_argument("--zoom", type=float, default=1); ap.add_argument("--target", default="")
ap.add_argument("--glass", type=float, default=0.75); ap.add_argument("--ao", action="store_true"); ap.add_argument("--threads", type=int, default=3)
ap.add_argument("--dark", action="store_true", help="night set-up with lamps on")
a = ap.parse_args()

bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils
addon_utils.enable("cycles", default_set=True)
S = bpy.context.scene
S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = a.spp; S.cycles.use_denoising = True
S.cycles.max_bounces = 6; S.cycles.transparent_max_bounces = 12; S.render.threads_mode = "FIXED"; S.render.threads = a.threads
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
W, H = map(int, a.size.split("x")); S.render.resolution_x, S.render.resolution_y = W, H
bpy.ops.import_scene.gltf(filepath=a.glb)
sel = dict((k, "0") for k in ("bumperF", "bumperR", "skirt", "hood", "spoiler", "wide"))
for kv in filter(None, a.set.split(",")):
    k, v = kv.split("="); sel[k] = v
wheels = {}
for o in list(S.objects):
    if o.name.startswith("part_"):
        _, s, n = o.name.split("_")
        if n != sel[s]: bpy.data.objects.remove(o, do_unlink=True); continue
    if o.name.startswith("wheel_"):
        wheels[o.name[6:8]] = (o.matrix_world.translation.copy(), o.get("radius", 0.33), o.get("width", 0.235))
track = 0.045 if sel["wide"] != "0" else 0.0
if os.path.exists(a.wheels) and wheels:
    before = set(S.objects)
    bpy.ops.import_scene.gltf(filepath=a.wheels)
    src = {o.name: o for o in set(S.objects) - before}
    for w, (p, r, wd) in wheels.items():
        sx = 1 if p.x > 0 else -1
        for n in (f"rim_{a.rim}", "tire", "disc", "caliper"):
            if n not in src: continue
            o = src[n].copy(); S.collection.objects.link(o)
            o.location = p + Vector((sx * track, 0, 0)); o.rotation_mode = "XYZ"
            k = (wd * (1.25 if track else 1)) / 0.7
            o.scale = (k, r, r); o.rotation_euler = (0, 0, 0 if sx > 0 else math.pi)
    for o in src.values(): bpy.data.objects.remove(o, do_unlink=True)

def principled(m, **kw):
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(b.outputs[0], o.inputs[0])
    for k, v in kw.items():
        b.inputs[k.replace("_", " ")].default_value = v
    return nt, b, o
C = lambda s: tuple(float(x) for x in s.split(",")) + (1,)
for m in list(bpy.data.materials):
    n = m.name.split(".")[0]
    if a.clay: principled(m, Base_Color=(0.4, 0.4, 0.4, 1), Roughness=0.5); continue
    if n in ("Paint", "PaintSecondary"):
        principled(m, Base_Color=C(a.color if n == "Paint" else a.sec), Roughness=0.35, Metallic=0.35, Coat_Weight=1.0, Coat_Roughness=0.02)
    elif n in ("Glass", "HeadlightGlass", "TailGlass"):
        nt, b, o = principled(m, Base_Color=(0.002, 0.003, 0.004, 1), Roughness=0.0)
        t = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader"); fr = nt.nodes.new("ShaderNodeFresnel")
        fr.inputs[0].default_value = 1.5
        gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0
        t.inputs[0].default_value = {"Glass": (a.glass * .92, a.glass, a.glass * .97, 1), "HeadlightGlass": (.95, .97, 1, 1), "TailGlass": (.75, .02, .02, 1)}[n]
        nt.links.new(fr.outputs[0], mix.inputs[0]); nt.links.new(t.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o.inputs[0])
    elif n in ("HeadlightEmit", "TailEmit", "SignalEmit"):
        c = {"HeadlightEmit": (1, .97, .9, 1), "TailEmit": (.8, .02, .02, 1), "SignalEmit": (.9, .3, .02, 1)}[n]
        principled(m, Base_Color=c, Roughness=0.3, Emission_Color=c, Emission_Strength=12 if a.dark else 0.35)
    if a.ao:
        nt, b, o = principled(m); at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "_AO"; e = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(at.outputs["Fac"], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])

def emit(name, loc, size, energy, target=(0, 0, 0.6), col=(1, 1, 1)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("Z", "Y").to_euler()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = energy
    oo = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], oo.inputs[0]); o.data.materials.append(m)
    o.visible_camera = False
    return o
if a.stripes:
    for i in range(-9, 10): emit(f"s{i}", (i * 0.75, 0, 5), (0.22, 14), 5, target=(i * 0.75, 0, 0))
    for sx in (-1, 1):
        for j in range(5): emit(f"w{sx}{j}", (sx * 6, 0, 0.6 + j * 0.8), (14, 0.22) , 5, target=(0, 0, 0.6 + j * 0.8)).rotation_euler = (0, math.pi / 2 * -sx, 0)
    for o in S.objects:
        if o.name.startswith("w"): 
            if o.type == "MESH" and o.name[1:2] in "-1": o.scale = (0.22, 14, 1)
else:
    k = 0.15 if a.dark else 1
    emit("top", (0, 0, 5.2), (3.2, 9), 5 * k)
    emit("L", (-6.5, 1.5, 2.4), (10, 1.1), 7 * k); emit("R", (6.5, 1.5, 2.4), (10, 1.1), 7 * k)
    emit("F", (0, 9, 2.8), (6, 1.6), 5 * k); emit("B", (0, -9, 2.8), (6, 1.6), 5 * k)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.17, 0.19, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.12 if a.dark else 0.8
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
g = bpy.context.object; gm = bpy.data.materials.new("g"); principled(gm, Base_Color=(0.09, 0.09, 0.095, 1), Roughness=0.35); g.data.materials.append(gm)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam
V = {"tl": ((2.6, -3.2, 1.0), (.62, -1.95, .72), 85), "cw": ((-2.2, 2.6, 1.7), (-.62, .8, .9), 85), "hl": ((-2.0, 3.6, .95), (-.6, 2.05, .6), 85), "roof": ((-2.4, 1.6, 2.2), (-.5, .2, 1.25), 70), "f34": ((-4.3, 5.6, 1.35), (0, 0.15, 0.55), 50), "r34": ((4.3, -5.6, 1.6), (0, -0.15, 0.6), 50), "side": ((-9.5, 0, 0.9), (0, 0, 0.62), 62),
     "front": ((0, 8.5, 1.0), (0, 0, 0.62), 75), "rear": ((0, -8.5, 1.1), (0, 0, 0.62), 75), "top": ((0, 0.01, 11), (0, 0, 0), 62),
     "f34r": ((4.0, 5.2, 2.4), (0, 0.2, 0.5), 50), "low": ((-3.2, 5.2, 0.5), (0, 0.4, 0.55), 45), "fc": ((-1.7, 4.4, 0.95), (-0.35, 2.0, 0.55), 55),
     "rc": ((1.7, -4.5, 1.15), (0.35, -2.0, 0.65), 55), "int": ((-2.6, 0.9, 1.7), (0.1, -0.3, 0.75), 45), "under": ((-3.0, 4.5, 0.15), (0, 0.4, 0.4), 45),
     "wheel": ((-3.0, 2.6, 0.7), (-0.75, 1.3, 0.4), 60), "hi": ((-3.6, 4.4, 3.4), (0, 0.3, 0.6), 45), "rhi": ((3.2, -4.4, 3.2), (0, -0.5, 0.6), 45)}
tiles = []
for i, v in enumerate(a.views.split(",")):
    p, t, f = V[v]
    cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = f * a.zoom
    S.render.filepath = f"{a.out}.{i}.png"; S.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True); tiles.append(S.render.filepath)
from PIL import Image
c = min(a.cols, len(tiles)); r = (len(tiles) + c - 1) // c
im = Image.new("RGB", (W * c, H * r))
for i, t in enumerate(tiles):
    im.paste(Image.open(t).convert("RGB"), ((i % c) * W, (i // c) * H)); os.remove(t)
im.save(a.out)
