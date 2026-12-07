"""G-02 train bridge (skeleton revision): open-worked to arms and bosses (see _skel_layout.train_bridge_layout),
flats `ruthenium` (web: Geneva stripes), anglage `steel_polished`. Every seat of the G-01/G-02 train bridge
is kept in place: jewels, screws, feet (rim foot + pillar)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CALIBRE", "g02")
from watchlib import *
import _structure_common as S
from _skel_layout import train_bridge_layout
from _skel_build import loops_from, check_seats

assert G02
reset()
NAME = "train_bridge"
SLOTS = ("ruthenium", S.POLISH)
A = S.ANGLAGE
G, D = train_bridge_layout()
loops, outers, holes = loops_from(G, D, outer=dict(lo=(A, A), hi=(0.04, 0.04), lo_mat=1, hi_mat=1),
                                  hole=dict(lo=(A, A), hi=(0.04, 0.04), lo_mat=1, hi_mat=1))
assert len(outers) == 1, len(outers)
print("[%s] windows: %d" % (NAME, len(holes)))
seats = [("jewel sink " + jn, c, sr) for jn, c, jr, sr in S.BRIDGE_JEWELS[NAME]]
for jn, c, jr, sr in S.BRIDGE_JEWELS[NAME]:
    loops.append(S.loop(S.circ(c, jr, 64), lo=(sr - jr, S.BR_BOT - S.BR_TOP - S.BRIDGE_JEWEL_T), hi=(0.02, 0.02), lo_mat=1, wall_mat=1, hole=True))
for s in S.TRAIN_SCREWS:
    loops.append(S.loop(S.circ(s, S.SCREW_HOLE_R, 64), lo=(0.15, 0.15), lo_mat=1, hole=True))
    seats.append(("screw", s, S.SCREW_HOLE_R + 0.15))
check_seats(G, D, seats, label=NAME)
slab = S.prism("slab", loops, S.BR_TOP, S.BR_BOT, slots=SLOTS)
feet = [S.prism(f"foot{k}", [S.loop(p, hi=(0.03, 0.03), hi_mat=1)], S.FOOT_TOP, S.FOOT_BOT, slots=SLOTS) for k, p in enumerate(S.feet_polys(NAME))]
objs = [slab] + feet
S.report_tris(objs)
export_part(NAME, objs, meta={"calibre": "G-02", "style": "skeleton", "note": "static, movement coordinates",
                              "outline": [[round(p[0], 3), round(p[1], 3)] for p in outers[0]],
                              "windows": [[[round(p[0], 3), round(p[1], 3)] for p in h] for h in holes],
                              "slots": {"flats": "ruthenium", "anglage": "steel_polished"}})
review(NAME, views=("bottom", "three_quarter_back"), size=1000, samples=32)
