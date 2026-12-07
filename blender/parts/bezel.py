"""Bezel: polished stepped ring on the case middle (z 2.2..3.33) holding the crystal. Inner flat
step round the crystal, a small riser, then a gently concave polished slope to the outer edge."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
C = CASE
B, P = "case_brushed", "case_polished"
top, rc, ro = C["bez_top"], C["crys_r"] + 0.05, C["bez_out"]
slope = []
for i in range(9):                                   # concave slope from the riser foot to the outer edge
    t = i / 8
    r = 19.05 + (ro - 0.12 - 19.05) * t
    z = (top - 0.13) - (top - 0.13 - 2.66) * (t ** 1.35)
    slope.append((r, z, P))
prof = [
    (C["crys_seat_r"], C["case_z1"], B),             # bottom face on the case middle
    (ro, C["case_z1"], P),                           # outer band
    (ro, 2.48, P),
] + list(reversed([(r, z, P) for (r, z, _) in slope])) + [
    (18.98, top - 0.05, P),                          # riser
    (18.92, top, P),                                 # inner flat step
    (rc + 0.04, top, P),
    (rc, top - 0.04, B),                             # crystal wall
    (rc, C["crys_z0"] - 0.03, B),                    # crystal seat ledge
    (C["crys_seat_r"], C["crys_z0"] - 0.03, B),
]
bez = lathe_multi("bezel", prof, seg=256)
export_part("bezel", bez, meta=dict(crystalBoreR=rc, seatZ=C["crys_z0"] - 0.03, top=top))
review("case_bezel", views=("three_quarter", "side"), size=700)
