"""Blued, slotted screws of the train bridge, in place."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _structure_common as S

reset()
angles = [0.9, 2.6]
objs = [S.screw(f"s{i}", xy, S.SCREW_SEAT_Z, head_r=S.SCREW_HEAD_R, slot_angle=a) for i, (xy, a) in enumerate(zip(S.TRAIN_SCREWS, angles))]
S.report_tris(objs)
export_part("screws_train_bridge", objs, meta={"screws": [list(map(lambda v: round(v, 4), s)) for s in S.TRAIN_SCREWS]})
S.closeup("screws_train_bridge_close", (S.TRAIN_SCREWS[1][0], S.TRAIN_SCREWS[1][1], -3.95), 0.9, [(0.5, -0.4, -1.0)], size=700, samples=32)
