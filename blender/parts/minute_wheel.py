"""Minute wheel: 36-tooth gilt wheel (z 0.1..0.35) driven by the cannon pinion, riveted onto a
10-leaf steel pinion (z 0.4..0.75) that drives the hour wheel. Runs on the mainplate post at
(3.6, 0): bore r 0.25."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
BORE = 0.25
W = G["minuteWheel"]
wz0, wz1 = W["zRange"]
rw = root_radius("minuteWheel")
wheel = toothed("wheel", "minuteWheel", bore=0.42, slot="brass", chamfer=0.03,
                windows=dict(r_in=0.92, r_out=rw - 0.30, n=5, w_in=0.40, w_out=0.30, corner=0.16))
pin = toothed("pinion", "minutePinion", bore=0.42, slot="steel_polished", chamfer=0.025)
core = turned("core", [(BORE, wz0 - 0.03), (0.55, wz0 - 0.03), (0.58, wz0 - 0.01), (0.58, wz0),  # rivet head (dial side of plate)
                       (0.42, wz0), (0.42, wz1),
                       (0.56, wz1), (0.56, 0.40),                                               # collet between wheel and pinion
                       (0.44, 0.40), (0.44, 0.75), (BORE + 0.03, 0.75), (BORE, 0.73)], seg=48, chamfer=0.012)
export_part("minute_wheel", [wheel, pin, core], meta={"postBore": BORE, "z": [wz0 - 0.03, 0.75]})
review("minute_wheel", views=("three_quarter", "three_quarter_back"), size=700)
