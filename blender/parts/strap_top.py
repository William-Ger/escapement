"""Strap stub (12 o'clock side): tapered padded leather, ~14 mm from the spring bar, gentle downward
curve, concave end following the case flank, stitch dashes along both edges. Slot leather."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
parts = strap_stub("strap_top")
export_part("strap_top", parts, meta=dict(springBarY=CASE["springbar_y"], springBarZ=round(springbar_z(), 3)))
review("case_strap_top", views=("three_quarter", "side"), size=600)
