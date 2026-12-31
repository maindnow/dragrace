#!/usr/bin/env python3
"""Generates the NEON 402 adaptive launcher icon (vector drawables). Original design: tach needle at redline + "402".
Optional argument: path of an SVG preview."""
import math, pathlib, sys

RES = pathlib.Path(__file__).resolve().parents[2] / "android/app/src/main/res"
BG, AMBER, XENON, RED = "#07090C", "#FFB02E", "#DCEBFF", "#FF3B30"
CX, CY, R = 54.0, 51.0, 27.0

def pt(deg, r):
    return CX + r * math.cos(math.radians(deg)), CY - r * math.sin(math.radians(deg))

def f(p):
    return f"{p[0]:.2f},{p[1]:.2f}"

def arc(a0, a1, r):  # clockwise on screen from a0 down to a1 (degrees)
    return f"M{f(pt(a0, r))} A{r},{r} 0 {1 if a0 - a1 > 180 else 0} 1 {f(pt(a1, r))}"

def digits():
    """Angular, slanted 402 as stroked polylines, centred under the hub, y 67..77.5."""
    y0, y1, w, gap, slant = 67.0, 77.5, 7.6, 4.0, 1.8
    ym = (y0 + y1) / 2
    x = CX - (3 * w + 2 * gap) / 2 - slant / 2
    def p(ox, u, y):
        return f"{ox + u * w + slant * (y1 - y) / (y1 - y0):.2f},{y:.2f}"
    a, b, c = x, x + w + gap, x + 2 * (w + gap)
    return " ".join([
        f"M{p(a, .72, y1)} L{p(a, .72, y0)} L{p(a, 0, ym + 2)} L{p(a, 1, ym + 2)}",
        f"M{p(b, 0, y0)} L{p(b, 1, y0)} L{p(b, 1, y1)} L{p(b, 0, y1)} Z",
        f"M{p(c, 0, y0)} L{p(c, 1, y0)} L{p(c, 1, ym)} L{p(c, 0, ym)} L{p(c, 0, y1)} L{p(c, 1, y1)}",
    ])

def layers(mono):
    c = lambda colour: "#FFFFFF" if mono else colour
    out = []  # (path, fill, stroke, width)
    out.append((arc(220, 30, R), None, c(XENON), 4.0))
    out.append((arc(25, -40, R), None, c(RED), 6.0))
    for deg in (220, 188, 156, 124, 92, 60):
        out.append((f"M{f(pt(deg, 18.5))} L{f(pt(deg, 22.5))}", None, c(XENON), 2.0))
    for deg in (25, -40):
        out.append((f"M{f(pt(deg, 18.5))} L{f(pt(deg, 22.5))}", None, c(RED), 2.4))
    ang = 6
    tip = pt(ang, 26.5)
    left, right, tail = pt(ang + 90, 3.2), pt(ang - 90, 3.2), pt(ang + 180, 8.0)
    out.append((f"M{f(left)} L{f(tip)} L{f(right)} L{f(tail)} Z", c(AMBER), None, 0))
    out.append((f"M{CX - 5},{CY} a5,5 0 1 0 10,0 a5,5 0 1 0 -10,0 Z", c(AMBER), None, 0))
    if not mono:
        out.append((f"M{CX - 1.9},{CY} a1.9,1.9 0 1 0 3.8,0 a1.9,1.9 0 1 0 -3.8,0 Z", BG, None, 0))
    out.append((digits(), None, c(AMBER), 3.0))
    return out

def vector(items):
    s = ['<vector xmlns:android="http://schemas.android.com/apk/res/android"',
         '    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">']
    for d, fill, stroke, width in items:
        a = f'android:pathData="{d}"'
        if fill:
            a += f' android:fillColor="{fill}" android:fillType="evenOdd"'
        if stroke:
            a += f' android:strokeColor="{stroke}" android:strokeWidth="{width}" android:strokeLineCap="butt" android:strokeLineJoin="bevel"'
        s.append(f"    <path {a}/>")
    s.append("</vector>")
    return "\n".join(s) + "\n"

BACKGROUND = f'''<vector xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:aapt="http://schemas.android.com/aapt"
    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
    <path android:pathData="M0,0h108v108h-108z" android:fillColor="{BG}"/>
    <path android:pathData="M0,0h108v108h-108z">
        <aapt:attr name="android:fillColor">
            <gradient android:type="radial" android:centerX="54" android:centerY="96" android:gradientRadius="70"
                android:startColor="#38FFB02E" android:endColor="#00FFB02E"/>
        </aapt:attr>
    </path>
</vector>
'''
ADAPTIVE = '''<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background"/>
    <foreground android:drawable="@drawable/ic_launcher_foreground"/>
    <monochrome android:drawable="@drawable/ic_launcher_monochrome"/>
</adaptive-icon>
'''

(RES / "drawable").mkdir(parents=True, exist_ok=True)
(RES / "mipmap-anydpi-v26").mkdir(parents=True, exist_ok=True)
(RES / "drawable/ic_launcher_foreground.xml").write_text(vector(layers(False)))
(RES / "drawable/ic_launcher_monochrome.xml").write_text(vector(layers(True)))
(RES / "drawable/ic_launcher_background.xml").write_text(BACKGROUND)
(RES / "mipmap-anydpi-v26/ic_launcher.xml").write_text(ADAPTIVE)

if len(sys.argv) > 1:
    paths = "".join(
        f'<path d="{d}" fill="{fill or "none"}" fill-rule="evenodd" stroke="{stroke or "none"}" stroke-width="{width}" stroke-linejoin="bevel"/>'
        for d, fill, stroke, width in layers(False))
    pathlib.Path(sys.argv[1]).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="18 18 72 72" width="432" height="432">'
        f'<defs><radialGradient id="g" gradientUnits="userSpaceOnUse" cx="54" cy="96" r="70"><stop offset="0" stop-color="{AMBER}" stop-opacity=".22"/>'
        f'<stop offset="1" stop-color="{AMBER}" stop-opacity="0"/></radialGradient></defs>'
        f'<rect width="108" height="108" fill="{BG}"/><rect width="108" height="108" fill="url(#g)"/>{paths}</svg>')
