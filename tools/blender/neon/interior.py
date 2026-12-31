"""Cabin furniture adapted from the Khronos "Car Concept" (CC-BY 4.0): bucket seat and steering wheel; the rest is procedural."""
import os
import numpy as np
from . import glb
from .mesh import simplify, join, Mesh
from .prims import box, loft, tube, revolve, disc_fan, grid
from .finish import SCRATCH

SRC = os.environ.get("CARCONCEPT", SCRATCH + "/../ext/gsa/Models/CarConcept/GLB/CarConcept.glb")
_c = {}


def pieces():
    """seat centred at the origin (front = -z, cushion bottom y=0) and wheel centred, facing the driver"""
    if _c:
        return _c
    seat = {"Interior": [], "InteriorAccent": []}
    wheel = {"Interior": [], "InteriorAccent": [], "Chrome": []}
    R = np.diag([-1.0, 1, -1])
    for nm, anc, mi, m in glb.flatten(SRC):
        m = m.transform(R)
        if nm.startswith("InteriorSeats"):
            c = m.v[m.f].mean(1)
            print(nm, m.v.min(0).round(2), m.v.max(0).round(2)) if os.environ.get("DBG") else None
            seat["InteriorAccent" if nm.endswith("Color1") else "Interior"].append(m)
        elif nm.startswith("InteriorSteering") and "Emblem" not in nm and "Dash" not in nm and "Base" not in nm:
            wheel["InteriorAccent" if nm.endswith("Wheel01") else "Chrome" if "Handle" in nm else "Interior"].append(m)
    _c["seat"], _c["wheel"] = seat, wheel
    return _c


def components(m):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, inv = np.unique(np.round(m.v * 1e4).astype(np.int64), axis=0, return_inverse=True)
    f = inv.ravel()[m.f]
    n = f.max() + 1
    e = np.concatenate([f[:, :2], f[:, 1:]])
    _, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
    return l[f[:, 0]]


def seat():
    """one bucket seat, x centred, front -z, floor y=0"""
    if "s1" not in _c:
        out = {}
        for k, l in pieces()["seat"].items():
            sel = []
            for m in l:
                lab = components(m)
                c = m.v[m.f]
                for q in np.unique(lab):
                    if c[lab == q][:, :, 0].min() > 0.24:
                        sel.append(m.faces(lab == q))
            j = join(sel)
            j.uv = None
            out[k] = simplify(j.transform(t=(-0.535, -0.09, 0.0)), error=0.0035, nweight=0.02)
        _c["s1"] = out
    return _c["s1"]


def steering():
    """wheel centred at the origin, rim plane tilted like the source, driver side +z"""
    if "w1" not in _c:
        out = {}
        for k, l in pieces()["wheel"].items():
            j = join(l)
            j.uv = None
            out[k] = simplify(j.transform(t=(0, -0.65, 0.95)), error=0.0015, nweight=0.03)
        # round rim around the yoke so that it reads as a classic sports wheel
        t = np.radians(22)
        a = np.linspace(0, 2 * np.pi, 29)
        ring = np.stack([0.172 * np.cos(a), 0.172 * np.sin(a) * np.cos(t), -0.172 * np.sin(a) * np.sin(t) + 0.045], 1)
        out["Interior"] = join([out["Interior"], tube(ring, 0.0145, 8, cap=False)])
        _c["w1"] = out
    return _c["w1"]


def cabin(add, z_dash, y_dash, half, z_seat, floor, seat_x=0.36, rear=None, console=True, scale=0.95, y_seat=None):
    """add(mat, mesh). z_dash = rear edge of the dash top, rear = z of the rear bench or None"""
    ys = floor if y_seat is None else y_seat
    for s in (-1, 1):
        for k, m in seat().items():
            add(k, m.transform(np.eye(3) * scale, (s * seat_x, ys, z_seat)))
    for k, m in steering().items():
        add(k, m.transform(None, (-seat_x, y_dash - 0.045, z_dash + 0.20)))
    add("Interior", tube([(-seat_x, y_dash - 0.05, z_dash + 0.19), (-seat_x, y_dash - 0.10, z_dash - 0.05)], 0.032, 8))
    # dash
    xs = np.linspace(-half, half, 19)
    S = []
    for x in xs:
        hump = 0.045 * np.exp(-(((x + seat_x) / 0.17) ** 4)) + 0.012 * np.exp(-((x / 0.14) ** 4))
        cz = -0.13 * (x / half) ** 2
        S.append(np.stack([np.full(9, x), y_dash + np.array([-0.075, -0.030, hump * 0.8, hump, hump * 0.75 - 0.012, -0.085, -0.13, -0.30, -0.36]),
                           z_dash + np.array([-0.40, -0.34, -0.10, -0.015, 0.012, -0.012, 0.022, -0.02, -0.40]) - cz * np.array([1, .9, .3, .1, .1, .1, .1, .1, 1])], 1))
    add("Interior", loft(S, angle=40))
    add("GlassDark", box((-seat_x, y_dash + 0.002, z_dash + 0.004), (0.26, 0.055, 0.02), 0.004, tilt(-0.25)))
    add("GlassDark", box((0.0, y_dash - 0.055, z_dash + 0.012), (0.19, 0.085, 0.02), 0.004, tilt(-0.12)))
    add("InteriorAccent", box((seat_x, y_dash - 0.055, z_dash + 0.002), (0.42, 0.012, 0.02), 0.003))
    for x in (-half + 0.09, half - 0.09, -0.135, 0.135):
        add("Chrome", revolve([(0.036, 0), (0.034, 0.008), (0.028, 0.008)], 14, axis=(0, 0, 1), center=(x, y_dash - 0.05, z_dash + 0.013 * (x / half) ** 2 + 0.004)))
    if console:
        add("Interior", box((0, floor + 0.10, z_seat - 0.22), (0.19, 0.30, 1.05), 0.03))
        add("InteriorAccent", box((0, floor + 0.27, z_seat + 0.06), (0.15, 0.07, 0.30), 0.02))
        add("Chrome", tube([(0, floor + 0.24, z_seat - 0.30), (0, floor + 0.36, z_seat - 0.28)], [0.012, 0.007], 6))
        add("InteriorAccent", revolve([(0.0, -0.024), (0.018, -0.016), (0.024, 0.0), (0.018, 0.016), (0, 0.024)], 10, axis=(0, 1, 0), center=(0, floor + 0.38, z_seat - 0.28)))
    if rear is not None:
        for s in (-1, 1):
            prof = [(-0.42, 0.18), (-0.42, 0.31), (-0.36, 0.35), (-0.05, 0.31), (0.06, 0.62), (0.13, 0.78), (0.20, 0.78), (0.22, 0.6), (0.12, 0.18)]
            S = []
            for t, k in ((-0.27, 0.93), (-0.22, 1.0), (0, 1.02), (0.22, 1.0), (0.27, 0.93)):
                S.append([[s * 0.30 + t, floor + p[1] * (0.9 if k < 1 else 1.0) - 0.02, rear + p[0]] for p in prof])
            add("Interior" , loft(S, angle=50))
    add("Interior", box((0, floor - 0.01, (z_dash + (rear or z_seat)) / 2 + 0.15), (2 * half, 0.02, (rear or z_seat) - z_dash + 1.1), 0))


def tilt(a):
    return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
