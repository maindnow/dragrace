"""Render every shipped prop (Cycles CPU) into one contact sheet. Usage: contact_sheet.py [out.png] [key...]"""
import math
import subprocess
import sys
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw
import blender_util as bu
from common import ENV, CACHE

W = 360


def render(glb, out):
    bu.reset()
    bpy.ops.import_scene.gltf(filepath=str(glb))
    sc = bpy.context.scene
    objs = bu.meshes()
    mn, mx = bu.bounds(objs)
    c, size = (mn + mx) / 2, (mx - mn).length
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12
    sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = W
    sc.render.filepath = str(out)
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.25, 0.27, 0.32, 1)
    bg.inputs["Strength"].default_value = 1.6
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3
    sun.rotation_euler = (math.radians(45), 0, math.radians(30))
    sc.collection.objects.link(sun)
    # ground plane at z=0 shows whether the origin is right
    bpy.ops.mesh.primitive_plane_add(size=size * 1.3, location=(0, 0, -0.002))
    mat = bpy.data.materials.new("g")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.09, 0.1, 1)
    bpy.context.object.data.materials.append(mat)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 70
    sc.collection.objects.link(cam)
    sc.camera = cam
    d = Vector((0.55, -1.0, 0.42)).normalized()  # front is -Y in Blender (+Z in glTF)
    cam.location = c + d * size * 2.1
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)


def main(out, keys):
    files = sorted((ENV / "props").glob("*.glb"))
    if keys:
        files = [f for f in files if f.stem in keys]
    dec = CACHE / "decoded"
    dec.mkdir(parents=True, exist_ok=True)
    subprocess.run(["node", str(bu.HERE / "decode.mjs"), str(bu.NODE), str(dec), *map(str, files)], check=True)
    shots = []
    for f in files:
        png = CACHE / "shots" / f"{f.stem}.png"
        render(dec / f.name, png)
        shots.append(png)
    cols = 6
    sheet = Image.new("RGB", (cols * W, math.ceil(len(shots) / cols) * W))
    for i, p in enumerate(shots):
        x, y = (i % cols) * W, (i // cols) * W
        sheet.paste(Image.open(p).convert("RGB"), (x, y))
        ImageDraw.Draw(sheet).text((x + 6, y + 6), p.stem, fill=(0, 255, 120))
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(CACHE / "contact_sheet.png"), sys.argv[2:])
