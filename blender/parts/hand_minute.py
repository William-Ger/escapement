"""Minute hand: blued leaf hand, tip r ~15.9 (reaches into the railroad track), boss hole r 0.45
on the cannon pinion. Blade bottom at zLevels.minuteHand (2.0)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
C = CASE
parts = leaf_hand("hand_minute", C["minute_z"], tip=15.9, W=0.74, neck=0.26, hole=0.45, boss_r=1.05,
                  collar=(0.70, 1.94), t_edge=0.06, t_mid=0.15)
export_part("hand_minute", parts, meta=dict(tip=15.9, bladeZ=C["minute_z"], hole=0.45))
review("case_hand_minute", views=("three_quarter", "top"), size=700)
