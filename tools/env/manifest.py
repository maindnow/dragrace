"""Merge the per-step fragments into public/assets/env/manifest.json and check files and size budget."""
import json
from common import ENV, CACHE

SECTIONS = ["hdri", "textures", "windows", "fx", "signs", "props"]


def paths(node):
    if isinstance(node, dict):
        if "path" in node:
            yield node["path"], node
        for v in node.values():
            yield from paths(v)


def main():
    out = {"version": 1, "units": "metres", "basePath": "assets/env/",
           "conventions": {"props": "root node = key, +Y up, front +Z, origin ground centre (tram_pole and drag "
                                    "hardware: authored base), respect node matrices (meshopt quantisation)",
                           "meshopt": "decode with MeshoptDecoder", "normals": "OpenGL (+Y)",
                           "orm": "R occlusion, G roughness, B metalness", "tile_m": "number or [u, v] in metres",
                           "screens": "finish_gantry screen_L/R: CanvasTexture flipY=false"}}
    for s in SECTIONS:
        f = CACHE / "manifest" / f"{s}.json"
        if f.exists():
            out[s] = json.loads(f.read_text())
    listed, total = set(), 0
    for p, node in paths(out):
        file = ENV / p
        node["bytes"] = file.stat().st_size
        listed.add(p)
        total += node["bytes"]
    out["totalBytes"] = total
    (ENV / "manifest.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    on_disk = {str(f.relative_to(ENV)) for f in ENV.rglob("*")
               if f.is_file() and f.name != "manifest.json" and f.relative_to(ENV).parts[0] != "cities"}
    print(f"{len(listed)} files, {total / 1e6:.1f} MB")
    print("unlisted:", sorted(on_disk - listed))


if __name__ == "__main__":
    main()
