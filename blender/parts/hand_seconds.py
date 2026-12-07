"""Seconds hand: blued needle, tip r 3.6, counterweight tail, hole r 0.12 on the fourth arbor.
Authored at the origin (runtime places it at arbors.fourth = (0, -7.5)). Blade z 1.60..1.68."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
C = CASE
parts = seconds_hand("hand_seconds", C["seconds_z"], tip=3.6, tail=1.15, hole=0.12)
export_part("hand_seconds", parts, meta=dict(tip=3.6, bladeZ=C["seconds_z"], hole=0.12))
review("case_hand_seconds", views=("three_quarter", "top"), size=700)
