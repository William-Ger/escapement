"""Publish G-02 meta: spec/meta/g02/cage.json and spec/meta/g02/structure.json.

    CALIBRE=g02 blender/run.sh blender/parts/g02/_meta.py
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cage_common import *              # noqa: F401,F403
from watchlib import *
import _structure_common as S

os.makedirs(META_DIR, exist_ok=True)
CAGE_RIGID = ("tourbillon_cage", "jewels_cage", "screws_cage")
ARBOR = {"escape_wheel": "escape", "pallet_fork": "pallet", "balance_wheel": "balance"}
parts = {}
for f in sorted(os.listdir(PARTS_DIR)):
    if not f.endswith(".glb"):
        continue
    n = f[:-4]
    if n in CAGE_RIGID:
        parts[n] = {"frame": "cage", "arbor": None}
    elif n in ARBOR:
        parts[n] = {"frame": "cage-arbor", "arbor": ARBOR[n]}
    else:
        parts[n] = {"frame": "movement", "arbor": None}

r = lambda v, k=4: round(float(v), k)
cage = {
    "note": "G-02 tourbillon cage. Movement coordinates, mm; +Z dial side. In-cage parts are authored in the cage frame "
            "(origin on the cage axis, z in movement z): world = T(cageXY) R(thetaC) T(arborXY) R(partAngle). "
            "Cage frame = G-01 escapement scaled by `scale` about the G-01 balance axis (= cageXY), z' = scale*z - 0.73.",
    "cageXY": [r(CAGE_XY[0]), r(CAGE_XY[1])],
    "scale": SC,
    "escapeXY": [r(E_C[0]), r(E_C[1])],
    "palletXY": [r(P_C[0]), r(P_C[1])],
    "balanceXY": [0.0, 0.0],
    "fixedWheelPhaseDeg": r(fixed_wheel_phase_deg(), 6),
    "fixedWheelPhaseNote": "fixed wheel tooth 0 at this angle (movement frame, about cageXY); unreduced value, mod 360/70 "
                           "it is %.6f. With it, thetaC = 0 when the escape wheel sits at escapePhaseDeg." % (fixed_wheel_phase_deg() % (360 / 70)),
    "escapePhaseDeg": round(EC.escape_phase(), 4),
    "forkHalfAngleDeg": 8,
    "engageHalfAngleDeg": 30,
    "impulseRadius": 0.54,
    "hairspring": {"colletRadius": HAIRSPRING["colletRadius"], "outerRadius": HAIRSPRING["outerRadius"],
                   "z": HAIRSPRING["z"], "studAngleDeg": HAIRSPRING["studAngleDeg"], "turns": HAIRSPRING["turns"]},
    "cageWheelPhaseDeg": 0.0,
    "cageWheelPhaseNote": "cage wheel tooth 0 on the cage +X axis; the fourth wheel angle follows the SPEC meshing formula "
                          "with alpha = atan2(cageXY - fourthXY).",
    "kinematics": {
        "escapeFromCage": "thetaE = alpha + pi + pi/7 - ((phi - thetaC) - alpha) * 70/7, alpha = atan2(escapeXY) = %.4f deg, phi = fixedWheelPhaseDeg" % ESC_DIR,
        "cageFromEscape": "thetaC = phi - alpha - (alpha + pi + pi/7 - thetaE) * 7/70",
        "fourthFromCage": "thetaF = a + pi + pi/84 - (thetaC - a), a = atan2(cageXY - fourthXY)",
    },
    "zLevels": {
        "cageWheel": list(Z_CAGE_PLATE), "fixedWheel": list(Z_FIXED), "escapePinion": list(Z_ESC_PINION),
        "escapeWheel": [r(Z_WHEEL[0]), r(Z_WHEEL[1])], "palletCock": [r(Z_PAL_COCK[0]), r(Z_PAL_COCK[1])],
        "escapeCock": list(Z_ESC_COCK), "balanceRim": [r(Z_RIM[0]), r(Z_RIM[1])], "hairspring": Z_HS,
        "upperBar": list(Z_BAR), "tourbillonBridge": list(Z_TB),
        "cageLowerPivot": CAGE_PIVOT_LO, "cageUpperPivot": CAGE_PIVOT_HI,
    },
    "pillars": {"r": PILLAR_R, "angDeg": list(PILLAR_ANG)},
    "parts": parts,
    "deviations": [
        "escape wheel plane: the G-01 escapement scaled x0.6 puts the escape wheel at z -1.798..-1.702 (spec escapeWheel "
        "zRange [-1.78,-1.62], G02.md ~-1.75); kept so stones, wheel and roller stay coplanar with the scaled fork",
        "escape arbor is supported by a jewel in the cage-plate platform (journal r 0.045, z -1.525..-1.345) with the 7-leaf "
        "pinion overhung below it (-1.30..-1.08); there is no room for a pivot below the pinion above the -1.05 floor. This is "
        "how the 'clearance opening' in G02.md was interpreted",
        "movement.g02.json has no arbors.cage entry; the code aliases it to keepOut.cageSwing.center (= the G-01 balance arbor)",
        "cage wheel and fourth wheel use 1.38 m tooth thickness (thin teeth) for the 84:84 wheel-to-wheel mesh; 2D sweep clearance 0.021",
        "train bridge pillar moved from (-3.6,-12.6) r 1.4 to (-4.0,-12.85) r 1.35 to clear the 84-tooth fourth wheel",
        "train bridge escape lobe replaced by a lobe hugging the cage swing (0.059 clearance); bridge carries third and fourth jewels only",
        "balance_cock, pallet_bridge and banking_pins are not built; their roles are taken by the cage upper bar, the in-cage "
        "pallet cock and two in-cage banking pins (all part of tourbillon_cage)",
        "jewel count 19: cage 8 (incl. 2 caps), pallet stones 2, impulse 1, plate 4, train/barrel bridges 3, tourbillon bridge 1",
        "fixed wheel is screwed to a pedestal on the mainplate (r 0.78..2.25, z -1.12..-0.98) rather than to a separate bridge",
    ],
}
json.dump(cage, open(os.path.join(META_DIR, "cage.json"), "w"), indent=1)
print("[meta]", os.path.join(META_DIR, "cage.json"), len(parts), "parts")
S.write_meta()
print("[meta] structure.json written to", META_DIR)
