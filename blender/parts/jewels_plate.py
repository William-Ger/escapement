"""Plate-side jewels: centre, third, fourth, escape, pallet, balance (+ balance cap jewel).
Working face flush with the plate's bridge-side face (z -1.0), oil sink facing the dial."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _structure_common as S

reset()
objs = []
T = S.PLATE_JEWEL_T
for jn, c, jr, rh, sr in S.PLATE_JEWELS:
    objs.append(S.jewel(jn, c, jr, T, rh, S.PLATE_Z[0], +1, seg=48 if jr < 0.6 else 64))
# balance cap jewel (endstone) sitting in the dial-side sink just above the hole jewel
# (G-02: the plate jewel on that axis carries the cage's lower pivot and has no cap)
z0 = S.PLATE_Z[0] + T + 0.02
for jn, c, jr, rh, sr in [j for j in S.PLATE_JEWELS if j[0] == "balance"]:
    cap = S.lathe_at("balance_cap", [(0, z0), (0.50, z0), (0.53, z0 + 0.03), (0.53, z0 + 0.08), (0.42, z0 + 0.13), (0, z0 + 0.15)], c, seg=48, slot="ruby")
    objs.append(cap)
S.report_tris(objs)
export_part("jewels_plate", objs, meta={"jewels": {n: {"xy": list(c), "r": jr, "hole": rh, "z": [S.PLATE_Z[0], S.PLATE_Z[0] + T]} for n, c, jr, rh, sr in S.PLATE_JEWELS},
                                        **({} if S.G02 else {"balanceCap": {"z": [z0, z0 + 0.15], "r": 0.53}})})
S.closeup("jewels_plate_close", (S.X_BAL[0], S.X_BAL[1], -0.8), 0.8, [(0.4, -0.5, 1.0)], size=700, samples=48)
