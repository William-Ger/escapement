"""G-02 barrel bridge (skeleton revision): open-worked to arms and bosses (see _skel_layout.barrel_bridge_layout),
flats `ruthenium` (web: Geneva stripes), anglage `steel_polished`. Every seat of the G-01/G-02 barrel bridge
is kept in place: jewels, screws, feet, barrel-arbor hole, crown-wheel screw, click and click-spring
screws, the channel over the stem corridor and the gold engraving (on the plaque arm)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CALIBRE", "g02")
from watchlib import *
import _structure_common as S
from _skel_layout import barrel_bridge_layout
from _skel_build import loops_from, check_seats

assert G02
reset()
NAME = "barrel_bridge"
SLOTS = ("ruthenium", S.POLISH)
A = S.ANGLAGE
G, D = barrel_bridge_layout()
loops, outers, holes = loops_from(G, D, outer=dict(lo=(A, A), hi=(0.04, 0.04), lo_mat=1, hi_mat=1),
                                  hole=dict(lo=(A, A), hi=(0.04, 0.04), lo_mat=1, hi_mat=1))
assert len(outers) == 1, len(outers)
print("[%s] windows: %d" % (NAME, len(holes)))
seats = [("jewel sink " + jn, c, sr) for jn, c, jr, sr in S.BRIDGE_JEWELS[NAME]]
for jn, c, jr, sr in S.BRIDGE_JEWELS[NAME]:
    loops.append(S.loop(S.circ(c, jr, 64), lo=(sr - jr, S.BR_BOT - S.BR_TOP - S.BRIDGE_JEWEL_T), hi=(0.02, 0.02), lo_mat=1, wall_mat=1, hole=True))
loops.append(S.loop(S.circ(S.X_B, S.BARREL_ARBOR_HOLE_R, 96), lo=(A, A), hi=(0.03, 0.03), lo_mat=1, wall_mat=1, hole=True))
seats.append(("barrel arbor", S.X_B, S.BARREL_ARBOR_HOLE_R + A))
for s in S.BARREL_SCREWS:
    loops.append(S.loop(S.circ(s, S.SCREW_HOLE_R, 64), lo=(0.15, 0.15), lo_mat=1, hole=True))
    seats.append(("screw", s, S.SCREW_HOLE_R + 0.15))
loops.append(S.loop(S.circ(S.X_CW, S.CROWN_SCREW_HOLE_R, 40), lo=(0.06, 0.06), lo_mat=1, wall_mat=1, hole=True))
seats.append(("crown screw", S.X_CW, S.CROWN_SCREW_HOLE_R + 0.06))
for c, r in S.click_holes():
    loops.append(S.loop(S.circ(c, r, 40), lo=(0.05, 0.05), lo_mat=1, hole=True))
    seats.append(("click", c, r + 0.05))
check_seats(G, D, seats, label=NAME)
slab = S.prism("slab", loops, S.BR_TOP, S.BR_BOT, slots=SLOTS)

# underside channel over the stem corridor (keepOut.stemCorridor z -3.9..-1.3)
cx0, cx1 = S.CHANNEL_X
bpy.ops.mesh.primitive_cube_add(size=1)
box = bpy.context.active_object
box.scale = (cx1 - cx0, 2 * S.CHANNEL_Y, 1.0)
box.location = ((cx0 + cx1) / 2, 0, S.CHANNEL_Z - 0.5 + 1.0)
apply(box)
boolean(slab, box)
assert len(slab.data.polygons) > 100

feet = [S.prism(f"foot{k}", [S.loop(p, hi=(0.03, 0.03), hi_mat=1)], S.FOOT_TOP, S.FOOT_BOT, slots=SLOTS) for k, p in enumerate(S.feet_polys(NAME))]
text = [S.text_mesh(t, sz, xy, font=S.ENGRAVE_FONT, spacing=sp) for t, sz, xy, sp in S.ENGRAVING]
objs = [slab] + feet + text
S.report_tris(objs)
export_part(NAME, objs, meta={"calibre": "G-02", "style": "skeleton", "note": "static, movement coordinates",
                              "outline": [[round(p[0], 3), round(p[1], 3)] for p in outers[0]],
                              "windows": [[[round(p[0], 3), round(p[1], 3)] for p in h] for h in holes],
                              "slots": {"flats": "ruthenium", "anglage": "steel_polished", "engraving": "gold"}})
review(NAME, views=("bottom", "three_quarter_back"), size=1000, samples=32)
S.closeup(NAME + "_close_text", (-10.5, 0.3, -4.0), 4.2, [(0.25, -0.35, -1.0)], size=900, samples=32)
