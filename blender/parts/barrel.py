"""Barrel drum: gilt drum, floor at the plate end carrying the 78 teeth as a ring round its rim,
open towards -Z where the snailed lid snaps into a groove. Inner radius 7.0; the annulus
r 1.3..7.0, z -2.55..-1.3 is left empty for the runtime mainspring except the barrel hook,
whose steep (catching) face lies on local +X (angle 0) at r 6.78..7.0."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
R_IN, R_OUT, R_GROOVE = 7.0, 7.42, 7.14
BORE = 0.905

prof = [(BORE, -1.30), (BORE, -1.08), (1.55, -1.08), (1.63, -1.12),       # floor hub (plate side)
        (R_OUT, -1.12), (R_OUT, -2.63), (R_OUT - 0.07, -2.70),             # outer wall, rim chamfer
        (R_GROOVE, -2.70), (R_GROOVE, -2.58),                               # lid groove
        (R_IN, -2.58), (R_IN, -1.36), (R_IN - 0.06, -1.30)]                 # inner wall + floor fillet
drum = lathe("drum", prof, seg=192, slot="brass", chamfer=0.015)
teeth = toothed("teeth", "barrelTeeth", holes=[circle(7.2, 192)], slot="brass", chamfer=0.03)
drum = boolean(drum, teeth, op="UNION")

# barrel hook: a small wedge on the inner wall; steep face radial on angle 0, ramp towards +theta
def ra(r, a):
    return (r * math.cos(a), r * math.sin(a))
hook_pts = round_corners([ra(7.06, -0.004), ra(6.78, 0.0), ra(6.78, 0.025), ra(7.06, 0.13)], 0.03, steps=3)
hook = extrude("hook", hook_pts, -2.35, -1.48, chamfer=0.02, slot="brass")

export_part("barrel", [drum, hook],
            meta={"innerRadius": R_IN, "outerWallRadius": R_OUT, "floorZ": [-1.30, -1.08], "rimZ": -2.70,
                  "lidGroove": {"r": R_GROOVE, "z": [-2.70, -2.58]}, "bore": BORE,
                  "hook": {"angleDeg": 0.0, "steepFace": "radial at angle 0, ramp towards +theta",
                           "r": [6.78, 7.0], "z": [-2.35, -1.48]}})
review("barrel", views=("three_quarter_back", "three_quarter"), size=800)
close_up("barrel_teeth", (7.2, -0.5, -1.6), 2.0, views=((0.9, -0.5, 0.6),), size=800)
close_up("barrel_inside", (6.5, 0.4, -1.9), 2.4, views=((-0.6, -0.5, -1.0),), size=800)
