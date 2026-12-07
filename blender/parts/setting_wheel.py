"""Setting wheel (long, z -1.9..+0.35): 20 teeth at the top (z 0.1..0.35) meshing the
intermediate setting wheel, the same 20 teeth repeated at the bottom (z -1.9..-1.42) where the
sliding pinion's contrate teeth engage it in the set position, joined by a turned shank
(r 0.55) that passes through the mainplate. Bore r 0.30 for a pin/post along its axis."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
BORE = 0.30
z0, z1 = G["settingWheel"]["zRange"]
top = toothed("top", "settingWheel", z0=0.10, z1=z1, bore=0.48, slot="steel_polished", chamfer=0.03)
low = toothed("low", "settingWheel", z0=z0, z1=-1.42, bore=0.48, slot="steel_polished", chamfer=0.04)
shank = turned("shank", [(BORE, z0), (0.50, z0), (0.50, -1.43), (0.80, -1.43),            # sleeve through the lower teeth
                         (0.80, -1.36), (0.62, -1.30), (0.55, -1.25),                     # turned collar off the teeth
                         (0.55, 0.02), (0.62, 0.06), (0.80, 0.08), (0.80, 0.11),
                         (0.50, 0.11), (0.50, z1), (BORE, z1)], seg=64, chamfer=0.012)
export_part("setting_wheel", [top, low, shank],
            meta={"bore": BORE, "shankR": 0.55, "shankZ": [-1.42, 0.10], "lowerTeethZ": [z0, -1.42],
                  "upperTeethZ": [0.10, z1], "tipR": round(tip_radius("settingWheel"), 4)})
review("setting_wheel", views=("three_quarter", "front"), size=700)
