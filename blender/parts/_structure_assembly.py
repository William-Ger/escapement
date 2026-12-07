"""Structure-group assembly: imports the structure parts plus whatever gears / keyless /
escapement GLBs already exist in web/public/parts (at their arbor XY, rotation 0), renders the
bridge side, the dial side, three-quarter views and close-ups, and checks clearances by numbers:
every foreign vertex is tested against the solid regions of the plate, bridge slabs and feet.

Usage: blender/run.sh blender/parts/_structure_assembly.py [-- fast | check]"""
import sys, os, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import numpy as np
import _structure_common as S

FAST = "fast" in sys.argv
CHECK = "check" in sys.argv          # clearance numbers only, no renders
reset()
A = S.ARB
MINE = ["mainplate", "barrel_bridge", "train_bridge", "screws_barrel_bridge", "screws_train_bridge",
        "jewels_plate", "jewels_bridges", "click", "click_spring"]
ISET = S.ISET_XY
FOREIGN = {  # part -> XY it is placed at (rotating parts are authored at the origin)
    "barrel": A["barrel"], "barrel_lid": A["barrel"], "barrel_arbor": A["barrel"], "ratchet_wheel": A["barrel"],
    "center_wheel": A["center"], "third_wheel": A["third"], "fourth_wheel": A["fourth"],
    "crown_wheel": A["crownWheel"], "cannon_pinion": A["center"], "hour_wheel": A["center"],
    "minute_wheel": A["minute"], "intermediate_setting_wheel": ISET, "setting_wheel": A["setting"],
    "escape_wheel": A["escape"], "pallet_fork": A["pallet"], "balance_wheel": A["balance"],
    "pallet_bridge": (0, 0), "balance_cock": (0, 0), "banking_pins": (0, 0),
    "stem": (0, 0), "winding_pinion": (0, 0), "sliding_pinion": (0, 0),
    "setting_lever": (0, 0), "yoke": (0, 0), "yoke_spring": (0, 0),
}
present = []
for n in MINE:
    import_part(n)
for n, xy in FOREIGN.items():
    if os.path.exists(os.path.join(PARTS_DIR, n + ".glb")):
        import_part(n, at=xy)
        present.append(n)
print("[assembly] foreign parts present:", ", ".join(present) or "none")
print("[assembly] foreign parts missing:", ", ".join(n for n in FOREIGN if n not in present))
bpy.context.view_layer.update()

