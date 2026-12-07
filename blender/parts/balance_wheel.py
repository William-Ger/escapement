"""Balance wheel: gold rim (z -3.0..-2.5, outer r 4.9) with 16 gold timing screws (heads
reach r 5.08, inside the 5.27 the fourth wheel leaves), three tapered arms, gold hub,
steel staff (z -1.05..-3.62) with fine pivots, double roller (impulse roller on the dial
side with a D-shaped ruby impulse jewel at r 0.9 hanging down into the fork plane + small
safety roller with crescent on the bridge side, for the fork's guard dart), hairspring collet.
No hairspring (the runtime builds it).  Rotating part at the origin.
HEADING IS BAKED: at rotation 0 the impulse jewel (and the crescent) points from the
balance axis towards the pallet arbor = local direction ALPHA + 180 deg."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _escapement_common as EC

reset()
A = EC.ALPHA
jdeg = math.degrees(A) + 180.0
objs = []
R_IN, R_OUT = 4.45, 4.9
objs.append(tube("rim", R_IN, R_OUT, *EC.Z_RIM, slot="gold", chamfer=0.035, seg=180))
# three arms, tapered, recessed 0.01 from the rim's dial-side face (no coplanar overlap)
for k in range(3):
    a = math.radians(jdeg + 90 + 120 * k)
    w0, w1 = 0.30, 0.20
    pts = [(0.3, -w0 / 2), (R_IN + 0.15, -w1 / 2), (R_IN + 0.15, w1 / 2), (0.3, w0 / 2)]
    arm = extrude("arm%d" % k, transform2d(pts, rot=a), -2.635, -2.51, chamfer=0.025, slot="gold")
    objs.append(arm)
objs.append(tube("hub", 0.19, 0.58, -2.665, -2.475, slot="gold", chamfer=0.03))
# timing screws
for k in range(16):
    ang = jdeg + 11.25 + 22.5 * k
    objs.append(EC.bl_radial_screw("screw%d" % k, ang, R_OUT - 0.02, 5.08, -2.75, 0.13, slot="gold"))
# staff
staff = lathe("staff", [(0, -1.05), (0.03, -1.05), (0.045, -1.065), (0.045, -1.16), (0.10, -1.21), (0.16, -1.26),
                        (0.16, -1.78), (0.20, -1.80), (0.20, -2.64), (0.27, -2.665), (0.27, -2.68), (0.20, -2.70),
                        (0.20, -3.18), (0.16, -3.20), (0.16, -3.40), (0.10, -3.45), (0.045, -3.50), (0.045, -3.605),
                        (0.03, -3.62), (0, -3.62)], seg=40, slot="steel_polished", chamfer=0.008)
objs.append(staff)
# double roller
objs.append(tube("impulse_roller", 0.16, EC.IMPULSE_ROLLER_R, *EC.Z_IMPULSE_ROLLER, slot="steel_polished", chamfer=0.02, seg=96))
objs.append(tube("roller_pipe", 0.16, 0.30, EC.Z_SAFETY_ROLLER[0] + 0.01, EC.Z_IMPULSE_ROLLER[1] - 0.01, slot="steel_polished", chamfer=0.0))
objs.append(extrude("safety_roller", EC.xform(EC.safety_roller_outline(), A), *EC.Z_SAFETY_ROLLER, holes=[circle(0.16, 32)],
                    chamfer=0.012, slot="steel_polished"))
objs.append(extrude("impulse_jewel", EC.xform(EC.jewel_outline_bal(), A), *EC.Z_JEWEL, chamfer=0.01, slot="ruby"))
# hairspring collet (split ring) at the hairspring z
zc0, zc1 = EC.Z_HAIRSPRING[0] + 0.01, EC.Z_HAIRSPRING[1] - 0.01
col = tube("collet", 0.16, EC.HAIRSPRING["colletRadius"], zc0, zc1, slot="steel_polished", chamfer=0.015)
slit = extrude("slit", transform2d([(0.0, -0.025), (0.6, -0.025), (0.6, 0.025), (0.0, 0.025)], rot=math.radians(jdeg + 180)),
               zc0 - 0.05, zc1 + 0.05, chamfer=0.0)
boolean(col, slit)
objs.append(col)
meta = {"jewelHeadingDeg": jdeg, "impulseRadius": EC.IMPULSE_R, "safetyRollerR": EC.safety_roller_radius(),
        "rimOuter": R_OUT, "screwReach": 5.08, "hairspring": EC.HAIRSPRING}
export_part("balance_wheel", objs, meta=meta)
review("balance_wheel", views=("three_quarter_back", "bottom"), size=800)
fr = EC.bl_frame((-1.4, -1.0, -2.0), (1.4, 1.2, -1.0))
review("balance_wheel_rollers", target=[fr], views=((-0.7, 0.6, -0.55),), size=800, margin=1.0)
