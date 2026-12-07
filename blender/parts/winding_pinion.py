"""Winding pinion, fixed at x 16.55 .. 18.15 on the stem's round bearing.  14 peripheral teeth
(m 0.2, pitch r 1.4) mesh under the crown-wheel rim; 12 Breguet teeth on the inner face take the
drive from the sliding pinion.  The tooth crowns are cone-relieved on the inner side so they
clear the crown-wheel disc (which reaches x 17.15 at y = 0)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _keyless_common import *

reset()
W = WP
x_t0, x_t1 = W["x_teeth"]
root = W["n"] * W["m"] / 2 - W["ded"]                     # 1.10
# body faces end INSIDE the tooth prism (no coplanar faces): hub on the inner side, boss outside
body = revolve_x("wp_body", [
    (16.80, W["bore"]), (16.80, 1.17), (16.83, 1.20), (x_t0 + 0.03, 1.20), (x_t0 + 0.03, 0.95),
    (x_t1 - 0.03, 0.95), (x_t1 - 0.03, 0.86), (W["x1"] - 0.03, 0.86), (W["x1"], 0.83),
    (W["x1"], W["bore"]),
], seg=112)

# peripheral teeth: prism about local Z, laid on the stem axis (tooth on local +X -> world +Y)
teeth = extrude("wp_teeth", gear_outline(W["n"], W["m"], pinion=True, addendum=W["add"], dedendum=W["ded"],
                                         thickness=W["t"], tip_pts=6),
                x_t0, x_t1, holes=[circle(0.7, 48)], chamfer=0.0, slot="steel_polished")
to_stem(teeth)
# relief cone: tip radius <= 1.38 out to x 17.26 (crown-wheel root 4.91 + root-fillet lift ~4.98)
cone = revolve_x("wp_cone", [(x_t0 - 0.05, 0.0), (x_t0 - 0.05, 1.12), (x_t0 + 0.02, 1.18), (17.26, 1.38), (17.38, 1.64),
                             (17.88, 1.64), (x_t1 + 0.01, 1.50), (x_t1 + 0.01, 0.0)], seg=112)
boolean(teeth, cone, op="INTERSECT")
bevel(teeth, width=0.012, segments=1, angle=40)

# Breguet teeth (winding side): just above the mating surface, walls shifted 0.008 rad back
DT = 0.008
bt = face_teeth("wp_breguet", BR_R[0], BR_R[1], 16.82, lambda t: breguet_surface(t, shift=DT) + 0.006,
                [t - DT for t in breguet_thetas()])

export_part("winding_pinion", [body, teeth, bt])
review("keyless_winding_pinion", views=((-1.0, -0.8, 0.6), (0.3, -1.0, -0.6)), size=900, margin=1.05)
