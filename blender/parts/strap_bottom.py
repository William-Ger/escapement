"""Strap stub (6 o'clock side): mirror of strap_top across the X axis. Slot leather."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
parts = strap_stub("strap_bottom_src")
src = join("strap_bottom_src", parts)
ob = mirror_copy(src, my=True, name="strap_bottom")
bpy.data.objects.remove(src, do_unlink=True)
export_part("strap_bottom", ob, meta=dict(springBarY=-CASE["springbar_y"], springBarZ=round(springbar_z(), 3)))
review("case_strap_bottom", views=("three_quarter",), size=600)
