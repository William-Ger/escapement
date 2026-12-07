"""Caseback: screwed display-back ring, outer face z -6.2, window r 15.0, six tool notches on the
rim, engraved legend round the window as relief letters standing in a sunk frosted band (reads
correctly seen from the back, i.e. mirrored in X in the movement frame)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
C = CASE
B, P = "case_brushed", "case_polished"
zo = C["cb_z_out"]
BAND = (16.25, 18.70)
band_z = zo + 0.15
prof = [
    (C["cb_win"], zo, P),                            # outer face, inner polished ring
    (BAND[0] - 0.06, zo, P),
    (BAND[0], band_z, B),                            # sunk frosted band
    (BAND[1], band_z, P),
    (BAND[1] + 0.06, zo, P),                         # outer face, outer ring
    (19.55, zo, P),
    (19.95, zo + 0.07, P), (20.22, zo + 0.22, P), (20.37, zo + 0.45, P),
    (C["cb_out"], zo + 0.70, B),                     # knurl-free side
    (C["cb_out"], C["case_z0"], B),                  # top face against the case middle
    (18.55, C["case_z0"], B),                        # thread neck
    (18.55, -4.80, B),
    (17.30, -4.80, B),
    (17.30, C["case_z0"], B),
    (C["cb_crys_r"] + 0.05, C["case_z0"], B),        # crystal bore
    (C["cb_crys_r"] + 0.05, C["cb_crys_z"][0] - 0.02, B),
    (C["cb_win"], C["cb_crys_z"][0] - 0.02, P),      # lip holding the crystal from outside
]
ring = lathe_multi("cb_ring", prof, seg=256)

# six tool notches in the rim
boxes = []
for k in range(6):
    a = math.radians(30 + 60 * k)
    pts = transform2d([(-0.85, 19.75), (0.85, 19.75), (0.85, 21.0), (-0.85, 21.0)], 0, 0, a)
    boxes.append(extrude("notch", round_corners(pts, 0.15), zo - 0.3, zo + 0.78, chamfer=0, slot=B))
notch = join("notches", boxes)
ring = boolean(ring, notch)
# re-slot notch walls polished (they are fresh faces; any face whose centre lies in a notch)
def finish(c, n):
    r = math.hypot(c.x, c.y)
    if r > 19.7 and c.z < zo + 0.8 and abs(n.z) < 0.3 and r < 20.38:
        return P
    return None
names = [m.name for m in ring.data.materials]
for p in ring.data.polygons:
    s = finish(Vector(p.center), Vector(p.normal))
    if s:
        if s not in names:
            ring.data.materials.append(mat(s)); names.append(s)
        p.material_index = names.index(s)

# legend: relief letters, top 0.05 below the outer face, standing on the band floor
FONT = "Futura.ttc"
H = 0.78


def legend(body, top):
    # build at z=0..depth with tops +Z, then flip (x,y,z)->(-x,y,-z) about the band so it reads from the back
    t = text_mesh(body, FONT, H, 0.0, depth=band_z - zo - 0.005, spacing=1.28, res=3, ref="H", slot=P, embed=0.02, name="legend")
    mid = 17.47
    R = (mid - H / 2) if top else (mid + H / 2)
    arc_wrap(t, R, top=top)
    xform(t, lambda p: (-p[0], p[1], band_z - p[2]))
    return t


top_txt = legend("STAINLESS STEEL  ·  SAPPHIRE CRYSTAL  ·  5 ATM", True)
bot_txt = legend("GERSTUNG  ·  %s  ·  HAND-WOUND" % SPEC["name"].upper(), False)
export_part("caseback", [ring, top_txt, bot_txt], meta=dict(windowR=C["cb_win"], outerZ=zo, notches=6))
review("case_caseback", views=("bottom", "three_quarter_back"), size=900)
