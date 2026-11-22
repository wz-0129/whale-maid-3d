import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import *


def setup_world(top=(0.55, 0.66, 0.82), bottom=(0.24, 0.27, 0.36), strength=0.14, top2=None):
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*bottom, 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs[0])


def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA')
    d.energy = energy
    d.size = size
    d.color = color
    if hasattr(d, "shape"):
        d.shape = 'DISK'
    ob = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    dvec = Vector(target) - Vector(loc)
    ob.rotation_euler = dvec.to_track_quat('-Z', 'Y').to_euler()
    return ob


def setup_lights(col):
    setup_world()
    lights = {}
    lights['key'] = add_area("Key", (-2.4, -3.2, 3.4), (0, 0, 1.25), 100, 3.0, (1.0, 0.97, 0.93))
    lights['fill'] = add_area("Fill", (3.2, -2.4, 1.4), (0, 0, 1.1), 26, 3.5, (0.80, 0.88, 1.0))
    lights['rim'] = add_area("Rim", (1.2, 3.4, 2.6), (0, 0, 1.3), 80, 2.6, (0.72, 0.86, 1.0))
    lights['rim2'] = add_area("Rim2", (-2.6, 2.6, 1.8), (0, 0, 1.1), 34, 2.2, (0.80, 0.90, 1.0))
    lights['bounce'] = add_area("Bounce", (0, -1.6, -0.6), (0, 0, 0.6), 22, 3.0, (1.0, 0.95, 0.92))
    return lights


def cam_ortho(name, loc, rot=(math.pi / 2, 0, 0), scale=2.0):
    d = bpy.data.cameras.new(name)
    d.type = 'ORTHO'
    d.ortho_scale = scale
    ob = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def cam_persp(name, loc, target, lens=85):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    ob = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    dvec = Vector(target) - Vector(loc)
    ob.rotation_euler = dvec.to_track_quat('-Z', 'Y').to_euler()
    return ob


def setup_cams(col):
    c = {}
    c['front'] = cam_ortho("CAM_front", (0, -6, 0.95), (math.pi / 2, 0, 0), 2.05)
    c['side'] = cam_ortho("CAM_side", (6, 0, 0.95), (math.pi / 2, 0, math.pi / 2), 2.05)
    c['back'] = cam_ortho("CAM_back", (0, 6, 0.95), (math.pi / 2, 0, math.pi), 2.05)
    c['q'] = cam_persp("CAM_hero", (-1.85, -2.55, 1.35), (0, 0, 0.98), 72)
    c['face'] = cam_persp("CAM_face", (-0.40, -1.62, 1.58), (0.0, 0, 1.43), 52)
    for k, v in c.items():
        if v.name not in col.objects:
            for cc in v.users_collection:
                cc.objects.unlink(v)
            col.objects.link(v)
    return c


def setup_render(res=(700, 900), samples=64, transparent=True):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    for attr, val in (("use_raytracing", True), ("use_fast_gi", True)):
        if hasattr(sc.eevee, attr):
            try:
                setattr(sc.eevee, attr, val)
            except Exception:
                pass
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [
        l.name for l in bpy.types.ColorManagedViewSettings.bl_rna.properties['look'].enum_items] else sc.view_settings.look
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'


def render_to(cam, path, res=None):
    sc = bpy.context.scene
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)
