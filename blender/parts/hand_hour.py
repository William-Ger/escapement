"""Hour hand: blued leaf hand, tip r ~10.4, boss hole r 0.75 on the hour wheel tube.
Blade bottom at z 1.72 (raised 0.02 over zLevels.hourHand so it clears the seconds hand at the
sub-dial); a pipe collar reaches down to z 1.50 round the tube."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
C = CASE
parts = leaf_hand("hand_hour", C["hour_z"], tip=10.4, W=0.92, neck=0.32, hole=0.75, boss_r=1.30,
                  collar=(1.0, 1.50), t_edge=0.06, t_mid=0.15)
export_part("hand_hour", parts, meta=dict(tip=10.4, bladeZ=C["hour_z"], hole=0.75))
review("case_hand_hour", views=("three_quarter", "top"), size=700)
