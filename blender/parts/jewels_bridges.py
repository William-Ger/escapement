"""Bridge-side jewels (centre on the barrel bridge; third, fourth, escape on the train bridge).
Working face flush with the slab underside (z -3.3), oil sink facing the caseback."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _structure_common as S

reset()
objs = []
for br in ("barrel_bridge", "train_bridge"):
    for jn, c, jr, sr in S.BRIDGE_JEWELS[br]:
        objs.append(S.jewel(jn, c, jr, S.BRIDGE_JEWEL_T, S.BRIDGE_JEWEL_HOLE[jn], S.BR_BOT, -1, seg=48))
S.report_tris(objs)
export_part("jewels_bridges", objs, meta={"jewels": {n: {"xy": list(c), "r": jr, "hole": S.BRIDGE_JEWEL_HOLE[n], "z": [S.BR_BOT - S.BRIDGE_JEWEL_T, S.BR_BOT]}
                                                    for br in S.BRIDGE_JEWELS for n, c, jr, sr in S.BRIDGE_JEWELS[br]}})
S.closeup("jewels_bridges_close", (S.X_3[0], S.X_3[1], -3.45), 0.7, [(0.4, -0.5, -1.0)], size=700, samples=48)
