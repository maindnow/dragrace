"""contact sheet of the rims: python3 wheelshot.py wheels.glb out.png"""
import sys, math, bpy
from mathutils import Vector
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2]]
src = open(__file__.replace("wheelshot", "render")).read()
head, tail = src.split("wheels = {}")
a_out = sys.argv[2]
exec(head)
objs = {o.name: o for o in S.objects}
for i in range(8):
    p = Vector(((i % 4) * 1.1 - 1.65, 0, 1.75 - (i // 4) * 1.15))
    for n in (f"rim_{i}", "tire", "disc", "caliper"):
        o = objs[n].copy(); S.collection.objects.link(o); o.location = p; o.scale = (0.33, 0.5, 0.5); o.rotation_mode = "XYZ"; o.rotation_euler = (0, 0, math.radians(90 - 28))
for o in objs.values(): bpy.data.objects.remove(o, do_unlink=True)
exec("def principled" + tail.split("def principled")[1].split("cam = bpy")[0].replace("g = bpy.context.object;", "g = bpy.context.object; g.location.z = -0.1;"))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam
cam.location = (0, 8, 1.3); cam.rotation_euler = (Vector((0, 0, 1.18)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 62
S.render.resolution_x, S.render.resolution_y = 1500, 800; S.render.filepath = a_out; bpy.ops.render.render(write_still=True)
