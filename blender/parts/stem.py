"""Winding stem (wind state).  Along X at y=0, z=-2.6: pilot, groove for the setting-lever pin,
square for the sliding pinion, round bearing for the winding pinion, thread for the crown."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _keyless_common import *

reset()
S = STEM
R = S["round_r"]
# round body: pilot, collars + groove, (square is a separate prism), bearing, neck
body = revolve_x("stem_round", [
    (S["x0"], 0.0), (S["x0"], 0.15), (S["x0"] + 0.03, 0.22), (S["x0"] + 0.08, S["pilot_r"]),
    (S["pilot_end"] - 0.03, S["pilot_r"]), (S["pilot_end"], S["pilot_r"] + 0.03),
    (S["pilot_end"] + 0.03, R - 0.03), (S["pilot_end"] + 0.06, R),        # collar 1
    (S["g0"] - 0.03, R), (S["g0"], R - 0.03),                              # groove (radiused root)
    (S["g0"] + 0.03, S["groove_r"] + 0.03), (S["g0"] + 0.07, S["groove_r"]),
    (S["g1"] - 0.07, S["groove_r"]), (S["g1"] - 0.03, S["groove_r"] + 0.03),
    (S["g1"], R - 0.03), (S["g1"] + 0.03, R),
    (S["sq0"] - 0.03, R), (S["sq0"], R - 0.03), (S["sq0"], 0.0),
], seg=48)
bearing = revolve_x("stem_bearing", [
    (S["sq1"], 0.0), (S["sq1"], R - 0.03), (S["sq1"] + 0.03, R),
    (S["neck0"] - 0.03, R), (S["neck0"], R - 0.04),
    (S["neck0"] + 0.02, 0.37), (S["th0"] - 0.02, 0.37), (S["th0"], 0.40), (S["th0"], 0.0),
], seg=48)

# square: chamfered-corner section, built in local XY then laid onto the stem axis
h = S["sq_half"]
sq = round_corners([(h, h), (-h, h), (-h, -h), (h, -h)], 0.07, steps=3, min_angle=0.1)
square = extrude("stem_square", sq, S["sq0"] - 0.012, S["sq1"] + 0.012, chamfer=0.0, slot="steel_polished")
to_stem(square)


# helical thread: 60-degree V with flat crest/root, right-hand, pitch 0.2
P, rM, rm = S["th_pitch"], S["th_major"], S["th_minor"]
def thread_r(x, t):
    u = ((x - P * t / (2 * math.pi)) / P) % 1.0
    # rounded trapezoid (smooth so the facets never alias against the helix)
    r = (rM + rm) / 2 + (rM - rm) / 2 * math.tanh(2.2 * math.cos(2 * math.pi * u)) / math.tanh(2.2)
    # chamfered entry at the outer end, run-out at the inner end
    r = min(r, rm - 0.06 + (S["end"] - x) * 1.2, 0.36 + (x - S["th0"]) * 1.5)
    return max(r, 0.2)

xs = [S["th0"] + (S["end"] - S["th0"]) * k / 140 for k in range(141)]
prof = [(S["th0"], 0.0)] + [(x, 0.4) for x in xs] + [(S["end"], 0.0)]
thread = revolve_x("stem_thread", prof, seg=56,
                   mod=lambda i, x, r, t: (x, thread_r(x, t)) if 0 < i < len(prof) - 1 else (x, r))
shade(thread, angle=85)

ob = export_part("stem", [body, bearing, square, thread])
write_meta()
review("keyless_stem", views=("three_quarter",), size=900)
review("keyless_stem_inner", target=frame((10.3, -0.6, SZ - 0.6), (13.6, 0.6, SZ + 0.6)), views=((0.5, -1, 0.6),), size=900)
review("keyless_stem_thread", target=frame((20.8, -0.6, SZ - 0.6), (23.6, 0.6, SZ + 0.6)), views=((0.4, -1, 0.5),), size=900)
