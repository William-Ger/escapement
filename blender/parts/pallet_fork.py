"""Pallet fork (Swiss lever): steel lever with entry and exit ruby pallet stones, stone
holders, fork horns + slot, guard dart (bridge side), arbor.  Rotating part, authored at the origin
(= pallet arbor).  HEADING IS BAKED: at rotation 0 the lever points from the pallet arbor
to the balance arbor, i.e. along local direction ALPHA = atan2(P - E) ~ -30.03 deg
(the local +X axis rotated by ALPHA).  Runtime rotation = -forkHalfAngleDeg * S."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _escapement_common as EC

reset()
A = EC.ALPHA
body = extrude("fork", EC.fork_final_outline(), *EC.Z_FORK, holes=[circle(0.118, 32)], chamfer=0.016, slot="steel_polished")
stones = [extrude("stone%d" % s, EC.xform(EC.stone_outline(s), A), *EC.Z_STONE, chamfer=0.007, slot="ruby") for s in (1, -1)]
# guard dart: thin finger under the slot on the bridge side, riveted to the fork by a post
dart = extrude("dart", EC.xform(EC.dart_outline(), A), *EC.Z_GUARD, chamfer=0.01, slot="steel_polished")
pp = EC.rot((EC.DART_POST_X, 0.0), A)
post = cylinder("post", 0.055, *EC.Z_DART_POST, cx=pp[0], cy=pp[1], slot="steel_polished", chamfer=0.01, seg=24)
arbor = lathe("arbor", [(0, -2.15), (0.03, -2.15), (0.05, -2.13), (0.05, -1.945), (0.12, -1.88), (0.12, -1.66), (0.26, -1.64),
                        (0.26, -1.42), (0.18, -1.40), (0.12, -1.40), (0.12, -1.14), (0.05, -1.07), (0.05, -0.92), (0.03, -0.90), (0, -0.90)],
              seg=40, slot="steel_polished", chamfer=0.01)
meta = {"headingDeg": math.degrees(A), "note": "lever axis baked along headingDeg (P->balance); stones z %s, body z %s" % (EC.Z_STONE, EC.Z_FORK),
        "guardDartTipLocal": list(EC.rot((EC.GUARD_X, 0.0), A)), "dartZ": list(EC.Z_GUARD)}
export_part("pallet_fork", [body] + stones + [dart, post, arbor], meta=meta)
review("pallet_fork", views=("three_quarter_back", "bottom", "top"), size=800)
