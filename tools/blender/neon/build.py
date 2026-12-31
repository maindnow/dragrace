"""Turns a Body into a finished asset: panels, lamps, interior, swap parts, AO, export."""
import sys, time
import numpy as np
from . import finish, interior
from .car import *
from .car import Region as R_
from .parts import *
from .field import polygonise, grad, Sheet, Outline, ellipse, smax, smin, step, Curve, ridge, bump


class Kit:
    """collects geometry; right-half pieces are mirrored at the end so both sides are identical"""

    def __init__(self):
        self.half, self.full = Asset(), Asset()

    def add(self, node, mat, m, sym=True):
        (self.half if sym else self.full).add(node, mat, m)

    def put(self, node, d, sym=True):
        for k, m in d.items():
            for q in (m if isinstance(m, list) else [m]):
                self.add(node, k, q, sym)

    def finish(self, limit):
        self.half.merged(); self.full.merged()
        hs = {n: {k: l[0] for k, l in ms.items()} for n, ms in self.half.nodes.items()}
        fs = {n: {k: l[0] for k, l in ms.items()} for n, ms in self.full.nodes.items()}
        e = 0.00035
        ERR = {"Paint": (1.0, .20), "PaintSecondary": (1.0, .2), "Gloss": (1.2, .15), "Glass": (1.0, .2), "GlassDark": (1.2, .15), "Carbon": (1.2, .15), "TailGlass": (.7, .3), "HeadlightGlass": (.7, .3), "Chrome": (1.0, .08),
               "Interior": (3.0, .03), "InteriorAccent": (3.0, .03), "Underbody": (3.0, .02), "Grille": (1.6, .03), "Trim": (1.4, .06)}
        while True:
            A = Asset()
            for src, sym in ((hs, True), (fs, False)):
                for n, ms in src.items():
                    A.nodes.setdefault(n, {})
                    for k, m in ms.items():
                        w, nw = ERR.get(k, (1.0, .08))
                        r = simplify(m, error=e * w, nweight=nw * (0.00035 / e) ** 0.4)
                        A.add(n, k, both(r) if sym else r)
            A.merged()
            if A.tris() <= limit:
                break
            e *= 1.18 if A.tris() < 1.3 * limit else 1.45
        print(f"  simplify error {e*1000:.2f} mm -> {A.tris()} tris")
        A.empties, A.extras = self.full.empties, self.full.extras
        return A


