"""Download the Poly Haven source models (1k glTF) into the cache."""
from common import CACHE, fetch, api_files

MODELS = ["street_lamp_01", "concrete_road_barrier", "modular_chainlink_fence", "modular_electricity_poles",
          "rollershutter_door", "exterior_aircon_unit", "trashbag", "metal_trash_can", "fire_hydrant",
          "planter_box_01", "covered_car", "utility_box_01", "security_light", "flood_lights", "modular_fire_escape",
          "old_tyre", "metal_tool_chest", "tool_cart", "steel_frame_shelves_01", "drill_press_01",
          "portable_generator", "hanging_industrial_lamp", "mounted_fluorescent_lights", "wooden_crate_01",
          "Barrel_01"]


def model_path(aid):
    d = CACHE / "models" / aid
    g = api_files(aid)["gltf"]["1k"]["gltf"]
    for rel, info in g["include"].items():
        fetch(info["url"], d / rel)
    return fetch(g["url"], d / f"{aid}.gltf")


if __name__ == "__main__":
    for m in MODELS:
        print(m, model_path(m).stat().st_size)
