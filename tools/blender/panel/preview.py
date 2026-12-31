"""Clay / zebra / paint previews with Blender. python3 preview.py raw.glb out_prefix view[,view] mode[,mode] [--size WxH]"""
import os, sys
import numpy as np
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from neon import glb

from panel.views import VIEWS
to_b = lambda p: Vector((p[0], -p[2], p[1]))


def material(name, mode):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    L = nt.links.new
    glass = name in ("Glass", "HeadlightGlass", "TailGlass")
    if mode == "zebra" and name in ("Paint", "Glass", "Gloss", "GlassDark"):
        tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Reflection"], sx.inputs[0])
        a = nt.nodes.new("ShaderNodeMath"); a.operation = "ARCTAN2"; L(sx.outputs["Z"], a.inputs[0])
        h = nt.nodes.new("ShaderNodeMath"); h.operation = "POWER"
        lx = nt.nodes.new("ShaderNodeVectorMath"); lx.operation = "LENGTH"; cb = nt.nodes.new("ShaderNodeCombineXYZ"); L(sx.outputs["X"], cb.inputs[0]); L(sx.outputs["Y"], cb.inputs[1]); L(cb.outputs[0], lx.inputs[0]); L(lx.outputs["Value"], a.inputs[1])
        k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 24; L(a.outputs[0], k.inputs[0])
        n = nt.nodes.new("ShaderNodeMath"); n.operation = "SINE"; L(k.outputs[0], n.inputs[0])
        g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = 0; L(n.outputs[0], g.inputs[0])
        e = nt.nodes.new("ShaderNodeEmission"); L(g.outputs[0], e.inputs[0]); L(e.outputs[0], o.inputs[0])
        return m
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    c, me, r = glb.MATERIALS[name]
    if mode == "clay":
        c, me, r = ([.42, .42, .43, 1], 0, .28) if name in ("Paint",) else (c, me, max(r, .3))
    if mode == "paint" and name == "Paint":
        c, me, r = [.012, .045, .42, 1], .5, .3
        b.inputs["Coat Weight"].default_value = 1; b.inputs["Coat Roughness"].default_value = .02
    b.inputs["Base Color"].default_value = (*c[:3], 1); b.inputs["Metallic"].default_value = me; b.inputs["Roughness"].default_value = r
    if name in glb.EMIT:
        b.inputs["Emission Color"].default_value = (*glb.EMIT[name], 1); b.inputs["Emission Strength"].default_value = 2.5
    if glass:
        t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = {"Glass": .42, "HeadlightGlass": .12, "TailGlass": .5}[name]
        f = nt.nodes.new("ShaderNodeFresnel"); mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MAXIMUM"; mm.inputs[1].default_value = mx.inputs[0].default_value; L(f.outputs[0], mm.inputs[0]); L(mm.outputs[0], mx.inputs[0])
        L(t.outputs[0], mx.inputs[1]); L(b.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    else:
        L(b.outputs[0], o.inputs[0])
    return m


def main():
    a = sys.argv[1:]
    size = (1280, 640)
    if "--size" in a:
        i = a.index("--size"); size = tuple(map(int, a[i + 1].split("x"))); del a[i:i + 2]
    cust = {}
    src, pre, views, modes = a[0], a[1], a[2].split(","), a[3].split(",")
    skip = tuple(a[4].split(",")) if len(a) > 4 else ()
    parts = [(n, m) for n, _, m in ((n, x, (mi, me)) for n, x, mi, me in glb.flatten(src)) if not (n.startswith("part_") and not n.endswith("_0"))]
    g, _ = glb.load(src)
    names = [m["name"] for m in g["materials"]]
    W = {n["name"]: n for n in g["nodes"] if n["name"].startswith("wheel_")}
    wh = os.environ.get("WHEELS")
    wheels = []
    if wh:
        gw, _ = glb.load(wh)
        wn = [m["name"] for m in gw["materials"]]
        for n, _x, mi, me in glb.flatten(wh):
            if n in (os.environ.get("RIM", "rim_0"), "tire", "disc", "caliper"):
                wheels.append((n, wn[mi], me))
    for mode in modes:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        S = bpy.context.scene
        S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 10 if mode == "zebra" else 28
        S.cycles.use_denoising = mode != "zebra"; S.render.resolution_x, S.render.resolution_y = size
        S.cycles.max_bounces = 5; S.cycles.transparent_max_bounces = 12
        S.view_settings.view_transform = "Standard" if mode == "zebra" else "AgX"
        S.render.image_settings.file_format = "JPEG"; S.render.image_settings.quality = 92
        mats = {}

        def put(m, nm, M=None):
            me = bpy.data.meshes.new(nm)
            v = m.v if M is None else m.v @ M[0].T + M[1]
            n = m.n if M is None else m.n @ np.linalg.inv(M[0])
            n = n / np.linalg.norm(n, axis=1)[:, None]
            f = m.f if M is None or np.linalg.det(M[0]) > 0 else m.f[:, ::-1]
            me.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], f.tolist())
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            me.normals_split_custom_set_from_vertices(np.stack([n[:, 0], -n[:, 2], n[:, 1]], 1).tolist())
            if nm not in mats:
                mats[nm] = material(nm, mode)
            me.materials.append(mats[nm])
            o = bpy.data.objects.new(nm, me); S.collection.objects.link(o)
            return o
        for n, (mi, m) in parts:
            if names[mi] not in skip:
                put(m, names[mi])
        for w, nd in W.items():
            r, wd = nd["extras"]["radius"], nd["extras"]["width"]
            sx = -1 if w.endswith("L") else 1
            for n, nm, m in wheels:
                put(m, nm, (np.diag([sx * wd / .7, r, r * (sx if n == "caliper" else 1)]), np.array(nd["translation"])))
        bpy.ops.mesh.primitive_plane_add(size=60); fl = bpy.context.object
        fm = bpy.data.materials.new("floor"); fm.use_nodes = True; fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.09, .09, .1, 1) if mode == "paint" else (.12, .12, .13, 1); fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .35; fl.data.materials.append(fm)
        w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.5, .55, .62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .10 if mode == "paint" else .16
        for loc, rot, sx, sy, e in (((-3.4, 0, 3.6), (0, -.75, 0), .35, 7, 330), ((3.4, 0, 3.6), (0, .75, 0), .35, 7, 330), ((0, 0, 5), (0, 0, 0), .5, 6, 200), ((0, 9, 3), (-1.3, 0, 0), 5, .7, 250), ((0, -9, 3), (1.3, 0, 0), 5, .7, 200)):
            l = bpy.data.lights.new("a", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y, l.energy = sx, sy, e; o = bpy.data.objects.new("a", l); o.location = loc; o.rotation_euler = rot; S.collection.objects.link(o)
        cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); S.collection.objects.link(co); S.camera = co
        for v in views:
            p, t, f = VIEWS[v]
            co.location = to_b(p); co.rotation_euler = (to_b(t) - to_b(p)).to_track_quat("-Z", "Y").to_euler(); cam.angle = np.radians(f)
            fl.hide_render = v == "under"
            S.render.filepath = f"{pre}{v}_{mode}.jpg"; bpy.ops.render.render(write_still=True)


main()
