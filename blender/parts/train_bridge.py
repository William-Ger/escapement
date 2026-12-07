"""Train bridge: covers the third, fourth and escape arbors; jewels sit at the bottom of polished
sinks; curves round the balance swing to reach the escape arbor; rim foot + pillar foot."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _structure_common as S

reset()
NAME = "train_bridge"
outline = S.train_bridge_outline()
A = S.ANGLAGE
loops = [S.loop(outline, lo=(A, A), hi=(0.04, 0.04), lo_mat=1, hi_mat=0)]
for jn, c, jr, sr in S.BRIDGE_JEWELS[NAME]:
    loops.append(S.loop(S.circ(c, jr, 64), lo=(sr - jr, S.BR_BOT - S.BR_TOP - S.BRIDGE_JEWEL_T), hi=(0.02, 0.02),
                        lo_mat=1, wall_mat=1, hole=True))
for s in S.TRAIN_SCREWS:
    loops.append(S.loop(S.circ(s, S.SCREW_HOLE_R, 64), lo=(0.15, 0.15), lo_mat=1, hole=True))
slab = S.prism("slab", loops, S.BR_TOP, S.BR_BOT)
feet = [S.prism(f"foot{k}", [S.loop(p, hi=(0.03, 0.03))], S.FOOT_TOP, S.FOOT_BOT) for k, p in enumerate(S.feet_polys(NAME))]
objs = [slab] + feet
S.report_tris(objs)
export_part(NAME, objs, meta={"note": "static, movement coordinates"})
review(NAME, views=("bottom", "three_quarter_back"), size=1000, samples=40)
S.closeup(NAME + "_close_escape", (S.X_E[0], S.X_E[1], -3.8), 1.6, [(0.3, -0.5, -1.0)], size=900)
