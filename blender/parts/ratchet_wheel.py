"""Ratchet wheel + ratchet screw (bridge-side showpiece). Polished steel, 80 wolf teeth whose steep
flank is on the -theta side of each tooth (blocks - rotation at the click, the arbor winds +).
Stepped face: rim -> polished bevel -> recessed field -> polished cone -> screw recess.
Square hole fits barrel_arbor's square (half 0.62). Big blued slotted screw, slot along X."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
z0, z1 = G["ratchetWheel"]["zRange"]          # -4.35 (outer face), -4.0 (on the bridge)
disk = toothed("disk", "ratchetWheel", holes=[square(0.63, corner=0.05)], slot="steel_polished", chamfer=0.035)

Z_FIELD, Z_RING, Z_FLOOR = -4.27, -4.33, -4.16
disk = stepped_face(disk, r_rim=7.0, r_ring_out=2.78, r_ring_in=2.40, r_floor=2.23, z_face=z0,
                    z_field=Z_FIELD, z_ring=Z_RING, z_floor=Z_FLOOR)
# underside relief: the wheel bears on the bridge only at its hub and rim
relief = lathe("relief", [(1.9, -4.03), (6.6, -4.03), (6.66, -3.9), (1.84, -3.9)], seg=160, slot="steel_polished")
disk = shade(boolean(disk, relief), 22.0)

screw = slotted_head("screw", 1.72, Z_FLOOR, 0.28, dome=0.07, slot_w=0.24, slot_d=0.13, slot="blued_steel")
export_part("ratchet_wheel", [disk, screw],
            meta={"teeth": "wolf; steep flank on -theta side of each tooth (click blocks - rotation)",
                  "faceZ": z0, "fieldZ": Z_FIELD, "ringZ": Z_RING, "recessFloorZ": Z_FLOOR, "screwTopZ": Z_FLOOR - 0.28,
                  "squareHoleHalf": 0.63, "underReliefR": [1.9, 6.6]})
review("ratchet_wheel", views=("three_quarter_back", "bottom"), size=900)
close_up("ratchet_wheel_close", (6.0, -3.0, -4.2), 3.0, views=((0.5, -0.8, -1.0),), size=900)
clay_review("ratchet_wheel_clay", views=("three_quarter_back",), size=900)
clay_review("ratchet_wheel_screw", views=((0.5, -0.6, -1.0),), close=((0, 0, -4.3), 2.4), size=800)
clay_review("ratchet_wheel_clayclose", views=((0.35, -0.6, -1.0),), close=((6.4, -2.6, -4.2), 2.6), size=900)
