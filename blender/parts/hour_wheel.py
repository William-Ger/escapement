"""Hour wheel: 40-tooth gilt wheel (z 0.45..0.7) driven by the minute pinion, with a tube to
z +1.8 riding over the cannon pinion tube (bore r 0.56 over r 0.50). Hour-hand seat r 0.745
over z 1.45..1.8 (hand_hour hole r 0.75); tube r 0.80 below it."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
BORE = 0.56
W = G["hourWheel"]
wz0, wz1 = W["zRange"]
rw = root_radius("hourWheel")
wheel = toothed("wheel", "hourWheel", bore=0.98, slot="brass", chamfer=0.03,
                windows=dict(r_in=1.25, r_out=rw - 0.28, n=6, w_in=0.42, w_out=0.34, corner=0.14))
tube = turned("tube", [(BORE, wz0), (1.0, wz0), (1.0, wz1),               # hub boss through the wheel
                       (1.0, wz1 + 0.06), (0.94, wz1 + 0.10), (0.80, wz1 + 0.12),
                       (0.80, 1.42), (0.77, 1.45), (0.745, 1.45),         # shoulder for the hour hand
                       (0.745, 1.775), (0.72, 1.80), (BORE, 1.80)], seg=64, slot="brass", chamfer=0.012)
export_part("hour_wheel", [wheel, tube], meta={"bore": BORE, "tubeOuterR": 0.80, "hourHandSeatR": 0.745, "hourHandSeatZ": [1.45, 1.80]})
review("hour_wheel", views=("three_quarter", "front"), size=700)
