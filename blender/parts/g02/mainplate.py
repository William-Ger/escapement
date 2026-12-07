"""G-02 skeleton mainplate (z -1.0..0, r 18.3). Material is kept only as a rim, bosses round every seat
(plate jewels, barrel bearing, setting bearing, keyless studs, motion-works posts, pillar, tourbillon-
bridge feet, dial feet, stem block, pilot block) and curved arms joining them: a U concentric with the
barrel drum running through the centre boss, three spokes carrying the barrel bearing, an arc framing
the third wheel, the keyless pad along the stem, and a ring round the cage opening (r 4.9). Across the
opening a polished bar carries the cage's lower jewel and the hub the fixed wheel is screwed to.
Flats `ruthenium`, anglage and the bar `steel_polished`. Seats come from _structure_common (unchanged)."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CALIBRE", "g02")
from watchlib import *
import _structure_common as S
from _skel_layout import PL, BOSS, CAGE, plate_layout, spider_layout, H
from _skel import disc, cut
from _skel_build import loops_from, is_circle

assert G02
reset()
NAME = "mainplate"
SLOTS = ("ruthenium", S.POLISH)
A = 0.10                                   # anglage on every window edge (both faces)
T = S.PLATE_JEWEL_T
Z_BS = (-1.0, -0.92)                       # bridge-side skin (winding-pinion pocket)
Z_CORE = (-0.92, 0.0)
JEWELS = [j for j in S.PLATE_JEWELS if j[0] != "cage"]      # the cage jewel sits in the polished hub
HUB_R = PL["spider_hub"]

G, D = plate_layout()


def plate_loops(lo, hi):
    L, outers, holes = loops_from(G, D, outer=dict(), hole=dict(lo=lo, hi=hi, lo_mat=1, hi_mat=1))
    assert len(outers) == 1, len(outers)
    return L, holes


# ---- bridge-side skin: jewel seats, setting bearing, keyless studs, feet holes, winding-pinion pocket
bs, holes = plate_loops((A, A), (0, 0))
print("[plate] windows:", len(holes))
for jn, c, jr, rh, sr in JEWELS:
    bs.append(S.loop(S.circ(c, jr, 64), lo=(0.03, 0.03), lo_mat=1, wall_mat=1, hole=True))
bs.append(S.loop(S.circ(S.X_B, S.BARREL_BEARING_R, 64), lo=(0.06, 0.06), lo_mat=1, wall_mat=1, hole=True))
bs.append(S.loop(S.circ(S.ARB["setting"], S.SETTING_HOLE_R, 96), lo=(0.05, 0.05), lo_mat=1, hole=True))
bs.append(S.loop(S.round_poly(S.WINDING_POCKET, 0.35), lo=(0.03, 0.03), lo_mat=1, hole=True))
for h in S.KEYLESS_STUD_HOLES:
    bs.append(S.loop(S.circ(h, 0.22, 32), lo=(0.03, 0.03), lo_mat=1, hole=True))
for h in S.TB_FEET:
    bs.append(S.loop(S.circ(h, 0.30, 32), lo=(0.03, 0.03), lo_mat=1, hole=True))
for d in S.DIAL_FEET:
    bs.append(S.loop(S.circ(d, 0.38, 40), hole=True))
skin_b = S.prism("skin_b", bs, *Z_BS, slots=SLOTS)

# ---- core: through-holes, jewel sinks opening to the dial side
core, _ = plate_loops((0, 0), (A, A))
sink_v = Z_CORE[1] - (S.PLATE_Z[0] + T)
for jn, c, jr, rh, sr in JEWELS:
    core.append(S.loop(S.circ(c, jr, 64), hi=(sr - jr, sink_v), hi_mat=1, wall_mat=1, hole=True))
core.append(S.loop(S.circ(S.X_B, S.BARREL_BEARING_R, 64), hi=(0.10, 0.10), hi_mat=1, wall_mat=1, hole=True))
core.append(S.loop(S.circ(S.ARB["setting"], S.SETTING_HOLE_R, 96), hi=(0.05, 0.05), hi_mat=1, hole=True))
for h in S.KEYLESS_STUD_HOLES:
    core.append(S.loop(S.circ(h, 0.22, 32), hole=True))
for h in S.TB_FEET:
    core.append(S.loop(S.circ(h, 0.30, 32), hole=True))
for d in S.DIAL_FEET:
    core.append(S.loop(S.circ(d, 0.38, 40), hi=(0.06, 0.06), hi_mat=1, hole=True))
core_ob = S.prism("core", core, *Z_CORE, slots=SLOTS)

# ---- rim ring (step on the bridge side, chamfer on the dial side) -- as G-01, in ruthenium
rim = lathe("rim", [(17.90, -1.0), (17.92, -1.0), (17.95, -0.97), (17.95, -0.78), (17.98, -0.75), (18.24, -0.75),
                    (18.30, -0.69), (18.30, -0.12), (18.18, 0.0), (17.90, 0.0)], seg=420, slot="ruthenium")

# ---- stem block cheeks + stem pilot block (as G-01)
B = S.STEM_BLOCK
cheeks = [S.prism(f"cheek{k}", [S.loop(p, lo=(0.08, 0.08), lo_mat=1)], B["z"][0], B["z"][1], slots=SLOTS)
          for k, p in enumerate(S.stem_block_cheeks())]
PB = S.PILOT_BLOCK
w = PB["half_w"]


def yz_prism(name, z_lo_, holes_, x0, x1, lo=(0.05, 0.05), hi=(0.05, 0.05)):
    o = S.round_poly([(-w, PB["z_top"]), (w, PB["z_top"]), (w, z_lo_), (-w, z_lo_)], 0.14)
    ob = S.prism(name, [S.loop(o, lo=lo, hi=hi, lo_mat=1, hi_mat=1)] + holes_, x0, x1, slots=SLOTS)
    for v in ob.data.vertices:            # (y, z, x) -> (x, y, z)
        yy, zz, xx = v.co
        v.co = (xx, yy, zz)
    ob.data.update()
    return ob


back = yz_prism("pilot_back", -0.9, [], PB["x_back"], PB["x_ped"], hi=(0, 0))
head = yz_prism("pilot_head", PB["z_head"], [S.loop(S.circ((0.0, S.STEM_Z), PB["bore_r"], 40), hi=(0.06, 0.06), hi_mat=1, wall_mat=1, hole=True)],
                PB["x_ped"] - 0.05, PB["x_front"], lo=(0, 0))

# ---- dial-side posts (pressed steel pins)
posts = [S.lathe_at("minute_post", [(0, -0.1), (S.MINUTE_POST_R, -0.1), (S.MINUTE_POST_R, 0.76), (S.MINUTE_POST_R - 0.06, 0.82), (0, 0.82)], S.ARB["minute"], seg=40, slot="steel_polished"),
         S.lathe_at("iset_post", [(0, -0.1), (S.ISET_POST_R, -0.1), (S.ISET_POST_R, 0.40), (S.ISET_POST_R - 0.05, 0.45), (0, 0.45)], S.ISET_XY, seg=40, slot="steel_polished")]

# ---- the polished cage bar: hub (cage jewel seat, fixed-wheel seat underneath at z -1.12) + two arms
PZ = (-1.12, -1.0)                         # hub underside the fixed wheel sits on (G-01 pedestal level)
JC = [j for j in S.PLATE_JEWELS if j[0] == "cage"][0]
_, _, jr, rh, sr = JC
import _cage_common as CC
fw_screws = [S.polar(CC.FW_SCREW_R, a, CAGE) for a in CC.fixed_wheel_screw_angles()]
hub_lo = S.prism("hub_lo", [S.loop(S.circ(CAGE, HUB_R, 120), lo=(0.03, 0.03), lo_mat=1),
                            S.loop(S.circ(CAGE, S.PEDESTAL["r_in"], 64), lo=(0.03, 0.03), lo_mat=1, wall_mat=1, hole=True)]
                 + [S.loop(S.circ(p, 0.085, 20), hole=True) for p in fw_screws], PZ[0], PZ[1], slots=(S.POLISH, S.POLISH))
hub_hi = S.prism("hub_hi", [S.loop(S.circ(CAGE, HUB_R, 120), hi=(0.12, 0.12), hi_mat=1),
                            S.loop(S.circ(CAGE, jr, 64), hi=(sr - jr, -0.08 - (-1.0 + T)), hi_mat=1, wall_mat=1, hole=True)]
                 + [S.loop(S.circ(p, 0.085, 20), hole=True) for p in fw_screws], PZ[1], -0.08, slots=(S.POLISH, S.POLISH))
Gs, Ds = spider_layout()
Ds = cut(Ds, disc(Gs, CAGE, HUB_R - 0.12), 0.0)           # arms stop inside the hub
sp, so, sh = loops_from(Gs, Ds, outer=dict(lo=(0.05, 0.05), hi=(0.08, 0.08), lo_mat=1, hi_mat=1))
bar = S.prism("cage_bar", sp, -0.86, -0.16, slots=(S.POLISH, S.POLISH))

objs = [skin_b, core_ob, rim, back, head] + cheeks + posts + [hub_lo, hub_hi, bar]
S.report_tris(objs)
export_part(NAME, objs, meta={"calibre": "G-02", "style": "skeleton", "note": "static, movement coordinates",
                              "cageOpening": {"center": list(CAGE), "r": PL["cage_open"]},
                              "cageBar": {"hubR": HUB_R, "hubZ": [PZ[0], -0.08], "armsDeg": list(PL["spider_deg"]), "armsZ": [-0.86, -0.16],
                                          "fixedWheelScrewHoles": [[round(v, 4) for v in p] for p in fw_screws]},
                              "tourbillonBridgeFeetHoles": [list(f) for f in S.TB_FEET],
                              "plateJewels": {j[0]: {"xy": list(j[1]), "r": j[2], "hole": j[3], "z": [-1.0, -1.0 + T]} for j in S.PLATE_JEWELS},
                              "slots": {"flats": "ruthenium", "anglage": "steel_polished", "cageBar": "steel_polished"}})
review(NAME, views=("top", "bottom", "three_quarter"), size=1100, samples=32)
