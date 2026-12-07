"""G-02 open-worked sword hands (polished steel frame, lume tip). Same lengths, bores, collars and
blade z as the G-01 hands (hand_hour / hand_minute in blender/parts/)."""
import math
import numpy as np
from watchlib import lathe
import _structure_common as S
from _skel import Grid, disc, polygon, smin, cut
from _skel_build import loops_from

T = 0.12                       # blade thickness


def sword(L, W, neck, boss_r):
    """Outline points (+Y): neck at the boss, widest at 0.22 L, near-parallel to the shoulder of a
    short pointed tip at y = L."""
    y0, y1, ys = boss_r * 0.55, 0.22 * L, L - 1.7 * W
    return [(-neck / 2, y0), (-W / 2, y1), (-W * 0.40, ys), (0.0, L), (W * 0.40, ys), (W / 2, y1), (neck / 2, y0)]


def skeleton_hand(name, z, L, W, neck, hole, boss_r, collar, frame=0.15, lume_len=2.4):
    G = Grid(-boss_r - 0.3, -boss_r - 0.3, boss_r + 0.3, L + 0.3, 0.006)
    Db = polygon(G, sword(L + 0.03, W, neck, boss_r))
    D = smin(disc(G, (0, 0), boss_r), Db, 0.35)
    y_win0 = boss_r + 0.3
    y_l1 = L - 0.5
    y_l0 = y_l1 - lume_len
    y_win1 = y_l0 - 0.2
    slab = lambda a, b: np.maximum(a - G.Y, G.Y - b)
    Dw = np.maximum(Db + frame, slab(y_win0, y_win1))
    Dl = np.maximum(Db + frame, slab(y_l0, y_l1))
    D = cut(D, Dw, 0.1)
    D = cut(D, Dl, 0.0)
    loops, outers, holes = loops_from(G, D, outer=dict(hi=(0.05, 0.05), hi_mat=1),
                                      hole=dict(hi=(0.035, 0.035), hi_mat=1), tol=0.0015, max_seg=0.08)
    assert len(outers) == 1 and len(holes) == 2, (len(outers), len(holes))
    blade = S.prism(name + "_blade", loops, z, z + T, slots=("steel_polished", "steel_polished"))
    lm_loops, _, _ = loops_from(G, Dl + 0.004, tol=0.0015, max_seg=0.08)
    lume_ob = S.prism(name + "_lume", lm_loops, z + 0.008, z + T - 0.025, slots=("lume", "lume"))
    cr, cz = collar
    prof = [(hole, cz), (cr, cz), (cr, z - 0.02), (boss_r, z - 0.02), (boss_r, z + T + 0.02),
            (boss_r * 0.82, z + T + 0.05), (hole + 0.08, z + T + 0.08), (hole, z + T + 0.05)]
    boss = lathe(name + "_boss", prof, seg=64, slot="steel_polished", chamfer=0.02)
    return [blade, lume_ob, boss], dict(window=[round(y_win0, 3), round(y_win1, 3)], lume=[round(y_l0, 3), round(y_l1, 3)],
                                        frame=frame, W=W)
