"""Dress, accessories, tail and shoes for the chibi whale maid."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
from lib import *

TAU = math.pi * 2

NAVY = (0.058, 0.080, 0.215)
NAVY2 = (0.088, 0.125, 0.300)
WHITE = (0.955, 0.960, 0.985)
WHITE2 = (0.975, 0.975, 0.995)
SKIN = (0.985, 0.785, 0.705)

WAIST = 0.815
HEM = 0.375
SKR0, SKR1 = 0.175, 0.430


def skirt_r(z):
    t = max(0.0, min(1.0, (WAIST - z) / (WAIST - HEM)))
    return lerp(SKR0, SKR1, t ** 0.72)


def torso_r(z):
    # matches char.build_body torso profile (before the x1.06 / y0.80 deform)
    pts = [(0.70, 0.0), (0.735, 0.13), (0.79, 0.163), (0.845, 0.152),
           (0.90, 0.168), (0.945, 0.185), (0.985, 0.175), (1.01, 0.13), (1.025, 0.0)]
    if z <= pts[0][0]:
        return pts[0][1]
    for i in range(len(pts) - 1):
        if pts[i][0] <= z <= pts[i + 1][0]:
            f = (z - pts[i][0]) / max(1e-6, pts[i + 1][0] - pts[i][0])
            return lerp(pts[i][1], pts[i + 1][1], f)
    return 0.0


def body_pt(a, z, off=0.008):
    """Point on the clothed body surface at azimuth a (rad), height z, pushed out by off."""
    if z >= WAIST + 0.004:
        r = torso_r(z) + off
        return Vector((r * 1.06 * math.sin(a), -r * 0.80 * math.cos(a), z))
    r = skirt_r(z) + off
    return Vector((r * math.sin(a), -r * 1.04 * math.cos(a), z))


def body_r(z):
    if z >= WAIST - 0.02:
        return torso_r(z)
    if z >= WAIST - 0.30:
        k = smoothstep(WAIST - 0.02, WAIST - 0.10, z)
        return lerp(skirt_r(z), skirt_r(WAIST - 0.02), k * 0.0) if False else skirt_r(z)
    return skirt_r(z)


MATS = {}


def mats():
    if MATS:
        return MATS
    MATS['navy'] = mat_solid("D_NAVY", NAVY, rough=0.42, sheen=0.45)
    MATS['navy2'] = mat_solid("D_NAVY2", NAVY2, rough=0.40, sheen=0.45)
    MATS['white'] = mat_solid("D_WHITE", WHITE, rough=0.62, sheen=0.55)
    MATS['white2'] = mat_solid("D_WHITE2", WHITE2, rough=0.58, sheen=0.60)
    MATS['skin'] = mat_solid("D_SKIN", SKIN, rough=0.60, spec=0.30)
    MATS['shoe'] = mat_solid("D_SHOE", (0.030, 0.042, 0.115), rough=0.26, coat=0.55, spec=0.5)
    MATS['sole'] = mat_solid("D_SOLE", (0.014, 0.018, 0.040), rough=0.45)
    MATS['metal'] = mat_solid("D_METAL", (0.85, 0.82, 0.62), rough=0.25, metal=0.9)
    return MATS



def bow_lobe(name, origin, d, length, thick, height, col, mat, curl=0.0):
    """Flared ribbon lobe: a cone swept along d (thin in Y, tall in Z)."""
    d = Vector(d).normalized()
    ts = [0.0, 0.22, 0.48, 0.74, 0.92, 1.0]
    pts = []
    for t in ts:
        p = Vector(origin) + d * (length * t)
        p.z += curl * (t ** 1.6)
        pts.append(p)
    ra = [thick * 0.35, thick * 0.75, thick * 0.95, thick, thick * 0.85, thick * 0.20]
    rb = [height * 0.10, height * 0.42, height * 0.74, height * 0.96, height * 0.90, height * 0.10]
    (v, f), _ = tube(pts, ra, rb, sides=10, up_hint=(0, 1, 0))
    ob = add_obj(name, v, f, col)
    subsurf(ob, 1)
    assign(ob, mat)
    return ob


def ribbon_tail(name, origin, d, length, wide, thick, col, mat, curl=0.0):
    d = Vector(d).normalized()
    ts = [0.0, 0.25, 0.55, 0.8, 1.0]
    pts = [Vector(origin) + d * (length * t) + Vector((0, 0, -curl * t * t)) for t in ts]
    ra = [thick, thick * 0.95, thick * 0.85, thick * 0.6, thick * 0.15]
    rb = [wide * 0.55, wide * 1.0, wide * 0.95, wide * 0.75, wide * 0.35]
    (v, f), _ = tube(pts, ra, rb, sides=8, up_hint=(0, 1, 0))
    ob = add_obj(name, v, f, col)
    subsurf(ob, 1)
    assign(ob, mat)
    return ob


# ---------------------------------------------------------------- collar
def build_collar(col):
    M = mats()
    prof = [(0.100, 0.992), (0.128, 0.998), (0.162, 0.988), (0.176, 0.972),
            (0.168, 0.964), (0.132, 0.968), (0.102, 0.978)]

    def ang(th, s, i):
        # dip the front, lift the back
        c = math.cos(th)
        return (1.0 + 0.06 * max(0.0, -c), -0.016 * max(0.0, c) - 0.010 * (-c) ** 2)
    v, f = revolve(prof, 64, ang_fn=ang)
    ob = add_obj("Collar", v, f, col)
    for vv in ob.data.vertices:
        vv.co.y *= 0.92
    solidify(ob, 0.010, 0)
    subsurf(ob, 1)
    assign(ob, M['white'])
    # scalloped edge ruffle
    path = []
    for i in range(41):
        th = TAU * i / 40
        c = math.cos(th)
        r = 0.176 * (1.0 + 0.06 * max(0.0, -c))
        path.append(Vector((r * math.sin(th), -r * math.cos(th) * 0.92,
                            0.976 - 0.016 * max(0.0, c) - 0.010 * (-c) ** 2)))
    v, f = ruffle_band(path, 0.020, 0.008, 30, seg_u=200, seg_v=2,
                       dir_fn=lambda i, u: Vector((0, 0, -1)))
    ob = add_obj("Collar_Frill", v, f, col)
    solidify(ob, 0.005, 0)
    subsurf(ob, 1)
    assign(ob, M['white2'])
    return ob


def build_neck_bow(col):
    M = mats()
    nb = mat_solid("NeckBow", (0.048, 0.135, 0.42), rough=0.34, sheen=0.5, coat=0.3)
    c = Vector((0, -0.170, 0.948))
    obs = []
    for sgn in (-1, 1):
        obs.append(bow_lobe("NeckBow_l%d" % sgn, c + Vector((sgn * 0.008, 0.004, 0)),
                            Vector((sgn, -0.10, 0.30)), 0.082, 0.013, 0.046, col, nb, curl=0.010))
        obs.append(ribbon_tail("NeckBow_t%d" % sgn, c + Vector((sgn * 0.012, -0.002, -0.006)),
                               Vector((sgn * 0.35, -0.10, -1.0)), 0.062, 0.030, 0.008, col, nb))
    obs.append(ellipsoid("NeckBow_knot", c + Vector((0, -0.010, 0)), (0.019, 0.016, 0.018),
                         collection=col, mat=nb))
    return obs


# ---------------------------------------------------------------- bodice trim
def build_bodice(col):
    M = mats()
    obs = []
    # white placket down the chest
    rings = []
    for j in range(16):
        z = lerp(0.945, 0.795, j / 15)
        r = torso_r(z) * 1.02 + 0.004
        w = 0.038 * (0.75 + 0.25 * math.sin(math.pi * j / 15))
        pts = []
        for i in range(7):
            u = -1 + 2 * i / 6
            a = u * 0.16
            pts.append(Vector((r * math.sin(a) * 1.06, -r * math.cos(a) * 0.80 - 0.004, z)))
        rings.append(pts)
    v, f = bridge(rings, close_u=False)
    ob = add_obj("Placket", v, f, col)
    solidify(ob, 0.006, 0)
    subsurf(ob, 1)
    assign(ob, M['white'])
    obs.append(ob)
    # buttons
    for k, z in enumerate((0.918, 0.878, 0.838)):
        r = torso_r(z) * 0.80 + 0.012
        ob = ellipsoid("Button_%d" % k, Vector((0, -r, z)), (0.011, 0.008, 0.011),
                       collection=col, mat=M['navy'])
        obs.append(ob)
    # waist sash
    rings = []
    for j in range(7):
        z = lerp(0.845, 0.775, j / 6)
        r = skirt_r(z) * 1.015 + 0.004
        ring = []
        for i in range(64):
            th = TAU * i / 64
            ring.append(Vector((r * math.sin(th), -r * math.cos(th) * 1.02, z)))
        rings.append(ring)
    v, f = bridge(rings, close_u=True)
    ob = add_obj("Sash", v, f, col)
    solidify(ob, 0.008, 0)
    subsurf(ob, 1)
    assign(ob, M['navy'])
    obs.append(ob)
    # sleeve cuffs
    for sgn in (-1, 1):
        ob = ellipsoid("Cuff_%d" % sgn, Vector((sgn * 0.286, -0.088, 0.742)),
                       (0.052, 0.052, 0.030), collection=col, mat=M['white'])
        obs.append(ob)
    # puff sleeves
    for sgn in (-1, 1):
        rot = Matrix.Rotation(math.radians(-14 * sgn), 3, 'Y')
        ob = ellipsoid("Puff_%d" % sgn, Vector((sgn * 0.212, -0.014, 0.942)),
                       (0.088, 0.082, 0.080), rot=rot, collection=col, mat=M['navy'])
        obs.append(ob)
    return obs


# ---------------------------------------------------------------- apron
def build_apron(col):
    M = mats()
    NAZ, NZ = 44, 34
    z_top, z_bot = 0.968, 0.555
    rings = []
    for j in range(NZ + 1):
        t = j / NZ
        z = lerp(z_top, z_bot, t)
        span = 0.68 if z > WAIST else 0.99
        ring = []
        for i in range(NAZ):
            u = -1 + 2 * i / (NAZ - 1)
            a = math.radians(u * 52.0 * span)
            ring.append(body_pt(a, z, 0.016))
        rings.append(ring)
    v, f = bridge(rings, close_u=False)
    ob = add_obj("Apron", v, f, col)
    solidify(ob, 0.006, 0)
    subsurf(ob, 1)
    assign(ob, M['white'])
    return ob


def _apron_border():
    pts = []
    NZ = 18
    for j in range(NZ + 1):
        z = lerp(0.968, 0.555, j / NZ)
        span = 0.68 if z > WAIST else 0.99
        pts.append(body_pt(math.radians(-52.0 * span), z, 0.020))
    for i in range(1, 17):
        u = -1 + 2 * i / 16
        pts.append(body_pt(math.radians(u * 52.0 * 0.99), 0.555, 0.020))
    for j in range(NZ + 1):
        z = lerp(0.555, 0.968, j / NZ)
        span = 0.68 if z > WAIST else 0.99
        pts.append(body_pt(math.radians(52.0 * span), z, 0.020))
    return pts


def build_apron_frill(col):
    M = mats()
    path = _apron_border()
    v, f = ruffle_band(path, 0.030, 0.010, 46, seg_u=420, seg_v=3,
                       dir_fn=lambda i, u: Vector((0, -0.30, -1.0)).normalized())
    ob = add_obj("Apron_Frill", v, f, col)
    solidify(ob, 0.005, 0)
    subsurf(ob, 1)
    assign(ob, M['white2'])
    return ob


def build_hem_frill(col):
    M = mats()
    path = []
    for i in range(97):
        th = TAU * i / 96
        r = skirt_r(HEM) + 0.004
        path.append(Vector((r * math.sin(th) * 1.02, -r * math.cos(th) * 1.06, HEM + 0.004)))
    v, f = ruffle_band(path, 0.052, 0.014, 60, seg_u=420, seg_v=3,
                       dir_fn=lambda i, u: Vector((0, 0, -1.0)))
    ob = add_obj("Hem_Frill", v, f, col)
    solidify(ob, 0.006, 0)
    subsurf(ob, 1)
    assign(ob, M['white2'])
    return ob


def build_back_bow(col):
    M = mats()
    c = Vector((0, 0.225, 0.800))
    obs = []
    for sgn in (-1, 1):
        obs.append(bow_lobe("BackBow_l%d" % sgn, c + Vector((sgn * 0.008, 0.004, 0.004)),
                            Vector((sgn, 0.12, 0.14)), 0.235, 0.030, 0.120, col, M['white'],
                            curl=0.030))
        obs.append(ribbon_tail("BackBow_t%d" % sgn, c + Vector((sgn * 0.020, 0.010, -0.010)),
                               Vector((sgn * 0.42, 0.10, -1.0)), 0.235, 0.062, 0.016, col,
                               M['white'], curl=0.02))
    obs.append(ellipsoid("BackBow_knot", c + Vector((0, -0.012, 0)), (0.046, 0.040, 0.042),
                         collection=col, mat=M['white']))
    return obs


# ---------------------------------------------------------------- socks & shoes
def build_socks(col):
    M = mats()
    obs = []
    for sgn in (-1, 1):
        rings = []
        for j in range(14):
            z = lerp(0.095, 0.315, j / 13)
            t = j / 13
            r = lerp(0.086, 0.083, t) + 0.006
            ring = []
            for i in range(28):
                a = TAU * i / 28
                ring.append(Vector((sgn * 0.098 + r * math.sin(a), r * math.cos(a) * 0.98, z)))
            rings.append(ring)
        v, f = bridge(rings, close_u=True, cap_start=True)
        ob = add_obj("Sock_%d" % sgn, v, f, col)
        subsurf(ob, 1)
        assign(ob, M['white'])
        obs.append(ob)
        # frilly cuff
        path = []
        for i in range(49):
            a = TAU * i / 48
            path.append(Vector((sgn * 0.098 + 0.090 * math.sin(a), 0.090 * math.cos(a) * 0.98, 0.315)))
        v, f = ruffle_band(path, 0.026, 0.010, 22, seg_u=200, seg_v=2,
                           dir_fn=lambda i, u: Vector((0, 0, 1)))
        ob = add_obj("SockFrill_%d" % sgn, v, f, col)
        solidify(ob, 0.004, 0)
        subsurf(ob, 1)
        assign(ob, M['white2'])
        obs.append(ob)
    return obs


def build_shoes(col):
    M = mats()
    obs = []
    for sgn in (-1, 1):
        x0 = sgn * 0.098
        rings = []
        NS = 22
        for i in range(NS + 1):
            t = i / NS
            # along the foot, heel(-) to toe(+)
            y = lerp(0.132, -0.190, t)   # +Y = heel/back, -Y = toe/front
            wf = math.sin(math.pi * min(1.0, 0.10 + t * 0.92)) ** 0.55
            w = lerp(0.072, 0.090, wf)
            hgt = lerp(0.112, 0.050, smoothstep(0.45, 1.0, t)) * (0.70 + 0.30 * wf)
            ring = []
            for k in range(20):
                a = TAU * k / 20
                x = math.cos(a) * w
                zz = math.sin(a) * hgt
                if zz < 0:
                    zz *= 0.16
                ring.append(Vector((x0 + x, y, 0.030 + zz + hgt * 0.55)))
            rings.append(ring)
        v, f = bridge(rings, close_u=True, cap_start=True, cap_end=True)
        ob = add_obj("Shoe_%d" % sgn, v, f, col)
        subsurf(ob, 1)
        assign(ob, M['shoe'])
        obs.append(ob)
        # sole
        rings = []
        for i in range(NS + 1):
            t = i / NS
            y = lerp(0.136, -0.193, t)
            wf = math.sin(math.pi * min(1.0, 0.10 + t * 0.92)) ** 0.55
            w = lerp(0.074, 0.092, wf)
            ring = []
            for k in range(16):
                a = TAU * k / 16
                ring.append(Vector((x0 + math.cos(a) * w * 1.03, y, 0.020 + math.sin(a) * 0.016)))
            rings.append(ring)
        v, f = bridge(rings, close_u=True, cap_start=True, cap_end=True)
        ob = add_obj("Sole_%d" % sgn, v, f, col)
        subsurf(ob, 1)
        assign(ob, M['sole'])
        obs.append(ob)
        # ankle strap
        rings = []
        for i in range(17):
            a = TAU * i / 16 * 0.5 + math.pi * 0.0
            pass
        strap = []
        for i in range(17):
            t = i / 16
            ang = math.pi * (0.15 + 0.70 * t)
            strap.append(Vector((x0 + 0.082 * math.cos(ang), lerp(0.020, -0.052, t),
                                 0.070 + 0.058 * math.sin(ang))))
        v, f = ruffle_band(strap, 0.014, 0.0, 1, seg_u=40, seg_v=2,
                           dir_fn=lambda i, u: Vector((0, 1, 0)))
        ob = add_obj("Strap_%d" % sgn, v, f, col)
        solidify(ob, 0.008, 0)
        subsurf(ob, 1)
        assign(ob, M['shoe'])
        obs.append(ob)
        # buckle
        ob = ellipsoid("Buckle_%d" % sgn, Vector((x0 + 0.032, -0.040, 0.108)),
                       (0.016, 0.008, 0.012), collection=col, mat=M['metal'])
        obs.append(ob)
    return obs


# ---------------------------------------------------------------- whale tail
def build_tail(col):
    M = mats()
    spine = [Vector((0.02, 0.290, 0.440)),
             Vector((0.10, 0.400, 0.440)),
             Vector((0.21, 0.480, 0.475)),
             Vector((0.31, 0.525, 0.545)),
             Vector((0.38, 0.550, 0.630)),
             Vector((0.42, 0.560, 0.680))]
    P = curve_pts(spine, 40)
    radii = []
    for i in range(len(P)):
        t = i / (len(P) - 1)
        radii.append(lerp(0.100, 0.038, t ** 0.72))
    (v, f), (tg, nm, bn) = tube(P, radii, [r * 1.10 for r in radii], sides=16, up_hint=(0, 0, 1))
    ob = add_obj("Tail", v, f, col)

    M2 = mat_vcol("TailSkin", rough=0.38, sheen=0.35, spec=0.35)
    idx = [0.0] * len(v)
    for i in range(len(v)):
        ring = min(i // 16, len(P) - 1)
        idx[i] = ring / (len(P) - 1)

    def cc(co, i):
        t = max(0.0, min(1.0, (co.z - 0.36) / 0.44))
        base = lerp3((0.105, 0.165, 0.390), (0.48, 0.66, 0.880), smoothstep(0.0, 1.0, t))
        return base

    set_vcols(ob, cc)
    subsurf(ob, 2)
    assign(ob, M2)

    # fluke: two wide flat lobes
    tip = P[-1]
    for sgn in (-1, 1):
        d = Vector((0.82 * sgn, 0.30, 0.50)).normalized()
        ts = [0.0, 0.25, 0.5, 0.75, 0.92, 1.0]
        pts = [tip + d * (0.235 * t) + Vector((0, 0, 0.030 * t * t)) for t in ts]
        ra = [0.018, 0.017, 0.015, 0.012, 0.008, 0.002]
        rb = [0.038, 0.082, 0.108, 0.106, 0.080, 0.010]
        (vv, ff), _ = tube(pts, ra, rb, sides=8, up_hint=(0, 0, 1))
        ob = add_obj("Fluke_%d" % sgn, vv, ff, col)

        def cc2(co, i):
            t = max(0.0, min(1.0, (co.z - 0.70) / 0.34))
            return lerp3((0.13, 0.20, 0.46), (0.44, 0.62, 0.88), smoothstep(0.0, 1.0, t))

        set_vcols(ob, cc2)
        subsurf(ob, 1)
        assign(ob, M2)
    return ob


def build_all(col):
    obs = []
    obs += [build_collar(col), build_hem_frill(col), build_apron(col),
            build_apron_frill(col)]
    obs += build_neck_bow(col)
    obs += build_bodice(col)
    obs += build_back_bow(col)
    obs.append(build_tail(col))
    obs += build_whale_charm(col)
    obs += build_socks(col)
    obs += build_shoes(col)
    return obs


# ---------------------------------------------------------------- whale charm
def build_whale_charm(col):
    M = mats()
    wm = mat_solid("Charm_Whale", (0.055, 0.085, 0.230), rough=0.34, sheen=0.4, coat=0.35)
    z = 0.665
    a = math.radians(-9.0)
    base = body_pt(a, z, 0.026)
    yaw = math.radians(-8)
    rot = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(math.radians(6), 3, 'Y')
    obs = []
    obs.append(ellipsoid("Whale_body", base, (0.036, 0.014, 0.024), rot=rot, collection=col, mat=wm))
    obs.append(ellipsoid("Whale_head", base + rot @ Vector((-0.024, 0.0, 0.002)), (0.020, 0.013, 0.019),
                         rot=rot, collection=col, mat=wm))
    # fluke fan at the tail
    tip = base + rot @ Vector((0.040, 0.0, 0.004))
    for sgn in (-1, 1):
        verts = [tip]
        n = 8
        for i in range(n + 1):
            fr = i / n
            d = rot @ Vector((0.030, 0.010, 0.030 * fr * sgn + 0.006 * sgn)).normalized()
            verts.append(tip + d * (0.010 + 0.016 * fr))
        faces = [(0, i + 1, i + 2) for i in range(n)]
        ob = add_obj("Whale_fluke%d" % sgn, verts, faces, col)
        solidify(ob, 0.004, 0)
        subsurf(ob, 1)
        assign(ob, wm)
        obs.append(ob)
    # eye
    obs.append(ellipsoid("Whale_eye", base + rot @ Vector((-0.030, -0.012, 0.006)),
                         (0.005, 0.004, 0.005), collection=col,
                         mat=mat_solid("Charm_White", (0.95, 0.96, 0.98), rough=0.4)))
    return obs
