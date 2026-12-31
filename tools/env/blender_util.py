"""bpy helpers: export a prop with a named root on ground centre and record it in the manifest."""
import json
import os
import struct
import subprocess
from pathlib import Path
import bpy
from mathutils import Vector
from common import ENV, CACHE, record, entry_file

HERE = Path(__file__).resolve().parent
NODE = Path(os.environ.get("NEON_NODE", CACHE / "node" / "node_modules"))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def bounds(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return (Vector([min(p[i] for p in pts) for i in range(3)]),
            Vector([max(p[i] for p in pts) for i in range(3)]))


def tris(objs):
    n = 0
    for o in objs:
        o.data.calc_loop_triangles()
        n += len(o.data.loop_triangles)
    return n


def select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def apply_transforms(objs):
    bpy.context.view_layer.update()
    for o in objs:
        m = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(m)
        o.matrix_world.identity()
        if m.determinant() < 0:
            o.data.flip_normals()


def join(objs, name):
    select(objs)
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


def export(key, objs, *, max_tex=512, compress=True, source, licence="CC0", note="", extra=None, recentre=True):
    """objs keep their names; a root empty `key` is added above them. Origin = ground centre of the
    bounding box, or the authored origin with recentre=False."""
    mn, mx = bounds(objs)
    off = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)) if recentre else Vector()
    root = bpy.data.objects.new(key, None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None:
            o.location -= off
            o.parent = root
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        o.select_set(o is root or o in objs)
    raw = CACHE / "raw" / f"{key}.glb"
    raw.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(raw), export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=True, export_extras=True, export_animations=False)
    dst = ENV / "props" / f"{key}.glb"
    subprocess.run(["node", str(HERE / "optimize.mjs"), str(NODE), str(raw), str(dst), str(max_tex),
                    "1" if compress else "0"], check=True)
    d = mx - mn
    entry = entry_file(dst, tris=tris(objs), dims=[round(d.x, 2), round(d.z, 2), round(d.y, 2)],
                       source=source, licence=licence, meshopt=compress, maxTexture=max_tex,
                       nodes=sorted(o.name for o in objs), **(extra or {}))
    if note:
        entry["note"] = note
    record("props", key, entry)
    print(f"prop {key}: {entry['tris']} tris, {entry['bytes'] // 1024} kB, dims {entry['dims']}")
