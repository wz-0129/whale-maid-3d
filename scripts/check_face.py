import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import lib
from lib import *
import scene as S

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders")

lib.clear_scene()
bodyCol = lib.coll("Maid_Body")
hairCol = lib.coll("Maid_Hair")
setupCol = lib.coll("Setup")

import char
char.build_body(bodyCol)
char.build_face_decal(bodyCol, os.path.join(ROOT, "tex", "face.png"))

import hair
hair.build_cap(hairCol)
hair.build_fringe(hairCol)
hair.build_sides(hairCol)
hair.build_back(hairCol)
hair.build_fins(hairCol)
hair.build_ahoge(hairCol)
hair.build_headband(hairCol)
hair.build_bows(hairCol)

S.setup_lights(setupCol)
cams = S.setup_cams(setupCol)
S.setup_render((560, 560), 48, True)
S.render_to(cams['face'], os.path.join(OUT, "chk_face.png"), (560, 560))
S.render_to(cams['front'], os.path.join(OUT, "chk_front.png"), (560, 720))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "whale_maid.blend"))
print("SAVED")
