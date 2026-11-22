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
setupCol = lib.coll("Setup")

import char
char.build_body(bodyCol)

S.setup_lights(setupCol)
cams = S.setup_cams(setupCol)
S.setup_render((520, 680), 32, True)

for k in ("front", "side", "back"):
    S.render_to(cams[k], os.path.join(OUT, "chk_%s.png" % k))
S.setup_render((520, 680), 32, True)
S.render_to(cams['q'], os.path.join(OUT, "chk_q.png"))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "whale_maid.blend"))
print("SAVED")
