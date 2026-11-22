import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import *

TAU = math.pi * 2
HC = Vector((0.0, 0.0, 1.42))
R = 0.44

ROOT = (0.013, 0.021, 0.085)
DARK = (0.026, 0.062, 0.215)
MID = (0.052, 0.160, 0.400)
LIGHT = (0.135, 0.375, 0.690)
TIP = (0.420, 0.820, 0.960)

GRAD = [(0.0, ROOT), (0.46, DARK), (0.74, MID), (0.90, LIGHT), (1.0, TIP)]
_HAIR = None


def hp(az, el, r=R):
    a, e = math.radians(az), math.radians(el)
    return HC + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * r


def grad_col(t, tint=1.0):
    t = max(0.0, min(1.0, t))
    for i in range(len(GRAD) - 1):
        t0, c0 = GRAD[i]
        t1, c1 = GRAD[i + 1]
        if t <= t1:
            k = (t - t0) / (t1 - t0 + 1e-9)
            k = k * k * (3 - 2 * k)
            c = lerp3(c0, c1, k)
            return (c[0] * tint, c[1] * tint, c[2] * tint)
    c = GRAD[-1][1]
    return (c[0] * tint, c[1] * tint, c[2] * tint)


def hair_mat(dark=False):
    global _HAIR
    if _HAIR is None:
        _HAIR = (mat_vcol("Hair", rough=0.27, sheen=0.50, spec=0.30, coat=0.10),
                 mat_vcol("HairDark", rough=0.31, sheen=0.40, spec=0.26, coat=0.08))
    return _HAIR[1 if dark else 0]


