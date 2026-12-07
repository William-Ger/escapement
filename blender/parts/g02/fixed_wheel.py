"""G-02 fixed wheel: 70 teeth, m 0.09929, z -1.24..-1.12, screwed (three blued screws) onto the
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
SCREW_RC = 1.55
SCREW_ANG = [PHI + 30 + 120 * k for k in range(3)]
holes = [circle(HOLE, 64)]
# six slim spokes between the hub (on the pedestal, r <= 2.25) and the rim
holes += spoke_windows(r_in=2.42, r_out=rr - 0.22, n=6, spoke=0.30, corner=0.12, phase=math.radians(PHI + 90))
wheel = extrude("wheel", transform2d(gear_outline(70, m, tip_pts=6), rot=math.radians(PHI)), z0, z1, holes=holes,
                chamfer=0.018, slot="brass")           # clocked: tooth 0 at phi
# screw seats (shallow counterbores on the bridge face)
for k, a in enumerate(SCREW_ANG):
    c = polar(SCREW_RC, a)
    boolean(wheel, cylinder("cb%d" % k, 0.2, z0 - 0.1, z0 + 0.035, cx=c[0], cy=c[1], seg=32, chamfer=0))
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
