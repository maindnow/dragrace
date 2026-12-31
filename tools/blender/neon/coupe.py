"""Shared build plan for two-door coupes: a car file holds curves, outlines and its own lamps, this file cuts the panels."""
from .std import *

O = Outline


class Coupe(Std):
    # front: BAND = dark lamp/grille slot, LENS = headlight lens, AIR = lower intake per front bumper, FOG = corner opening
    BAND = None; LENS = None; AIR = (); FOG = None; band_z = -1.9; lens_cut = (-1.9, .5); band_d = .07
    yb = .52; zb_f = -1.45; mark = None                     # top edge of the front bumper, its rear end, side marker (z, y)
    hood_x = (.66, .05); hood_z = (-.80, .17); hood_n = 0.  # bonnet half width, rear edge z0 + k x^2, front edge offset
    # rear: PANEL = tail panel, TL = tail lenses, PN = plate recess, DIF = lower opening per rear bumper
    PANEL = None; panel_mat = "Gloss"; TL = (); PN = None; DIF = (); br = (.60, 1.60); trunk = (.66, 1.6, .85)
    GL = dict(); za = zb = None; zbw = staticmethod(lambda y: .6 + 0 * y); cup_ = (.50, .75); cup_s = (.16, .045); cupm = "Paint"
    CAP = None; STRIP = None                                # fuel door, rubbing strip (z0, z1, y, half height)

    def design(s, sh):
        b, X, Y, Z = s.body, s.X, s.Y, s.Z
        if s.stock:
            s.glass(sh, **s.GL)
        if s.F:
            if s.LENS is not None:
                s.recess(sh, lambda p: smax(s.LENS(X(p), Y(p)), Z(p) - s.lens_cut[0] - s.lens_cut[1] * (Y(p) - .6), .012), "lens", "HeadlightGlass", .002)
            if s.BAND is not None:
                s.mouth(sh, s.BAND, s.band_z, s.band_d, name="grille", wallm="Gloss")
            s.mouth(sh, s.AIR[s.nf], s.band_z, .08, name="low")
            if s.FOG is not None:
                s.mouth(sh, s.FOG, s.band_z + .15, .05, "Underbody", name="fog")
            if s.STRIP and s.nf == 0:
                s.recess(sh, lambda p: smax(np.abs(Y(p) - s.STRIP[2]) - s.STRIP[3], Z(p) - s.zf + s.Ra + .03, .004), "bF_strip", "Trim", -.010, "Trim", node=s.nF)
            s.panel(sh, lambda p: smax(Y(p) - s.yb, Z(p) - s.zb_f, .01), "bF_", s.nF, floor=True)
            if s.nf == 0 and s.mark:
                z, y = s.mark
                s.recess(sh, s.sd(O([(z - .055, y - .014), (z + .055, y - .014), (z + .055, y + .014), (z - .055, y + .014)], .008)), "bF_mk", "SignalEmit", -.004, "SignalEmit", ("bF_paint",), node=s.nF)
        if s.H:
            z0, k = s.hood_z
            s.bonnet_cuts(sh)
            zc = b.ws[0] + b.ws[3] * .1
            if s.nh == 1:
                y = b.cowl(0.)
                bk = O([(-.4, y + .012), (.30, y + .012), (.29, y + .066), (-.4, y + .070)], .008)
                s.recess(sh, lambda p: smax(bk(X(p), Y(p)), smax(z0 - .075 - Z(p), Z(p) - z0 - .005, .001), .001), "h_open", "Grille", .05, "Trim", ("h_paint",), node=s.nH, dir=(0, 0, -1))
            zn = float(b.nose(.62)) + s.hood_n
            g = lambda p: smax(smax(X(p) - s.hood_x[0] - s.hood_x[1] * step(Z(p), -2.0, -.9), Z(p) - z0 - k * X(p) ** 2, .02), smax(-(Z(p) - zn - b.nosebow(X(p))), .5 - Y(p), .001), .02)
            s.panel(sh, g, "h_", s.nH)
            if s.stock:
                s.cowl(sh, z0, k, .62)
        if s.Rr:
            y0, z0 = s.br
            if s.PN is not None:
                s.tailhole(sh, s.PN, z0 + .3, .016, "Trim", "Paint", "plate", ("paint",))
            s.tailhole(sh, s.DIF[s.nr], z0 + .3, .05, "Underbody" if not s.nr else "Carbon")
            if s.STRIP and s.nr == 0:
                s.recess(sh, lambda p: smax(np.abs(Y(p) - s.STRIP[2]) - s.STRIP[3], s.zr + s.Ra + .03 - Z(p), .004), "bR_strip", "Trim", -.010, "Trim", node=s.nR)
            s.panel(sh, lambda p: smax(Y(p) - y0, z0 - Z(p), .002), "bR_", s.nR, floor=True)
        if s.stock:
            zt = float(b.tail(.7)) - .35
            if s.PANEL is not None:
                s.recess(sh, s.fr(s.PANEL, zt, False), "tailpanel", s.panel_mat, .010, "Gloss", dir=(0, 0, -1))
            for i, o in enumerate(s.TL):
                s.recess(sh, s.fr(o, zt, False), f"tl{i}", "TailGlass", .002, "Gloss", ("tailpanel", "paint"), dir=(0, 0, -1))
            x, z, y = s.trunk
            sh.gap(lambda p: smax(smax(X(p) - x, z - .1 * X(p) ** 2 - Z(p), .03), y - Y(p), .02), .0045, ("paint",), where=lambda q: q[:, 2] > z - .2)
            if s.STRIP:
                a, c, y, h = s.STRIP
                s.recess(sh, s.sd(O([(a, y - h), (c, y - h), (c, y + h), (a, y + h)], .004)), "strip", "Trim", -.010, "Trim")
            s.doorset(sh, s.za, s.zb, s.zbw, s.cup_, .22, s.cup_s, s.cupm)
            if s.CAP:
                z, y, r = s.CAP
                sh.gap(s.sd(O([(z - r, y - r), (z + r, y - r), (z + r, y + r), (z - r, y + r)], .03)), .003)
        s.more(sh)

    def bonnet_cuts(s, sh):
        pass

    def more(s, sh):
        pass

    # swap parts: F1/F2/R1/H1 = modified bodies, the rest are sizes
    F1 = F2 = R1 = H1 = None
    MIRROR = ((.95, .95, -.40), (.18, .115, .12), (.79, .90, -.45), .10); mirror_m = "Paint"
    HANDLE = None; handle_m = "Paint"; WIPE = ([(.52, -.72), (-.03, -.76)], (-81, -84), (.50, .46)); wipe_m = "Trim"
    lat = ("mesh", .045, .003); split1 = (.120, .042, "Trim"); split2 = (.108, .075, "Carbon"); CANARDS = ()
    SKIRT = (.130, .045, .070, "Gloss"); LIP = (2.2, 2.35, .06, .75); lip_zero = None; FLARE = (.035, .080)
    WING = (1.2, 1.5, .24, .55, .10); WING3 = (1.32, 1.56, .36, .44, .24); wing_m = ("Gloss", "Gloss")
    band_in_bumper = False; band_lat = ("bars", .030, .0045)

    def hood2(s):
        pass

    def extras(s):
        k, S = s.k, s.surf
        box_ = (0, .80, .10, .60)
        k.add("part_bumperF_0", "Trim", lattice(S, s.AIR[0], box_, .035, *s.lat))
        if s.BAND is not None:
            for n in range(3 if s.band_in_bumper else 1):
                k.add(f"part_bumperF_{n}" if s.band_in_bumper else "body", "Trim", lattice(S, s.BAND, (0, .9, .40, .80), .030, *s.band_lat))
        s.wipers(*s.WIPE, s.wipe_m)
        c, sz, arm, yaw = s.MIRROR
        k.put("body", mirror_unit(c, *sz, arm_to=arm, yaw=yaw, body=s.mirror_m))
        if s.HANDLE:
            k.add("body", s.handle_m, handle(S, *s.HANDLE))
        z1 = s.zb_f + .22
        s.front(1, s.F1, [("Trim", s.AIR[1], box_, .03, *s.lat)], s.split1, z1=z1)
        s.front(2, s.F2, [("Trim", s.AIR[2], box_, .02, "mesh", .06, .0028)], s.split2, s.CANARDS, z1=z1)
        s.rear(s.R1, s.br[0] + .35, s.br[1] - .27)
        zh = s.body.ws[0] + .2
        s.hood(1, s.H1, zh); s.hood(2, s.body, zh)
        s.hood2()
        y, o, h, m = s.SKIRT
        k.add("part_skirt_1", m, blade(S, s.zf + s.Ra + .01, s.zr - s.Ra - .01, y, o, up_h=h, flick=.025))
        z0, z1, h, half = s.LIP
        edge = lambda x: z1 - .09 * (x / half) ** 2
        if s.lip_zero:
            k.add("part_spoiler_0", "Paint", decklip(S, z0 + .05, edge, s.lip_zero, half - .02, over=.02), sym=False)
        else:
            k.add("part_spoiler_0", None, None)
        k.add("part_spoiler_1", "Paint", decklip(S, z0, edge, h, half, over=.04), sym=False)
        for n, (y, span, ch, fx, ph), at in ((2, s.WING, 7), (3, s.WING3, 11)):
            k.put(f"part_spoiler_{n}", gt_wing(S, z1 - .12, y, span, ch, foot_x=fx, foot_z=z1 - .13, plate_h=ph, attack=at, mat=s.wing_m[n - 2], stand="Gloss"), sym=False)
        s.arches(*s.FLARE, .12)


def bodies(Shape, y0=.20, y1=.36, f1=.045, f2=.080, r1=.040, cowl=(.065, .30, .40), z=(-2.0, -1.15, -.88, -.855)):
    """the usual set of modified bodies: lip bumper, show bumper, rear apron, cowl hood"""
    def nose(a, b):
        return lambda s, x, y, zz: -a * (1 - step(y, y0, b))
    F1 = type("F1", (Shape,), {"extra_nose": nose(f1, y1)})
    F2 = type("F2", (Shape,), {"extra_nose": nose(f2, y1 + .06)})
    R1 = type("R1", (Shape,), {"extra_tail": lambda s, x, y, zz: r1 * (1 - step(y, .30, .47))})
    H1 = type("H1", (Shape,), {"extra_top": lambda s, x, y, zz: Shape.extra_top(s, x, y, zz) + cowl[0] * step(zz, z[0], z[1]) * (1 - step(zz, z[2], z[3])) * (1 - step(x, cowl[1], cowl[2]))})
    return F1(), F2(), R1(), H1()
