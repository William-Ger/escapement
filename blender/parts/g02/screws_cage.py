"""G-02 blued screws riding on the cage (cage frame, origin on the cage axis): three upper-bar screws
into the pillars, the hairspring-stud screw, the escape-cock screw and the two pallet-cock screws
(G-01 pallet-bridge screws scaled 0.6). Heads sit in counterbores; nothing rises past z -3.335."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cage_common import *              # noqa: F401,F403
from watchlib import *

reset()
objs = []
for k, a in enumerate(PILLAR_ANG):
    objs += EC.bl_screw("bar%d" % k, polar(PILLAR_R, a), -3.335, 0.20, 0.075, slot="blued_steel", slot_angle=a + 40,
                        shank_len=0.15, shank_r=0.09)
objs += EC.bl_screw("stud", polar(STUD_RC, STUD_ANG), -3.325, 0.12, 0.055, slot="blued_steel", slot_angle=STUD_ANG,
                    shank_len=0.1, shank_r=0.055)
objs += EC.bl_screw("escape_cock", ESC_FOOT, Z_ESC_COCK[0] - 0.025, 0.20, 0.07, slot="blued_steel", slot_angle=75,
                    shank_len=0.15, shank_r=0.09)
for i, f in enumerate(PAL_FEET):
    objs += EC.bl_screw("pallet_cock%d" % i, f, zmap(-2.25 + 0.008), 0.235 * SC, 0.12 * SC, slot="blued_steel",
                        slot_angle=35 + 70 * i, shank_len=0.25 * SC, shank_r=0.11 * SC)
export_part("screws_cage", objs, meta={"calibre": "G-02", "frame": "cage",
                                       "screws": {"bar": [[round(v, 4) for v in polar(PILLAR_R, a)] for a in PILLAR_ANG],
                                                  "stud": [round(v, 4) for v in polar(STUD_RC, STUD_ANG)],
                                                  "escapeCock": list(ESC_FOOT), "palletCock": [[round(v, 4) for v in f] for f in PAL_FEET]}})
