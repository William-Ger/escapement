"""Escape wheel: 15 club-foot teeth (tip r 2.4), thin polished steel with 5 spokes,
7-leaf pinion (m 0.11) and a fine arbor.  Rotating part, authored at the origin.
Tooth 0 is centred on +X (club centre); its toe (locking corner) is at +a_toe().
The club sole is the conjugate of the pallets' locking corners under the SPEC motion."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _escapement_common as EC

reset()
z0, z1 = EC.Z_WHEEL
holes = [circle(0.135, 32)] + spoke_windows(r_in=0.44, r_out=1.42, n=5, spoke=0.17, corner=0.14, phase=math.radians(12))
wheel = extrude("wheel", EC.escape_outline(), z0, z1, holes=holes, chamfer=0.01, slot="steel_polished")
p = SPEC["gears"]["escapePinion"]
pin = gear("pinion", p["z"], p["m"], *p["zRange"], pinion=True, slot="steel_polished", chamfer=0.018)
collet = tube("collet", 0.12, 0.34, -1.93, z0, slot="steel_polished", chamfer=0.025)
arbor = lathe("arbor", [(0, -3.45), (0.035, -3.45), (0.055, -3.43), (0.055, -3.31), (0.15, -3.22), (0.15, -2.36), (0.21, -2.33),
                        (0.21, -2.29), (0.15, -2.26), (0.15, -1.93), (0.13, -1.93), (0.13, -1.62), (0.2, -1.6), (0.2, -1.56), (0.13, -1.54),
                        (0.13, -1.17), (0.055, -1.09), (0.055, -0.93), (0.035, -0.9), (0, -0.9)], seg=40, slot="steel_polished", chamfer=0.01)
meta = {"toeAngleDeg": EC.a_toe(), "clubSpanDeg": EC.club_span(), "toeRadius": EC.R_TOE, "heelRadius": EC.R_HEEL,
        "note": "tooth 0 centred on +X; toe at +toeAngleDeg; escapePhaseDeg in spec/meta/escapement.json"}
ob = export_part("escape_wheel", [wheel, pin, collet, arbor], meta=meta)
review("escape_wheel", views=("three_quarter_back", "bottom"), size=800)
fr = EC.bl_frame((1.2, -0.9, -1.9), (2.6, 0.9, -1.5))
review("escape_wheel_teeth", target=[fr], views=((0.5, -0.3, -1.0),), size=800, margin=1.1)
