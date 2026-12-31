"""Shared helpers for the environment asset pipeline (Poly Haven, CC0)."""
import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENV = ROOT / "public/assets/env"
CACHE = Path(os.environ.get("NEON_ENV_CACHE", "/tmp/neon402-env-cache"))
UA = {"User-Agent": "asset-fetch/1.0"}


def fetch(url: str, path: Path) -> Path:
    path = Path(path)
    if path.exists() and path.stat().st_size > 0:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        data = r.read()
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(data)
    tmp.rename(path)
    return path


def api_files(asset: str) -> dict:
    return json.loads(fetch(f"https://api.polyhaven.com/files/{asset}", CACHE / "api" / f"{asset}.json").read_text())


def record(section: str, key: str, value: dict) -> None:
    """Each build step writes its own manifest fragment; manifest.py merges them."""
    f = CACHE / "manifest" / f"{section}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(f.read_text()) if f.exists() else {}
    data[key] = value
    f.write_text(json.dumps(data, indent=1))


def entry_file(path: Path, **extra) -> dict:
    return {"path": str(path.relative_to(ENV)), "bytes": path.stat().st_size, **extra}
