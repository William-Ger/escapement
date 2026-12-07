"""Intermediate setting wheel: 28-tooth steel wheel (z 0.1..0.35) between the minute wheel and
the setting wheel. Runs on a post: bore r 0.30. NOTE the spec arbor XY (7.8, 0) does not mesh;
the meshing position is (8.4, 0) (see spec/meta/gears.json)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
BORE = 0.30
z0, z1 = G["intermediateSettingWheel"]["zRange"]
rr = root_radius("intermediateSettingWheel")
disk = toothed("disk", "intermediateSettingWheel", bore=BORE, slot="steel_polished", chamfer=0.03)
# dial-side face: shallow recessed field with 45 deg bevels and a raised hub ring
cut = lathe("cut", [(0, z1 + 0.1), (rr - 0.18 + 0.1, z1 + 0.1), (rr - 0.18 - 0.06, z1 - 0.06),
                    (0.78, z1 - 0.06), (0.70, z1 + 0.02), (0, z1 + 0.02)], seg=128, slot="steel_polished")
disk = shade(boolean(disk, cut), 22.0)
export_part("intermediate_setting_wheel", [disk], meta={"postBore": BORE, "meshingXY": [8.4, 0]})
review("intermediate_setting_wheel", views=("three_quarter",), size=700)
clay_review("intermediate_setting_wheel_clay", views=("three_quarter",), size=700)
