"""G-02 tourbillon bridge (skeleton revision): STATIC, movement coordinates. A polished-steel crescent
(z -4.0..-3.5) spanning the cage from two feet on the plate outside the cage swing (r 5.6): each arm
flares out of its foot, pinches to a waist and swells into a round hub over the cage axis that carries
the cage's upper jewel (ruby, working face flush with the underside z -3.5) in a gold chaton. Deep
polished bevel (anglage 0.18) on the visible face, two blued screws through the feet."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CALIBRE", "g02")
from _cage_common import *              # noqa: F401,F403
from watchlib import *
import _structure_common as S
from _skel_layout import tb_bridge_layout, TB
from _skel_build import loops_from

reset()
Z0, Z1 = S.TB_Z
C = S.X_CAGE
A = 0.18
CHATON = (0.36, 0.62)
POL = ("steel_polished", "steel_polished")
G, D = tb_bridge_layout()
loops, outers, holes = loops_from(G, D, outer=dict(lo=(A, A), hi=(0.05, 0.05), lo_mat=1, hi_mat=1))
assert len(outers) == 1 and not holes, (len(outers), len(holes))
loops.append(S.loop(S.circ(C, CHATON[1] + 0.005, 72), lo=(0.05, 0.05), lo_mat=1, wall_mat=1, hole=True))
for f in S.TB_FEET:
    loops.append(S.loop(S.circ(f, 0.47, 48), lo=(0.10, 0.10), lo_mat=1, hole=True))
slab = S.prism("slab", loops, Z0, Z1, slots=POL)
feet = [S.prism("foot%d" % k, [S.loop(S.circ(f, S.TB_FOOT_R, 96), hi=(0.03, 0.03), hi_mat=1)], S.FOOT_TOP, S.FOOT_BOT, slots=POL)
        for k, f in enumerate(S.TB_FEET)]
chaton = S.lathe_at("chaton", [(CHATON[0], Z1 - 0.02), (CHATON[1], Z1 - 0.02), (CHATON[1], Z0 + 0.02), (CHATON[1] - 0.05, Z0 - 0.03),
                               (CHATON[0] + 0.06, Z0 - 0.03), (CHATON[0], Z0 + 0.01)], C, seg=64, slot="gold")
jewel = S.jewel("jewel", C, CHATON[0], 0.22, 0.105, Z1, -1, seg=48)
screws = [S.screw("screw%d" % k, f, S.FOOT_TOP, head_r=0.45, head_h=0.30, slot_angle=0.6 + 1.1 * k, shank=1.0)
          for k, f in enumerate(S.TB_FEET)]
objs = [slab] + feet + [chaton, jewel] + screws
S.report_tris(objs)
export_part("tourbillon_bridge", objs, meta={"calibre": "G-02", "frame": "movement", "z": [Z0, Z1], "style": "skeleton",
                                              "outline": [[round(p[0], 3), round(p[1], 3)] for p in outers[0]],
                                              "shape": TB, "anglage": A, "slots": {"all": "steel_polished", "chaton": "gold"},
                                              "feet": [{"xy": [round(v, 4) for v in f], "r": S.TB_FOOT_R, "z": [S.FOOT_TOP, S.FOOT_BOT]} for f in S.TB_FEET],
                                              "screws": [[round(v, 4) for v in f] for f in S.TB_FEET],
                                              "jewel": {"xy": list(C), "r": CHATON[0], "hole": 0.105, "z": [Z1 - 0.22, Z1]},
                                              "chaton": {"r": list(CHATON)}})
review("tourbillon_bridge", views=("bottom", "three_quarter_back"), size=900, samples=32)
