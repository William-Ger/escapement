"""Barrel bridge: covers the barrel, the centre arbor and the crown-wheel area. Slab z -4.0..-3.3
with rim feet down to the mainplate, polished anglage, a polished sink for the centre jewel,
the barrel-arbor hole, the crown-wheel seat + screw hole, the winding-pinion slot, an underside
channel over the stem corridor, countersunk screw holes and raised gold engraving."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _structure_common as S

reset()
NAME = "barrel_bridge"
outline = S.barrel_bridge_outline()
A = S.ANGLAGE

loops = [S.loop(outline, lo=(A, A), hi=(0.04, 0.04), lo_mat=1, hi_mat=0)]
for jn, c, jr, sr in S.BRIDGE_JEWELS[NAME]:
    loops.append(S.loop(S.circ(c, jr, 64), lo=(sr - jr, S.BR_BOT - S.BR_TOP - S.BRIDGE_JEWEL_T), hi=(0.02, 0.02), lo_mat=1, wall_mat=1, hole=True))
loops.append(S.loop(S.circ(S.X_B, S.BARREL_ARBOR_HOLE_R, 96), lo=(A, A), hi=(0.03, 0.03), lo_mat=1, wall_mat=1, hole=True))
for s in S.BARREL_SCREWS:
    loops.append(S.loop(S.circ(s, S.SCREW_HOLE_R, 64), lo=(0.15, 0.15), lo_mat=1, hole=True))
loops.append(S.loop(S.circ(S.X_CW, S.CROWN_SCREW_HOLE_R, 40), lo=(0.06, 0.06), lo_mat=1, wall_mat=1, hole=True))
for c, r in S.click_holes():
    loops.append(S.loop(S.circ(c, r, 40), lo=(0.05, 0.05), lo_mat=1, hole=True))
slab = S.prism("slab", loops, S.BR_TOP, S.BR_BOT)

# underside channel over the stem corridor (keepOut.stemCorridor z -3.9..-1.3)
cx0, cx1 = S.CHANNEL_X
bpy.ops.mesh.primitive_cube_add(size=1)
box = bpy.context.active_object
box.scale = (cx1 - cx0, 2 * S.CHANNEL_Y, 1.0)
box.location = ((cx0 + cx1) / 2, 0, S.CHANNEL_Z - 0.5 + 1.0)
apply(box)
boolean(slab, box)

feet = [S.prism(f"foot{k}", [S.loop(p, hi=(0.03, 0.03))], S.FOOT_TOP, S.FOOT_BOT) for k, p in enumerate(S.feet_polys(NAME))]

text = [S.text_mesh(t, sz, xy, font=S.ENGRAVE_FONT, spacing=sp) for t, sz, xy, sp in S.ENGRAVING]

objs = [slab] + feet + text
S.report_tris(objs)
export_part(NAME, objs, meta={"note": "static, movement coordinates"})
ob = bpy.data.objects[NAME]
review(NAME, views=("bottom", "three_quarter_back"), size=1000, samples=40)
S.closeup(NAME + "_close_text", (-10.5, 0.3, -4.0), 4.2, [(0.25, -0.35, -1.0)], size=900)
S.closeup(NAME + "_close_slot", (15.5, 0.0, -3.4), 3.2, [(0.9, -0.6, -0.7)], size=900)
