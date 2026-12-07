"""Fourth (seconds) wheel: 8-leaf pinion driven by the third wheel, 70-tooth gilt wheel driving
the escape pinion. Long arbor through the plate jewel to z +1.69 (spec +1.75, see TOP) for the seconds hand.
Bridge pivot tip z -3.45 (r 0.075); pivot r 0.10 through the plate; hand seat r ~0.115."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
W = G["fourthWheel"]
rw = root_radius("fourthWheel")
wz0, wz1 = W["zRange"]
bore = 0.19
# DEVIATION: spec says +1.75, but the hour-hand blade underside is z 1.72 at r 7-8 and sweeps over
# (0,-7.5). The tip ends flush with the seconds-hand pipe top (z 1.69).
TOP = 1.69

wheel = toothed("wheel", "fourthWheel", bore=bore, slot="brass", chamfer=0.02,
                windows=dict(r_in=0.70, r_out=rw - 0.30, n=5, w_in=0.34, w_out=0.23, corner=0.14))
pin = toothed("pinion", "fourthPinion", slot="steel_polished", chamfer=0.026)

prof = (pivot_tip(0.075, -3.45, -1) + [
    (0.075, -3.27), (0.16, -3.27), (0.16, -3.23),                   # pivot shoulder
    (0.15, -3.21), (0.19, wz0 - 0.09),                              # taper up to the collet
    (0.36, wz0 - 0.09), (0.36, wz0),                                # riveting collet
    (bore, wz0), (bore, wz1),
    (0.33, wz1), (0.30, wz1 + 0.035), (0.23, wz1 + 0.055),          # rivet head
    (0.19, wz1 + 0.065), (0.19, -2.40),
    (0.18, -2.0), (0.14, -1.13), (0.14, -1.08), (0.10, -1.08),      # taper + shoulder at the plate jewel
    (0.10, 0.06), (0.13, 0.09), (0.12, 1.62)] + pivot_tip(0.11, TOP, +1))
arbor = turned("arbor", prof, seg=36)
export_part("fourth_wheel", [wheel, pin, arbor],
            meta={"pivotR": 0.075, "pivotTip": -3.45, "plateJournalR": 0.10, "plateJournalZ": [-1.08, 0.06],
                  "handSeatR": 0.12, "topZ": TOP, "specTopZ": 1.75})
review("fourth_wheel", views=("three_quarter_back", "three_quarter"), size=800)
close_up("fourth_wheel_close", (2.6, -2.6, -2.3), 2.0, views=((0.5, -1.0, -0.9),), size=800)