# ------------------------------------------------------------------ clearance by numbers
def pip(P, poly):
    """Vectorised even-odd point-in-polygon. P: (N,2), poly: list of (x,y)."""
    q = np.asarray(poly)
    x1, y1 = q[:, 0], q[:, 1]
    x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
    X, Y = P[:, 0:1], P[:, 1:2]
    cond = (y1 > Y) != (y2 > Y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = (x2 - x1) * (Y - y1) / (y2 - y1) + x1
    return np.count_nonzero(cond & (X < xi), axis=1) % 2 == 1


def in_circles(P, circles):
    m = np.zeros(len(P), bool)
    for c, r in circles:
        m |= (P[:, 0] - c[0]) ** 2 + (P[:, 1] - c[1]) ** 2 < r * r
    return m


bb_out, tb_out = S.barrel_bridge_outline(), S.train_bridge_outline()
bb_holes = [(c, sr) for _, c, jr, sr in S.BRIDGE_JEWELS["barrel_bridge"]] + [(S.X_B, S.BARREL_ARBOR_HOLE_R), (S.X_CW, S.CROWN_SCREW_HOLE_R)] \
    + [(s, S.SCREW_HOLE_R) for s in S.BARREL_SCREWS] + S.click_holes()
tb_holes = [(c, sr) for _, c, jr, sr in S.BRIDGE_JEWELS["train_bridge"]] + [(s, S.SCREW_HOLE_R) for s in S.TRAIN_SCREWS]
plate_holes = [(c, jr) for _, c, jr, rh, sr in S.PLATE_JEWELS] + [(S.X_B, S.BARREL_BEARING_R), (A["setting"], S.SETTING_HOLE_R)] \
    + [(h, 0.22) for h in S.KEYLESS_STUD_HOLES] + [(h, S.BANKING_PIN_HOLE_R) for h in S.BANKING_PIN_HOLES]
solids = [  # (label, z0, z1, polygon, holes, extra test)
    ("barrel_bridge slab", S.BR_TOP + 0.005, S.BR_BOT - 0.005, bb_out, bb_holes, "channel"),
    ("train_bridge slab", S.BR_TOP + 0.005, S.BR_BOT - 0.005, tb_out, tb_holes, None),
] + [(f"barrel_bridge foot{k}", S.BR_BOT, S.FOOT_BOT - 0.005, p, [], None) for k, p in enumerate(S.feet_polys("barrel_bridge"))] \
  + [(f"train_bridge foot{k}", S.BR_BOT, S.FOOT_BOT - 0.005, p, [], None) for k, p in enumerate(S.feet_polys("train_bridge"))] \
  + [("mainplate", -0.995, -0.005, S.circ((0, 0), 18.3, 360), plate_holes, None)] \
  + [(f"stem cheek{k}", S.STEM_BLOCK["z"][0] + 0.005, -1.0, p, [], None) for k, p in enumerate(S.stem_block_cheeks())] \
  + [("stem pilot block (excl. bore)", S.PILOT_BLOCK["z_top"] + 0.005, -1.0,
      [(S.PILOT_BLOCK["x_back"], -S.PILOT_BLOCK["half_w"]), (S.PILOT_BLOCK["x_front"], -S.PILOT_BLOCK["half_w"]),
       (S.PILOT_BLOCK["x_front"], S.PILOT_BLOCK["half_w"]), (S.PILOT_BLOCK["x_back"], S.PILOT_BLOCK["half_w"])], [], "pilot")]

rows = []
for ob in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
    name = ob.name.split(".")[0]
    if name in MINE:
        continue
    V = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
    if len(V) == 0:
        continue
    for label, z0, z1, poly, holes, extra in solids:
        sel = (V[:, 2] > min(z0, z1)) & (V[:, 2] < max(z0, z1))
        if not sel.any():
            continue
        P = V[sel][:, :2]
        hit = pip(P, poly) & ~in_circles(P, holes)
        if extra == "channel":
            Z = V[sel][:, 2]
            inchan = (P[:, 0] > S.CHANNEL_X[0]) & (P[:, 0] < S.CHANNEL_X[1]) & (np.abs(P[:, 1]) < S.CHANNEL_Y) & (Z > S.CHANNEL_Z)
            hit &= ~inchan
        if extra == "pilot":
            Z = V[sel][:, 2]
            bore = (P[:, 0] > S.PILOT_BLOCK["x_ped"]) & ((P[:, 1]) ** 2 + (Z - S.STEM_Z) ** 2 < S.PILOT_BLOCK["bore_r"] ** 2)
            under = (P[:, 0] > S.PILOT_BLOCK["x_ped"]) & (Z > S.PILOT_BLOCK["z_head"])
            hit &= ~bore & ~under
        if hit.any():
            rows.append((name, label, int(hit.sum()), P[hit].min(0).round(2).tolist(), P[hit].max(0).round(2).tolist()))
# sanity: the test must flag the bridge's own slab vertices
_own = bpy.data.objects.get("barrel_bridge")
if _own:
    _V = np.array([_own.matrix_world @ v.co for v in _own.data.vertices])
    _s = (_V[:, 2] > -3.9) & (_V[:, 2] < -3.4)
    print("[clearance] self-test: barrel_bridge vertices mid-slab flagged inside slab outline:",
          int(pip(_V[_s][:, :2], bb_out).sum()), "of", int(_s.sum()))
print("[clearance] foreign vertices inside structure solids (part, solid, count, xy min, xy max):")
for r in rows:
    print("   ", r)
if not rows:
    print("    none")
S.clearance_report()
# balance cock arm (escapement) vs the train bridge slab, same z band
import json as _json
_cj = os.path.join(PARTS_DIR, "balance_cock.json")
if os.path.exists(_cj):
    _arm = _json.load(open(_cj))["meta"].get("armOutline")
    if _arm:
        print("[clearance] balance-cock arm outline to train bridge outline: %.3f mm" % min(S.poly_dist(p, tb_out) for p in _arm))
        print("[clearance] balance-cock arm outline to barrel bridge outline: %.3f mm" % min(S.poly_dist(p, bb_out) for p in _arm))

# ------------------------------------------------------------------ renders
def rot180(paths):
    for p in paths:
        subprocess.run(["sips", "-r", "180", p], capture_output=True)


if CHECK:
    raise SystemExit(0)
size = 900 if FAST else 1400
spp = 24 if FAST else 64
p = review("structure_assembly", views=("bottom",), size=size, samples=spp)
rot180(p)          # 12 o'clock up, crown on the left: the usual caseback photograph
review("structure_assembly", views=("top", "three_quarter_back", (-0.9, 1.0, -0.8)), size=size, samples=spp)
if not FAST and "noclose" not in sys.argv:
    S.closeup("structure_close_gap", (-6.5, -3.6, -3.9), 4.5, [(-0.15, 0.25, -1.0)], size=1100, samples=64)
    S.closeup("structure_close_escape", (5.0, -5.6, -3.4), 3.2, [(-0.4, 0.55, -1.0)], size=1100, samples=64)
    S.closeup("structure_close_crown", (15.5, 0.5, -3.6), 3.6, [(0.9, -0.35, -0.75)], size=1100, samples=64)
    S.closeup("structure_close_click", (-6.4, 6.6, -4.2), 2.6, [(-0.3, 0.2, -1.0)], size=1100, samples=64)
