"""Caseback crystal: flat sapphire display window, r 15.8, z -5.95 (outer) .. -5.25 (inner face,
kept below zLevels.casebackInner -5.2). Chamfered edges."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
C = CASE
z_out, z_in = C["cb_crys_z"]
cr = lathe("caseback_crystal", [(0, z_out), (C["cb_crys_r"] - 0.1, z_out), (C["cb_crys_r"], z_out + 0.1),
                                (C["cb_crys_r"], z_in - 0.06), (C["cb_crys_r"] - 0.06, z_in), (0, z_in)], seg=160, slot="sapphire")
export_part("caseback_crystal", cr, meta=dict(radius=C["cb_crys_r"], z=[z_out, z_in]))
review("case_caseback_crystal", views=("three_quarter_back",), size=500)
