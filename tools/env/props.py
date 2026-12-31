"""Poly Haven models -> mobile GLB props (pick pieces, decimate, WebP, meshopt)."""
import re
import sys
import bpy
from mathutils import Matrix
from PIL import Image
import blender_util as bu
from common import CACHE, fetch, api_files
from fetch_models import model_path

# key: (model, object regex, triangle budget, texture size, scale)
PROPS = {
    "street_lamp": ("street_lamp_01", r".*", 2600, 512, 1),
    "concrete_barrier": ("concrete_road_barrier", r".*", 700, 512, 1),
    "chainlink_fence": ("modular_chainlink_fence", r"modular_chainlink_fence_(double|post)$", 1400, 512, 1),
    "electricity_pole": ("modular_electricity_poles",
                         r"preset_01_(pole|connection|fuse|transformer|cap|fastener$)", 2600, 512, 1),
    "rollershutter_door": ("rollershutter_door", r"rollershutter_door_graffiti", 600, 512, 1),
    "aircon_unit": ("exterior_aircon_unit", r"exterior_aircon_unit$", 1400, 512, 1),
    "trashbag": ("trashbag", r".*", 700, 512, 1),
    "trash_can": ("metal_trash_can", r"metal_trash_can(_handle_left|_handle_right)?$", 1200, 512, 1),
    "fire_hydrant": ("fire_hydrant", r"fire_hydrant(_cap_0\d)?$", 3200, 512, 1),
    "planter_box": ("planter_box_01", r".*", 700, 512, 1),
    "covered_car": ("covered_car", r".*", 5000, 512, 1),
    "utility_box": ("utility_box_01", r".*", 600, 512, 1),
    "security_light": ("security_light", r".*", 900, 512, 1),
    "flood_light": ("flood_lights", r"flood_lights_standing_double_c_(?!cable)", 2800, 512, 1),
    "fire_escape": ("modular_fire_escape", r"modular_fire_escape_(platform_middle|railing_middle|stairs)", 3500,
                    512, 1),
    "old_tyre": ("old_tyre", r".*", 900, 512, 1),
    "tool_chest": ("metal_tool_chest", r".*", 1800, 512, 1),
    "tool_cart": ("tool_cart", r".*", 3500, 1024, 1),
    "steel_shelves": ("steel_frame_shelves_01", r".*", 1800, 512, 0.1),
    "drill_press": ("drill_press_01", r"drill_press_01(_(handle|plate|bit|gear_a|limiter|belt))?$", 3500,
                    512, 1),
    "generator": ("portable_generator", r".*", 3500, 512, 1),
    "hanging_lamp": ("hanging_industrial_lamp", r".*", 1500, 512, 1),
    "fluorescent_light": ("mounted_fluorescent_lights", r"mounted_fluorescent_lights_d$", 500, 512, 1),
    "wooden_crate": ("wooden_crate_01", r".*", 700, 512, 1),
    "barrel": ("Barrel_01", r".*", 700, 512, 1),
}


def cut_out_wire():
    """The glTF ships the fence wire without opacity: put Poly Haven's alpha map into the colour texture."""
    f = api_files("modular_chainlink_fence")
    alpha = fetch(f["wire_alpha"]["1k"]["png"]["url"], CACHE / "models" / "modular_chainlink_fence" / "alpha.png")
    node = next(n for n in bpy.data.materials["modular_chainlink_fence_wire"].node_tree.nodes
                if n.type == "TEX_IMAGE" and "diff" in n.image.name)
    colour = model_path("modular_chainlink_fence").parent / "textures" / "modular_chainlink_fence_wire_diff_1k.jpg"
    a = Image.open(alpha)
    a = a.point(lambda v: v / 257).convert("L") if a.mode.startswith("I") else a.convert("L")
    rgba = Image.open(colour).convert("RGB")
    rgba.putalpha(a.resize(rgba.size))
    out = CACHE / "labels" / "chainlink_wire.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    rgba.save(out)
    node.image = bpy.data.images.load(str(out))
    m = bpy.data.materials["modular_chainlink_fence_wire"]
    bsdf = m.node_tree.nodes["Principled BSDF"]
    m.node_tree.links.new(node.outputs["Alpha"], bsdf.inputs["Alpha"])


def build(key):
    model, pattern, budget, tex, scale = PROPS[key]
    bu.reset()
    bpy.ops.import_scene.gltf(filepath=str(model_path(model)), merge_vertices=True)
    keep = [o for o in bu.meshes() if re.match(pattern, o.name)]
    bu.apply_transforms(keep)
    for o in list(bpy.context.scene.objects):
        if o not in keep:
            bpy.data.objects.remove(o)
    if key == "chainlink_fence":  # one 1.91 m panel plus its post on the left end
        panel = next(o for o in keep if o.name.endswith("double"))
        post = next(o for o in keep if o.name.endswith("post"))
        pmn, pmx = bu.bounds([panel])
        qmn, qmx = bu.bounds([post])
        post.data.transform(Matrix.Translation((pmn.x - (qmn.x + qmx.x) / 2,
                                                (pmn.y + pmx.y) / 2 - (qmn.y + qmx.y) / 2, -qmn.z)))
    if key == "chainlink_fence":
        cut_out_wire()
    if key == "fire_escape":  # the library is an exploded view: seat railing and stairs on the platform
        plat = next(o for o in keep if "platform" in o.name)
        rail = next(o for o in keep if "railing" in o.name)
        stairs = next(o for o in keep if o.name.endswith("stairs"))
        top = bu.bounds([plat])[1].z
        rail.data.transform(Matrix.Translation((0, 0, top - 0.03 - bu.bounds([rail])[0].z)))
        stairs.data.transform(Matrix.Translation((0, 0, top + 1.0 - bu.bounds([stairs])[1].z)))
    obj = bu.join(keep, f"{key}_mesh")
    if scale != 1:
        obj.data.transform(Matrix.Scale(scale, 4))
        mn, mx = bu.bounds([obj])
        assert mx.z - mn.z < 5, "unexpected size"
    bu.select([obj])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0002)
    bpy.ops.object.mode_set(mode="OBJECT")
    total = bu.tris([obj])
    if total > budget:
        m = obj.modifiers.new("dec", "DECIMATE")
        m.ratio = budget / total
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.shade_smooth_by_angle(angle=0.7)
    bu.export(key, [obj], max_tex=tex, source=f"https://polyhaven.com/a/{model}")


if __name__ == "__main__":
    for k in (sys.argv[1:] or PROPS):
        build(k)
