"""G-02 skeleton layouts (pure numpy): dial, mainplate, tourbillon bridge, barrel and train bridges.
Every function returns (Grid, D) with D < 0 in metal; seats come from _structure_common (G-02
layout) so nothing that screws or pivots into the plate / bridges moves.

Run with Blender's bundled python for 2D previews:  python3.11 blender/parts/g02/_skel_layout.py
"""
import math, os, sys
os.environ.setdefault("CALIBRE", "g02")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
import _structure_common as S
from _skel import *          # noqa: F401,F403

assert S.G02
CAGE = S.X_CAGE                         # (9.2, -8.6)
SUB_C = (0.0, -7.5)
H = 0.02


def P(r, deg, c=(0.0, 0.0)):
    return (c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg)))


# ============================================================================ dial
DIAL = dict(ring=(13.6, 17.6), sub=(3.3, 4.2), ap_r=4.6, ap_rim=5.0, z=(1.0, 1.4),
            sub_arm_deg=(236.0, 304.0), sub_arm_w=0.62, markers=(14.65, 16.05), track=(16.3, 16.9),
            text_r=14.12)


def dial_layout(h=H):
    G = Grid(-17.7, -17.7, 17.7, 17.7, h)
    d = DIAL
    D = ring(G, (0, 0), *d["ring"])
    D = union(D, ring(G, SUB_C, *d["sub"]), k=0.0)
    for a in d["sub_arm_deg"]:
        p0 = P(sum(d["sub"]) / 2, a, SUB_C)
        u = (math.cos(math.radians(a)), math.sin(math.radians(a)))
        t = 0.0
        while math.hypot(p0[0] + u[0] * t, p0[1] + u[1] * t) < d["ring"][0] + 0.45:
            t += 0.01
        p1 = (p0[0] + u[0] * t, p0[1] + u[1] * t)
        D = union(D, stroke(G, [p0, p1], d["sub_arm_w"]), k=0.45)
    D = union(D, ring(G, CAGE, d["ap_r"] - 0.3, d["ap_rim"]), k=0.45)     # rim round the aperture (filleted onto ring + sub ring)
    D = cut(D, disc(G, CAGE, d["ap_r"]), k=0.0)
    D = intersect(D, disc(G, (0, 0), d["ring"][1]), 0.0)                  # never past the chapter ring edge (case seat r 17.7)
    return G, D


# ============================================================================ mainplate
PL = dict(rim_in=15.7, r_out=17.92, arm=1.05, fillet=0.7, cage_open=4.75, cage_ring=5.8,
          spider_hub=1.6, spider_w=0.85, spider_deg=(20.0, 200.0))
BOSS = {  # name: (xy, r)
    "center": (S.X_C, 1.6), "barrel": (S.X_B, 1.45), "third": (S.X_3, 1.3), "fourth": (S.X_4, 1.3),
    "minute": (S.ARB["minute"], 0.78), "iset": (S.ISET_XY, 0.82), "setting": (S.ARB["setting"], 1.05),
    "pillar": (S.PILLAR[0], 1.8), "tb0": (S.TB_FEET[0], 1.2), "tb1": (S.TB_FEET[1], 1.2),
    "stud0": (S.KEYLESS_STUD_HOLES[0], 0.62), "stud1": (S.KEYLESS_STUD_HOLES[1], 0.62), "stud2": (S.KEYLESS_STUD_HOLES[2], 0.62),
}


