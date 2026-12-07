"""Case middle: 43 mm drum (r 18.6..21.5, z -5.0..2.2) with a polished rehaut cone over the dial
edge, four curved tapering lugs for a 22 mm strap (drilled spring-bar holes), crown tube on +X at
z -2.6. Finish: brushed flank and lug tops, polished chamfers / lug bevels / outer lug flanks."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

reset()
C = CASE
B, P = "case_brushed", "case_polished"
SEG = 256

# ---------------------------------------------------------------- drum (lathe)
prof = [
    (C["case_in"], C["case_z0"], B),                 # bottom face (under caseback)
    (20.55, C["case_z0"], P),                        # lower polished round-over
    (20.98, -4.92, P), (21.26, -4.70, P), (21.43, -4.35, P),
    (21.50, -3.90, B),                               # brushed flank
    (21.50, 1.40, P),                                # top polished chamfer
    (21.00, 2.20, B),                                # top face (under the bezel)
    (C["reh_r1"], C["case_z1"], P),                  # rehaut cone (polished)
    (C["reh_r0"], C["reh_z0"], B),                   # rehaut underside, sits just above dial
    (C["seat_r"], C["reh_z0"], B),
    (C["seat_r"], 0.95, B),
    (C["case_in"], 0.95, B),                         # movement bore down to the bottom
]
drum = lathe_multi("drum", prof, seg=SEG)

# crown-tube bore through the flank
bore = cylinder("bore", C["crown_tube_r_in"], 16.5, 23.0, slot=B, chamfer=0, seg=40)
bore.rotation_euler.y = math.pi / 2
bore.location.z = C["stem_z"]
apply(bore)
# cylinder() builds along z then we rotated: z range 16.5..23 -> x range (rotation maps z->x)
drum = boolean(drum, bore)

ctube = tube("ctube", C["crown_tube_r_in"], C["crown_tube_r_out"], 21.0, C["crown_tube_x1"], slot=P, chamfer=0.06, seg=48)
ctube.rotation_euler.y = math.pi / 2
ctube.location.z = C["stem_z"]
apply(ctube)


# ---------------------------------------------------------------- lugs (loft with authored bevels)
def lug_section(y, inset=0.0):
    s = max(0.0, min(1.0, (y - 16.0) / (C["lug_tip"] - 16.0)))
    # plan-view fillet: the outer flank sweeps out to meet the drum circle
    a, yt = 1.0, 18.3
    y0 = math.sqrt(C["case_out"] ** 2 - (C["lug_out"] + a) ** 2)
    flare = a * max(0.0, min(1.0, (yt - y) / (yt - y0))) ** 2
    xi = C["lug_in"] + inset
    xo = C["lug_out"] - 0.75 * s ** 1.3 + flare - inset
    t = lug_top(y) - inset
    b = lug_bot(y) + inset
    cb, cti = 0.16, 0.14
    rr = 0.85 - 0.2 * s                                  # rounded polished top-outer edge
    pts = [(xi, y, b + cb), (xi + cb, y, b), (xo - cb, y, b), (xo, y, b + cb)]
    for k in range(7):                                   # quarter round, flank -> top
        ph = math.pi / 2 * k / 6
        pts.append((xo - rr + rr * math.cos(ph), y, t - rr * 0.75 + rr * 0.75 * math.sin(ph)))
    pts += [(xi + cti, y, t), (xi, y, t - cti)]
    return pts


ys = [C["lug_root"] + (C["lug_tip"] - C["lug_root"]) * (i / 30) for i in range(31)]
secs = [lug_section(y) for y in ys]
RT = 0.95                                                # rounded tip (side view)
for k in range(1, 7):
    ph = math.radians(84) * k / 6
    secs.append(lug_section(C["lug_tip"] + RT * math.sin(ph) * 0.7, inset=RT * (1 - math.cos(ph))))
lug = loft("lug", secs, slot=B)
hole = cylinder("sbhole", C["springbar_r"], 10.0, 14.5, slot=B, chamfer=0, seg=32)
hole.rotation_euler.y = math.pi / 2
hole.location = (0, C["springbar_y"], springbar_z())
apply(hole)
lug = boolean(lug, hole)


def lug_finish(c, n):
    if n.z > 0.80:
        return B                                  # brushed lug top
    if 0.25 < n.z <= 0.80:
        return P                                  # bevels
    if n.y * c.y > 0.6:
        return P                                  # tip end
    return B


assign_by(lug, lug_finish)
lugs = [lug, mirror_copy(lug, mx=True), mirror_copy(lug, my=True), mirror_copy(lug, mx=True, my=True)]
for l in lugs[1:]:
    assign_by(l, lug_finish)

ob = export_part("case_middle", [drum, ctube] + lugs,
                 meta=dict(springBarY=C["springbar_y"], springBarZ=round(springbar_z(), 3), springBarHoleR=C["springbar_r"],
                           lugInnerX=C["lug_in"], crownTubeBoreR=C["crown_tube_r_in"], crownTubeX=[21.0, C["crown_tube_x1"]],
                           rehaut=dict(r0=C["reh_r0"], z0=C["reh_z0"], r1=C["reh_r1"], z1=C["case_z1"])))
review("case_case_middle", views=("three_quarter", "side", "top"), size=800)
