"""Centre wheel: 12-leaf pinion driven by the barrel, 64-tooth gilt wheel driving the third
pinion, arbor running through the mainplate to z +0.95 where the cannon pinion is friction-fitted.
Bridge pivot tip z -3.45 (r 0.1). Plate journal r 0.38 through z -1.03..+0.02; top r 0.29."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
W = G["centerWheel"]
rw = root_radius("centerWheel")
wz0, wz1 = W["zRange"]
bore = 0.32

wheel = toothed("wheel", "centerWheel", bore=bore, slot="brass", chamfer=0.022,
                windows=dict(r_in=1.05, r_out=rw - 0.42, n=5, w_in=0.52, w_out=0.34, corner=0.2))
# pinion leaves stop 0.03 short of the plate face; the arbor shoulder carries on into the plate
pin = toothed("pinion", "centerPinion", z1=-1.03, slot="steel_polished", chamfer=0.03)

prof = (pivot_tip(0.10, -3.45, -1) + [
    (0.10, -3.27), (0.22, -3.27), (0.22, -3.22), (0.26, -3.19),    # pivot shoulder + neck
    (0.26, wz0 - 0.10), (0.52, wz0 - 0.10), (0.52, wz0),            # riveting collet
    (bore, wz0), (bore, wz1),
    (0.47, wz1), (0.44, wz1 + 0.04), (0.36, wz1 + 0.07),            # rivet head
    (0.33, wz1 + 0.08), (0.36, -1.70), (0.40, -1.62),               # arbor swelling into the pinion
    (0.40, -1.03), (0.38, -1.03), (0.38, 0.02),                     # journal through the plate
    (0.29, 0.02), (0.29, 0.91), (0.25, 0.95), (0, 0.95)])
arbor = turned("arbor", prof, seg=48)
export_part("center_wheel", [wheel, pin, arbor],
            meta={"pivotR": 0.10, "pivotTip": -3.45, "plateJournalR": 0.38, "plateJournalZ": [-1.03, 0.02],
                  "cannonSeatR": 0.29, "topZ": 0.95})
review("center_wheel", views=("three_quarter_back", "three_quarter"), size=800)
clay_review("center_wheel_spoke", views=((0.9, -1.0, 0.85),), close=((-2.2, -2.4, -3.0), 2.4), size=800)
close_up("center_wheel_spoke_metal", (-2.2, -2.4, -3.0), 2.4, views=((0.9, -1.0, 0.85),), size=800)
close_up("center_wheel_arbor", (0, 0, -1.25), 2.6, views=((1.0, -0.7, -0.25),), size=800)
