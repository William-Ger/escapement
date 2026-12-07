"""Cannon pinion: polished steel 12-leaf pinion at z 0.1..0.35 with a long tube to z +2.1 that
carries the minute hand. Friction-fitted on the centre arbor (bore r 0.30 over the arbor's r 0.29).
Minute-hand seat: r 0.445 over z 1.88..2.1 (hand_minute hole r 0.45)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
BORE = 0.30
pin = toothed("pinion", "cannonPinion", bore=0.50, slot="steel_polished", chamfer=0.025)
tube = turned("tube", [(BORE, 0.10), (0.55, 0.10), (0.55, 0.35),        # inside the leaves
                       (0.50, 0.38), (0.50, 1.80),                       # tube (hour wheel rides over it)
                       (0.475, 1.85), (0.475, 1.88), (0.445, 1.88),      # shoulder for the minute hand
                       (0.445, 2.075), (0.42, 2.10), (BORE + 0.02, 2.10), (BORE, 2.08)], seg=48, chamfer=0.01)
export_part("cannon_pinion", [pin, tube],
            meta={"bore": BORE, "tubeOuterR": 0.50, "minuteHandSeatR": 0.445, "minuteHandSeatZ": [1.88, 2.10]})
review("cannon_pinion", views=("three_quarter", "front"), size=700)