class Builder:
    """override field parameters on `body`, and the hooks panels() / lamps() / extras()
    track: wheel centre from the middle (front, rear); wide: extra for the wide body. Checked by tests/render/poke.mjs"""
    id = "car"; wb = 2.6; R = 0.33; Ra = 0.375; track = (0.75, 0.75); wide = (0.045, 0.045); tyre = 0.235; xin = 0.47
    seat_z = 0.18; dash = (-0.42, 0.92); rear_seat = 0.95; limit = 88000; floor = 0.20
    h = 0.012; bbox = ((-0.03, 0.08, -2.7), (1.1, 1.5, 2.7))
    wells = True
    plate_f = None  # height of the front number plate on the stock bumper

    def __init__(s, fast=False):
        s.zf, s.zr = -s.wb / 2, s.wb / 2
        s.k = Kit()
        s.fast = fast
        if fast:
            s.h = 0.02
        s.reg = {
            "paint": R_("Paint"), "neg": R_("Paint", drop=True), "floor": R_("Underbody"), "sill": R_("Trim"),
            "arch": R_("Paint", drop=True, lip=lambda v, n: np.stack([-0.032 * (v[:, 1] > s.body.rocker(v[:, 2]) + 0.004), 0 * v[:, 0], 0 * v[:, 0]], 1)),
            "gap": R_("Underbody", 0.012, wall="Underbody"), "glass": R_("Glass", 0.004, wall="Trim"), "frit": R_("GlassDark", 0.004, wall="Trim"),
            "seal": R_("Trim", -0.001, wall="Trim"), "pillar": R_("Gloss", 0.002, wall="Trim"), "void": R_("Paint", drop=True),
        }

    # ── helpers for panels() ──
    def arch(s, zc, extra=0.0):
        return lambda p: smax(np.hypot(p[:, 2] - zc, p[:, 1] - s.R) - s.Ra - extra, s.xin - np.abs(p[:, 0]), 0.001)

    def base_cuts(s, sh):
        b = s.body
        sh.cut(lambda p: p[:, 1] - b.rocker(p[:, 2]) - 0.014, "floor", ["paint"])
        if b.sill:
            sh.cut(lambda p: p[:, 1] - b.rocker(p[:, 2]) - b.sill_h(p[:, 2]), "sill", ["paint"])
        # edge loops on the creases, so that they stay crisp in the mesh
        if b.crease[1]:
            for o in (-.006, 0, .006):
                sh.line(lambda p: p[:, 1] - b.waist(p[:, 2]) - b.crease[0] - o, ("paint",))
        if b.bonnet[2]:
            z0, zw = float(b.ends()[0]), b.ws[0]
            for o in (-.006, 0, .006):
                sh.line(lambda p: np.where(p[:, 2] < zw, p[:, 0] - (b.bonnet[0] + (b.bonnet[1] - b.bonnet[0]) * np.clip((p[:, 2] - z0) / (zw - z0), 0, 1)) - o, 1.0) + 10 * (p[:, 1] < .5), ("paint",))
        if b.shelf[2]:
            for q, front in ((b.shelf[0], True), (b.shelf[1], False)):
                for o in (-.006, 0, .006):
                    sh.line(lambda p: np.where((p[:, 2] < 0) == front, p[:, 1] - q - o, 1.0), ("paint",))
        if b.ledge:
            for o in (-.014, -.0075, -.001):
                sh.line(lambda p: np.where(p[:, 2] > 0, p[:, 1] - b.ledge[0] - o, 1.0), ("paint",))
        for zc, yc, R, *_ in b.flares:
            sh.line(lambda p: np.hypot(p[:, 2] - zc, p[:, 1] - yc) - R - .015, ("paint",))
        for zc in (s.zf, s.zr):
            sh.cut(s.arch(zc), "arch", ["paint", "floor", "sill"])

    def glazing(s, sh, g, frit=0.03, name="glass", seal=0.011):
        if seal:
            sh.cut(off(g, -seal), "seal", ["paint"])
            sh.cut(g, name if not frit else "frit", ["seal"])
        else:
            sh.cut(g, name if not frit else "frit", ["paint"])
        if frit:
            sh.cut(off(g, frit), name, ["frit"])

    def recess(s, sh, g, name, mat, depth, wall="Trim", only=("paint",), node=None, dir=None, where=None, **kw):
        if "paint" in only:
            only = (*only, "sill")
        sh.cut(g, name, list(only), where)
        s.reg[name] = R_(mat, depth, dir, wall, node, **kw)

    def sheet(s, body=None, lo=None, hi=None):
        return Sheet(body or s.body, lo or s.bbox[0], hi or s.bbox[1], s.h)

    def raw_surf(s, body=None):
        v, t = polygonise(body or s.body, (-1.12, 0.08, s.bbox[0][2]), s.bbox[1], 0.02, lips=2.2)
        return Surf([Mesh(v, t, grad(body or s.body, v))])

    # ── recurring panels ──
    X = staticmethod(lambda p: np.abs(p[:, 0])); Y = staticmethod(lambda p: p[:, 1]); Z = staticmethod(lambda p: p[:, 2])

    def fr(s, o, z, front=True):
        """outline o(x,y) projected from the front (or rear), valid ahead of (behind) plane z"""
        return lambda p: smax(o(np.abs(p[:, 0]), p[:, 1]), (p[:, 2] - z) * (1 if front else -1), .001)

    def sd(s, o, x=.5):
        """outline o(z,y) projected from the side"""
        return lambda p: smax(o(p[:, 2], p[:, 1]), x - np.abs(p[:, 0]), .001)

    def tp(s, o, y=.6):
        """outline o(x,z) projected from above"""
        return lambda p: smax(o(np.abs(p[:, 0]), p[:, 2]), y - p[:, 1], .001)

    def panel(s, sh, g, pre, node, mat="Paint", w=.0045, floor=False, depth=.012, where=None):
        """separate panel with its own shut line: labels <pre>gap, <pre>paint, <pre>floor"""
        if pre == "bR_":
            s.reflectors(sh, node)
        sh.gap(g, w, name=pre + "gap", where=where)
        sh.cut(g, pre + "paint", ["paint"], where=where)
        s.reg[pre + "gap"] = R_("Underbody", depth, wall="Underbody", node=node)
        s.reg[pre + "paint"] = R_(mat, node=node)
        if floor:
            sh.cut(lambda p: smax(g(p), p[:, 1] - s.body.rocker(p[:, 2]) - .014, .001), pre + "floor", ["floor"])
            s.reg[pre + "floor"] = R_("Underbody", node=node)
            sh.cut(g, pre + "sill", ["sill"], where=where)
            s.reg[pre + "sill"] = R_("Trim", node=node)

    refl = (.54, .68); ex = None; ex_both = True

    def reflectors(s, sh, node):
        if s.refl:
            b = s.body
            y = float(b.rocker(b.tail(.5))) + b.valance[1] + .030
            a, c = s.refl
            s.recess(sh, s.fr(Outline([(a, y - .011), (c, y - .011), (c, y + .011), (a, y + .011)], .008), b.tail(.5) - .4, False), "bR_refl", "TailGlass", -.003, "Trim", node=node, dir=None)

    def slots(s, z):
        """cut-outs of the rear valance round the exhaust tips s.ex = (x, y, r)"""
        x, y, r = s.ex
        w = r + .020
        o = Outline([(x - w, .05), (x + w, .05), (x + w, y + w), (x - w, y + w)], r * .75)
        return lambda p: smax(o(np.abs(p[:, 0]) if s.ex_both else p[:, 0], p[:, 1]), z - p[:, 2], .001)

    def door(s, sh, za, zb, dlo, zb_win, ybot=.225, frame=.030, r=.03, name="gap"):
        b = s.body
        ybot = max(ybot, float(b.rocker(0.0)) + b.sill + .010)
        low = lambda p: smax(smax(za(p[:, 1]) - p[:, 2], p[:, 2] - zb(p[:, 1]), r), smax(ybot - p[:, 1], p[:, 1] - b.belt(p[:, 2]) - .02, .002), r)
        g = low if dlo is None else (lambda p: smin(low(p), smax(off(dlo, -frame)(p), p[:, 2] - zb_win(p[:, 1]), .01), .004))
        sh.gap(g, .0045, where=lambda q: q[:, 0] > .4, name=name)

    def cowl(s, sh, zc, k, xh=.68):
        """black plenum panel between the bonnet edge z = zc + k x^2 and the windscreen"""
        z0, _, _, bow = s.body.ws
        g = lambda p: smax(smax(zc + k * p[:, 0] ** 2 + .0045 - p[:, 2], p[:, 2] - z0 - bow * p[:, 0] ** 2 - .05, .001), np.abs(p[:, 0]) - xh, .015)
        s.recess(sh, g, "cowl", "Trim", .004, "Trim", where=lambda q: (q[:, 1] > .6) & (q[:, 2] < z0 + .3))

    def cup(s, sh, z, y, L=.17, h=.05, mat="Paint", depth=.014, only=("paint",)):
        o = Outline([(z - L / 2, y - h / 2), (z + L / 2, y - h / 2), (z + L / 2, y + h / 2), (z - L / 2, y + h / 2)], h * .42)
        s.recess(sh, s.sd(o), "cup", mat, depth, mat, only)

    def empties(s, hl, tl, plate_, ex):
        """marker nodes: hl/tl = (x,y), plate_ = (x,y,z), ex = (x,y,z) of the right tip"""
        S, k = s.surf, s.k.full
        for sx, n in ((-1, "L"), (1, "R")):
            k.empty(f"headlight_{n}", (sx * hl[0], hl[1], float(S.end([hl[0]], [hl[1]])[0]) - .01))
            k.empty(f"taillight_{n}", (sx * tl[0], tl[1], float(S.end([tl[0]], [tl[1]], front=False)[0]) + .01))
            k.empty(f"exhaust_{n}", (sx * ex[0], ex[1], ex[2]))
        k.empty("plate_R", plate_)

    def front_z(s, x, y, S=None):
        return float((S or s.surf).end([x], [y])[0])

    def rear_z(s, x, y, S=None):
        return float((S or s.surf).end([x], [y], front=False)[0])

    def bucket(s, label, depth, mat="Gloss", rim="Chrome", dir=(0, 0, 1), sheet=None):
        """closed lamp housing behind a lens label"""
        from .mesh import boundary_edges
        sh = sheet or s.sh
        q = sh.is_(label)
        if dir is None:  # square to the bodywork, for lenses that wrap round a corner
            from .car import smooth_normals
            d = -smooth_normals(sh.t[q], sh.normals(), 60) * depth
        else:
            d = np.asarray(dir, float) * depth
        m = Mesh(sh.v + d, sh.t[q], sh.n).compact()
        s.k.add("body", mat, simplify(m.normals(), error=.002))
        s.k.add("body", rim, wall(sh.v, sh.v + d, boundary_edges(sh.t[q])))

    def lay_front_plate(s):
        if s.plate_f:
            z = min(s.front_z(x, s.plate_f + q) for x in (0, .16) for q in (-.035, .035)) - .004
            for k, m in plate((0, 0, 0), 0, .34, .075).items():
                s.k.add("part_bumperF_0", k, m.transform(np.diag([-1.0, 1.0, -1.0]), (0, s.plate_f, z)), sym=False)

    # ── main ──
    def panels(s, sh, var):
        raise NotImplementedError

    def lamps(s):
        pass

    def extras(s):
        pass

    def variant(s, slot, n, body, prefix, lo, hi):
        """re-mesh one region with a modified body and emit its panels as swap part"""
        sh = s.sheet(body, lo, hi)
        s.base_cuts(sh)
        s.panels(sh, {slot: n})
        node = f"part_{slot}_{n}"
        only = [x for x in sh.names if x.startswith(prefix)]
        for nd, mat, m in assemble(sh, s.reg, node, only):
            s.k.add(node, mat, m)
        return sh

    def build(s):
        t = time.time()
        b = s.body
        s.surf = s.raw_surf()
        sh = s.sheet()
        s.base_cuts(sh)
        s.panels(sh, {})
        s.sh = sh
        for nd, mat, m in assemble(sh, s.reg, "body"):
            s.k.add(nd, mat, m)
        print(f"  shell {time.time()-t:.1f}s, {len(sh.t)} faces")
        if s.wells:
            lx = lambda z, y: fill(s.surf.side(z, y)) - 0.031
            for zc in (s.zf, s.zr):
                s.k.add("body", "Underbody", wheel_well(zc, s.R, s.Ra, s.xin, 0, s.body.rocker(zc) + 0.012, lx))
        s.lining(sh)
        s.lamps()
        s.cabin()
        s.extras()
        s.lay_front_plate()
        for w, sx, z in (("FL", -1, s.zf), ("FR", 1, s.zf), ("RL", -1, s.zr), ("RR", 1, s.zr)):
            s.k.full.empty(f"wheel_{w}", (sx * s.track[z > 0], s.R, z), {"radius": s.R, "width": s.tyre})
        s.k.full.empty("driver_head", (-0.36, b.roof(s.seat_z) - 0.20, s.seat_z + 0.22))
        for slot, n in finish.SLOTS.items():
            for i in range(n):
                s.k.half.nodes.setdefault(f"part_{slot}_{i}", {})
        s.k.full.extras["part_wide_1"] = {"trackOffset": s.wide[0], "trackOffsetRear": s.wide[1], "tireScale": 1.2}
        return s

    lining_z = None

    def lining(s, sh):
        """headliner, pillars and door cards: inner skin of the painted cabin panels"""
        z0, z1 = s.lining_z or (s.dash[0] - 0.55, (s.rear_seat or s.seat_z) + 0.75)
        c = sh.v[sh.t].mean(1)
        lab = np.isin(np.array(sh.names)[sh.lab], ["paint", "seal", "pillar", "gap", "door", "frit"])
        m = lab & (c[:, 2] > z0) & (c[:, 2] < z1) & (c[:, 1] > 0.32) & ~((c[:, 1] < s.dash[1] - 0.05) & (np.hypot(c[:, 2] - s.zr, c[:, 1] - s.R) < s.Ra + 0.05))
        q = Mesh(sh.v - sh.n * 0.03, sh.t[m], sh.n).compact()
        q.v[:, 0] = np.maximum(q.v[:, 0], 0)
        s.k.add("body", "Interior", simplify(q.flip(), error=0.004, nweight=0.02))

    def cabin(s):
        half = float(s.body.cabw(np.array([s.dash[0]]))[0]) - 0.055
        interior.cabin(lambda k, m: s.k.add("body", k, m, sym=False), s.dash[0], s.dash[1], half, s.seat_z, s.floor, rear=s.rear_seat)

    def export(s, raw=False):
        A = s.k.finish(s.limit)
        print({n: A.tris(n) for n in A.nodes})
        if raw:
            A.write(f"{finish.SCRATCH}/raw/{s.id}.glb")
            return
        finish.bake_ao(A, finish.wheel_proxies(A))
        finish.export(A, s.id, {"copyright": "NEON 402 original design; seat and steering wheel adapted from 'Car Concept' (Eric Chadwick / DGG, Khronos, CC-BY 4.0)", "extras": {"carId": s.id}})


def main(cls):
    a = sys.argv[1:]
    b = cls("fast" in a).build()
    b.export("raw" in a or "fast" in a)
