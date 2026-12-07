"""Banking pins: two polished steel pins pressed into the mainplate (shank to z -0.70,
inside the plate) standing down to z -1.585 beside the lever; the lever's sides touch them
exactly at fork rotation +/- forkHalfAngleDeg.  Static, movement frame."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _escapement_common as EC

reset()
objs = []
r = EC.BANK_R
for i, (x, y) in enumerate(EC.banking_pins_xy()):
    pin = lathe("pin%d" % i, [(0, -0.70), (r * 0.8, -0.70), (r, -0.72), (r, -1.555), (r * 0.65, -1.585), (0, -1.585)],
                seg=32, slot="steel_polished")
    pin.location.x, pin.location.y = x, y
    objs.append(apply(pin))
pins = EC.banking_pins_xy()
export_part("banking_pins", objs, meta={"pinsXY": [[round(v, 4) for v in p] for p in pins], "radius": r,
                                         "z": [-0.70, -1.585], "plateHoleRadius": r,
                                         "note": "pin 0 stops the fork at +forkHalfAngle, pin 1 at -forkHalfAngle"})
fr = EC.bl_frame((6.9, -8.4, -1.7), (8.1, -6.9, -0.6))
review("banking_pins", target=[fr], views=("three_quarter_back",), size=600)
