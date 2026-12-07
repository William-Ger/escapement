"""G-02 tourbillon cage: ONE rigid part, authored in the cage frame at cage angle 0, origin on the
cage axis (movement (9.2, -8.6)). It carries the regulating organ and turns once a minute.

  * lower plate = the 84-tooth cage wheel (m 0.11030, z -1.50..-1.36, tooth 0 on +X): toothed rim,
    hub (balance lower jewel), two plain spokes and the escapement platform along the B-P-E line
    (pallet lower jewel, banking pins, pallet-cock feet, escape lower jewel at the rim). The escape
    arbor passes through the platform's jewel; the pinion overhangs below the plate.
  * three turned pillars on r 4.12 at 90 / 210 / 330 deg
  * upper bar (z -3.30..-3.05): three-armed, brushed top, polished anglage, balance upper jewel seat,
    gold chaton ring and the cage's upper pivot (tip z -3.62, into the tourbillon-bridge jewel)
  * escape cock (single foot on the rim at 180 deg, z -2.12..-1.96) and pallet cock (the G-01 pallet
    bridge scaled 0.6, z -2.08..-1.90, two feet on the platform)
  * banking pins (G-01 scaled), hairspring stud hanging from the 330 deg arm, cage lower arbor
    (pivot tip z -0.92 into the plate jewel through the fixed wheel and its pedestal)
Jewels: jewels_cage. Screws: screws_cage."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cage_common import *              # noqa: F401,F403
from watchlib import *
import _structure_common as S

PLATE_SLOT = os.environ.get("CAGE_PLATE_SLOT", "steel_polished")
reset()
z0, z1 = Z_CAGE_PLATE
objs = []

# ---- lower plate / cage wheel
holes = window_outlines()
holes += [circle(0.28, 40), circle(0.22, 32, *P_C), circle(0.26, 36, *E_C)]       # jewel seats
plate = extrude("plate", gear_outline(84, M_CAGE, thickness=WW_THICK * M_CAGE, tip_pts=6), z0, z1, holes=holes,
                chamfer=0.02, slot=PLATE_SLOT)
objs.append(plate)

# ---- pillars
for k, a in enumerate(PILLAR_ANG):
    c = polar(PILLAR_R, a)
    pr = [(0, -1.46), (0.24, -1.46), (0.24, -1.555), (0.205, -1.59), (0.15, -1.64), (0.15, -2.93),
          (0.205, -2.975), (0.24, -3.005), (0.24, -3.09), (0, -3.09)]
    objs.append(at(lathe("pillar%d" % k, pr, seg=28, slot="steel_polished", chamfer=0.012), c))

# ---- upper bar
bz0, bz1 = Z_BAR
bar = S.prism("bar", [S.loop(upper_bar_outline(), lo=(0.07, 0.07), hi=(0.025, 0.025), lo_mat=1, hi_mat=1)], bz0, bz1,
              slots=("steel_brushed", "steel_polished"))
boolean(bar, cylinder("jseat", 0.28, -3.225, bz1 + 0.1, seg=40, chamfer=0))             # blind seat for jewel + cap
for k, a in enumerate(PILLAR_ANG):
    c = polar(PILLAR_R, a)
    boolean(bar, cylinder("cb%d" % k, 0.215, bz0 - 0.1, bz0 + 0.04, cx=c[0], cy=c[1], seg=32, chamfer=0))
sc = polar(STUD_RC, STUD_ANG)
boolean(bar, cylinder("cbs", 0.135, bz0 - 0.1, bz0 + 0.03, cx=sc[0], cy=sc[1], seg=24, chamfer=0))
boolean(bar, cylinder("chs", 0.405, bz0 - 0.1, bz0 + 0.025, seg=48, chamfer=0))           # chaton sink on the hub
objs.append(bar)
objs.append(tube("chaton", 0.225, 0.40, bz0 - 0.03, bz0 + 0.024, slot="gold", chamfer=0.012, seg=48))
objs.append(lathe("upper_pivot", [(0, bz0 + 0.02), (0.22, bz0 + 0.02), (0.22, -3.39), (0.19, -3.425), (CAGE_PIVOT_HI["r"], -3.44),
                                  (CAGE_PIVOT_HI["r"], -3.60), (0.07, -3.62), (0, -3.62)], seg=36, slot="steel_polished", chamfer=0.006))

# ---- hairspring stud (hangs from the arm to the hairspring plane)
stud = extrude("stud", transform2d([(-0.09, -0.075), (0.09, -0.075), (0.09, 0.075), (-0.09, 0.075)], dx=sc[0], dy=sc[1],
                                    rot=math.radians(STUD_ANG)), Z_HS - 0.05, bz1 + 0.01, chamfer=0.015, slot="steel_polished")
objs.append(stud)

# ---- escape cock
ez0, ez1 = Z_ESC_COCK
ecock = S.prism("escape_cock", [S.loop(escape_cock_outline(), lo=(0.05, 0.05), hi=(0.02, 0.02), lo_mat=1, hi_mat=1),
                                S.loop(S.circ(E_C, 0.25, 40), lo=(0.03, 0.03), lo_mat=1, wall_mat=1, hole=True)],
                ez0, ez1, slots=("steel_brushed", "steel_polished"))
boolean(ecock, cylinder("ecb", 0.215, ez0 - 0.1, ez0 + 0.045, cx=ESC_FOOT[0], cy=ESC_FOOT[1], seg=32, chamfer=0))
objs.append(ecock)
objs.append(cylinder("escape_foot", ESC_FOOT_R, -1.46, ez1 + 0.01, cx=ESC_FOOT[0], cy=ESC_FOOT[1], chamfer=0.02, seg=40))

# ---- pallet cock (G-01 pallet bridge, scaled)
pz0, pz1 = Z_PAL_COCK
pcock = extrude("pallet_cock", pallet_cock_outline(), pz0, pz1, chamfer=0.0, slot="steel_polished")
nc, nr = pallet_cock_notch()
boolean(pcock, cylinder("notch", nr, pz0 - 0.1, pz1 + 0.1, cx=nc[0], cy=nc[1], seg=64, chamfer=0))
boolean(pcock, cylinder("jhole", 0.275 * SC, pz0 - 0.1, pz1 + 0.1, cx=P_C[0], cy=P_C[1], seg=40, chamfer=0))
for i, f in enumerate(PAL_FEET):
    boolean(pcock, cylinder("pcb%d" % i, 0.25 * SC, pz0 - 0.1, zmap(-2.25 + 0.13), cx=f[0], cy=f[1], seg=32, chamfer=0))
bevel(pcock, width=0.11 * SC, segments=1, angle=40)
objs.append(pcock)
for i, f in enumerate(PAL_FEET):
    objs.append(cylinder("pallet_foot%d" % i, PAL_FOOT_R, -1.46, zmap(-1.97), cx=f[0], cy=f[1], chamfer=0.018, seg=32))

# ---- banking pins
for i, (x, y) in enumerate(BANK_PINS):
    r = BANK_R
    pin = lathe("bank%d" % i, [(0, -1.46), (r * 0.8, -1.46), (r, -1.47), (r, zmap(-1.555)), (r * 0.65, zmap(-1.585)), (0, zmap(-1.585))],
                seg=24, slot="steel_polished")
    objs.append(at(pin, (x, y)))

# ---- cage lower arbor (through the fixed wheel and pedestal into the plate jewel)
lo = CAGE_PIVOT_LO
objs.append(lathe("lower_arbor", [(0, lo["tip"]), (0.07, lo["tip"]), (lo["r"], lo["tip"] - 0.025), (lo["r"], lo["shoulder"]),
                                  (lo["body_r"], lo["shoulder"] - 0.015), (lo["body_r"], -1.30), (lo["boss_r"], -1.315),
                                  (lo["boss_r"], z1), (0, z1)], seg=40, slot="steel_polished", chamfer=0.008))

meta = {"calibre": "G-02", "frame": "cage", "origin": "cage axis", "cageWheel": {"teeth": 84, "m": M_CAGE, "z": [z0, z1],
        "phaseDeg": 0.0, "toothThicknessM": WW_THICK},
        "pillars": {"r": PILLAR_R, "anglesDeg": list(PILLAR_ANG)}, "upperBarZ": list(Z_BAR), "escapeCockZ": list(Z_ESC_COCK),
        "palletCockZ": [round(z, 4) for z in Z_PAL_COCK], "studXY": [round(v, 4) for v in sc], "studAngleDeg": STUD_ANG,
        "bankingPins": [[round(v, 4) for v in p] for p in BANK_PINS], "pivots": {"lower": CAGE_PIVOT_LO, "upper": CAGE_PIVOT_HI},
        "plateSlot": PLATE_SLOT}
export_part("tourbillon_cage", objs, meta=meta)
review("tourbillon_cage", views=("bottom", "three_quarter_back", (0.9, -0.5, -0.35)), size=900, samples=40)
