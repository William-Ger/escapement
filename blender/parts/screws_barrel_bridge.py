"""Blued, slotted screws of the barrel bridge, in place (heads seated in the polished sinks)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _structure_common as S

reset()
angles = [0.35, 1.25, 2.2]
objs = [S.screw(f"s{i}", xy, S.SCREW_SEAT_Z, head_r=S.SCREW_HEAD_R, slot_angle=a) for i, (xy, a) in enumerate(zip(S.BARREL_SCREWS, angles))]
S.report_tris(objs)
export_part("screws_barrel_bridge", objs, meta={"screws": [list(map(lambda v: round(v, 4), s)) for s in S.BARREL_SCREWS]})
S.closeup("screws_barrel_bridge_close", (S.BARREL_SCREWS[0][0], S.BARREL_SCREWS[0][1], -3.95), 0.9, [(0.5, -0.4, -1.0)], size=700, samples=48)
