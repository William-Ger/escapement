"""Third wheel: 8-leaf pinion driven by the centre wheel, 60-tooth gilt wheel driving the
fourth pinion. Wheel riveted onto the pinion arbor; bridge pivot tip z -3.45, plate pivot tip -0.9."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
W, P = G["thirdWheel"], G["thirdPinion"]
rw = root_radius("thirdWheel")
wz0, wz1 = W["zRange"]
bore = 0.21

wheel = toothed("wheel", "thirdWheel", bore=bore, slot="brass", chamfer=0.022,
                windows=dict(r_in=0.82, r_out=rw - 0.36, n=5, w_in=0.40, w_out=0.27, corner=0.16))
pin = toothed("pinion", "thirdPinion", slot="steel_polished", chamfer=0.028)

prof = (pivot_tip(0.075, -3.45, -1) + [
    (0.075, -3.27), (0.17, -3.27), (0.17, -3.2),          # pivot shoulder, short neck into the leaves
    (0.20, -3.2), (0.20, -2.80),                          # through the pinion (hidden by leaves)
    (0.19, -2.78), (0.19, wz0 - 0.10),                    # arbor between pinion and wheel
    (0.40, wz0 - 0.10), (0.40, wz0),                      # riveting collet (bridge side of wheel)
    (bore, wz0), (bore, wz1),                             # through the wheel
    (0.36, wz1), (0.33, wz1 + 0.035), (0.25, wz1 + 0.06), # rivet head turned over the wheel
    (0.22, wz1 + 0.07), (0.15, -1.16),                    # long taper towards the plate
    (0.15, -1.10), (0.075, -1.10)] + pivot_tip(0.075, -0.90, +1))
arbor = turned("arbor", prof, seg=40)
ob = export_part("third_wheel", [wheel, pin, arbor], meta={"pivotR": 0.075, "pivotTips": [-3.45, -0.90]})
review("third_wheel", views=("three_quarter_back", "three_quarter"), size=800)
close_up("third_wheel_close", (3.2, -3.2, -2.4), 2.2, views=((0.5, -1.0, -0.9),), size=800)
close_up("third_wheel_pinion", (0, 0, -2.2), 1.6, views=((1.0, -0.6, -0.35),), size=800)