def plate_layout(h=H):
    G = Grid(-18.0, -18.0, 18.0, 18.0, h)
    w = PL["arm"]
    RB = math.hypot(*S.X_B)                        # 9.0: the barrel arc passes through the centre boss
    arms = []                                      # (field, fillet)
    # the barrel: a U concentric with the drum, through the centre boss, legs running up into the rim
    arms.append((arc_band(G, S.X_B, RB, w * 1.1, 180.0, 0.0, caps="flat"), 0.0))
    for x in (S.X_B[0] - RB, S.X_B[0] + RB):
        arms.append((stroke(G, [(x, S.X_B[1]), (x, 16.5)], w * 1.1), 0.0))
    for a in (75.0, 195.0, 315.0):                 # three spokes carrying the barrel bearing
        arms.append((stroke(G, [S.X_B, P(RB, a, S.X_B)], 1.25, 0.85), 0.45))
    # keyless: pad along the stem (pilot block, setting bearing, intermediate post, cheeks) + stud band
    arms.append((stroke(G, [(S.ISET_XY[0], -0.15), (18.0, -0.15)], 2.3), 0.4))
    arms.append((disc(G, (8.55, 1.05), 1.0), 0.4))
    arms.append((arc_band(G, (0, 0), 15.7, 1.8, -22.0, 6.0), 0.6))      # under the stem-block cheeks (r >= 14.9)
    arms.append((stroke(G, [S.KEYLESS_STUD_HOLES[2], S.KEYLESS_STUD_HOLES[0], S.KEYLESS_STUD_HOLES[1], P(17.0, 14.5)], 1.25), 0.4))
    # train side: the third wheel framed by an arc, the 9 o'clock arm, the pillar, the fourth
    R3 = 5.45
    arms.append((stroke(G, [(S.X_3[0] - R3, S.X_3[1]), (-16.5, S.X_3[1])], w * 1.1), 0.45))   # 9 o'clock arm off the frame arc
    arms.append((arc_band(G, S.X_3, R3, w, 78.0, 268.0), 0.45))
    arms.append((stroke(G, [S.X_C, S.X_3], w), 0.45))
    arms.append((stroke(G, [S.X_3, S.X_4], w), 0.45))
    arms.append((stroke(G, [S.X_3, S.PILLAR[0]], w), 0.45))
    arms.append((stroke(G, [S.PILLAR[0], P(16.5, math.degrees(math.atan2(S.PILLAR[0][1], S.PILLAR[0][0])))], 3.2, 2.2), 0.6))
    f0 = S.TB_FEET[0]                              # the tourbillon-bridge foot by 6 o'clock: tie it into the rim
    arms.append((stroke(G, [f0, P(16.5, math.degrees(math.atan2(f0[1], f0[0])))], 2.1, 1.6), 0.5))
    arms.append((stroke(G, [(8.8, 1.85), (16.2, 1.85)], 2.6), 0.4))     # close the ragged slot under the keyless studs
    arms.append((disc(G, (6.0, -13.7), 0.8), 0.3))                       # and the pocket between that tie, the cage ring and the rim
    arms.append((stroke(G, [S.X_4, (CAGE[0] - PL["cage_open"] - 0.4, CAGE[1] + 0.6)], w), 0.45))
    # the cage: a ring round the opening, tied into the rim and the tourbillon-bridge feet
    arms.append((ring(G, CAGE, PL["cage_open"], PL["cage_ring"]), 0.5))
    D = ring(G, (0, 0), PL["rim_in"], PL["r_out"] + 0.3)
    for f, k in arms:
        D = smin(D, f, max(k, 0.5) if k else 0.0)
    for c, r in BOSS.values():
        D = smin(D, disc(G, c, r), 0.4)
    D = intersect(D, disc(G, (0, 0), PL["r_out"]), 0.0)
    D = cut(D, disc(G, CAGE, PL["cage_open"]), 0.0)
    return G, D


def spider_layout(h=H):
    """Polished bar across the cage opening carrying the cage jewel + fixed-wheel boss (own part of
    the mainplate object, slot steel_polished)."""
    G = Grid(CAGE[0] - 6.0, CAGE[1] - 6.0, CAGE[0] + 6.0, CAGE[1] + 6.0, h)
    D = disc(G, CAGE, PL["spider_hub"])
    for a in PL["spider_deg"]:
        D = smin(D, stroke(G, [CAGE, P(PL["cage_open"] + 0.45, a, CAGE)], PL["spider_w"] * 1.25, PL["spider_w"]), 0.5)
    return G, D


# ============================================================================ tourbillon bridge
TB = dict(foot=0.95, hub=1.15, w_foot=1.6, w_hub=1.45, w_mid=0.86, waist_t=0.5, bow=0.6, fillet=0.4)


