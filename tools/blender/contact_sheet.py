"""python3 contact_sheet.py out.png [carId ...] – front and rear 3/4 of every car, stock and tuned (uses render.py / Blender Cycles)."""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ["NEON_SCRATCH"] + "/raw/"
CARS = {"hibana": ("0.6,0.02,0.02", 0, "0.55,0.5,0.02", 4), "kagero": ("0.75,0.03,0.02", 1, "0.03,0.35,0.10", 2), "yamori": ("0.02,0.08,0.45", 5, "0.7,0.7,0.7", 5),
        "kumotori": ("0.45,0.47,0.5", 0, "0.02,0.06,0.4", 1), "akatombo": ("0.75,0.25,0.01", 2, "0.25,0.02,0.35", 3), "amagumo": ("0.6,0.02,0.02", 5, "0.7,0.7,0.7", 4),
        "stormjaw": ("0.02,0.12,0.45", 6, "0.75,0.25,0.01", 7), "duskrider": ("0.30,0.02,0.02", 1, "0.02,0.02,0.022", 7), "gravelhorn": ("0.02,0.02,0.022", 6, "0.25,0.02,0.35", 7),
        "vexhammer": ("0.6,0.02,0.02", 5, "0.10,0.35,0.02", 7),
        "tsumuji": ("0.27,0.68,1.0", 3, "0.6,0.02,0.02", 1), "oboro": ("0.0,0.37,0.35", 7, "0.02,0.02,0.022", 5), "coldharrow": ("0.07,0.09,0.11", 4, "0.02,0.08,0.45", 6), "slagrunner": ("0.40,0.10,0.02", 6, "0.02,0.02,0.022", 7)}
W, H = 480, 270
ids = sys.argv[2:] or list(CARS)
sheet = Image.new("RGB", (W * 4, (H + 22) * len(ids)), (18, 19, 22))
d = ImageDraw.Draw(sheet)
for i, c in enumerate(ids):
    c0, r0, c1, r1 = CARS[c]
    for j, (col, rim, parts) in enumerate(((c0, r0, ""), (c1, r1, "bumperF=2,bumperR=1,skirt=1,hood=2,spoiler=3,wide=1"))):
        out = os.environ["NEON_SCRATCH"] + f"/shots/sheet_{c}_{j}.png"
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        subprocess.run([sys.executable, HERE + "/render.py", RAW + c + ".glb", out, "--views", "f34,r34", "--size", f"{W}x{H}", "--spp", "16", "--color", col, "--rim", str(rim)] + (["--set", parts] if parts else []),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, check=False)
        sheet.paste(Image.open(out).convert("RGB"), (j * 2 * W, i * (H + 22) + 22))
    d.text((8, i * (H + 22) + 5), f"{c}   stock  |  tuned", fill=(235, 235, 235))
    sheet.save(sys.argv[1])
