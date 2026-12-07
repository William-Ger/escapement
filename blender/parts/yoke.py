"""Yoke (wind state).  Flat steel lever in the lever plane, pivoting on a stud at PY.  Its fork
tongue rides in the sliding pinion's groove; its knob is pushed by the setting lever's beak
(from below) and held down by the yoke spring (from above).  Set = rotate ANG_Y about PY."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _keyless_common import *

reset()


circles = yoke_circles()
outline = belt(circles, step=0.03)
yoke = extrude("yoke_body", outline, LZ[0], LZ[1], chamfer=0.045, slot="steel_brushed")
two_tone(yoke)
st = stud("yoke_stud", PY)

export_part("yoke", [yoke, st])
log("fork", FORK, "pivot", PY, "angle", ANG_Y)
review("keyless_yoke", views=("bottom", "three_quarter_back"), size=900, margin=1.05)