def tb_bridge_layout(h=0.01):
    """Two arms from the feet to a round hub over the cage axis: each flares out of its foot, pinches to
    a narrow waist, then swells into the hub; both bow outwards (away from the movement centre) so the
    bridge reads as one shallow crescent."""
    A, B, C = S.TB_FEET[0], S.TB_FEET[1], CAGE
    G = Grid(min(A[0], B[0]) - 2.0, min(A[1], B[1]) - 2.0, max(A[0], B[0]) + 2.0, max(A[1], B[1]) + 2.0, h)
    D = union(disc(G, A, TB["foot"]), disc(G, B, TB["foot"]), disc(G, C, TB["hub"]))
    ux, uy = B[0] - A[0], B[1] - A[1]
    L = math.hypot(ux, uy)
    n = (-uy / L, ux / L)
    mid = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    if n[0] * mid[0] + n[1] * mid[1] < 0:
        n = (-n[0], -n[1])                              # outwards
    tw = TB["waist_t"]

    def wf(t):
        a = np.clip(1 - t / tw, 0, 1) ** 2
        b = np.clip((t - tw) / (1 - tw), 0, 1) ** 2
        return TB["w_mid"] + (TB["w_foot"] - TB["w_mid"]) * a + (TB["w_hub"] - TB["w_mid"]) * b
    for p in (A, B):
        ctrl = ((p[0] + C[0]) / 2 + n[0] * TB["bow"], (p[1] + C[1]) / 2 + n[1] * TB["bow"])
        D = smin(D, stroke(G, bezier(p, ctrl, C, 60), 0, wfun=wf), TB["fillet"])
    return G, D


# ============================================================================ barrel + train bridges
BR = dict(arm=1.15, fillet=0.45, rim_w=1.95, env_k=0.25)


def _envelope(G, outline, k):
    return polygon(G, outline)


def barrel_bridge_layout(h=H):
    G = Grid(-18.0, -6.5, 18.0, 18.0, h)
    w, k = BR["arm"], BR["fillet"]
    env = polygon(G, S.barrel_bridge_outline())
    parts = []
    parts.append((arc_band(G, (0, 0), S.RIM_R - BR["rim_w"] / 2 + 0.2, BR["rim_w"] + 0.4, 8.0, 199.0), k))      # rim band over the feet
    parts.append((disc(G, S.X_C, 1.65), k))                                         # centre jewel
    parts.append((disc(G, S.X_B, 1.75), k))                                         # barrel arbor
    parts.append((disc(G, S.X_CW, 1.05), k))                                        # crown-wheel core screw
    RB = 8.95
    parts.append((arc_band(G, S.X_B, RB, w, 126.0, 15.0), k))                       # frames the ratchet (tip 8.26), ends in the rim
    for a in (75.0, 195.0, 315.0):
        parts.append((stroke(G, [S.X_B, P(RB, a, S.X_B)], 1.35, 0.95), k))
    # engraving plaque (G-02 / NINETEEN JEWELS / UNADJUSTED at x ~ -10.7) from the rim towards the centre
    parts.append((stroke(G, [(-17.0, 0.05), (-7.4, 0.05)], 4.1, 3.5), 0.6))
    parts.append((stroke(G, [(-7.4, 0.05), S.X_C], 2.2, w * 1.1), k))
    # stem corridor: the bridge underside carries a channel (roof 0.09) over x 10.25..17.6, |y| < 1.68
    parts.append((stroke(G, [(9.6, 0.0), (18.0, 0.0)], 4.6), 0.5))
    parts.append((stroke(G, [S.X_C, S.X_CW], w), k))
    # click + click spring sit on the slab: keep metal under both, plus their screws
    parts.append((polygon(G, S.click_outline()) - 0.35, 0.3))
    parts.append((polygon(G, S.click_spring_outline()) - 0.3, 0.3))
    for c, r in S.click_holes():
        parts.append((disc(G, c, 0.8), 0.3))
    for s_ in S.BARREL_SCREWS:
        parts.append((disc(G, s_, 1.15), k))
    D = env * 0 + 1e3
    for f, kk in parts:
        D = smin(D, f, kk)
    D = intersect(D, env, BR["env_k"])
    return G, D


