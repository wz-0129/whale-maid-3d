"""Full build: assemble the character, set up the scene, render a 4-view sheet."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import lib
from lib import *
import scene as S

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RES = int(ARGS[0]) if ARGS else 700

lib.clear_scene()
bodyCol = lib.coll("Maid_Body")
dressCol = lib.coll("Maid_Dress")
hairCol = lib.coll("Maid_Hair")
setupCol = lib.coll("Setup")

import char
import hair
import dress

root = bpy.data.objects.new("WhaleMaid", None)
bpy.context.scene.collection.objects.link(root)
root.empty_display_type = 'PLAIN_AXES'
root.empty_display_size = 0.3

char.build_body(bodyCol)
char.build_face_decal(bodyCol, os.path.join(ROOT, "tex", "face.png"))

hair.build_cap(hairCol)
hair.build_back(hairCol)
hair.build_fringe(hairCol)
hair.build_sides(hairCol)
hair.build_fins(hairCol)
hair.build_ahoge(hairCol)
hair.build_headband(hairCol)
hair.build_bows(hairCol)

dress.build_all(dressCol)

for c in (bodyCol, dressCol, hairCol):
    for ob in c.objects:
        ob.parent = root
        ob.matrix_parent_inverse = root.matrix_world.inverted()

S.setup_lights(setupCol)
cams = S.setup_cams(setupCol)
S.setup_render((int(RES * 0.75), int(RES * 1.22)), 40, True)

bpy.context.scene.camera = cams['q']
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "whale_maid.blend"))
print("SAVED", os.path.join(ROOT, "whale_maid.blend"))

if "--render" in ARGS:
    for k in ("front", "side", "back", "q"):
        S.render_to(cams[k], os.path.join(OUT, "view_%s.png" % k))
