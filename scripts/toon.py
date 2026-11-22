"""Convert every material in the file to a cel-shaded (Shader to RGB) equivalent."""
import bpy
from mathutils import Vector


def _out(nt):
    for n in nt.nodes:
        if n.type == 'OUTPUT_MATERIAL':
            return n
    return nt.nodes.new("ShaderNodeOutputMaterial")


def _base_source(nt, p):
    """Returns (socket or None, value) feeding Base Color."""
    if p.inputs['Base Color'].is_linked:
        return p.inputs['Base Color'].links[0].from_socket, None
    return None, tuple(p.inputs['Base Color'].default_value)


def toonify_mat(m, lit=1.0, shade=0.62, highlight=1.14, hl_pos=0.92):
    if m.get("__toon"):
        return
    if not m.use_nodes:
        m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    if p is None:
        for n in nt.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                p = n
                break
    if p is None:
        return
    src, val = _base_source(nt, p)
    rough = p.inputs['Roughness'].default_value if 'Roughness' in p.inputs else 0.5
    alpha_src = None
    if p.inputs['Alpha'].is_linked:
        alpha_src = p.inputs['Alpha'].links[0].from_socket

    for n in list(nt.nodes):
        if n.type in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'):
            continue
        if n.type == 'TEX_IMAGE':
            continue
        if n.type == 'ATTRIBUTE':
            continue
    # rebuild
    out = _out(nt)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.30
    cr.elements[0].color = (shade, shade, shade, 1)
    e2 = cr.elements.new(hl_pos)
    e2.color = (lit, lit, lit, 1)
    if highlight > 1.0:
        e3 = cr.elements.new(hl_pos + 0.055)
        e3.color = (highlight, highlight, highlight, 1)
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs['Color'], ramp.inputs[0])

    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0
    nt.links.new(ramp.outputs['Color'], mul.inputs[1])
    if src is not None:
        nt.links.new(src, mul.inputs[2])
    else:
        mul.inputs[2].default_value = (*val[:3], 1)

    emis = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mul.outputs[0], emis.inputs['Color'])
    emis.inputs['Strength'].default_value = 1.0
    nt.links.new(emis.outputs[0], out.inputs['Surface'])
    if alpha_src is not None:
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(alpha_src, mix.inputs[0])
        nt.links.new(transp.outputs[0], mix.inputs[1])
        nt.links.new(emis.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
    m["__toon"] = 1
    m.blend_method = 'BLEND' if alpha_src is not None else m.blend_method


def toonify_all(lit=1.0, shade=0.52, highlight=1.16):
    for m in bpy.data.materials:
        if "Face_Mat" in m.name:
            continue
        toonify_mat(m, lit, shade, highlight)
    fm = bpy.data.materials.get("Face_Mat")
    if fm:
        toonify_face(fm)


def toonify_face(m):
    nt = m.node_tree
    out = _out(nt)
    tex = None
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE':
            tex = n
    if tex is None:
        return
    p = nt.nodes.get("Principled BSDF")
    msh = nt.nodes.new("ShaderNodeMixShader")
    emis = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tex.outputs['Color'], emis.inputs['Color'])
    emis.inputs['Strength'].default_value = 1.0
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(tex.outputs['Alpha'], msh.inputs[0])
    nt.links.new(transp.outputs[0], msh.inputs[1])
    nt.links.new(emis.outputs[0], msh.inputs[2])
    nt.links.new(msh.outputs[0], out.inputs['Surface'])
    m.blend_method = 'BLEND'
    if hasattr(m, 'surface_render_method'):
        m.surface_render_method = 'BLENDED'
    m["__toon"] = 1


def setup_toon_lights(col):
    for ob in list(bpy.data.objects):
        if ob.type == 'LIGHT':
            bpy.data.objects.remove(ob, do_unlink=True)
    specs = [("SunKey", 'SUN', 3.2, (-0.55, -0.75, 0.9), (1.0, 0.98, 0.95), 0.09),
             ("SunFill", 'SUN', 0.9, (0.8, -0.5, 0.35), (0.78, 0.87, 1.0), 0.5),
             ("SunRim", 'SUN', 1.6, (0.25, 0.9, 0.45), (0.80, 0.92, 1.0), 0.2)]
    for name, kind, energy, d, color, angle in specs:
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        ld.color = color
        if hasattr(ld, "angle"):
            ld.angle = angle
        ob = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(ob)
        dv = Vector(d).normalized()
        ob.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
