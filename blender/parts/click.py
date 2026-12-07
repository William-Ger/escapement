"""Click (ratchet pawl) on the barrel bridge top, nose in a ratchet tooth gap at rotation 0,
with its shouldered blued pivot screw."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _structure_common as S

reset()
z0, z1 = S.CLICK_Z
body = S.prism("click", [S.loop(S.click_outline(), lo=(0.035, 0.035), hi=(0.03, 0.03), lo_mat=0, hi_mat=0)], z0, z1,
               slots=("steel_polished",))
# shouldered pivot screw: head sits on the click top, shoulder passes through the click
scr = S.screw("click_screw", S.CLICK_PIVOT, z0, head_r=0.50, head_h=0.24, slot_angle=0.6, shank=0.75)
objs = [body, scr]
S.report_tris(objs)
export_part("click", objs, meta={"pivot": [round(v, 4) for v in S.CLICK_PIVOT], "noseDeg": S.CLICK_NOSE_DEG, "z": list(S.CLICK_Z)})
S.closeup("click_close", (S.CLICK_PIVOT[0] + 1.0, S.CLICK_PIVOT[1] - 1.0, -4.2), 2.2, [(0.3, -0.4, -1.0)], size=800, samples=40)
