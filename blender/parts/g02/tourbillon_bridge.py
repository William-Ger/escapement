"""G-02 tourbillon bridge: STATIC, full movement coordinates. A slim rhodium bar (z -4.0..-3.5) with
polished anglage spanning the cage from two feet on the plate outside the cage swing (r 5.6), a round
boss over the cage axis carrying the cage's upper jewel (ruby, working face flush with the underside
z -3.5) in a gold chaton, and two blued screws through the feet. Feet clear the 84-tooth fourth wheel,
the barrel / train bridges and the crown wheel (see _structure_common G-02 layout)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cage_common import *              # noqa: F401,F403
from watchlib import *
import _structure_common as S

reset()
Z0, Z1 = S.TB_Z
C = S.X_CAGE
A = S.ANGLAGE
CHATON = (0.36, 0.62)
outline = S.tourbillon_bridge_outline()
loops = [S.loop(outline, lo=(A, A), hi=(0.04, 0.04), lo_mat=1, hi_mat=0),
         S.loop(S.circ(C, CHATON[1] + 0.005, 72), lo=(0.03, 0.03), lo_mat=1, wall_mat=1, hole=True)]
for f in S.TB_FEET:
    loops.append(S.loop(S.circ(f, 0.47, 48), lo=(0.10, 0.10), lo_mat=1, hole=True))
slab = S.prism("slab", loops, Z0, Z1)
feet = [S.prism("foot%d" % k, [S.loop(S.circ(f, S.TB_FOOT_R, 96), hi=(0.03, 0.03))], S.FOOT_TOP, S.FOOT_BOT)
        for k, f in enumerate(S.TB_FEET)]
chaton = S.lathe_at("chaton", [(CHATON[0], Z1 - 0.02), (CHATON[1], Z1 - 0.02), (CHATON[1], Z0 + 0.02), (CHATON[1] - 0.05, Z0 - 0.03),
                               (CHATON[0] + 0.06, Z0 - 0.03), (CHATON[0], Z0 + 0.01)], C, seg=64, slot="gold")
jewel = S.jewel("jewel", C, CHATON[0], 0.22, 0.105, Z1, -1, seg=48)
screws = [S.screw("screw%d" % k, f, S.FOOT_TOP, head_r=0.45, head_h=0.30, slot_angle=0.6 + 1.1 * k, shank=1.0)
          for k, f in enumerate(S.TB_FEET)]
objs = [slab] + feet + [chaton, jewel] + screws
S.report_tris(objs)
export_part("tourbillon_bridge", objs, meta={"calibre": "G-02", "frame": "movement", "z": [Z0, Z1],
                                              "feet": [{"xy": [round(v, 4) for v in f], "r": S.TB_FOOT_R, "z": [S.FOOT_TOP, S.FOOT_BOT]} for f in S.TB_FEET],
                                              "screws": [[round(v, 4) for v in f] for f in S.TB_FEET],
                                              "jewel": {"xy": list(C), "r": CHATON[0], "hole": 0.105, "z": [Z1 - 0.22, Z1]},
                                              "chaton": {"r": list(CHATON)}})
review("tourbillon_bridge", views=("bottom", "three_quarter_back"), size=800, samples=32)
