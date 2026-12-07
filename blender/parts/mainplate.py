"""Mainplate: disc r 18.3, z -1.0..0, stepped + chamfered rim. Jewel seats flush on the bridge
side with polished oil sinks on the dial side, barrel bearing, setting-wheel through-cut,
shallow recesses (barrel, winding pinion on the bridge side; motion works on the dial side),
dial-feet holes, keyless stud holes, dial-side posts, a raised stem block at the rim and the
stem pilot block with its blind bore at z -2.6."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _structure_common as S

reset()
NAME = "mainplate"
R_L = 17.92                      # layers' outer radius (inside the rim ring's step wall at r 17.95)
OUT = S.circ((0, 0), R_L, 420)
J = {j[0]: j for j in S.PLATE_JEWELS}
T = S.PLATE_JEWEL_T
Z_BS = (-1.0, -0.90)             # bridge-side skin (recess depth = 0.08)
Z_CORE = (-0.92, -0.08)
Z_DS = (-0.10, 0.0)              # dial-side skin

# ---- bridge-side skin: jewel seats, setting cut, barrel recess, winding-pinion pocket
bs = [S.loop(OUT)]
for jn, c, jr, rh, sr in S.PLATE_JEWELS:
    bs.append(S.loop(S.circ(c, jr, 64), lo=(0.03, 0.03), lo_mat=1, wall_mat=1, hole=True))
bs.append(S.loop(S.circ(S.ARB["setting"], S.SETTING_HOLE_R, 96), lo=(0.05, 0.05), lo_mat=1, hole=True))
bs.append(S.loop(S.circ(S.X_B, S.BARREL_RECESS_R, 300), lo=(0.03, 0.03), lo_mat=1, hole=True))
bs.append(S.loop(S.round_poly(S.WINDING_POCKET, 0.35), lo=(0.03, 0.03), lo_mat=1, hole=True))
for h in S.KEYLESS_STUD_HOLES:
    bs.append(S.loop(S.circ(h, 0.22, 32), lo=(0.03, 0.03), lo_mat=1, hole=True))
for h in S.BANKING_PIN_HOLES:
    bs.append(S.loop(S.circ(h, S.BANKING_PIN_HOLE_R, 20), lo=(0.02, 0.02), lo_mat=1, hole=True))
for h in S.TB_FEET:                   # G-02: tapped holes for the tourbillon-bridge screws (under the feet)
    bs.append(S.loop(S.circ(h, 0.30, 32), lo=(0.03, 0.03), lo_mat=1, hole=True))
skin_b = S.prism("skin_b", bs, *Z_BS)

# ---- core: every through-hole; jewel sinks open towards the dial
core = [S.loop(OUT)]
sink_v = Z_CORE[1] - (S.PLATE_Z[0] + T)
for jn, c, jr, rh, sr in S.PLATE_JEWELS:
    core.append(S.loop(S.circ(c, jr, 64), hi=(sr - jr, sink_v), hi_mat=1, wall_mat=1, hole=True))
core.append(S.loop(S.circ(S.X_B, S.BARREL_BEARING_R, 64), lo=(0.06, 0.06), hi=(0.10, 0.10), lo_mat=1, hi_mat=1, wall_mat=1, hole=True))
core.append(S.loop(S.circ(S.ARB["setting"], S.SETTING_HOLE_R, 96), hole=True))
for d in S.DIAL_FEET:
    core.append(S.loop(S.circ(d, 0.38, 40), hole=True))
for h in S.KEYLESS_STUD_HOLES:
    core.append(S.loop(S.circ(h, 0.22, 32), hole=True))
for h in S.BANKING_PIN_HOLES:
    core.append(S.loop(S.circ(h, S.BANKING_PIN_HOLE_R, 20), hole=True))
for h in S.TB_FEET:
    core.append(S.loop(S.circ(h, 0.30, 32), hole=True))
core_ob = S.prism("core", core, *Z_CORE)

# ---- dial-side skin: motion-works recess, sinks outside it, barrel bearing, dial feet holes
recess = S.motion_recess()
ds = [S.loop(OUT), S.loop(recess, hi=(0.03, 0.03), hi_mat=1, hole=True)]
for jn, c, jr, rh, sr in S.PLATE_JEWELS:
    if S.inside(c, recess):
        continue
    ds.append(S.loop(S.circ(c, sr, 64), hi=(0.02, 0.02), hi_mat=1, wall_mat=1, hole=True))
ds.append(S.loop(S.circ(S.X_B, S.BARREL_BEARING_R + 0.10, 64), hi=(0.02, 0.02), hi_mat=1, wall_mat=1, hole=True))
for d in S.DIAL_FEET:
    ds.append(S.loop(S.circ(d, 0.38, 40), hi=(0.06, 0.06), hi_mat=1, hole=True))
skin_d = S.prism("skin_d", ds, *Z_DS)

# ---- rim ring: step on the bridge side, chamfer on the dial side
rim = lathe("rim", [(17.90, -1.0), (17.92, -1.0), (17.95, -0.97), (17.95, -0.78), (17.98, -0.75), (18.24, -0.75),
                    (18.30, -0.69), (18.30, -0.12), (18.18, 0.0), (17.90, 0.0)], seg=420, slot="rhodium")

# ---- stem block: raised cheek at the rim below the corridor + the stem pilot block with its bore
B = S.STEM_BLOCK
cheeks = [S.prism(f"cheek{k}", [S.loop(p, lo=(0.08, 0.08), lo_mat=1)], B["z"][0], B["z"][1]) for k, p in enumerate(S.stem_block_cheeks())]
PB = S.PILOT_BLOCK
w = PB["half_w"]


def yz_prism(name, z_lo_, holes, x0, x1, lo=(0.05, 0.05), hi=(0.05, 0.05)):
    o = S.round_poly([(-w, PB["z_top"]), (w, PB["z_top"]), (w, z_lo_), (-w, z_lo_)], 0.14)
    ob = S.prism(name, [S.loop(o, lo=lo, hi=hi, lo_mat=1, hi_mat=1)] + holes, x0, x1)
    for v in ob.data.vertices:            # (y, z, x) -> (x, y, z): a proper rotation
        yy, zz, xx = v.co
        v.co = (xx, yy, zz)
    ob.data.update()
    return ob


back = yz_prism("pilot_back", -0.9, [], PB["x_back"], PB["x_ped"], hi=(0, 0))
head = yz_prism("pilot_head", PB["z_head"], [S.loop(S.circ((0.0, S.STEM_Z), PB["bore_r"], 40), hi=(0.06, 0.06), hi_mat=1, wall_mat=1, hole=True)],
                PB["x_ped"] - 0.05, PB["x_front"], lo=(0, 0))
saddle = None

# ---- dial-side posts (pressed steel pins)
posts = [S.lathe_at("minute_post", [(0, -0.1), (S.MINUTE_POST_R, -0.1), (S.MINUTE_POST_R, 0.76), (S.MINUTE_POST_R - 0.06, 0.82), (0, 0.82)], S.ARB["minute"], seg=40, slot="steel_polished"),
         S.lathe_at("iset_post", [(0, -0.1), (S.ISET_POST_R, -0.1), (S.ISET_POST_R, 0.40), (S.ISET_POST_R - 0.05, 0.45), (0, 0.45)], S.ISET_XY, seg=40, slot="steel_polished")]

objs = [skin_b, core_ob, skin_d, rim, back, head] + cheeks + posts
if S.G02:   # fixed-wheel pedestal: raised ring round the cage jewel, the fixed wheel is screwed onto it
    pd = S.PEDESTAL
    objs.append(S.prism("pedestal", [S.loop(S.circ(pd["c"], pd["r_out"], 160), lo=(0.03, 0.03), lo_mat=1),
                                     S.loop(S.circ(pd["c"], pd["r_in"], 64), lo=(0.03, 0.03), lo_mat=1, wall_mat=1, hole=True)],
                        pd["z"][0], pd["z"][1] + 0.02))
S.report_tris(objs)
export_part(NAME, objs, meta={"note": "static, movement coordinates", **({"pedestal": S.PEDESTAL, "tourbillonBridgeFeetHoles": [list(f) for f in S.TB_FEET]} if S.G02 else {}),
                              "plateJewels": {j[0]: {"xy": list(j[1]), "r": j[2], "hole": j[3], "z": [-1.0, -1.0 + T]} for j in S.PLATE_JEWELS}})
review(NAME, views=("bottom", "top", "three_quarter_back"), size=1000, samples=36)
S.closeup(NAME + "_close_stem", (13.5, 0.0, -2.0), 5.0, [(0.8, -0.7, -0.8)], size=800, samples=40)
S.closeup(NAME + "_close_dial", (4.0, -1.5, 0.0), 4.5, [(0.3, -0.5, 1.0)], size=800, samples=40)
