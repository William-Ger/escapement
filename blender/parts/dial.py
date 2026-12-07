"""Dial: warm off-white grained dial, r 17.6, z 1.0..1.4, with railroad minute track, printed
Arabic numerals (no 6), GERSTUNG signature and a recessed, concentric-ringed sub-seconds dial at 6.
All printing is raised geometry (slot dial_print, 0.025 mm proud).
Env overrides for typography studies: CASE_NUM_FONT, CASE_BRAND_FONT, CASE_SUB_FONT, CASE_TAG."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _case_common import *

NUM_FONT = os.environ.get("CASE_NUM_FONT", "Bodoni 72.ttc")
BRAND_FONT = os.environ.get("CASE_BRAND_FONT", "Didot.ttc")
SMALL_FONT = os.environ.get("CASE_SMALL_FONT", "Bodoni 72.ttc")
SUB_FONT = os.environ.get("CASE_SUB_FONT", NUM_FONT)
TAG = os.environ.get("CASE_TAG", "")
RENDER = os.environ.get("CASE_RENDER", "1") == "1"

reset()
C = CASE
R = C["dial_r"]
z0, z1 = C["dial_z0"], C["dial_z1"]
PH = C["print_h"]
sx, sy = SUB
parts = []

# ---------------------------------------------------------------- base plate
base = extrude("dial_base", circle(R, 256), z0, z1,
               holes=[circle(C["dial_hole_c"], 48), circle(C["sub_r"], 160, cx=sx, cy=sy)],
               chamfer=0.04, slot="dial")
parts.append(base)

# ---------------------------------------------------------------- sub-seconds floor (concentric rings)
fl = C["sub_floor"]
prof = [(C["dial_hole_sub"], z0, "dial"), (C["dial_hole_sub"], fl - 0.02, "dial"), (C["dial_hole_sub"] + 0.03, fl, "dial")]
r = 0.62
pitch, depth = 0.28, 0.025
while r < C["sub_r"] - 0.30:
    prof.append((r, fl, "dial"))
    prof.append((r + pitch * 0.5, fl - depth, "dial"))
    r += pitch
prof += [(r, fl, "dial"), (C["sub_r"] + 0.05, fl, "dial"), (C["sub_r"] + 0.05, z0, "dial")]
floor = lathe_multi("sub_floor", prof, seg=128, cx=sx, cy=sy)
shade(floor, 8)                       # keep the ring facets crisp
parts.append(floor)


def ring(name, rad, w, z, cx=0.0, cy=0.0, n=360):
    return extrude(name, circle(rad + w / 2, n, cx, cy), z - 0.006, z + PH, holes=[circle(rad - w / 2, n, cx, cy)],
                   chamfer=0.004, slot="dial_print")


def tick(name, r0, r1, w, ang, z, cx=0.0, cy=0.0, taper=1.0):
    """Radial tick from r0 to r1 at angle ang (rad from +Y, clockwise), width w (outer end w*taper)."""
    pts = [(-w / 2, r0), (w / 2, r0), (w * taper / 2, r1), (-w * taper / 2, r1)]
    pts = transform2d(pts, cx, cy, -ang)
    return extrude(name, pts, z - 0.006, z + PH, chamfer=0.004, slot="dial_print")


# ---------------------------------------------------------------- railroad minute track
TR_O, TR_I = 16.55, 15.50
parts.append(ring("track_o", TR_O, 0.075, z1))
parts.append(ring("track_i", TR_I, 0.075, z1))
for i in range(60):
    a = 2 * math.pi * i / 60
    if i % 5 == 0:
        parts.append(tick("t5", TR_I, TR_O, 0.17, a, z1))
    else:
        parts.append(tick("t1", TR_I, TR_O, 0.065, a, z1))

# ---------------------------------------------------------------- numerals
NUM_R = float(os.environ.get("CASE_NUM_R", "12.8"))
NUM_H = float(os.environ.get("CASE_NUM_H", "2.95"))
for h in range(1, 13):
    if h == 6:
        continue
    t = text_mesh(str(h), NUM_FONT, NUM_H, z1, ref="0", center_y=True, spacing=0.92, res=4, name=f"num{h}")
    a = 2 * math.pi * h / 12
    rr = NUM_R - (0.25 if h in (12,) else 0.0) + (0.15 if h in (10, 11, 1, 2) else 0.0)
    place(t, rr * math.sin(a), rr * math.cos(a))
    parts.append(t)

# ---------------------------------------------------------------- signature
BR_Y = float(os.environ.get("CASE_BR_Y", "6.85"))
brand = text_mesh("GERSTUNG", BRAND_FONT, 1.18, z1, spacing=float(os.environ.get("CASE_BR_SP", "1.32")), res=4, name="brand")
place(brand, 0, BR_Y)
parts.append(brand)
line2 = text_mesh(os.environ.get("CASE_LINE2", "MÉCANIQUE"), SMALL_FONT, 0.52, z1, spacing=1.9, res=3, name="line2")
place(line2, 0, BR_Y - 1.32)
parts.append(line2)
# tiny lower legend between the sub-dial and the 6 o'clock track
low = text_mesh("%d JEWELS" % SPEC.get("jewels", 17), SMALL_FONT, 0.40, z1, spacing=1.8, res=3, name="low")
place(low, 0, -(TR_I - 1.25))
parts.append(low)
if SPEC.get("cage"):   # G-02: small TOURBILLON line under the signature
    tb = text_mesh("TOURBILLON", SMALL_FONT, 0.40, z1, spacing=1.9, res=3, name="tourbillon")
    place(tb, 0, BR_Y - 2.28)
    parts.append(tb)

# ---------------------------------------------------------------- sub-seconds track
zf = fl
SR_O = C["sub_r"] - 0.32
parts.append(ring("sub_ring", SR_O, 0.05, zf, sx, sy, 200))
for i in range(60):
    a = 2 * math.pi * i / 60
    if i % 15 == 0:
        continue
    if i % 5 == 0:
        parts.append(tick("s5", SR_O - 0.55, SR_O, 0.085, a, zf, sx, sy))
    else:
        parts.append(tick("s1", SR_O - 0.30, SR_O, 0.04, a, zf, sx, sy))
SUB_NR = SR_O - 1.12
for i, lab in ((0, "60"), (15, "15"), (30, "30"), (45, "45")):
    a = 2 * math.pi * i / 60
    t = text_mesh(lab, SUB_FONT, 0.62, zf, ref="0", center_y=True, spacing=0.9, res=3, name="sublab")
    place(t, sx + SUB_NR * math.sin(a), sy + SUB_NR * math.cos(a))
    parts.append(t)
# small triangle at 60 replaced by numeral; dots at 15/30/45 positions outside numerals
for i in (0, 15, 30, 45):
    a = 2 * math.pi * i / 60
    parts.append(tick("s15", SR_O - 0.45, SR_O, 0.13, a, zf, sx, sy))

name = "dial" + TAG
ob = export_part(name, parts, meta=dict(numeralFont=NUM_FONT, brandFont=BRAND_FONT, subFloorZ=fl, printHeight=PH))
if TAG:   # study variants should not leave stray GLBs behind
    for ext in (".glb", ".json"):
        try:
            os.remove(os.path.join(PARTS_DIR, name + ext))
        except OSError:
            pass

if RENDER:
    os.makedirs(os.path.join(REVIEW_DIR, "tmp"), exist_ok=True)
    studio_shot(os.path.join(REVIEW_DIR, f"case_dial{TAG}_top.png"), (0, 0, 1.2), (0, -0.0001, 1), 160,
                lens=100, size=1400, samples=48, up=(0, 1, 0), exposure=0.6)
    studio_shot(os.path.join(REVIEW_DIR, f"case_dial{TAG}_detail.png"), (0, 3.0, 1.2), (0, -0.0001, 1), 160,
                lens=260, size=1000, samples=48, up=(0, 1, 0), exposure=0.6)
    studio_shot(os.path.join(REVIEW_DIR, f"case_dial{TAG}_subdial.png"), (sx, sy, 1.2), (0.25, -0.35, 1), 160,
                lens=420, size=900, samples=48, up=(0, 1, 0), exposure=0.6)
