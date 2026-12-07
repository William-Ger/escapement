"""G-02 fixed wheel (skeleton revision: a thin toothed ring on five slim spokes from a hub r 1.58 that is
screwed (r 1.25) to the polished hub of the plate's cage bar): 70 teeth, m 0.09929, z -1.24..-1.12, screwed (three blued screws) onto the
pedestal on the plate (pedestal z -1.12..-1.0, r 0.78..2.25, part of the mainplate), coaxial with the
cage. Centre hole r 0.45 passes the cage's lower arbor. STATIC, full movement coordinates. Clocked
by phi (fixedWheelPhaseDeg in spec/meta/g02/cage.json): tooth 0 at angle phi, so that at cage
angle 0 the escape pinion (leaf 0 on +X, escape angle = escapePhaseDeg) meshes."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cage_common import *              # noqa: F401,F403
from watchlib import *

reset()
g = G["fixedWheel"]
z0, z1 = g["zRange"]
m = g["m"]
PHI = fixed_wheel_phase_deg()
rr = root_r(70, m)
HOLE = 0.45
SCREW_RC = FW_SCREW_R                    # 1.25: screwed into the polished hub of the plate's cage bar
SCREW_ANG = fixed_wheel_screw_angles()
HUB_OUT = 1.58                           # hub ring under the plate hub (r 1.6)
RING_IN = rr - 0.30                      # thin toothed ring: the cage shows through the spokes from the dial
holes = [circle(HOLE, 64)]
# five slim spokes between the hub and the toothed ring (G-02 skeleton)
holes += spoke_windows(r_in=HUB_OUT, r_out=RING_IN, n=5, spoke=0.20, corner=0.10, phase=math.radians(PHI + 90))
wheel = extrude("wheel", transform2d(gear_outline(70, m, tip_pts=6), rot=math.radians(PHI)), z0, z1, holes=holes,
                chamfer=0.018, slot="brass")           # clocked: tooth 0 at phi
# screw seats (shallow counterbores on the bridge face)
for k, a in enumerate(SCREW_ANG):
    c = polar(SCREW_RC, a)
    boolean(wheel, cylinder("cb%d" % k, 0.19, z0 - 0.1, z0 + 0.035, cx=c[0], cy=c[1], seg=32, chamfer=0))
objs = [wheel]
for k, a in enumerate(SCREW_ANG):
    c = polar(SCREW_RC, a)
    objs += EC.bl_screw("screw%d" % k, c, z0 - 0.035, 0.175, 0.075, slot="blued_steel", slot_angle=a + 20,
                        shank_len=0.16, shank_r=0.08)
for o in objs:                           # cage frame -> movement frame (static part)
    at(o, CAGE_XY)
export_part("fixed_wheel", objs, meta={"calibre": "G-02", "teeth": 70, "m": m, "z": [z0, z1], "center": list(CAGE_XY),
                                        "fixedWheelPhaseDeg": round(PHI, 6), "centreHoleR": HOLE,
                                        "screws": {"r": SCREW_RC, "anglesDeg": [round(a, 4) for a in SCREW_ANG], "headR": 0.175,
                                                   "headTopZ": round(z0 - 0.035, 4)},
                                        "note": "static, movement coordinates; tooth 0 at fixedWheelPhaseDeg about the cage axis"})
fr = frame((CAGE_XY[0] - 3.8, CAGE_XY[1] - 3.8, -1.4), (CAGE_XY[0] + 3.8, CAGE_XY[1] + 3.8, -1.0))
review("fixed_wheel", target=[fr], views=("bottom", "three_quarter_back"), size=700, samples=32)
