import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import *

TAU = math.pi * 2

# ------------------------------------------------------------------ palette
SKIN = (0.985, 0.785, 0.705)
SKIN_D = (0.90, 0.60, 0.55)
NAVY = (0.062, 0.085, 0.225)
NAVY2 = (0.095, 0.135, 0.320)
WHITE = (0.96, 0.965, 0.985)
WHITE_SH = (0.80, 0.85, 0.94)
HAIR_ROOT = (0.055, 0.085, 0.215)
HAIR_MID = (0.105, 0.245, 0.52)
HAIR_TIP = (0.42, 0.78, 0.95)
CYAN = (0.35, 0.72, 0.92)
BOW = (0.10, 0.28, 0.68)
RED = (0.55, 0.10, 0.16)

# ------------------------------------------------------------------ key dims
HEAD_Z = 1.42
HEAD_R = 0.435
CHIN = 0.985
WAIST = 0.815
HEM = 0.375
HIP = 0.74
SH_Z = 0.965          # shoulder height
SH_X = 0.185

C = {}


def build_body(col):
    # ---- head
    segs = 64
    rings = 72
    prof = []
    for i in range(rings + 1):
        s = i / rings                      # 0 chin -> 1 crown
        zz = -1 + 2 * s
        r = math.sqrt(max(0.0, 1 - zz * zz))
        # jaw taper below centre
        if zz < 0:
            r *= 1 - 0.235 * (abs(zz) ** 2.0)
        prof.append((r * HEAD_R, HEAD_Z + zz * HEAD_R * 0.98))
    verts, faces = revolve(prof, segs)
    head = add_obj("Head", verts, faces, col)

    def deform(co):
        x, y, z = co
        # slightly deeper skull at back, flatter face
        if y > 0:
            y *= 1.02
        else:
            y *= 0.97
        # cheek fullness on lower front
        f = smoothstep(0.0, -0.35, (z - HEAD_Z) / HEAD_R)
        y -= 0.012 * f
        # chin: pull the very bottom front slightly forward & down
        return (x * 1.030, y, z)

    shape_sphere(head, deform)
    subsurf(head, 1)
    assign(head, mat_solid("Skin", SKIN, rough=0.62, spec=0.35, subsurf=0.15))
    C['head'] = head

    # ---- neck
    v, f = revolve([(0.0, 0.90), (0.115, 0.93), (0.125, 0.98), (0.12, 1.02), (0.0, 1.04)], 24)
    neck = add_obj("Neck", v, f, col)
    subsurf(neck, 1)
    assign(neck, mat_solid("Skin2", SKIN, rough=0.62, spec=0.35))
    C['neck'] = neck

    # ---- torso (sleeveless dress body)
    tp = []
    for (r, z) in [(0.0, 0.70), (0.13, 0.735), (0.163, 0.79), (0.152, 0.845),
                   (0.168, 0.90), (0.185, 0.945), (0.175, 0.985), (0.13, 1.01), (0.0, 1.025)]:
        tp.append((r, z))
    v, f = revolve(tp, 48)
    torso = add_obj("Torso", v, f, col)

    def td(co):
        x, y, z = co
        return (x * 1.06, y * 0.80, z)
    shape_sphere(torso, td)
    subsurf(torso, 2)
    assign(torso, mat_solid("Dress_Navy", NAVY, rough=0.45, sheen=0.35))
    C['torso'] = torso

    # ---- skirt (pleated bell)
    sProf = []
    NS = 16
    for i in range(NS + 1):
        t = i / NS
        z = lerp(WAIST - 0.005, HEM, t)
        r = lerp(0.175, 0.430, t ** 0.72)
        sProf.append((r, z))

    def pleat(th, s, i):
        t = i / NS
        # 12 soft pleats, deeper towards hem
        w = 0.055 * math.sin(12 * th + 0.4) * (t ** 1.5)
        return (1 + w * 0.9, 0.0)

    v, f = revolve(sProf, 96, ang_fn=pleat)
    skirt = add_obj("Skirt", v, f, col)

    def sd(co):
        x, y, z = co
        # front hem lifted slightly, back fuller
        return (x, y * 1.04, z)
    shape_sphere(skirt, sd)
    subsurf(skirt, 1)
    solidify(skirt, 0.012, -1)
    assign(skirt, mat_solid("Skirt_Navy", NAVY2, rough=0.42, sheen=0.4))
    C['skirt'] = skirt

    # ---- legs
    for sgn in (-1, 1):
        x0 = sgn * 0.098
        lp = []
        for (z, r) in [(0.085, 0.082), (0.14, 0.074), (0.22, 0.070), (0.32, 0.076),
                       (0.42, 0.086), (0.52, 0.098), (0.66, 0.108), (0.76, 0.110)]:
            lp.append((r, z))
        v, f = revolve(lp, 32, cx=x0)
        leg = add_obj("Leg_%s" % ("L" if sgn > 0 else "R"), v, f, col)
        subsurf(leg, 2)
        assign(leg, mat_solid("LegSkin", SKIN, rough=0.6, spec=0.3))
        C['leg%d' % sgn] = leg

    # ---- arms
    for sgn in (-1, 1):
        sh = Vector((sgn * 0.200, -0.020, SH_Z))
        pts = [sh + Vector((sgn * 0.010, -0.004, 0.018)),
               sh + Vector((sgn * 0.045, -0.016, -0.070)),
               sh + Vector((sgn * 0.068, -0.032, -0.150)),
               sh + Vector((sgn * 0.078, -0.048, -0.225))]
        P = curve_pts(pts, 16)
        radii = [lerp(0.052, 0.042, i / 15) for i in range(16)]
        (v, f), _ = tube(P, radii, radii, sides=12, up_hint=(0, -1, 0))
        arm = add_obj("Arm_%s" % ("L" if sgn > 0 else "R"), v, f, col)
        subsurf(arm, 2)
        assign(arm, mat_solid("Sleeve", NAVY, rough=0.45, sheen=0.3))
        # hand
        hv = []
        hc = sh + Vector((sgn * 0.092, -0.075, -0.262))
        v, f = revolve([(0.0, -0.06), (0.03, -0.05), (0.05, -0.02), (0.052, 0.01), (0.03, 0.03), (0.0, 0.035)], 20,
                       cx=hc.x, cy=hc.y)
        hand = add_obj("Hand_%s" % ("L" if sgn > 0 else "R"), v, f, col)
        for vv in hand.data.vertices:
            vv.co.z += hc.z
        subsurf(hand, 2)
        assign(hand, mat_solid("HandSkin", SKIN, rough=0.6, spec=0.3))

    # ---- feet placeholder shoes
    for sgn in (-1, 1):
        x0 = sgn * 0.098
        v, f = revolve([(0.0, 0.0), (0.075, 0.005), (0.082, 0.045), (0.07, 0.085), (0.045, 0.10), (0.0, 0.105)], 24,
                       cx=x0)
        for vv in v:
            vv.y *= 1.5
            vv.y -= 0.03
        shoe = add_obj("Shoe_%s" % ("L" if sgn > 0 else "R"), v, f, col)
        subsurf(shoe, 2)
        assign(shoe, mat_solid("Shoe", (0.03, 0.04, 0.10), rough=0.28, coat=0.6))


