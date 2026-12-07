"""Publish G-02 meta: spec/meta/g02/cage.json and spec/meta/g02/structure.json.

    CALIBRE=g02 blender/run.sh blender/parts/g02/_meta.py
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cage_common import *              # noqa: F401,F403
from watchlib import *
import _structure_common as S
import _skel_layout as SL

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
        "train bridge carries third and fourth jewels only; its envelope outline (structure.json trainBridge.outline) has a lobe "
        "hugging the cage swing (0.059 clearance), but the skeleton revision keeps no metal in that lobe (the open-worked bridge "
        "ends at the fourth-jewel boss, >= 2 from the cage swing)",
        "balance_cock, pallet_bridge and banking_pins are not built; their roles are taken by the cage upper bar, the in-cage "
        "pallet cock and two in-cage banking pins (all part of tourbillon_cage)",
        "jewel count 19: cage 8 (incl. 2 caps), pallet stones 2, impulse 1, plate 4, train/barrel bridges 3, tourbillon bridge 1",
        "skeleton revision: the fixed wheel (same 70 teeth, module and phase) is a toothed ring on 5 slim spokes, screwed with "
        "3 screws at r %.2f to the polished hub (r 1.6, z -1.12..-0.08) of the plate's cage bar; the hub carries the cage "
        "lower jewel" % FW_SCREW_R,
        "skeleton revision: the mainplate is open under the cage to r %.2f;" % SL.PL["cage_open"] + " a polished two-arm bar (20/200 deg, z -0.86..-0.16) "
        "carries the hub; the barrel recess and the motion-works recess were dropped (0.08 / 0.07 clearance to the plate faces "
        "without them), the winding-pinion pocket is kept",
        "skeleton revision: the barrel and barrel lid are unchanged (solid): the drum floor faces the dial side and the "
        "procedural mainspring would show through any open-work",
    ],
    "skeleton": {
        "dialAperture": {"xy": [r(CAGE_XY[0]), r(CAGE_XY[1])], "r": SL.DIAL["ap_r"], "rTop": round(SL.DIAL["ap_r"] + 0.28, 3), "rimR": SL.DIAL["ap_rim"], "z": [1.0, 1.4],
                         "note": "r is the opening at the dial underside; a 0.28 polished chamfer opens it to rTop at the face. The cage axis is 12.6 from the centre and the dial edge 17.6, so the frame is 0.4 wide at its outermost point"},
        "plateCageOpeningR": SL.PL["cage_open"],
        "cageBar": {"hubR": 1.6, "armsDeg": [20.0, 200.0], "z": [-0.86, -0.16], "slot": "steel_polished"},
        "fixedWheelScrews": {"r": FW_SCREW_R, "anglesDeg": [r(a_) for a_ in fixed_wheel_screw_angles()]},
        "slots": {"plates/bridges/chapter ring": "ruthenium", "bevels, bar, tourbillon bridge, hands, markers": "steel_polished",
                  "dial print + hand tips": "lume", "engraving": "gold"},
    },
}
json.dump(cage, open(os.path.join(META_DIR, "cage.json"), "w"), indent=1)
print("[meta]", os.path.join(META_DIR, "cage.json"), len(parts), "parts")
S.write_meta()
# skeleton revision: write_meta() describes the solid G-02 structure; patch what the open-work changed
sp = os.path.join(META_DIR, "structure.json")
st = json.load(open(sp))
gm = lambda n: json.load(open(os.path.join(PARTS_DIR, n + ".json")))["meta"]
for key, n in (("barrelBridge", "barrel_bridge"), ("trainBridge", "train_bridge")):
    m = gm(n)
    st[key]["envelopeNote"] = "outline is the envelope the open-worked bridge is cut from; the bridge itself is skeleton.outline minus skeleton.windows"
    st[key]["skeleton"] = {"outline": m["outline"], "windows": m["windows"], "slots": m["slots"],
                           "note": "flats ruthenium, anglage steel_polished; every seat of the solid bridge is kept"}
tb = gm("tourbillon_bridge")
st["tourbillonBridge"] = {"outline": tb["outline"], "z": tb["z"], "feet": tb["feet"], "screws": tb["screws"], "jewel": tb["jewel"],
                          "chaton": tb["chaton"], "anglage": tb["anglage"], "slots": tb["slots"],
                          "note": "waisted crescent in polished steel (no rhodium/ruthenium flats, so no Geneva stripes)"}
mp = st["mainplate"]
dropped = {k: mp.pop(k) for k in ("barrelRecess", "motionWorksRecess") if k in mp}
mm = gm("mainplate")
mp["skeleton"] = {"note": "rim, bosses round every seat and curved arms (>= 0.8 wide; the rim beside the cage opening is 0.56 of plate "
                          "plus the rim step); open under the cage; flats ruthenium, anglage and cage bar steel_polished",
                  "droppedRecesses": {k: "not cut in the skeleton plate (barrel top -1.08 vs plate face -1.0; motion works from z 0.07 "
                                         "vs plate top 0.0)" for k in dropped},
                  "cageOpening": mm.get("cageOpening"), "cageBar": mm.get("cageBar"), "slots": mm.get("slots")}
json.dump(st, open(sp, "w"), indent=1)
print("[meta] structure.json written to", META_DIR)