def train_bridge_layout(h=H):
    G = Grid(-18.0, -18.0, 6.0, -1.5, h)
    w, k = BR["arm"], BR["fillet"]
    env = polygon(G, S.train_bridge_outline())
    parts = []
    parts.append((arc_band(G, (0, 0), S.RIM_R - BR["rim_w"] / 2 + 0.2, BR["rim_w"] + 0.4, 196.0, 222.5), k))
    parts.append((disc(G, S.X_3, 1.55), k))
    parts.append((disc(G, S.X_4, 1.55), k))
    parts.append((disc(G, S.PILLAR[0], S.PILLAR[1] + 0.3), k))
    parts.append((disc(G, S.TRAIN_SCREWS[0], 1.15), k))
    parts.append((stroke(G, [S.X_3, S.X_4], w), k))
    parts.append((stroke(G, [S.X_4, S.PILLAR[0]], w), k))
    parts.append((stroke(G, [S.X_3, P(16.6, 207.0)], w * 1.1), k))
    parts.append((stroke(G, [S.PILLAR[0], S.TRAIN_SCREWS[0]], w * 1.1), k))
    D = env * 0 + 1e3
    for f, kk in parts:
        D = smin(D, f, kk)
    D = intersect(D, env, BR["env_k"])
    return G, D


# ============================================================================ preview
def preview(path, what=("plate", "dial")):
    C = Canvas(-19, -19, 19, 19, px=1300)
    C.circle((0, 0), 18.3, (90, 90, 90), w=1.5)
    # wheels (bridge side) as faint discs
    for c, r, col in ((S.X_B, 8.06, (150, 120, 60)), (S.X_C, 5.66, (150, 120, 60)), (S.X_3, 4.7, (150, 120, 60)),
                      (S.X_4, 4.776, (150, 120, 60)), (CAGE, 4.776, (120, 120, 140)), (CAGE, 3.6, (150, 120, 60))):
        C.circle(c, r, col, w=1.0, fill=col, alpha=0.18)
    for c, r in ((S.X_C, 3.07), (S.ARB["minute"], 2.9), (S.ISET_XY, 2.3), (S.ARB["setting"], 1.7)):
        C.circle(c, r, (200, 170, 90), w=1.0)
    if "plate" in what:
        G, D = plate_layout()
        C.field(G, D, (70, 72, 80), 0.85, edge=(200, 200, 205))
        G2, D2 = spider_layout()
        C.field(G2, D2, (180, 180, 185), 0.9, edge=(240, 240, 240))
        print("plate min width ~", loop_min_width(G, D))
    if "bridges" in what:
        for fn in (barrel_bridge_layout, train_bridge_layout):
            G, D = fn()
            C.field(G, D, (150, 150, 160), 0.85, edge=(255, 255, 255))
            print(fn.__name__, "min width ~", loop_min_width(G, D))
        C.poly(S.barrel_bridge_outline(), (90, 160, 90), 1.0)
        C.poly(S.train_bridge_outline(), (90, 160, 90), 1.0)
        C.circle(S.X_B, 8.26, (220, 220, 120), w=1.0)
        C.circle(S.X_CW, 5.42, (220, 220, 120), w=1.0)
        C.poly(S.click_outline(), (240, 120, 120), 1.0)
        C.poly(S.click_spring_outline(), (240, 120, 120), 1.0)
        for t, sz, xy, sp in S.ENGRAVING:
            C.circle(xy, sz * 0.5, (240, 200, 60), w=1.0)
    if "tb" in what:
        G, D = tb_bridge_layout()
        C.field(G, D, (190, 190, 195), 0.95, edge=(255, 255, 255))
        C.circle(S.X_CW, 5.42, (200, 170, 90), w=1.0)
        C.circle(CAGE, 5.6, (120, 120, 200), w=1.0)
    if "dial" in what:
        G, D = dial_layout()
        C.field(G, D, (40, 42, 48), 0.92, edge=(220, 220, 220))
    for c, r in [(BOSS[n][0], 0.2) for n in BOSS]:
        C.circle(c, r, (230, 60, 60), w=1.5)
    C.save(path)
    print("[preview]", path)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/skel.png"
    what = sys.argv[2].split(",") if len(sys.argv) > 2 else ("plate",)
    preview(out, what)
