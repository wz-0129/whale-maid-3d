import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import lib, scene as S, toon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
res = int(ARGS[0]) if ARGS else 620

bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "whale_maid.blend"))
toon.setup_toon_lights(None)
toon.toonify_all()
sc = bpy.context.scene
sc.world.node_tree.nodes["Background"].inputs['Strength'].default_value = 0.55
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 32
sc.view_settings.view_transform = 'Standard'
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = int(res * 0.75), int(res * 1.22)
for k in ("front", "side", "back", "q"):
    sc.camera = bpy.data.objects["CAM_" + ("hero" if k == "q" else k)]
    sc.render.filepath = os.path.join(OUT, "toon_%s.png" % k)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", k)
