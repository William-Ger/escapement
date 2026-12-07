"""Crystal: slightly domed sapphire, closed solid. Flat inner face at z 2.8, edge 18.25, top of the
dome 3.6 at the centre, small chamfer on the top edge. Slot sapphire (runtime: physical transmission)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
C = CASE
R, z0, ze, zt = C["crys_r"], C["crys_z0"], C["crys_edge_top"], C["crys_top"]
rd = R - 0.14                                        # where the dome starts (inside the chamfer)
prof = [(0, z0), (R - 0.05, z0), (R, z0 + 0.05), (R, ze - 0.10), (rd, ze)]
for i in range(1, 24):
    r = rd * (1 - i / 24)
    prof.append((r, ze + (zt - ze) * (1 - (r / rd) ** 2)))
prof.append((0, zt))
cr = lathe("crystal", prof, seg=192, slot="sapphire")
export_part("crystal", cr, meta=dict(radius=R, innerZ=z0, top=zt, edgeTop=ze))
review("case_crystal", views=("side",), size=600)