def lock(name, pts, ws, ts, col, sides=6, tcol=None, sub=1, tint=1.0, dark=False,
         samples=24):
    P = curve_pts(pts, samples)
    n = len(P)

    def rs(arr):
        out = []
        for i in range(n):
            u = i / (n - 1) * (len(arr) - 1)
            k = min(int(u), len(arr) - 2)
            f = u - k
            out.append(arr[k] * (1 - f) + arr[k + 1] * f)
        return out
    W = rs(ws)
    T = rs(ts)
    (v, f), _ = tube(P, T, W, sides=sides, up_hint=(0, 0, 1), cap=True)
    ob = add_obj(name, v, f, col)

    def cc(co, i):
        ring = min(i // sides, n - 1)
        t = ring / (n - 1)
        if tcol:
            t = tcol(t)
        return grad_col(t, tint)

    set_vcols(ob, cc)
    if sub:
        subsurf(ob, sub)
    assign(ob, hair_mat(dark))
    return ob


# ================================================================ skull cap
def build_cap(col):
    segs, rows = 84, 16
    rings = []
    for j in range(rows + 1):
        v = j / rows
        ring = []
        for s in range(segs):
            az = 360.0 * s / segs
            a = math.radians(az)
            elb = 34.0 * math.cos(a) - 3.0 * math.cos(2 * a) - 2.0
            el = lerp(elb, 90.0, v ** 0.90)
            vol = 0.024 * math.sin(math.pi * min(1.0, v * 1.08)) + 0.008
            p = hp(az, el, R * 1.005 + vol)
            p += Vector((math.sin(a), -math.cos(a), 0)) * (0.014 * math.sin(math.pi * v) ** 1.5)
            ring.append(p)
        rings.append(ring)
    v, f = bridge(rings, close_u=True, cap_start=False, cap_end=True)
    ob = add_obj("Hair_Cap", v, f, col)

    def cc(co, i):
        t = smoothstep(1.84, 1.30, co.z) * 0.34
        return grad_col(0.04 + t, 0.95)

    set_vcols(ob, cc)
    solidify(ob, 0.020, -1)
    subsurf(ob, 1)
    assign(ob, hair_mat())
    return ob


# ================================================================ fringe
FRINGE_TIPS = [(-86, -22), (-56, -10), (-26, -2), (4, 2),
               (34, -3), (62, -14), (88, -28)]
F_ROOT = 50.0
F_NOTCH = 17.0


def build_fringe(col):
    segs = 300
    NM = 12
    grid = []
    azs = [lerp(-86, 86, i / segs) for i in range(segs + 1)]
    tip_el = []
    for az in azs:
        val = None
        T = FRINGE_TIPS
        if az <= T[0][0]:
            val = T[0][1]
        elif az >= T[-1][0]:
            val = T[-1][1]
        else:
            for k in range(len(T) - 1):
                if T[k][0] <= az <= T[k + 1][0]:
                    f = (az - T[k][0]) / (T[k + 1][0] - T[k][0])
                    base = lerp(T[k][1], T[k + 1][1], 0.5 - 0.5 * math.cos(math.pi * f))
                    nz = math.sin(math.pi * f) ** 2.1
                    val = lerp(base, max(base, F_NOTCH - 4.0), nz)
                    break
        tip_el.append(val if val is not None else T[-1][1])
    for m in range(NM):
        t = m / (NM - 1)
        row = []
        for i, az in enumerate(azs):
            el = lerp(F_ROOT, tip_el[i], t ** 0.80)
            ridge = 0.0
            for (ta, te) in FRINGE_TIPS:
                ridge += 0.010 * math.exp(-((az - ta) / 10.0) ** 2)
            r = R * (1.030 + 0.026 * math.sin(math.pi * min(1.0, t * 1.15)) + ridge * (t ** 1.5))
            p = hp(az, el, r)
            if t > 0.86:
                p += Vector((0, -1, 0)) * (0.006 * (t - 0.86) / 0.14)
            row.append(p)
        grid.append(row)
    v, f = bridge(grid, close_u=False)
    ob = add_obj("Hair_Fringe", v, f, col)
    S = segs + 1

    def cc(co, i):
        ring = min(i // S, NM - 1)
        t = ring / (NM - 1)
        return grad_col(0.015 + 0.30 * t ** 1.2, 0.97)

    set_vcols(ob, cc)
    solidify(ob, 0.024, -1)
    subsurf(ob, 1)
    assign(ob, hair_mat())
    return ob


# ================================================================ side locks
def build_sides(col):
    obs = []
    for sgn in (-1, 1):
        L = "L" if sgn > 0 else "R"
        # inner face-framing lock
        pts = [hp(sgn * 80, 26, R * 1.015),
               hp(sgn * 88, 4, R * 1.055),
               Vector((sgn * 0.395, -0.190, 1.245)),
               Vector((sgn * 0.415, -0.225, 1.105)),
               Vector((sgn * 0.440, -0.190, 0.960)),
               Vector((sgn * 0.405, -0.215, 0.835)),
               Vector((sgn * 0.440, -0.255, 0.735)),
               Vector((sgn * 0.420, -0.245, 0.668))]
        ws = [0.052, 0.084, 0.104, 0.108, 0.098, 0.078, 0.046, 0.002]
        ts = [0.030, 0.038, 0.042, 0.040, 0.034, 0.026, 0.014, 0.002]
        obs.append(lock("SideFront_%s" % L, pts, ws, ts, col, sides=6,
                        tcol=lambda t: 0.04 + 0.96 * t ** 1.25, sub=1))

        # outer sweeping wave
        pts2 = [hp(sgn * 62, 36, R * 0.995),
                hp(sgn * 96, 12, R * 1.03),
                Vector((sgn * 0.455, 0.005, 1.275)),
                Vector((sgn * 0.500, -0.060, 1.130)),
                Vector((sgn * 0.472, -0.015, 0.965)),
                Vector((sgn * 0.515, -0.080, 0.830)),
                Vector((sgn * 0.480, -0.020, 0.700)),
                Vector((sgn * 0.512, -0.095, 0.625))]
        ws2 = [0.060, 0.090, 0.110, 0.116, 0.104, 0.080, 0.048, 0.002]
        ts2 = [0.038, 0.046, 0.052, 0.050, 0.042, 0.032, 0.018, 0.002]
        obs.append(lock("SideOuter_%s" % L, pts2, ws2, ts2, col, sides=6,
                        tcol=lambda t: 0.03 + 0.97 * t ** 1.3, sub=1, tint=0.97))
    return obs




def build_side_fill(col):
    """Curtain that hugs the skull at the sides and hangs, filling the hair mass."""
    obs = []
    for sgn in (-1, 1):
        NA, NU = 26, 24
        grid = []
        for j in range(NU + 1):
            u = j / NU
            row = []
            for i in range(NA):
                az = sgn * lerp(50.0, 120.0, i / (NA - 1))
                el = lerp(38.0, -34.0, min(1.0, u / 0.58))
                p = hp(az, el, R * 1.048)
                if u > 0.58:
                    t = (u - 0.58) / 0.42
                    out = Vector((p.x, p.y, 0.0))
                    out = out.normalized() if out.length > 1e-5 else Vector((sgn, 0, 0))
                    z = lerp(p.z, 0.700, t ** 0.92)
                    p = Vector((p.x, p.y, z)) + out * (0.022 * t)
                    p.x += 0.016 * math.sin(t * 3.4) * t
                row.append(p)
            grid.append(row)
        v, f = bridge(grid, close_u=False)
        ob = add_obj("SideFill_%s" % ("L" if sgn > 0 else "R"), v, f, col)

        def cc(co, i):
            t = smoothstep(1.60, 0.70, co.z)
            return grad_col(0.04 + 0.92 * t, 0.95)

        set_vcols(ob, cc)
        solidify(ob, 0.024, -1)
        subsurf(ob, 1)
        assign(ob, hair_mat())
        obs.append(ob)
    return obs


# ================================================================ back mass
BACK_SPEC = [(180, 0.60, 0.132), (166, 0.62, 0.130), (-166, 0.62, 0.130),
             (150, 0.58, 0.128), (-150, 0.58, 0.128),
             (134, 0.60, 0.126), (-134, 0.60, 0.126),
             (112, 0.62, 0.122), (-112, 0.62, 0.122),
             (90, 0.66, 0.118), (-90, 0.66, 0.118),
             (70, 0.72, 0.112), (-70, 0.72, 0.112)]


def back_strand(az, z_end, w, tint):
    """A lock that rides the skull from the crown then hangs down."""
    a = math.radians(az)
    els = [72, 50, 28, 6, -16, -34]
    pts = [hp(az, e, R * (1.030 + 0.010 * (1 - i / 5.0))) for i, e in enumerate(els)]
    last = pts[-1]
    out = Vector((last.x, last.y, 0.0))
    out = out.normalized() if out.length > 1e-5 else Vector((0, 1, 0))
    n_h = 6
    for k in range(1, n_h + 1):
        t = k / n_h
        z = lerp(last.z, z_end, t ** 0.92)
        drift = 0.030 * (t ** 0.8)
        wave = 0.020 * math.sin(t * 4.2 + a * 2.0) * t
        p = Vector((last.x, last.y, z)) + out * drift
        p.x += wave
        pts.append(p)
    ws = [w * 0.72, w * 0.92, w, w * 0.98, w * 0.92, w * 0.84,
          w * 0.74, w * 0.60, w * 0.44, w * 0.28, w * 0.12, 0.002]
    ts = [0.040, 0.046, 0.048, 0.046, 0.042, 0.038, 0.034, 0.028, 0.022, 0.016, 0.008, 0.002]
    return lock("BackLock_%d" % az, pts, ws, ts, col_ref[0], sides=6,
                tcol=lambda t: 0.06 + 0.94 * t ** 1.12, sub=1, tint=tint)


col_ref = [None]


def build_back(col):
    col_ref[0] = col
    obs = []
    obs = []
    for k, (az, z_end, w) in enumerate(BACK_SPEC):
        obs.append(back_strand(az, z_end, w, 0.93 + 0.05 * (k % 3)))
    return obs


# ================================================================ ahoge
def build_ahoge(col):
    pts = []
    for i in range(18):
        t = i / 17
        ang = math.radians(-80 + 480 * t)
        rad = 0.115 * (1 - t * 0.78)
        x = 0.010 + rad * math.sin(ang) * 0.95
        z = 1.900 + rad * math.cos(ang) + 0.115 * t
        y = 0.035 - 0.085 * t * math.sin(math.pi * min(1, t * 1.15))
        pts.append(Vector((x, y, z)))
    ws = [0.036 * (1 - i / 17) ** 0.75 + 0.004 for i in range(18)]
    ts = [0.028 * (1 - i / 17) ** 0.75 + 0.003 for i in range(18)]
    return lock("Ahoge", pts, ws, ts, col, sides=6, tcol=lambda t: 0.02 + 0.42 * t, sub=1, tint=0.92)


# ================================================================ fins
def build_fins(col):
    obs = []
    for sgn in (-1, 1):
        hinge = hp(sgn * 92, 2, R * 0.96)
        out = Vector((sgn, 0.0, 0.0))
        back = Vector((0.0, 1.0, 0.0))
        down = Vector((0.0, 0.0, -1.0))
        n = 16
        verts = [hinge]
        for i in range(n + 1):
            f = i / n
            ang = math.radians(lerp(-26, 88, f))
            lobe = 0.5 + 0.5 * math.cos(ang * 3.0 + 0.2)
            ln = lerp(0.17, 0.345, f) * (0.70 + 0.30 * lobe)
            dirv = (out * math.cos(ang) * 0.92 + down * math.sin(ang) * 0.95 + back * 0.16).normalized()
            p = hinge + dirv * ln
            p += back * (0.020 * math.sin(f * math.pi))
            verts.append(p)
        faces = [(0, i + 2, i + 1) for i in range(n)]
        ob = add_obj("FinEar_%s" % ("L" if sgn > 0 else "R"), verts, faces, col)

        def cc(co, i):
            d = (co - hinge).length
            return grad_col(0.00 + min(1.0, d / 0.40) * 0.62, 1.02)

        set_vcols(ob, cc)
        solidify(ob, 0.022, 0)
        bevel(ob, 0.005, 2)
        subsurf(ob, 1)
        assign(ob, hair_mat())
        obs.append(ob)
    return obs


# ================================================================ headband
def build_headband(col):
    obs = []
    N = 54
    ctrl = [hp(-88, 12, R * 1.094), hp(-66, 32, R * 1.096), hp(-34, 48, R * 1.098),
            hp(0, 54, R * 1.097), hp(34, 48, R * 1.098), hp(66, 32, R * 1.096),
            hp(88, 12, R * 1.094)]
    P = curve_pts(ctrl, N)
    rings = []
    for i, p in enumerate(P):
        tg = (P[min(N - 1, i + 1)] - P[max(0, i - 1)]).normalized()
        rad = (p - HC).normalized()
        side = tg.cross(rad).normalized()
        u = i / (N - 1)
        wdt = (0.044 + 0.010 * math.sin(math.pi * u)) * (0.55 + 0.45 * math.sin(math.pi * u) ** 0.35)
        ph = u * TAU * 17
        outer = 0.5 * wdt + 0.010 + 0.014 * math.cos(ph)
        inner = 0.5 * wdt
        rings.append([p + side * outer + rad * 0.012, p - side * inner + rad * 0.012])
    v, f = bridge(rings, close_u=False)
    ob = add_obj("Headband", v, f, col)
    solidify(ob, 0.012, 0)
    subsurf(ob, 1)
    assign(ob, mat_solid("Band_White", (0.955, 0.962, 0.995), rough=0.60, sheen=0.45))
    obs.append(ob)
    return obs


def bow_at(name, c, sgn, col, mat, scale=1.0):
    """Flat ribbon bow lying against the head surface."""
    from mathutils import Matrix
    n = (c - HC).normalized()
    t = Vector((0, 0, 1)).cross(n).normalized()
    b = n.cross(t).normalized()
    obs = []
    for lobe, ang in ((-1, -38), (1, 38)):
        R = Matrix.Rotation(math.radians(ang * sgn), 3, n)
        d = (R @ t)
        cc = c + d * 0.052 * scale + b * 0.030 * scale + n * 0.004
        R2 = Matrix((t, b, n))            # local -> world
        rot = Matrix.Rotation(math.radians(ang * sgn), 3, n) @ R2
        ob = ellipsoid(name + "_%d" % lobe, cc, (0.058 * scale, 0.030 * scale, 0.016 * scale),
                       rot=rot, collection=col, segs=24, rings=12, mat=mat)
        obs.append(ob)
        # tail
        tc = c + d * 0.040 * scale - b * (0.048 * scale)
        ob2 = ellipsoid(name + "_t%d" % lobe, tc, (0.030 * scale, 0.016 * scale, 0.012 * scale),
                        rot=rot, collection=col, segs=20, rings=10, mat=mat)
        obs.append(ob2)
    kn = ellipsoid(name + "_knot", c + n * 0.012, (0.024 * scale, 0.020 * scale, 0.016 * scale),
                   collection=col, segs=20, rings=12, mat=mat)
    obs.append(kn)
    return obs


def build_bows(col):
    obs = []
    m = mat_solid("Ribbon_Blue", (0.050, 0.180, 0.545), rough=0.34, sheen=0.45, coat=0.35)
    for sgn in (-1, 1):
        c = hp(sgn * 84, 10, R * 1.045)
        obs += bow_at("BowSide_%s" % ("L" if sgn > 0 else "R"), c, sgn, col, m, 1.5)
    return obs
