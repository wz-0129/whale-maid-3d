"""Mesh / material helper library for the chibi whale maid build."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

TAU = math.pi * 2


# ---------------------------------------------------------------- scene utils
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for d in list(c):
            c.remove(d)


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def V(*a):
    if len(a) == 1:
        return Vector(a[0])
    return Vector(a)


# ---------------------------------------------------------------- geometry
def add_obj(name, verts, faces, collection=None, smooth=True, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate(verbose=False)
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if uvs is not None:
        uvl = me.uv_layers.new(name="UVMap")
        for li, loop in enumerate(me.loops):
            uvl.data[li].uv = uvs[loop.vertex_index]
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


def bridge(rings, close_u=True, cap_start=False, cap_end=False, flip=False):
    """rings: list of list-of-Vector (equal length). Returns (verts, faces)."""
    verts = []
    idx = []
    for r in rings:
        idx.append(len(verts))
        verts.extend(r)
    n = len(rings[0])
    faces = []
    for i in range(len(rings) - 1):
        a, b = idx[i], idx[i + 1]
        m = n if close_u else n - 1
        for j in range(m):
            j2 = (j + 1) % n
            f = (a + j, a + j2, b + j2, b + j)
            faces.append(f[::-1] if flip else f)
    if cap_start:
        f = tuple(idx[0] + j for j in range(n))
        faces.append(f if flip else f[::-1])
    if cap_end:
        f = tuple(idx[-1] + j for j in range(n))
        faces.append(f[::-1] if flip else f)
    return verts, faces


def revolve(profile, segs=48, ang_fn=None, cx=0.0, cy=0.0, flip=False):
    """profile: [(r,z),...] bottom->top. ang_fn(theta,i)->(rmul, zadd)."""
    rings = []
    poles = []
    for i, (r, z) in enumerate(profile):
        if abs(r) < 1e-6:
            poles.append((len(rings), i))
            rings.append(None)
            continue
        ring = []
        for s in range(segs):
            th = TAU * s / segs
            rm, za = (1.0, 0.0)
            if ang_fn:
                rm, za = ang_fn(th, s, i)
            ring.append(Vector((cx + r * rm * math.cos(th), cy + r * rm * math.sin(th), z + za)))
        rings.append(ring)
    verts = []
    polys = []
    ringidx = []
    for r in rings:
        if r is None:
            ringidx.append(None)
            continue
        ringidx.append(len(verts))
        verts.extend(r)
    for i in range(len(rings) - 1):
        a, b = ringidx[i], ringidx[i + 1]
        if a is None and b is None:
            continue
        if a is None:  # bottom pole fan
            pv = len(verts)
            verts.append(Vector((cx, cy, profile[i][1])))
            ordr = range(segs)
            for s in ordr:
                s2 = (s + 1) % segs
                polys.append((pv, b + s2, b + s)[::-1] if flip else (pv, b + s, b + s2))
        elif b is None:  # top pole fan
            pv = len(verts)
            verts.append(Vector((cx, cy, profile[i + 1][1])))
            for s in range(segs):
                s2 = (s + 1) % segs
                polys.append((pv, a + s, a + s2)[::-1] if flip else (pv, a + s, a + s2))
        else:
            for s in range(segs):
                s2 = (s + 1) % segs
                polys.append((a + s, a + s2, b + s2, b + s)[::-1] if flip else (a + s, a + s2, b + s2, b + s))
    return verts, polys


def frames(path, up_hint=None):
    n = len(path)
    tg = []
    for i in range(n):
        if i == 0:
            t = path[1] - path[0]
        elif i == n - 1:
            t = path[-1] - path[-2]
        else:
            t = path[i + 1] - path[i - 1]
        if t.length < 1e-9:
            t = Vector((0, 0, 1))
        tg.append(t.normalized())
    up = Vector(up_hint) if up_hint is not None else Vector((0, 0, 1))
    if abs(tg[0].dot(up)) > 0.95:
        up = Vector((1, 0, 0)) if abs(tg[0].dot(Vector((1, 0, 0)))) < 0.95 else Vector((0, 1, 0))
    nm = (up - tg[0] * up.dot(tg[0])).normalized()
    norms = [nm]
    for i in range(1, n):
        pt, ct = tg[i - 1], tg[i]
        ax = pt.cross(ct)
        if ax.length < 1e-9:
            norms.append(norms[-1].copy())
        else:
            R = Matrix.Rotation(pt.angle(ct), 3, ax.normalized())
            norms.append((R @ norms[-1]).normalized())
    bins = [ct.cross(nm).normalized() for ct, nm in zip(tg, norms)]
    return tg, norms, bins


def tube(path, radii_a, radii_b=None, sides=8, up_hint=None, cap=True, phase=0.0,
         flat_axis=None, wobble=0.0):
    """Elliptical tube: radii_a along normal, radii_b along binormal."""
    if radii_b is None:
        radii_b = radii_a
    tg, nm, bn = frames(path, flat_axis or up_hint)
    rings = []
    for i, p in enumerate(path):
        ra, rb = radii_a[i], radii_b[i]
        ring = []
        for s in range(sides):
            th = TAU * s / sides + phase
            ring.append(p + nm[i] * (ra * math.cos(th)) + bn[i] * (rb * math.sin(th)))
        rings.append(ring)
    return bridge(rings, close_u=True, cap_start=cap, cap_end=cap), (tg, nm, bn)


# ---------------------------------------------------------------- deformers
def shape_sphere(ob, fn):
    me = ob.data
    for v in me.vertices:
        v.co = Vector(fn(v.co))
    me.update()


def subsurf(ob, levels=2):
    m = ob.modifiers.new("Subsurf", 'SUBSURF')
    m.levels = levels
    m.render_levels = levels
    return m


def solidify(ob, th, offset=-1.0):
    m = ob.modifiers.new("Solidify", 'SOLIDIFY')
    m.thickness = th
    m.offset = offset
    return m


def bevel(ob, w=0.01, seg=2):
    m = ob.modifiers.new("Bevel", 'BEVEL')
    m.width = w
    m.segments = seg
    m.limit_method = 'ANGLE'
    return m


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)


def smooth_all(ob):
    for p in ob.data.polygons:
        p.use_smooth = True


def set_vcols(ob, fn, name="Col"):
    """fn(co, i)->(r,g,b) linear. Creates POINT float color attribute."""
    me = ob.data
    ca = me.color_attributes.get(name)
    if ca is None:
        ca = me.color_attributes.new(name=name, type='FLOAT_COLOR', domain='POINT')
    for i, v in enumerate(me.vertices):
        c = fn(v.co, i)
        ca.data[i].color = (c[0], c[1], c[2], 1.0)
    me.color_attributes.active_color = ca
    return ca


def parent_to(ob, root):
    ob.parent = root
    ob.matrix_parent_inverse = root.matrix_world.inverted()


# ---------------------------------------------------------------- materials
def _principled(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def set_in(node, key, val):
    if key in node.inputs:
        node.inputs[key].default_value = val


def mat_solid(name, rgb, rough=0.55, sheen=0.0, spec=0.5, metal=0.0, subsurf=0.0,
              sss_radius=(0.3, 0.15, 0.1), emit=None, coat=0.0):
    m = _principled(name)
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    if p is None:
        p = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(p.outputs[0], out.inputs[0])
    set_in(p, "Base Color", (*rgb, 1.0))
    set_in(p, "Roughness", rough)
    set_in(p, "Metallic", metal)
    set_in(p, "Specular IOR Level", spec)
    set_in(p, "Sheen Weight", sheen)
    set_in(p, "Coat Weight", coat)
    if subsurf > 0:
        set_in(p, "Subsurface Weight", subsurf)
        set_in(p, "Subsurface Radius", sss_radius)
        set_in(p, "Subsurface Scale", 0.06)
    if emit is not None:
        set_in(p, "Emission Color", (*emit, 1.0))
        set_in(p, "Emission Strength", 1.0)
    return m


def mat_vcol(name, rough=0.45, sheen=0.3, spec=0.5, coat=0.0, attr="Col", boost=1.0):
    """Material whose base colour comes from vertex colour attribute."""
    m = _principled(name)
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    if p is None:
        p = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(p.outputs[0], out.inputs[0])
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = attr
    a.attribute_type = 'GEOMETRY'
    a.location = (-400, 200)
    if boost != 1.0:
        mul = nt.nodes.new("ShaderNodeMixRGB") if hasattr(bpy.types, "ShaderNodeMixRGB") else nt.nodes.new("ShaderNodeMix")
        mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1.0
        mul.inputs[2].default_value = (boost, boost, boost, 1)
        nt.links.new(a.outputs['Color'], mul.inputs[1])
        nt.links.new(mul.outputs[0], p.inputs['Base Color'])
    else:
        nt.links.new(a.outputs['Color'], p.inputs['Base Color'])
    set_in(p, "Roughness", rough)
    set_in(p, "Specular IOR Level", spec)
    set_in(p, "Sheen Weight", sheen)
    set_in(p, "Coat Weight", coat)
    return m


def mat_grad_z(name, stops, axis='Z', obj_space=True, rough=0.45, sheen=0.3):
    """Vertical gradient material. stops: [(t, (r,g,b)), ...] t in 0..1."""
    m = _principled(name)
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs['Object'] if obj_space else tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    while len(cr.elements) > 1:
        cr.elements.remove(cr.elements[-1])
    cr.elements[0].position = stops[0][0]
    cr.elements[0].color = (*stops[0][1], 1)
    for t, c in stops[1:]:
        e = cr.elements.new(t)
        e.color = (*c, 1)
    nt.links.new(sep.outputs[axis], ramp.inputs[0])
    nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    set_in(p, "Roughness", rough)
    set_in(p, "Sheen Weight", sheen)
    return m


def assign(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(c1, c2, t):
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-9)))
    return t * t * (3 - 2 * t)


def catmull(pts, n):
    """Sample a Catmull-Rom spline through pts, returning n points."""
    P = [Vector(p) for p in pts]
    P = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    out = []
    segs = len(P) - 3
    for i in range(n):
        u = i / (n - 1) * segs
        k = min(int(u), segs - 1)
        t = u - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        t2, t3 = t * t, t * t * t
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                          (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return out


def curve_pts(pts, n=40):
    return catmull(pts, n)


def ruffle_band(path, width, amp, freq, seg_u=60, seg_v=4, wave_tangent=0.0,
                dir_fn=None, curl=0.0):
    """A frilled cloth band following `path` (list of points). Returns verts,faces.
    dir_fn(i) -> unit vector the width extends along (default: outward from path tangent)."""
    P = curve_pts(path, seg_u)
    tg = []
    for i in range(len(P)):
        if i == 0:
            t = P[1] - P[0]
        elif i == len(P) - 1:
            t = P[-1] - P[-2]
        else:
            t = P[i + 1] - P[i - 1]
        tg.append(t.normalized())
    rings = []
    for i, p in enumerate(P):
        u = i / (len(P) - 1)
        d = dir_fn(i, u) if dir_fn else Vector((0, 0, 1))
        d = d.normalized()
        side = tg[i].cross(d).normalized()
        w = width * (1.0 + curl * math.sin(math.pi * u))
        wave = math.sin(u * TAU * freq) * amp
        ring = []
        for j in range(seg_v + 1):
            v = j / seg_v
            off = d * (v * w)
            off += side * (wave * (v ** 1.6))
            off += tg[i] * (wave_tangent * (v ** 1.6))
            # slight ripple along width
            ring.append(p + off)
        rings.append(ring)
    return bridge(rings, close_u=False)


def ribbon_strip(path, left_fn, right_fn, seg_u=60):
    P = curve_pts(path, seg_u)
    rings = []
    for i, p in enumerate(P):
        u = i / (len(P) - 1)
        rings.append([left_fn(p, u), right_fn(p, u)])
    return bridge(rings, close_u=False)


def ellipsoid(name, center, axes, rot=None, collection=None, segs=32, rings=20, mat=None):
    """Scaled UV sphere. axes=(ax,ay,az) half-sizes, rot=mathutils rotation matrix."""
    from mathutils import Matrix
    prof = []
    for i in range(rings + 1):
        t = i / rings
        ang = math.pi * (0.5 - t)
        prof.append((math.cos(ang) * axes[0], math.sin(ang) * axes[2]))
    v, f = revolve([(max(1e-5, r), z) for r, z in prof], segs)
    R = rot if rot is not None else Matrix.Identity(3)
    out = []
    for p in v:
        q = Vector((p.x * (axes[1] / max(1e-6, axes[0])), p.y * (axes[1] / max(1e-6, axes[0])), p.z))
        out.append(Vector(center) + R @ Vector((p.x, p.y * (axes[1] / max(1e-6, axes[0])), p.z)))
    ob = add_obj(name, out, f, collection)
    if mat:
        assign(ob, mat)
    return ob
