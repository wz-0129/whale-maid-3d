"""Final presentation renders + GLB export."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import lib, scene as S

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders")
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "whale_maid.blend"))

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 96
sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'

cams = {o.name: o for o in bpy.data.objects if o.type == 'CAMERA'}

# ---- turntable-ish 4 orthographic views
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = 900, 1400
for key, name in (("front", "front"), ("side", "side"), ("back", "back")):
    sc.camera = cams["CAM_" + key]
    sc.render.filepath = os.path.join(OUT, "final_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("OK", name)

# ---- hero: 3/4 with backdrop + soft floor shadow
sc.render.film_transparent = False
w = sc.world
bg = w.node_tree.nodes.get("Background")
if bg:
    bg.inputs['Strength'].default_value = 0.70
    for n in w.node_tree.nodes:
        if n.type == 'VALTORGB':
            n.color_ramp.elements[0].color = (0.60, 0.65, 0.74, 1)
            n.color_ramp.elements[1].color = (0.70, 0.75, 0.84, 1)
sc.view_settings.exposure = 0.02
bpy.ops.mesh.primitive_plane_add(size=44, location=(0, 0, -0.002))
floor = bpy.context.object
floor.name = "Backdrop"
m = bpy.data.materials.new("BackdropMat")
m.use_nodes = True
p = m.node_tree.nodes["Principled BSDF"]
p.inputs['Base Color'].default_value = (0.58, 0.63, 0.72, 1)
p.inputs['Roughness'].default_value = 0.85
floor.data.materials.append(m)

cam = cams["CAM_hero"]
cam.data.lens = 66
tgt = Vector((0.0, 0.02, 0.94))
cam.location = tgt + Vector((0.46, -0.86, 0.17)).normalized() * 4.75
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 1240, 1650
sc.render.filepath = os.path.join(OUT, "final_hero.png")
bpy.ops.render.render(write_still=True)
print("OK hero")

# ---- face close-up
cam = cams["CAM_face"]
sc.camera = cam
cam.data.lens = 58
tgt = Vector((0.0, -0.05, 1.34))
cam.location = tgt + Vector((-0.34, -0.92, 0.14)).normalized() * 2.15
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x, sc.render.resolution_y = 1100, 1100
sc.render.filepath = os.path.join(OUT, "final_face.png")
bpy.ops.render.render(write_still=True)
print("OK face")

# ---- detail: apron + tail from a low 3/4
cam = cams["CAM_hero"]
cam.data.lens = 85
tgt = Vector((0.06, 0.08, 0.62))
cam.location = tgt + Vector((0.62, -0.75, 0.16)).normalized() * 2.30
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 1300, 1000
sc.render.filepath = os.path.join(OUT, "final_detail.png")
bpy.ops.render.render(write_still=True)
print("OK detail")

# ---- GLB
for ob in list(bpy.data.objects):
    if ob.name == "Backdrop":
        bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "whale_maid.glb"),
                          export_format='GLB', export_apply=True,
                          export_yup=True, use_selection=False)
print("OK glb")
