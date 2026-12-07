"""Barrel lid (cover): snaps into the drum groove at the -Z end. Outer face is the snailed face
(runtime texture on the planar UVs). Opening notch on the rim at local +Y."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
BORE, R = 0.905, 7.115
prof = [(BORE, -2.70), (1.25, -2.70), (1.27, -2.68),            # raised bearing ring round the bore (45 deg)
        (R - 0.03, -2.68), (R, -2.65), (R, -2.58),              # rim, sits on the drum step at -2.58
        (1.72, -2.58), (1.60, -2.555), (BORE, -2.555)]          # inner boss (stays clear of z -2.55)
lid = lathe("lid", prof, seg=192, slot="brass", chamfer=0.012)
# opening notch for the case-opener blade, on the rim at +Y
notch = extrude("notch", round_corners([(-0.32, 6.82), (0.32, 6.82), (0.32, 7.4), (-0.32, 7.4)], 0.1, steps=4),
                -2.75, -2.645, chamfer=0.0, slot="brass")
lid = shade(bevel(boolean(lid, notch), width=0.012, segments=2, angle=50.0), 22.0)
export_part("barrel_lid", [lid], meta={"bore": BORE, "radius": R, "z": [-2.70, -2.555]})
review("barrel_lid", views=("three_quarter_back", "bottom"), size=800)
clay_review("barrel_lid_notch", views=((0.2, 0.6, -1.0),), close=((0, 7.0, -2.65), 1.6), size=700)