# ------------------------------------------------------------------ face
FACE_AZ0, FACE_AZ1 = -62.0, 62.0
FACE_EL0, FACE_EL1 = -52.0, 44.0
_HPROF = None


def head_profile():
    global _HPROF
    if _HPROF is None:
        _HPROF = []
        rings = 72
        for i in range(rings + 1):
            s = i / rings
            zz = -1 + 2 * s
            r = math.sqrt(max(0.0, 1 - zz * zz))
            if zz < 0:
                r *= 1 - 0.235 * (abs(zz) ** 2.0)
            _HPROF.append((r * HEAD_R, HEAD_Z + zz * HEAD_R * 0.98))
    return _HPROF


def head_radius_at(z):
    P = head_profile()
    for i in range(len(P) - 1):
        if P[i][1] <= z <= P[i + 1][1]:
            f = (z - P[i][1]) / max(1e-6, P[i + 1][1] - P[i][1])
            return P[i][0] * (1 - f) + P[i + 1][0] * f
    return 0.0


def build_face_decal(col, tex_path):
    NAZ, NEL = 90, 76
    verts = []
    uvs = []
    for j in range(NEL):
        el = lerp(FACE_EL0, FACE_EL1, j / (NEL - 1))
        for i in range(NAZ):
            az = lerp(FACE_AZ0, FACE_AZ1, i / (NAZ - 1))
            a = math.radians(az)
            z = HEAD_Z + HEAD_R * 0.98 * math.sin(math.radians(el))
            r = head_radius_at(z)
            if r < 0.02:
                r = 0.02
            # replicate the head deform exactly, then float outward
            x = r * math.sin(a) * 1.030
            y = -r * math.cos(a) * 0.97
            f = smoothstep(0.0, -0.35, (z - HEAD_Z) / HEAD_R)
            y -= 0.012 * f
            p = Vector((x, y, z))
            n = Vector((x, y * 1.05, 0.0))
            if n.length > 1e-6:
                p += n.normalized() * 0.007
            verts.append(p)
            uvs.append(((az - FACE_AZ0) / (FACE_AZ1 - FACE_AZ0),
                        (el - FACE_EL0) / (FACE_EL1 - FACE_EL0)))
    faces = []
    for j in range(NEL - 1):
        for i in range(NAZ - 1):
            a = j * NAZ + i
            faces.append((a, a + 1, a + NAZ + 1, a + NAZ))
    ob = add_obj("Face_Decal", verts, faces, col, smooth=True, uvs=uvs)

    m = bpy.data.materials.new("Face_Mat")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path)
    img.colorspace_settings.name = 'sRGB'
    tex.image = img
    tex.extension = 'CLIP'
    tex.interpolation = 'Cubic'
    nt.links.new(tex.outputs['Color'], p.inputs['Base Color'])
    nt.links.new(tex.outputs['Alpha'], p.inputs['Alpha'])
    nt.links.new(p.outputs[0], out.inputs[0])
    p.inputs['Roughness'].default_value = 0.55
    p.inputs['Specular IOR Level'].default_value = 0.25
    for attr, val in (("surface_render_method", 'BLENDED'), ("blend_method", 'BLEND')):
        if hasattr(m, attr):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    if hasattr(m, "use_backface_culling"):
        m.use_backface_culling = False
    if hasattr(m, "use_transparent_shadow"):
        m.use_transparent_shadow = True
    ob.data.materials.append(m)
    return ob
