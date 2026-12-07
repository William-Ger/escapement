"""G-02 hand hour: open-worked sword hand in polished steel with a lume tip; same length (tip 10.4),
bore (r 0.75), collar (1.0, 1.50) and blade z as the G-01 hand. Rotates about the centre arbor."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CALIBRE", "g02")
from _case_common import *               # noqa: F401,F403
from _hands import skeleton_hand

assert G02
reset()
z = CASE["hour_z"]
parts, info = skeleton_hand("hand_hour", z, L=10.4, W=1.40, neck=0.46, hole=0.75, boss_r=1.30, collar=(1.0, 1.50), frame=0.24, lume_len=3.6)
export_part("hand_hour", parts, meta=dict(calibre="G-02", style="skeleton sword", tip=10.4, bladeZ=z, hole=0.75, collar=list((1.0, 1.50)), **info))
review("hand_hour", views=("top", "three_quarter"), size=800, samples=32)
