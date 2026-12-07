"""Barrel arbor: core r 1.3 with the mainspring hook (steep face radial on local +X, ramp towards
-theta), bearings for the drum floor and lid, journals into the plate and the barrel bridge,
square for the ratchet wheel (z -4.18..-4.0) and a stub up to z -4.4 that the ratchet screw
threads onto (hidden inside the screw head)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
reset()
prof = [(0, -4.40), (0.40, -4.40), (0.45, -4.36), (0.45, -4.0),     # threaded stub (inside the screw)
        (0.90, -4.0), (0.90, -2.80),                                 # bridge journal
        (1.05, -2.80), (1.05, -2.72),                                # collar under the lid
        (0.90, -2.72), (0.90, -2.545),                               # lid bearing
        (1.30, -2.545), (1.30, -1.31),                               # core
        (0.90, -1.31), (0.90, -1.08),                                # floor bearing
        (0.60, -1.08), (0.60, -0.50), (0.52, -0.45), (0, -0.45)]     # plate journal
arbor = turned("arbor", prof, seg=96, chamfer=0.008)
sq = extrude("square", square(0.62, corner=0.05), -4.18, -4.0, chamfer=0.025, slot="steel_polished")

def ra(r, a):
    return (r * math.cos(a), r * math.sin(a))
hook = extrude("hook", round_corners([ra(1.22, -0.36), ra(1.22, 0.0), ra(1.47, 0.0), ra(1.47, -0.06)], 0.025, steps=3),
               -2.22, -1.62, chamfer=0.02, slot="steel_polished")
export_part("barrel_arbor", [arbor, sq, hook],
            meta={"coreRadius": 1.3, "coreZ": [-2.545, -1.31], "squareHalf": 0.62, "squareZ": [-4.18, -4.0],
                  "bridgeJournalR": 0.9, "bridgeJournalZ": [-4.0, -2.80], "plateJournalR": 0.6,
                  "plateJournalZ": [-1.08, -0.45], "topZ": -4.4,
                  "hook": {"angleDeg": 0.0, "steepFace": "radial at angle 0, ramp towards -theta",
                           "r": [1.3, 1.47], "z": [-2.22, -1.62]}})
review("barrel_arbor", views=("three_quarter_back", "front"), size=800)
