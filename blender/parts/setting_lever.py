"""Setting lever (wind state).  Flat steel lever in the lever plane at stem height, pivoting on a
shouldered stud at PS.  Its pin rides in the stem's groove; its beak knob pushes the yoke's knob.
Pulling the stem 0.8 mm rocks it +ANG_S about PS (CCW seen from the dial)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _keyless_common import *

reset()


circles = setting_lever_circles()
outline = belt(circles, step=0.03)
lever = extrude("setting_lever_body", outline, LZ[0], LZ[1], chamfer=0.045, slot="steel_brushed")
two_tone(lever)

# the pin: a hardened round pin pressed through the tongue end, standing 0.05 proud each side
pin = lathe("sl_pin", [(0, LZ[0] - 0.05), (PIN_R - 0.03, LZ[0] - 0.05), (PIN_R, LZ[0] - 0.02),
                       (PIN_R, LZ[1] + 0.02), (PIN_R - 0.03, LZ[1] + 0.05), (0, LZ[1] + 0.05)], seg=32)
pin.location.x, pin.location.y = PIN
apply(pin)
st = stud("sl_stud", PS)

export_part("setting_lever", [lever, pin, st])
log("pin", PIN, "pivot", PS, "angle", ANG_S, "knobA", KNOB_A, KNOB_A_R, "knobB", KNOB_B, KNOB_B_R, "gaps", [round(g, 4) for g in KNOB_GAPS])
review("keyless_setting_lever", views=("bottom", "three_quarter_back"), size=900, margin=1.05)
