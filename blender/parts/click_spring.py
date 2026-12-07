"""Click spring: thin curved steel blade screwed to the barrel bridge, its tip bearing on the
back of the click."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _structure_common as S

reset()
z0, z1 = S.CLICK_SPRING_Z
blade = S.prism("blade", [S.loop(S.click_spring_outline(), lo=(0.02, 0.02), hi=(0.02, 0.02))], z0 + 0.006, z1 - 0.006, slots=("steel_polished",))
foot = S.prism("foot", [S.loop(S.click_spring_foot(), lo=(0.04, 0.04), hi=(0.02, 0.02))], z0, z1, slots=("steel_polished",))
scr = S.screw("spring_screw", S.CLICK_SPRING_ROOT, z0, head_r=0.40, head_h=0.22, slot_angle=1.9, shank=0.7)
objs = [blade, foot, scr]
S.report_tris(objs)
export_part("click_spring", objs, meta={"root": [round(v, 4) for v in S.CLICK_SPRING_ROOT], "z": list(S.CLICK_SPRING_Z)})
S.closeup("click_spring_close", (S.CLICK_SPRING_ROOT[0] + 0.9, S.CLICK_SPRING_ROOT[1] - 1.2, -4.15), 1.9, [(0.3, -0.4, -1.0)], size=700, samples=32)
