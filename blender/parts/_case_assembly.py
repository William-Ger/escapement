"""Case-group assembly review: imports every case GLB, sets the hands to 10:10:35 at their arbors
and renders product shots: hero three-quarter, straight top, side (crown), back, plus a standard
review() sheet. Render-only stand-ins (NOT exported): hour-wheel tube / cannon pinion / fourth
arbor ends under the hand bosses, and a plain plate behind the display back.
Env: CASE_VIEWS=hero,top,side,back,sheet,detail  CASE_SIZE=1200  CASE_SAMPLES=96  CASE_HDRI=studio.exr"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

VIEWS = os.environ.get("CASE_VIEWS", "hero,top,side,back,sheet").split(",")
SIZE = int(os.environ.get("CASE_SIZE", "1200"))
SAMPLES = int(os.environ.get("CASE_SAMPLES", "96"))
HDRI = os.environ.get("CASE_HDRI", "studio.exr")
TAG = os.environ.get("CASE_TAG", "")

reset()
static = ["case_middle", "bezel", "crystal", "caseback", "caseback_crystal", "dial", "strap_top", "strap_bottom"]
objs = {}
for n in static:
    objs[n] = import_part(n)[0]

H, M, S = 10, 10, 35
ang = {"hand_hour": -math.radians((H + M / 60 + S / 3600) * 30),
       "hand_minute": -math.radians((M + S / 60) * 6),
       "hand_seconds": -math.radians(S * 6)}
for n, at in (("hand_hour", (0, 0)), ("hand_minute", (0, 0)), ("hand_seconds", SUB)):
    o = import_part(n, at=at)[0]
    o.data.transform(Matrix.Rotation(ang[n], 4, "Z"))      # about the hand's own axis (object origin)
    o.data.update()
    objs[n] = o

# neighbour parts (movement, motion works, keyless) where they already exist; otherwise
# render-only stand-ins for the motion-works ends that fill the hand bosses (NOT exported)
ARB = {n: tuple(v["xy"]) for n, v in SPEC["arbors"].items() if "xy" in v}
ON = {"barrel": "barrel", "barrel_arbor": "barrel", "barrel_lid": "barrel", "ratchet_wheel": "barrel",
      "center_wheel": "center", "cannon_pinion": "center", "hour_wheel": "center", "third_wheel": "third",
      "fourth_wheel": "fourth", "escape_wheel": "escape", "pallet_fork": "pallet", "balance_wheel": "balance",
      "minute_wheel": "minute", "setting_wheel": "setting", "intermediate_setting_wheel": "intermediateSetting",
      "crown_wheel": "crownWheel"}
mine = set(static) | {"hand_hour", "hand_minute", "hand_seconds"}
others = sorted(f[:-4] for f in os.listdir(PARTS_DIR) if f.endswith(".glb") and f[:-4] not in mine)
if os.environ.get("CASE_NEIGHBOURS", "1") == "1":
    for n in others:
        for o in import_part(n, at=ARB[ON[n]] if n in ON else (0, 0)):
            o["neighbour"] = True
    print("[neighbours]", others)
standins = []
if "hour_wheel" not in others:
    standins.append(tube("hw_tube", 0.47, 0.74, 1.0, 1.80, slot="brass", chamfer=0.03))
if "cannon_pinion" not in others:
    standins.append(tube("cannon", 0.18, 0.44, 1.0, 2.12, slot="steel_polished", chamfer=0.03))
if "fourth_wheel" not in others:
    standins.append(cylinder("fourth_pivot", 0.11, 1.0, 1.72, slot="steel_polished", chamfer=0.02, cx=SUB[0], cy=SUB[1]))
if "mainplate" not in others:
    standins.append(cylinder("plate", 18.3, -4.0, -1.0, slot="rhodium", chamfer=0.1, seg=128))
for n in ("crystal", "caseback_crystal"):
    objs[n].visible_shadow = False          # Cycles would otherwise shadow the dial through sapphire

# bbox report (clearances by numbers)
def bb(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [round(min(p[i] for p in pts), 3) for i in range(3)], [round(max(p[i] for p in pts), 3) for i in range(3)]
for n, o in objs.items():
    print("[bbox]", n, *bb(o))

out = lambda v: os.path.join(REVIEW_DIR, f"case_assembly{TAG}_{v}.png")
if "hero" in VIEWS:
    studio_shot(out("hero"), (0.6, -2.0, -0.5), (0.38, -0.85, 1.15), 168, lens=100, size=SIZE, samples=SAMPLES, hdri=HDRI,
                up=(0, 0, 1), exposure=0.0)
if "top" in VIEWS:
    studio_shot(out("top"), (0, 0, 0), (0, -0.0001, 1), 190, lens=100, size=SIZE, samples=SAMPLES, hdri=HDRI, up=(0, 1, 0),
                exposure=0.0)
if "detail" in VIEWS:
    studio_shot(out("detail"), (4, 4, 1.5), (0.3, -0.6, 1.0), 90, lens=100, size=SIZE, samples=SAMPLES, hdri=HDRI,
                up=(0, 0, 1), exposure=0.0)
if "side" in VIEWS:
    studio_shot(out("side"), (0, 0, -1.2), (1, -0.18, 0.12), 215, lens=100, size=SIZE, samples=SAMPLES, hdri=HDRI,
                up=(0, 0, 1), exposure=0.0)
if "back" in VIEWS:
    studio_shot(out("back"), (0, 0, -3), (0.3, -0.35, -1.0), 205, lens=100, size=SIZE, samples=SAMPLES, hdri=HDRI,
                up=(0, 1, 0), exposure=0.0)
if "backdetail" in VIEWS:
    studio_shot(out("backdetail"), (0, 14, -6.2), (0.05, 0.25, -1.0), 70, lens=100, size=SIZE, samples=SAMPLES, hdri=HDRI,
                up=(0, 1, 0), exposure=0.0)
if "sheet" in VIEWS:
    review("case_assembly_sheet", views=("three_quarter", "top", "bottom"), size=900, samples=48, margin=0.8)
