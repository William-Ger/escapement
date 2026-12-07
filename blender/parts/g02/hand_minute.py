"""G-02 hand minute: open-worked sword hand in polished steel with a lume tip; same length (tip 15.9),
bore (r 0.45), collar (0.70, 1.94) and blade z as the G-01 hand. Rotates about the centre arbor."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CALIBRE", "g02")
from _case_common import *               # noqa: F401,F403
from _hands import skeleton_hand

assert G02
reset()
z = CASE["minute_z"]
parts, info = skeleton_hand("hand_minute", z, L=15.9, W=1.10, neck=0.36, hole=0.45, boss_r=1.05, collar=(0.70, 1.94), frame=0.21, lume_len=4.6)
export_part("hand_minute", parts, meta=dict(calibre="G-02", style="skeleton sword", tip=15.9, bladeZ=z, hole=0.45, collar=list((0.70, 1.94)), **info))
review("hand_minute", views=("top", "three_quarter"), size=800, samples=32)
