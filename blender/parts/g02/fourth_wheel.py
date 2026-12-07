"""G-02 fourth (seconds) wheel: the unchanged 8-leaf pinion (third wheel drives it, z -2.4..-2.0) and a
new 84-tooth gilt wheel (m 0.11030, z -1.50..-1.36) at the PLATE end of the arbor, driving the
84-tooth cage wheel 1:1 (wheel-on-wheel teeth, thickness 1.38 m for backlash). Same long arbor as
G-01: bridge pivot tip -3.45 (r 0.075), plate journal r 0.10, seconds-hand seat, tip z +1.69.
Rotating part at the origin; tooth 0 / leaf 0 on +X."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cage_common import *              # noqa: F401,F403
from _gears_common import *             # noqa: F401,F403

reset()
Wk = G["fourthWheel"]
m = Wk["m"]
assert Wk["z"] == 84 and abs(m - M_CAGE) < 1e-9
rw = root_r(84, m)
wz0, wz1 = Wk["zRange"]
bore = 0.19
TOP = 1.69                               # as G-01 (spec says 1.75; see G-01 fourth_wheel.py)
holes = [circle(bore, 48)] + tapered_windows(r_in=0.72, r_out=rw - 0.30, n=6, w_in=0.34, w_out=0.22, corner=0.14)
wheel = extrude("wheel", gear_outline(84, m, thickness=WW_THICK * m, tip_pts=8), wz0, wz1, holes=holes, chamfer=0.02, slot="brass")
pin = toothed("pinion", "fourthPinion", slot="steel_polished", chamfer=0.026)

prof = (pivot_tip(0.075, -3.45, -1) + [
    (0.075, -3.27), (0.16, -3.27), (0.16, -3.23),                   # pivot shoulder
    (0.15, -3.21), (0.19, -2.45), (0.20, -2.42), (0.20, -1.99),     # into / through the pinion
    (0.18, -1.96), (0.17, wz0 - 0.12),                              # arbor down to the wheel
    (0.36, wz0 - 0.09), (0.36, wz0),                                # riveting collet (bridge side)
    (bore, wz0), (bore, wz1),
    (0.33, wz1), (0.30, wz1 + 0.035), (0.23, wz1 + 0.055),          # rivet head (plate side)
    (0.19, wz1 + 0.065), (0.15, -1.16),
    (0.14, -1.13), (0.14, -1.08), (0.10, -1.08),                    # shoulder at the plate jewel
    (0.10, 0.06), (0.13, 0.09), (0.12, 1.62)] + pivot_tip(0.11, TOP, +1))
arbor = turned("arbor", prof, seg=36)
export_part("fourth_wheel", [wheel, pin, arbor],
            meta={"calibre": "G-02", "wheelTeeth": 84, "m": m, "wheelZ": [wz0, wz1], "toothThicknessM": WW_THICK,
                  "pivotR": 0.075, "pivotTip": -3.45, "plateJournalR": 0.10, "plateJournalZ": [-1.08, 0.06],
                  "handSeatR": 0.12, "topZ": TOP, "specTopZ": 1.75})
review("fourth_wheel", views=("three_quarter_back", "three_quarter"), size=700, samples=32)
