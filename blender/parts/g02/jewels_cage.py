"""G-02 jewels riding on the cage (cage frame, origin on the cage axis): balance lower hole jewel +
cap (cage hub, working face z -1.50), balance upper hole jewel + cap (upper bar, face -3.05), escape
lower jewel (platform, the arbor's journal runs through it) and upper jewel (escape cock), pallet
lower jewel (platform) and upper jewel (pallet cock, G-01 jewel scaled 0.6). Eight jewels; with the
two pallet stones, the impulse jewel, the plate (4), train/barrel bridge (3) and tourbillon bridge (1)
jewels the calibre has 19."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cage_common import *              # noqa: F401,F403
from watchlib import *
import _structure_common as S

reset()
F = JEWEL_FACE_LO
objs = [
    S.jewel("balance_lower", (0.0, 0.0), 0.28, 0.10, 0.03, F, +1, seg=40),
    S.lathe_at("balance_lower_cap", [(0, -1.395), (0.26, -1.395), (0.27, -1.385), (0.27, -1.37), (0.24, -1.362), (0, -1.362)], (0, 0), seg=40, slot="ruby"),
    S.jewel("pallet_lower", P_C, 0.22, 0.10, 0.035, F, +1, seg=32),
    S.jewel("escape_lower", E_C, 0.26, 0.12, 0.05, F, +1, seg=36),
    S.jewel("escape_upper", E_C, 0.25, 0.12, 0.04, Z_ESC_COCK[1], -1, seg=36),
    S.jewel("balance_upper", (0.0, 0.0), 0.28, 0.12, 0.03, Z_BAR[1], -1, seg=40),
    S.lathe_at("balance_upper_cap", [(0, -3.222), (0.24, -3.222), (0.27, -3.214), (0.27, -3.19), (0.26, -3.18), (0, -3.18)], (0, 0), seg=40, slot="ruby"),
]
z0, z1 = EC.Z_PALLET_BRIDGE            # G-01 pallet-bridge jewel, scaled
pr = [(0.055, z0 + 0.03), (0.14, z0 + 0.03), (0.272, z0 + 0.015), (0.272, z1 - 0.025), (0.055, z1 - 0.025)]
objs.append(S.lathe_at("pallet_upper", [(r * SC, zmap(z)) for r, z in pr], P_C, seg=32, slot="ruby"))
S.report_tris(objs)
export_part("jewels_cage", objs, meta={"calibre": "G-02", "frame": "cage", "count": len(objs) - 2,
                                       "jewels": {"balanceLower": {"xy": [0, 0], "z": [F, F + 0.10]},
                                                  "balanceUpper": {"xy": [0, 0], "z": [Z_BAR[1] - 0.12, Z_BAR[1]]},
                                                  "escapeLower": {"xy": [round(v, 4) for v in E_C], "z": [F, F + 0.12]},
                                                  "escapeUpper": {"xy": [round(v, 4) for v in E_C], "z": [Z_ESC_COCK[1] - 0.12, Z_ESC_COCK[1]]},
                                                  "palletLower": {"xy": [round(v, 4) for v in P_C], "z": [F, F + 0.10]},
                                                  "palletUpper": {"xy": [round(v, 4) for v in P_C]}},
                                       "caps": ["balanceLower", "balanceUpper"]})
