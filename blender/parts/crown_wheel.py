"""Crown wheel + core + screw. Polished steel, 52 wolf teeth (steep flank on the -theta side,
same handedness as the ratchet wheel so the pair meshes; turns - when winding). Stepped face
like the ratchet wheel, a polished core proud of the recess and a blued slotted screw.
All geometry stays at z <= -4.0 (clear of the stem corridor below the bridge)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
z0, z1 = G["crownWheel"]["zRange"]
disk = toothed("disk", "crownWheel", bore=0.905, slot="steel_polished", chamfer=0.035)

Z_FIELD, Z_RING, Z_FLOOR = -4.27, -4.33, -4.16
disk = stepped_face(disk, r_rim=4.47, r_ring_out=2.22, r_ring_in=1.90, r_floor=1.73, z_face=z0,
                    z_field=Z_FIELD, z_ring=Z_RING, z_floor=Z_FLOOR)
relief = lathe("relief", [(1.6, -4.03), (4.2, -4.03), (4.26, -3.9), (1.54, -3.9)], seg=128, slot="steel_polished")
disk = shade(boolean(disk, relief), 22.0)

core = lathe("core", [(0.45, -4.0), (1.45, -4.0), (1.45, -4.19), (1.39, -4.245), (0.45, -4.245)],
             seg=96, slot="steel_polished", chamfer=0.02)
screw = slotted_head("screw", 1.05, -4.245, 0.24, dome=0.06, slot_w=0.2, slot_d=0.11, slot="blued_steel",
                     slot_angle=math.pi / 2)
export_part("crown_wheel", [disk, core, screw],
            meta={"teeth": "wolf; steep flank on -theta side (same handedness as the ratchet)",
                  "faceZ": z0, "screwTopZ": -4.245 - 0.24, "boreForCore": 0.905,
                  "note": "the winding pinion engages the underside of the rim at x = 17.46 (crown-gear contact)"})
review("crown_wheel", views=("three_quarter_back", "bottom"), size=900)
close_up("crown_wheel_close", (0.0, 0.0, -4.25), 3.2, views=((0.6, -0.8, -1.0),), size=900)
clay_review("crown_wheel_clay", views=("three_quarter_back",), size=900)
clay_review("crown_wheel_clayclose", views=((0.35, -0.6, -1.0),), close=((0.8, -1.0, -4.2), 3.6), size=900)
