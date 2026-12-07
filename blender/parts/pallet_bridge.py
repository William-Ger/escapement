"""Pallet bridge: small rhodium bridge over the pallet arbor, z -2.25..-1.95 (under the
balance rim), boomerang shape with anglage, ruby jewel for the fork's upper pivot, two
feet down to the plate face (z -1.0) and two flush blued screws.  Static, movement frame."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _escapement_common as EC

reset()
z0, z1 = EC.Z_PALLET_BRIDGE
px, py = EC.P_XY
br = extrude("bridge", EC.pallet_bridge_outline(), z0, z1, chamfer=0.0, slot="rhodium")
nc, nr = EC.pallet_bridge_notch()
boolean(br, cylinder("notch", nr, z0 - 0.1, z1 + 0.1, cx=nc[0], cy=nc[1], seg=96, chamfer=0))
boolean(br, cylinder("jhole", 0.275, z0 - 0.1, z1 + 0.1, cx=px, cy=py, seg=48, chamfer=0))
feet = EC.pallet_bridge_feet_xy()
for i, (fx, fy) in enumerate(feet):
    boolean(br, cylinder("cb%d" % i, 0.25, z0 - 0.1, z0 + 0.13, cx=fx, cy=fy, seg=40, chamfer=0))
bevel(br, width=0.11, segments=1, angle=40)
objs = [br]
for i, (fx, fy) in enumerate(feet):
    objs.append(cylinder("foot%d" % i, EC.FOOT_R, -1.97, -1.0, cx=fx, cy=fy, slot="rhodium", chamfer=0.03, seg=40))
    objs += EC.bl_screw("screw%d" % i, (fx, fy), z0 + 0.008, 0.235, 0.12, slot="blued_steel", slot_angle=35 + 70 * i,
                        shank_len=0.25, shank_r=0.11)
jw = lathe("jewel", [(0.055, z0 + 0.03), (0.14, z0 + 0.03), (0.272, z0 + 0.015), (0.272, z1 - 0.025), (0.055, z1 - 0.025)],
           seg=48, slot="ruby", chamfer=0.0)
jw.location.x, jw.location.y = px, py
apply(jw)
objs.append(jw)
meta = {"feetXY": [list(map(lambda v: round(v, 4), f)) for f in feet], "footRadius": EC.FOOT_R, "feetZ": [-1.97, -1.0],
        "screwsXY": [list(map(lambda v: round(v, 4), f)) for f in feet], "jewelXY": [px, py]}
export_part("pallet_bridge", objs, meta=meta)
review("pallet_bridge", views=("three_quarter_back", "bottom"), size=800)
