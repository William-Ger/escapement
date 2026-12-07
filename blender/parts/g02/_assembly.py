"""G-02 assembly + verification.

Imports the whole movement (g02/ parts, G-01 files for everything else; balance_cock, pallet_bridge
and banking_pins are not part of G-02), poses it with the spec/G02.md kinematics and checks:

  A. in-cage moving parts (balance, escape wheel, pallet fork) against each other and against the
     cage / its jewels / screws: 3D triangle overlap (BVH) at 3 cage angles x 10 escapement phases
     plus a dense sweep over two beats;
  B. positive contacts: pallet stone on the escape tooth at lock, impulse jewel inside the fork slot;
  C. tooth meshes: fixed wheel / escape pinion and fourth wheel / cage wheel, 3D overlap + nearest
     distance over 360 deg of cage rotation and a 2D outline sweep over one pitch;
  D. the cage group swept through 360 deg about the cage axis (z-sliced radial occupancy) against
     every static part, and against every other rotating part (own-axis envelopes); clearances;
  E. keepOut.cageSwing (r 5.6, z -3.35..-1.05; pivots listed separately).
Renders review images (bridge side, three-quarter, close-ups) to blender/review/g02/.

    CALIBRE=g02 blender/run.sh blender/parts/g02/_assembly.py [--no-render]
"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cage_common import *              # noqa: F401,F403
from watchlib import *
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

NO_RENDER = "--no-render" in sys.argv
reset()
OUT = {}
ASM = json.load(open(os.path.join(ROOT, "blender", "assembly.json")))
ARBXY = {k: tuple(v["xy"]) for k, v in SPEC["arbors"].items() if "xy" in v}
ARBXY["intermediateSetting"] = (8.4, 0.0)            # gears.json override (G-01)
CAGE_RIGID = ["tourbillon_cage", "jewels_cage", "screws_cage"]
IN_CAGE = {"balance_wheel": (0.0, 0.0), "escape_wheel": E_C, "pallet_fork": P_C}
CAGE_GROUP = CAGE_RIGID + list(IN_CAGE)
NEW_STATIC = ["fixed_wheel", "tourbillon_bridge"]
CASE_HIDE = {"crystal", "bezel", "case_middle", "strap_top", "strap_bottom", "caseback_crystal", "dial",
             "hand_minute", "hand_hour", "hand_seconds"}

parts = {}                                # name -> dict(obj, motion, arbor)
for p in ASM["parts"]:
    n = p["id"]
    if p["motion"]["type"] == "procedural" or n in G02_DROPPED:
        continue
    motion = p["motion"]["type"]
    if n in IN_CAGE:
        motion = "in_cage"
    parts[n] = {"motion": motion, "arbor": p["motion"].get("arbor")}
for n in CAGE_RIGID:
    parts[n] = {"motion": "cage", "arbor": None}
for n in NEW_STATIC:
    parts[n] = {"motion": "static", "arbor": None}


def load(name):
    objs = [o for o in import_part(name) if o.type == "MESH"]
    for o in objs:
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in list(bpy.data.objects):
        if o.type == "EMPTY":
            bpy.data.objects.remove(o, do_unlink=True)
    ob = join(name, objs) if len(objs) > 1 else objs[0]
    ob.name = name
    return ob


for n, d in parts.items():
    d["obj"] = load(n)
    d["src"] = "g02" if os.path.exists(os.path.join(PARTS_DIR, n + ".glb")) else "g01"
    me = d["obj"].data
    me.calc_loop_triangles()
    d["V"] = np.array([v.co[:] for v in me.vertices])
    d["T"] = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.int64)
OUT["sources"] = {n: d["src"] for n, d in parts.items()}
print("[load]", len(parts), "parts;", "g02:", sorted(n for n, d in parts.items() if d["src"] == "g02"))


# ------------------------------------------------------------------ kinematics
def inv_mesh(thB, zA, zB, pA, pB):
    """Driver angle of A from the driven angle of B (SPEC meshing formula inverted), radians."""
    a = math.atan2(pB[1] - pA[1], pB[0] - pA[0])
    return a + (a + math.pi + math.pi / zB - thB) * zB / zA


def Rz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def T(xy):
    return Matrix.Translation((xy[0], xy[1], 0.0))


def pose_mats(t=None, theta_c=None):
    """World matrices for every part. Either an escapement time t (EC.pose, cage angle from the
    escape angle) or a bare cage angle (escapement at lock with the escape angle from theta_c)."""
    if t is not None:
        q = EC.pose(t)
        te, tf, tb = q["escape"], q["fork"], q["balance"]
        tc = cage_angle_deg(te)
    else:
        tc = theta_c
        te, tf, tb = escape_angle_deg(tc), EC.FORK_HALF, 0.0
    M = {}
    Mc = T(CAGE_XY) @ Rz(tc)
    for n in CAGE_RIGID:
        M[n] = Mc
    M["balance_wheel"] = Mc @ Rz(tb)
    M["escape_wheel"] = Mc @ T(E_C) @ Rz(te)
    M["pallet_fork"] = Mc @ T(P_C) @ Rz(tf)
    t4 = math.radians(fourth_angle_deg(tc))
    G_ = SPEC["gears"]
    t3 = inv_mesh(t4, G_["thirdWheel"]["z"], G_["fourthPinion"]["z"], ARBXY["third"], ARBXY["fourth"])
    tcen = inv_mesh(t3, G_["centerWheel"]["z"], G_["thirdPinion"]["z"], ARBXY["center"], ARBXY["third"])
    tbar = inv_mesh(tcen, G_["barrelTeeth"]["z"], G_["centerPinion"]["z"], ARBXY["barrel"], ARBXY["center"])
    ang = {"fourth": t4, "third": t3, "center": tcen, "barrel": tbar}
    for n, d in parts.items():
        if n in M:
            continue
        if d["motion"] in ("arbor", "hand"):
            a = d["arbor"]
            th = ang.get(a, 0.0) if n not in ("barrel_arbor", "ratchet_wheel", "cannon_pinion", "hour_wheel", "hand_hour", "hand_minute", "hand_seconds") else 0.0
            M[n] = T(ARBXY[a]) @ Matrix.Rotation(th, 4, "Z")
        else:
            M[n] = Matrix.Identity(4)
    return M, dict(tc=tc, te=te, tf=tf, tb=tb, t4=math.degrees(t4))


def apply_pose(M):
    for n, m in M.items():
        parts[n]["obj"].matrix_world = m
    bpy.context.view_layer.update()


def bvh(n):
    o = parts[n]["obj"]
    mw = o.matrix_world
    V = [mw @ Vector(v) for v in parts[n]["V"]]
    return BVHTree.FromPolygons(V, [tuple(t) for t in parts[n]["T"]], epsilon=0.0)


def min_dist2(a, b, sel_a=None, sel_b=None):
    """Two-way nearest distance (vertices of each to the other's surface)."""
    return min(min_dist(a, b, sel_a), min_dist(b, a, sel_b))


def min_dist(a, b, sel=None):
    """Nearest distance from (a subset of) a's vertices to b's surface (world)."""
    tb = bvh(b)
    o = parts[a]["obj"]
    mw = o.matrix_world
    V = parts[a]["V"] if sel is None else parts[a]["V"][sel]
    best = 9e9
    for v in V:
        r = tb.find_nearest(mw @ Vector(v))
        if r[0] is not None and r[3] < best:
            best = r[3]
    return best


# ------------------------------------------------------------------ A + B: escapement in the cage
MOVING = list(IN_CAGE)
PAIRS_A = [("escape_wheel", "pallet_fork"), ("pallet_fork", "balance_wheel"), ("escape_wheel", "balance_wheel")]
PAIRS_A += [(m, r) for m in MOVING for r in CAGE_RIGID]


def overlaps(pairs):
    names = {x for p in pairs for x in p}
    trees = {n: bvh(n) for n in names}
    return {"%s/%s" % p: len(trees[p[0]].overlap(trees[p[1]])) for p in pairs}


J_FOR = {0: 0, 100: round(100 * 10 / 12), 230: round(230 * 10 / 12)}
phase_rows, bad_phase = [], {}
for tag, J in J_FOR.items():
    for k in (0, 1):
        for p in (0.02, 0.2, 0.4, 0.6, 0.8):
            t = EC.t_for(J + k, p)
            M, info = pose_mats(t=t)
            apply_pose(M)
            ov = overlaps(PAIRS_A)
            bad = {a: b for a, b in ov.items() if b}
            phase_rows.append({"cageTarget": tag, "j": J + k, "p": p, "thetaC": round(info["tc"], 3), "escape": round(info["te"], 3),
                               "fork": round(info["tf"], 3), "balance": round(info["tb"], 2), "overlaps": bad or "none"})
            if bad:
                bad_phase[f"{tag}/{J + k}/{p}"] = bad
            print("[phase] cage~%3d j=%3d p=%.2f thetaC=%8.3f escape=%9.3f fork=%+6.3f balance=%+8.2f overlaps=%s"
                  % (tag, J + k, p, info["tc"], info["te"], info["tf"], info["tb"], bad or "none"))
# dense sweep over two beats incl. supplementary arcs (escapement only: the cage frame is rigid)
sweep_bad = {}
for i in range(241):
    t = -0.1 + 0.4 * i / 240
    M, info = pose_mats(t=t)
    apply_pose(M)
    for k, v in overlaps(PAIRS_A[:3] + [(m, "tourbillon_cage") for m in MOVING]).items():
        if v:
            sweep_bad.setdefault(k, []).append(round(t, 4))
print("[sweep] 241 samples, two beats; overlapping pairs:", sweep_bad or "none")
OUT["escapementPhases"] = phase_rows
OUT["escapementSweep"] = sweep_bad or "none"

# B. positive contacts (prove the 0.6 scaling was consistent across wheel, fork and balance)
fork_V = parts["pallet_fork"]["V"]
stone_sel = np.where((fork_V[:, 2] > zmap(EC.Z_STONE[0]) - 1e-4) & (fork_V[:, 2] < zmap(-1.64)))[0]
M, info = pose_mats(t=EC.t_for(0, 0.001))
apply_pose(M)
esc_V = parts["escape_wheel"]["V"]
tooth_sel = np.where((np.hypot(esc_V[:, 0], esc_V[:, 1]) > EC.R_ROOT * SC) & (esc_V[:, 2] < -1.69))[0]
d_lock = min_dist2("pallet_fork", "escape_wheel", stone_sel, tooth_sel)
M, info = pose_mats(t=EC.t_for(1, 0.001))
apply_pose(M)
d_lock2 = min_dist2("pallet_fork", "escape_wheel", stone_sel, tooth_sel)
bal_V = parts["balance_wheel"]["V"]
jr = np.hypot(bal_V[:, 0], bal_V[:, 1])
jewel_sel = np.where((bal_V[:, 2] > zmap(EC.Z_JEWEL[0]) - 1e-4) & (bal_V[:, 2] < zmap(EC.Z_JEWEL[1]) + 1e-4) & (jr > 0.45) & (jr < 0.64))[0]
M, info = pose_mats(t=EC.t_for(0, 0.5))
apply_pose(M)
d_slot = min_dist("balance_wheel", "pallet_fork", jewel_sel)
# where is the jewel relative to the slot (fork frame) at p=0.5
jw = M["balance_wheel"] @ Vector((-EC.IMPULSE_R * SC * math.cos(EC.ALPHA), -EC.IMPULSE_R * SC * math.sin(EC.ALPHA), 0))
fk = (M["pallet_fork"].inverted() @ jw)
along = fk.x * math.cos(EC.ALPHA) + fk.y * math.sin(EC.ALPHA)
lat = -fk.x * math.sin(EC.ALPHA) + fk.y * math.cos(EC.ALPHA)
OUT["contacts"] = {"lockExitStoneToTooth": round(d_lock, 5), "lockEntryStoneToTooth": round(d_lock2, 5),
                   "impulseJewelToForkAtMidImpulse": round(d_slot, 5),
                   "jewelCentreInForkFrame": {"alongLever": round(along, 4), "lateral": round(lat, 4),
                                              "slotBottom": round(EC.SLOT_BOTTOM * SC, 4), "hornTips": round(EC.HORN_TIP_X * SC, 4),
                                              "slotHalfWidth": round(EC.SLOT_HALF * SC, 4)}}
print("[contact]", OUT["contacts"])


# ------------------------------------------------------------------ C. tooth meshes
def gear_check(a, b, n_steps=180):
    worst_ov, dmin, dmax = 0, 9e9, 0.0
    for i in range(n_steps):
        tc = 360.0 * i / n_steps + 0.37
        M, _ = pose_mats(theta_c=tc)
        apply_pose(M)
        ta, tb_ = bvh(a), bvh(b)
        ov = len(ta.overlap(tb_))
        worst_ov = max(worst_ov, ov)
    return worst_ov


def near_mesh_dist(a, b, centre_fn, radius=0.6, angles=(0.37, 100.0, 230.0, 47.3)):
    """Nearest distance between a and b vertices close to the mesh point, at several cage angles."""
    out = []
    for tc in angles:
        M, _ = pose_mats(theta_c=tc)
        apply_pose(M)
        c = centre_fn(tc)
        mw = parts[a]["obj"].matrix_world
        Vw = np.array([(mw @ Vector(v))[:] for v in parts[a]["V"]])
        sel = np.where(np.hypot(Vw[:, 0] - c[0], Vw[:, 1] - c[1]) < radius)[0]
        out.append(round(min_dist(a, b, sel), 5) if len(sel) else None)
    return out


def fix_mesh_pt(tc):
    e = Matrix.Rotation(math.radians(tc), 2) @ Vector(E_C)
    u = e.normalized()
    r = pitch_r(70, M_FIX)
    return (CAGE_XY[0] + u.x * r, CAGE_XY[1] + u.y * r)


def fourth_mesh_pt(tc):
    d = Vector((CAGE_XY[0] - FOURTH_XY[0], CAGE_XY[1] - FOURTH_XY[1])).normalized()
    r = pitch_r(84, M_CAGE)
    return (FOURTH_XY[0] + d.x * r, FOURTH_XY[1] + d.y * r)


ov_fix = gear_check("fixed_wheel", "escape_wheel")
ov_4 = gear_check("fourth_wheel", "tourbillon_cage")
nd_fix = near_mesh_dist("escape_wheel", "fixed_wheel", fix_mesh_pt)
nd_4 = near_mesh_dist("fourth_wheel", "tourbillon_cage", fourth_mesh_pt)


def poly_sweep(oA, oB, pA, pB, zA, zB, thA_fn, thB_fn, steps=120):
    """2D outline sweep: max penetration / min clearance between two outlines over one pitch of A."""
    oA, oB = np.array(oA), np.array(oB)

    def star(o):
        a = np.unwrap(np.arctan2(o[:, 1], o[:, 0]))
        return a, np.hypot(o[:, 0], o[:, 1])

    def inside(q, o, a, r):
        phi = np.arctan2(q[:, 1], q[:, 0])
        phi = a[0] + np.mod(phi - a[0], 2 * math.pi)
        return np.hypot(q[:, 0], q[:, 1]) < np.interp(phi, a, r)

    def rot(p, t):
        c, s = math.cos(t), math.sin(t)
        return p @ np.array([[c, s], [-s, c]])

    def seg_d(P, S0, S1):
        dd = S1 - S0
        L2 = np.maximum((dd ** 2).sum(1), 1e-12)
        tt = np.clip(((P[:, None, :] - S0[None]) * dd[None]).sum(2) / L2[None], 0, 1)
        Q = S0[None] + tt[..., None] * dd[None]
        return np.sqrt(((P[:, None, :] - Q) ** 2).sum(2)).min(1)
    aA, rA = star(oA)
    aB, rB = star(oB)
    pA, pB = np.array(pA), np.array(pB)
    al = math.atan2(*(pB - pA)[::-1])
    P = pA + np.linalg.norm(pB - pA) * zA / (zA + zB) * np.array([math.cos(al), math.sin(al)])
    win = 0.6
    pen, clear = 0.0, 9.0
    for i in range(steps):
        s = i / steps
        tA, tB = thA_fn(s), thB_fn(s)
        WA, WB = rot(oA, tA) + pA, rot(oB, tB) + pB
        nA = np.where(np.hypot(*(WA - P).T) < win)[0]
        nB = np.where(np.hypot(*(WB - P).T) < win)[0]
        for W1, n1, W2, o2, a2, r2, t2, p2 in ((WA, nA, WB, oB, aB, rB, tB, pB), (WB, nB, WA, oA, aA, rA, tA, pA)):
            n2 = nB if W2 is WB else nA
            e2 = np.array([j for j in n2 if (j + 1) % len(o2) in set(n2)])
            if len(n1) == 0 or len(e2) == 0:
                continue
            pts = W1[n1]
            ins = inside(rot(pts - p2, -t2), o2, a2, r2)
            d = seg_d(pts, W2[e2], W2[(e2 + 1) % len(o2)])
            if ins.any():
                pen = max(pen, float(d[ins].max()))
            if (~ins).any():
                clear = min(clear, float(d[~ins].min()))
    return {"maxPenetration": round(pen, 5), "minClearance": round(clear, 5), "ok": pen < 0.002}


PHI = fixed_wheel_phase_deg()
o_fix = gear_outline(70, M_FIX, tip_pts=6)
o_pin = gear_outline(7, M_FIX, pinion=True)
# cage frame: fixed wheel at the origin appears at phi - tc; pinion at E_C at te(tc). One fixed-wheel pitch.
sw_fix = poly_sweep(o_fix, o_pin, (0, 0), E_C, 70, 7,
                    lambda s: math.radians(PHI - 360.0 / 70 * s), lambda s: math.radians(escape_angle_deg(360.0 / 70 * s)))
o_cw = gear_outline(84, M_CAGE, thickness=WW_THICK * M_CAGE, tip_pts=6)
sw_4 = poly_sweep(o_cw, o_cw, CAGE_XY, FOURTH_XY, 84, 84,
                  lambda s: math.radians(360.0 / 84 * s), lambda s: math.radians(fourth_angle_deg(360.0 / 84 * s)))
OUT["toothMesh"] = {
    "fixedWheel/escapePinion": {"overlapTrisMax3D": ov_fix, "nearestNearMeshPt": nd_fix, "sweep2D": sw_fix},
    "fourthWheel/cageWheel": {"overlapTrisMax3D": ov_4, "nearestNearMeshPt": nd_4, "sweep2D": sw_4}}
print("[mesh] fixed/pinion 3D overlap tris (max over 180 cage angles):", ov_fix, " nearest at mesh pt:", nd_fix, " 2D:", sw_fix)
print("[mesh] fourth/cage   3D overlap tris (max over 180 cage angles):", ov_4, " nearest at mesh pt:", nd_4, " 2D:", sw_4)

# ------------------------------------------------------------------ D. swept cage vs everything
Z0, DZ, NZ = -6.4, 0.005, 1700          # z grid
DR, NR = 0.005, 1300                     # radial grid about the cage axis (0 .. 6.5)


def tri_rect(V, Tri, c):
    """Per triangle: z range and [rmin, rmax] of distance to the vertical axis through c (rmin exact in plan)."""
    P = V[Tri]                                        # (n, 3, 3)
    x = P[:, :, 0] - c[0]
    y = P[:, :, 1] - c[1]
    rmax = np.hypot(x, y).max(1)
    # exact min distance from the origin to the projected triangle
    def seg(ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        L2 = np.maximum(dx * dx + dy * dy, 1e-18)
        t = np.clip(-(ax * dx + ay * dy) / L2, 0, 1)
        return np.hypot(ax + t * dx, ay + t * dy)
    d = np.minimum(np.minimum(seg(x[:, 0], y[:, 0], x[:, 1], y[:, 1]), seg(x[:, 1], y[:, 1], x[:, 2], y[:, 2])),
                   seg(x[:, 2], y[:, 2], x[:, 0], y[:, 0]))
    cr = lambda i, j: (x[:, i] * y[:, j] - x[:, j] * y[:, i])
    s0, s1, s2 = cr(0, 1), cr(1, 2), cr(2, 0)
    area2 = np.abs(s0 + s1 + s2)
    inside = (((s0 >= 0) & (s1 >= 0) & (s2 >= 0)) | ((s0 <= 0) & (s1 <= 0) & (s2 <= 0))) & (area2 > 1e-9)
    rmin = np.where(inside, 0.0, d)
    return P[:, :, 2].min(1), P[:, :, 2].max(1), rmin, rmax


def world_VT(n, M=None):
    m = np.array(M if M is not None else parts[n]["obj"].matrix_world)
    V = parts[n]["V"] @ m[:3, :3].T + m[:3, 3]
    return V, parts[n]["T"]


def rect_idx(z0, z1, r0, r1):
    i0 = np.clip(np.floor((z0 - Z0) / DZ).astype(int), 0, NZ - 1)
    i1 = np.clip(np.floor((z1 - Z0) / DZ).astype(int), 0, NZ - 1)
    b0 = np.clip(np.floor(r0 / DR).astype(int), 0, NR - 1)
    b1 = np.clip(np.floor(r1 / DR).astype(int), 0, NR - 1)
    return i0, i1, b0, b1


def fill(grid_diff, i0, i1, b0, b1):
    np.add.at(grid_diff, (i0, b0), 1)
    np.add.at(grid_diff, (i0, b1 + 1), -1)
    np.add.at(grid_diff, (i1 + 1, b0), -1)
    np.add.at(grid_diff, (i1 + 1, b1 + 1), 1)


def occupancy(rects):
    diff = np.zeros((NZ + 1, NR + 1), np.int64)
    for i0, i1, b0, b1 in rects:
        fill(diff, i0, i1, b0, b1)
    return diff.cumsum(0).cumsum(1)[:NZ, :NR] > 0


def integral(g):
    I = np.zeros((g.shape[0] + 1, g.shape[1] + 1), np.int64)
    I[1:, 1:] = g.astype(np.int64).cumsum(0).cumsum(1)
    return I


def box_any(I, i0, i1, b0, b1):
    return (I[i1 + 1, b1 + 1] - I[i0, b1 + 1] - I[i1 + 1, b0] + I[i0, b0]) > 0


# cage group occupancy (cage frame = movement frame at tc = 0, about the cage axis)
M0, _ = pose_mats(theta_c=0.0)
cage_rects, cage_part_rects = [], {}
for n in CAGE_RIGID + ["balance_wheel"]:
    V, Tr = world_VT(n, M0[n])
    z0_, z1_, r0, r1 = tri_rect(V, Tr, CAGE_XY)
    rr = rect_idx(z0_, z1_, r0, r1)
    cage_rects.append(rr)
    cage_part_rects[n] = (z0_, z1_, r0, r1)
nopin_rects = list(cage_rects)
for n, a in (("escape_wheel", E_C), ("pallet_fork", P_C)):
    # own-axis envelope swept by its own rotation, then swept about the cage axis -> annulus
    V = parts[n]["V"]
    z0_, z1_, r0, r1 = tri_rect(V, parts[n]["T"], (0.0, 0.0))
    d = math.hypot(*a)
    rr = rect_idx(z0_, z1_, np.maximum(0.0, d - r1), d + r1)
    cage_rects.append(rr)
    cage_part_rects[n] = (z0_, z1_, np.maximum(0.0, d - r1), d + r1)
    if n == "escape_wheel":      # the same without the pinion leaves (for the fixed wheel: its teeth mesh is check C)
        k = ~((z0_ >= Z_ESC_PINION[0] - 0.012) & (z1_ <= Z_ESC_PINION[1] + 0.012) & (r1 > PIN_ROOT - 0.02))
        nopin_rects.append(rect_idx(z0_[k], z1_[k], np.maximum(0.0, d - r1[k]), d + r1[k]))
    else:
        nopin_rects.append(rr)
occ = occupancy(cage_rects)
Iocc_full = integral(occ)
Iocc_nopin = integral(occupancy(nopin_rects))
ZC = Z0 + (np.arange(NZ) + 0.5) * DZ

# pivots (expected to enter static jewels) and tooth-mesh zones, as (static part, z range, r range, why)
ALLOW = [   # pivot running in a static jewel: reported separately (hole r - pivot r), not counted as clearance
    ("jewels_plate", (-1.01, -0.70), (0.0, 0.12), "cage lower pivot in its plate jewel"),
    ("tourbillon_bridge", (-3.75, -3.45), (0.0, 0.25), "cage upper pivot in the tourbillon-bridge jewel (hole, oil sink)"),
]
PIVOT_FITS = {"cageLowerPivot": {"pivotR": CAGE_PIVOT_LO["r"], "jewelHoleR": 0.10, "radialPlay": round(0.10 - CAGE_PIVOT_LO["r"], 4)},
              "cageUpperPivot": {"pivotR": CAGE_PIVOT_HI["r"], "jewelHoleR": 0.105, "radialPlay": round(0.105 - CAGE_PIVOT_HI["r"], 4)}}


def static_check(n, axis=CAGE_XY, Iocc=None, rlim=6.6, allow=None):
    allow = ALLOW if allow is None else allow
    V, Tr = world_VT(n)
    z0_, z1_, r0, r1 = tri_rect(V, Tr, axis)
    keep = (r0 < rlim) & (z1_ > -4.2) & (z0_ < -0.85)
    if not keep.any():
        return None
    z0_, z1_, r0, r1 = z0_[keep], z1_[keep], r0[keep], r1[keep]
    i0, i1, b0, b1 = rect_idx(z0_, z1_, r0, r1)
    if Iocc is None:
        Iocc = Iocc_nopin if n == "fixed_wheel" else Iocc_full
    rows = []
    clear = None
    for dmm in (0.0, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.2, 0.3, 0.5):
        k = int(round(dmm / DZ))
        hit = box_any(Iocc, np.clip(i0 - k, 0, NZ - 1), np.clip(i1 + k, 0, NZ - 1), np.clip(b0 - k, 0, NR - 1), np.clip(b1 + k, 0, NR - 1))
        allowed = np.zeros_like(hit)
        for an, (az0, az1), (ar0, ar1), why in allow:
            if an == n:
                allowed |= (z0_ >= az0) & (z1_ <= az1) & (r0 >= ar0) & (r0 <= ar1)
        hit &= ~allowed
        if dmm == 0.0 and hit.any():
            rows = [{"z": [round(float(z0_[hit].min()), 3), round(float(z1_[hit].max()), 3)],
                     "r": [round(float(r0[hit].min()), 3), round(float(r1[hit].max()), 3)], "tris": int(hit.sum())}]
            return {"collision": rows}
        if hit.any():
            return {"clearance": "%.2f..%.2f" % (prev, dmm), "nearZ": [round(float(z0_[hit].min()), 3), round(float(z1_[hit].max()), 3)],
                    "nearR": [round(float(r0[hit].min()), 3), round(float(r1[hit].max()), 3)]}
        prev = dmm
    return {"clearance": ">0.5"}


static_res, rot_res = {}, {}
for n, d in parts.items():
    if n in CAGE_GROUP:
        continue
    if d["motion"] in ("static", "stem"):
        r = static_check(n)
        if r:
            static_res[n] = r
# rotating non-cage parts: swept envelope about their own axis vs the cage's swept annuli
for n, d in parts.items():
    if n in CAGE_GROUP or d["motion"] not in ("arbor", "hand"):
        continue
    A_ = ARBXY[d["arbor"]]
    dist = math.dist(A_, CAGE_XY)
    V, Tr = parts[n]["V"], parts[n]["T"]
    z0_, z1_, r0, r1 = tri_rect(V, Tr, (0.0, 0.0))
    if (dist - r1.max()) > 6.6:
        continue
    # per z slice: part reach h(z); cage occupancy -> outermost cage r below dist + h and innermost above dist - h
    i0, i1, _, _ = rect_idx(z0_, z1_, r0, r1)
    h = np.full(NZ, -1.0)
    np.maximum.at(h, np.concatenate([np.arange(a, b + 1) for a, b in zip(i0, i1)]),
                  np.concatenate([np.full(b - a + 1, r) for a, b, r in zip(i0, i1, r1)]))
    worst = 9.0
    worst_z = None
    for i in np.where(h >= 0)[0]:
        row = np.where(occ[i])[0]
        if len(row) == 0:
            continue
        rc = (row + 0.5) * DR
        # distance from part's swept disc (radius h about A) to each occupied cage annulus cell (circle of radius rc about C)
        gap = np.abs(rc - dist) - h[i]          # >0 means the circle rc misses the disc
        gap = np.where(rc + h[i] < dist, dist - h[i] - rc, gap)
        g = float(gap.min())
        if g < worst:
            worst, worst_z = g, float(ZC[i])
    entry = {"axisDist": round(dist, 4), "minGap": round(worst, 3), "atZ": round(worst_z, 3) if worst_z is not None else None}
    if n == "fourth_wheel":
        entry["note"] = "negative inside the 84:84 mesh zone z -1.50..-1.36 is the tooth mesh (checked in C)"
        # re-check excluding the mesh zone
        worst2 = 9.0
        for i in np.where(h >= 0)[0]:
            if Z_FOURTH[0] - 0.012 <= ZC[i] <= Z_FOURTH[1] + 0.012:
                continue
            row = np.where(occ[i])[0]
            if len(row) == 0:
                continue
            rc = (row + 0.5) * DR
            gap = np.abs(rc - dist) - h[i]
            worst2 = min(worst2, float(gap.min()))
        entry["minGapOutsideMeshZone"] = round(worst2, 3)
    rot_res[n] = entry
OUT["sweptCageVsStatic"] = static_res
OUT["pivotFits"] = PIVOT_FITS
OUT["sweptNote"] = ("cage group swept 360 deg about the cage axis; escape wheel and fork also swept about their own arbors "
                    "(conservative annuli). fixed_wheel is checked without the escape-pinion leaves (tooth mesh: section C).")
OUT["sweptCageVsRotating"] = rot_res
for n, r in sorted(static_res.items()):
    print("[static] %-26s %s" % (n, r))
for n, r in sorted(rot_res.items()):
    print("[rotating] %-24s %s" % (n, r))


# D2. the new 84-tooth fourth wheel (plate end of its arbor) swept about its own axis
def own_occ(n):
    z0_, z1_, r0, r1 = tri_rect(parts[n]["V"], parts[n]["T"], (0.0, 0.0))
    return occupancy([rect_idx(z0_, z1_, r0, r1)])


def pair_gap(occ_a, axis_a, n, exclude=()):
    """Min gap between the swept part n (own-axis disc per slice) and the swept occupancy occ_a about axis_a."""
    d = parts[n]
    A_ = ARBXY[d["arbor"]]
    dist = math.dist(A_, axis_a)
    z0_, z1_, r0, r1 = tri_rect(d["V"], d["T"], (0.0, 0.0))
    i0, i1, _, _ = rect_idx(z0_, z1_, r0, r1)
    h = np.full(NZ, -1.0)
    np.maximum.at(h, np.concatenate([np.arange(a, b + 1) for a, b in zip(i0, i1)]),
                  np.concatenate([np.full(b - a + 1, r) for a, b, r in zip(i0, i1, r1)]))
    worst, wz = 9.0, None
    for i in np.where(h >= 0)[0]:
        if any(e0 <= ZC[i] <= e1 for e0, e1 in exclude):
            continue
        row = np.where(occ_a[i])[0]
        if len(row) == 0:
            continue
        g = float((np.abs((row + 0.5) * DR - dist) - h[i]).min())
        if g < worst:
            worst, wz = g, float(ZC[i])
    return {"axisDist": round(dist, 4), "minGap": round(worst, 3), "atZ": round(wz, 3) if wz is not None else None}


occ4 = own_occ("fourth_wheel")
I4 = integral(occ4)
ALLOW4 = [("jewels_plate", (-1.01, -0.70), (0.0, 0.2), "fourth plate journal in its jewel"),
          ("jewels_bridges", (-3.6, -3.29), (0.0, 0.2), "fourth bridge pivot in its jewel")]
fw_static = {}
for n, d in parts.items():
    if n in CAGE_GROUP or n == "fourth_wheel" or d["motion"] not in ("static", "stem"):
        continue
    r = static_check(n, axis=FOURTH_XY, Iocc=I4, rlim=4.9 + 0.6, allow=ALLOW4)
    if r:
        fw_static[n] = r
fw_rot = {}
for n, d in parts.items():
    if n in CAGE_GROUP or n == "fourth_wheel" or d["motion"] not in ("arbor",):
        continue
    if math.dist(ARBXY[d["arbor"]], FOURTH_XY) > 15:
        continue
    excl = [(-2.41, -1.99)] if n == "third_wheel" else []        # third wheel / fourth pinion mesh
    fw_rot[n] = pair_gap(occ4, FOURTH_XY, n, excl)
    if excl:
        fw_rot[n]["excludedMeshZ"] = excl
OUT["fourthWheelVsStatic"] = fw_static
OUT["fourthWheelVsRotating"] = fw_rot
for n, r in sorted(fw_static.items()):
    print("[fourth/static] %-22s %s" % (n, r))
for n, r in sorted(fw_rot.items()):
    print("[fourth/rotating] %-20s %s" % (n, r))

# D3. balance swept 360 deg about its own (= cage) axis vs the cage's rigid parts (stud, cocks, banking pins, bar, plate)
M0, _ = pose_mats(theta_c=0.0)
apply_pose(M0)
Vb, Tb = world_VT("balance_wheel", M0["balance_wheel"])
bz0, bz1, br0, br1 = tri_rect(Vb, Tb, CAGE_XY)
Ibal = integral(occupancy([rect_idx(bz0, bz1, br0, br1)]))
ALLOW_BAL = [("jewels_cage", (-1.52, -1.38), (0.0, 0.06), "balance lower pivot in its jewel"),
             ("jewels_cage", (-3.16, -3.02), (0.0, 0.06), "balance upper pivot in its jewel"),
             ("tourbillon_cage", (-1.60, -1.30), (0.0, 0.06), "balance lower pivot through the plate seat"),
             ("tourbillon_cage", (-3.25, -2.95), (0.0, 0.06), "balance upper pivot through the bar seat")]
bal_res = {n: static_check(n, axis=CAGE_XY, Iocc=Ibal, rlim=3.6, allow=ALLOW_BAL) for n in CAGE_RIGID}
OUT["balanceSweptVsCageRigid"] = bal_res
for n, r in bal_res.items():
    print("[balance/cage] %-16s %s" % (n, r))

# D4. caseback (inner face) vs the lowest bridge-side parts over the cage
Vcb, _t = world_VT("caseback")
near = np.hypot(Vcb[:, 0] - CAGE_XY[0], Vcb[:, 1] - CAGE_XY[1]) < 7.0
cb_top = float(Vcb[near, 2].max())
low = {}
for n in ("tourbillon_bridge", "tourbillon_cage", "screws_train_bridge", "train_bridge", "barrel_bridge"):
    Vn, _t = world_VT(n)
    k = np.hypot(Vn[:, 0] - CAGE_XY[0], Vn[:, 1] - CAGE_XY[1]) < 7.0
    if k.any():
        low[n] = round(float(Vn[k, 2].min()), 4)
OUT["caseback"] = {"casebackInnerFaceZ": round(cb_top, 4), "lowestZ": low,
                   "gap": round(min(low.values()) - cb_top, 4)}
print("[caseback]", OUT["caseback"])

# ------------------------------------------------------------------ E. keepOut.cageSwing
ko = SPEC["keepOut"]["cageSwing"]
ko_rows = {}
for n, (z0_, z1_, r0, r1) in cage_part_rects.items():
    out_r = r1 > ko["r"]
    out_z = (z0_ < ko["zRange"][0]) | (z1_ > ko["zRange"][1])
    ko_rows[n] = {"rMax": round(float(r1.max()), 4), "z": [round(float(z0_.min()), 4), round(float(z1_.max()), 4)],
                  "trisOutsideR": int(out_r.sum()), "trisOutsideZ": int(out_z.sum())}
    if out_z.any():
        zz = np.concatenate([z0_[out_z], z1_[out_z]])
        ko_rows[n]["outsideZ"] = {"z": [round(float(zz.min()), 4), round(float(zz.max()), 4)], "rMax": round(float(r1[out_z].max()), 4)}
OUT["keepOutCageSwing"] = ko_rows
for n, r in ko_rows.items():
    print("[keepout] %-16s %s" % (n, r))

# ------------------------------------------------------------------ F. skeleton: nothing floating
# Every seated item must have metal of its host part under / round it. Ray columns along z through the
# exported GLBs (posed), sampled on a ring just outside each jewel / screw / post / stud / foot.
import _structure_common as S
import _skel_layout as SL
M0, _ = pose_mats(theta_c=0.0)
apply_pose(M0)
_solids = {}


def welded_islands(n):
    """The part's closed solids: weld the GLB's split vertices, then split into connected pieces.
    Returns [(bbox_min, bbox_max, BVHTree)] in world coordinates."""
    import bmesh
    if n in _solids:
        return _solids[n]
    ob = parts[n]["obj"]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.faces.ensure_lookup_table()
    seen, out = set(), []
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        comp, stack = [], [f0]
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        vidx = sorted({v.index for f in comp for v in f.verts})
        remap = {v: k for k, v in enumerate(vidx)}
        bm.verts.ensure_lookup_table()
        V = [bm.verts[v].co.copy() for v in vidx]
        P = [[remap[v.index] for v in f.verts] for f in comp]
        A = np.array([v[:] for v in V])
        out.append((A.min(0) - 1e-6, A.max(0) + 1e-6, BVHTree.FromPolygons(V, P, epsilon=0.0)))
    bm.free()
    _solids[n] = out
    return out


def inside(n, p):
    """Point in metal of part n: inside any of its closed solids (nearest face's outward normal, per
    solid, so overlapping joined solids and coincident faces do not confuse it)."""
    q = Vector(p)
    for lo, hi, t in welded_islands(n):
        if lo[0] <= q.x <= hi[0] and lo[1] <= q.y <= hi[1] and lo[2] <= q.z <= hi[2]:
            hit = t.find_nearest(q)
            if hit[0] is not None and (q - hit[0]).dot(hit[1]) < 0.0:
                return True
    return False


def metal_in(n, x, y, z0, z1, k=5):
    return any(inside(n, (x, y, z0 + (z1 - z0) * (i + 0.5) / k)) for i in range(k))


def ring_supported(host, c, r, z0, z1, k=16):
    ok = sum(metal_in(host, c[0] + r * math.cos(2 * math.pi * i / k), c[1] + r * math.sin(2 * math.pi * i / k), z0, z1) for i in range(k))
    return ok / k


SEATS = []      # (label, host, centre, ring r, z0, z1)
for jn, c, jr, rh, sr in S.PLATE_JEWELS:
    SEATS.append(("plate jewel " + jn, "mainplate", c, jr + 0.06, -1.0, -0.72))
SEATS += [("barrel bearing", "mainplate", S.X_B, S.BARREL_BEARING_R + 0.08, -1.0, 0.0),
          ("setting bearing", "mainplate", S.ARB["setting"], S.SETTING_HOLE_R + 0.08, -1.0, 0.0),
          ("minute post", "mainplate", S.ARB["minute"], S.MINUTE_POST_R + 0.06, -0.1, 0.0),
          ("iset post", "mainplate", S.ISET_XY, S.ISET_POST_R + 0.06, -0.1, 0.0)]
SEATS += [("keyless stud %d" % i, "mainplate", h, 0.3, -1.0, -0.12) for i, h in enumerate(S.KEYLESS_STUD_HOLES)]
SEATS += [("dial foot %d" % i, "mainplate", d, 0.46, -1.0, 0.0) for i, d in enumerate(S.DIAL_FEET)]
SEATS += [("tb foot %d (on plate)" % i, "mainplate", f, 0.62, -1.0, -0.95) for i, f in enumerate(S.TB_FEET)]
SEATS += [("pillar foot (on plate)", "mainplate", S.PILLAR[0], S.PILLAR[1] - 0.15, -1.0, -0.95)]
SEATS += [("fixed-wheel screw %d (hub)" % i, "mainplate", S.polar(FW_SCREW_R, a, CAGE_XY), 0.13, -1.12, -1.0)
          for i, a in enumerate(fixed_wheel_screw_angles())]
SEATS += [("fixed wheel on hub", "mainplate", CAGE_XY, 1.45, -1.12, -1.09)]
for which, bands in (("barrel_bridge", S.BARREL_FEET), ("train_bridge", S.TRAIN_FEET)):
    for a0, a1 in bands:
        for a in np.linspace(a0 + 1.0, a1 - 1.0, 6):
            p_ = S.polar(16.9, a)
            if min(math.dist(p_, s_) for s_ in S.BARREL_SCREWS + S.TRAIN_SCREWS) < S.SCREW_HOLE_R + 0.25:
                continue                    # the bridge screw passes through the slab into the foot here
            SEATS.append(("%s foot @%.0f on plate" % (which, a), "mainplate", p_, 0.05, -1.0, -0.95))
            SEATS.append(("%s slab over foot @%.0f" % (which, a), which, p_, 0.05, -4.0, -3.72))
SEATS += [("bridge jewel " + jn, br, c, jr + 0.06, -3.58, -3.3) for br in S.BRIDGE_JEWELS for jn, c, jr, sr in S.BRIDGE_JEWELS[br]]
SEATS += [("barrel screw %d" % i, "barrel_bridge", s_, S.SCREW_HOLE_R + 0.06, -4.0, -3.3) for i, s_ in enumerate(S.BARREL_SCREWS)]
SEATS += [("train screw %d" % i, "train_bridge", s_, S.SCREW_HOLE_R + 0.06, -4.0, -3.3) for i, s_ in enumerate(S.TRAIN_SCREWS)]
SEATS += [("barrel arbor hole", "barrel_bridge", S.X_B, S.BARREL_ARBOR_HOLE_R + 0.15, -4.0, -3.3),
          ("crown-wheel screw", "barrel_bridge", S.X_CW, S.CROWN_SCREW_HOLE_R + 0.1, -4.0, -3.3)]
SEATS += [("click hole %d" % i, "barrel_bridge", c, r + 0.08, -4.0, -3.3) for i, (c, r) in enumerate(S.click_holes())]
SEATS += [("click spring foot", "barrel_bridge", S.CLICK_SPRING_ROOT, 0.5, -4.0, -3.95)]
SEATS += [("pillar top under slab", "train_bridge", S.PILLAR[0], 1.15, -4.0, -3.72)]
SEATS += [("tb jewel chaton", "tourbillon_bridge", CAGE_XY, 0.68, -4.0, -3.5)]
SEATS += [("tb screw %d" % i, "tourbillon_bridge", f, 0.55, -4.0, -3.5) for i, f in enumerate(S.TB_FEET)]
SEATS += [("tb foot %d under slab" % i, "tourbillon_bridge", f, 0.6, -4.0, -3.72) for i, f in enumerate(S.TB_FEET)]
seat_rows, seat_bad = {}, []
for label, host, c, r, z0_, z1_ in SEATS:
    f = ring_supported(host, c, r, z0_, z1_)
    seat_rows[label] = round(f, 3)
    if f < 1.0:
        seat_bad.append((label, f))
print("[seats] %d seats checked; unsupported: %s" % (len(SEATS), seat_bad or "none"))


def mat_verts(n, slot, zmin=-99.0, zmax=99.0):
    ob = parts[n]["obj"]
    me = ob.data
    idx = [i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] == slot]
    vs = set()
    for poly in me.polygons:
        if poly.material_index in idx:
            vs.update(poly.vertices)
    mw = ob.matrix_world
    pts = [mw @ me.vertices[i].co for i in sorted(vs)]
    return [p for p in pts if zmin <= p.z <= zmax]


def sample(pts, k=400):
    if len(pts) <= k:
        return pts
    step = len(pts) / k
    return [pts[int(i * step)] for i in range(k)]


# gold engraving on the barrel bridge, applied markers / light print on the dial: metal under every sample
eng = sample(mat_verts("barrel_bridge", "gold"))
eng_bad = [tuple(round(v, 3) for v in p[:2]) for p in eng if not metal_in("barrel_bridge", p.x, p.y, -3.98, -3.9)]
mk = sample(mat_verts("dial", "steel_polished", zmin=1.405))
mk_bad = [tuple(round(v, 3) for v in p[:2]) for p in mk if not metal_in("dial", p.x, p.y, 1.2, 1.38)]
lp = sample(mat_verts("dial", "lume"))
lp_bad = [tuple(round(v, 3) for v in p[:2]) for p in lp if not metal_in("dial", p.x, p.y, 1.2, 1.38)]
OUT["seats"] = {"supportedFraction": seat_rows, "unsupported": seat_bad,
                "engravingSamples": len(eng), "engravingOffMetal": eng_bad[:10],
                "dialMarkerSamples": len(mk), "dialMarkersOffMetal": mk_bad[:10],
                "dialPrintSamples": len(lp), "dialPrintOffMetal": lp_bad[:10]}
print("[seats] engraving off metal %d/%d, dial markers off metal %d/%d, dial print off metal %d/%d"
      % (len(eng_bad), len(eng), len(mk_bad), len(mk), len(lp_bad), len(lp)))


OUT["islands"] = {n: len(welded_islands(n)) for n in ("mainplate", "barrel_bridge", "train_bridge", "tourbillon_bridge", "dial", "fixed_wheel",
                                          "hand_hour", "hand_minute")}
print("[islands]", OUT["islands"])

# ------------------------------------------------------------------ G. hands, sub-seconds, motion works vs the open dial
# Each rotating part is swept 360 deg about its own axis (its local mesh, posed at its arbor) into an
# (z, r) annulus grid; every static triangle near the dial side is tested against it, grown step by step.
# This is conservative (a full-turn annulus), so a clearance here holds at every hand angle.
_GRID_SAVE = (Z0, DZ, NZ, DR, NR)
Z0, DZ, NZ, DR, NR = -0.3, 0.004, 900, 0.01, 1950        # z -0.3 .. 3.3, r 0 .. 19.5


def own_axis_occ(n):
    z0_, z1_, r0, r1 = tri_rect(parts[n]["V"], parts[n]["T"], (0.0, 0.0))
    return integral(occupancy([rect_idx(z0_, z1_, r0, r1)]))


def swept_vs(n_static, I_sw, axis, rlim=19.0, local=False,
             steps=(0.0, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.2, 0.3, 0.5)):
    V, Tr = (parts[n_static]["V"], parts[n_static]["T"]) if local else world_VT(n_static)
    z0_, z1_, r0, r1 = tri_rect(V, Tr, axis)
    keep = (r0 < rlim) & (z1_ > Z0) & (z0_ < Z0 + NZ * DZ)
    if not keep.any():
        return {"clearance": "n/a"}
    z0_, z1_, r0, r1 = z0_[keep], z1_[keep], r0[keep], r1[keep]
    i0, i1, b0, b1 = rect_idx(z0_, z1_, r0, r1)
    prev = 0.0
    for dmm in steps:
        kz, kr = int(round(dmm / DZ)), int(round(dmm / DR))
        hit = box_any(I_sw, np.clip(i0 - kz, 0, NZ - 1), np.clip(i1 + kz, 0, NZ - 1),
                      np.clip(b0 - kr, 0, NR - 1), np.clip(b1 + kr, 0, NR - 1))
        if hit.any():
            near = {"z": [round(float(z0_[hit].min()), 3), round(float(z1_[hit].max()), 3)],
                    "r": [round(float(r0[hit].min()), 3), round(float(r1[hit].max()), 3)], "tris": int(hit.sum())}
            if dmm == 0.0:
                return {"collision": near}
            return {"clearance": "%.2f..%.2f" % (prev, dmm), "near": near}
        prev = dmm
    return {"clearance": ">0.5"}


M0, _ = pose_mats(theta_c=0.0)
apply_pose(M0)
hand_res = {}
HANDS = [h for h in ("hand_hour", "hand_minute", "hand_seconds") if h in parts]
for h in HANDS:
    ax = ARBXY[parts[h]["arbor"]] if parts[h]["arbor"] in ARBXY else (0.0, 0.0)
    I_h = own_axis_occ(h)
    for st in ("dial", "case_middle", "crystal", "bezel"):
        if st in parts:
            hand_res["%s vs %s" % (h, st)] = swept_vs(st, I_h, ax)
# hour vs minute (same axis, relative turn): sweep the hour hand, test the minute hand's own triangles
hand_res["hand_minute vs hand_hour"] = swept_vs("hand_minute", own_axis_occ("hand_hour"), (0.0, 0.0), local=True)
# seconds hand vs hour/minute hands: the seconds hand sweeps its own disc; the hour/minute hands sweep theirs.
# Their swept volumes overlap in plan, so separation must come from z alone.
sec_top = float(parts["hand_seconds"]["V"][:, 2].max())
hr_V = parts["hand_hour"]["V"]
sec_ax = ARBXY[parts["hand_seconds"]["arbor"]]
sec_R = float(np.hypot(*parts["hand_seconds"]["V"][:, :2].T).max())
far = np.hypot(*hr_V[:, :2].T) > max(0.0, math.hypot(*sec_ax) - sec_R - 0.05)
hand_res["hand_seconds vs hour/minute (z)"] = {"secondsTopZ": round(sec_top, 4),
                                               "hourLowestZOverSubDial": round(float(hr_V[far][:, 2].min()), 4),
                                               "gap": round(float(hr_V[far][:, 2].min()) - sec_top, 4)}
for mw_ in ("cannon_pinion", "hour_wheel", "minute_wheel", "intermediate_setting_wheel", "setting_wheel"):
    if mw_ in parts:
        hand_res["%s vs dial" % mw_] = swept_vs("dial", own_axis_occ(mw_), ARBXY[parts[mw_]["arbor"]])
# the hour wheel / cannon pinion pass through the dial's centre window: radial room there
Z0, DZ, NZ, DR, NR = _GRID_SAVE
OUT["handsAndMotionWorks"] = hand_res
for k_, v_ in hand_res.items():
    print("[hands] %-40s %s" % (k_, v_))

# ------------------------------------------------------------------ H. remade statics vs their non-cage neighbours
# 3D triangle overlap at one pose. Seated contacts (feet on the plate, jewels and screws in their holes,
# posts in wheels) also count as overlaps, so every non-zero pair is compared with the same pair using
# the phase-1 (solid) G-02 file of the remade part (G02_BASE, extracted from git HEAD): a skeleton part
# should never overlap more than the solid part it replaces.
NEIGH = {
    "mainplate": ["barrel", "barrel_arbor", "barrel_lid", "center_wheel", "third_wheel", "fourth_wheel", "cannon_pinion",
                  "hour_wheel", "minute_wheel", "intermediate_setting_wheel", "setting_wheel", "stem", "winding_pinion",
                  "sliding_pinion", "setting_lever", "yoke", "yoke_spring", "jewels_plate", "crown_wheel", "click",
                  "click_spring", "fixed_wheel", "barrel_bridge", "train_bridge", "tourbillon_bridge", "jewels_bridges",
                  "screws_barrel_bridge", "screws_train_bridge", "ratchet_wheel", "dial"],
    "barrel_bridge": ["ratchet_wheel", "crown_wheel", "click", "click_spring", "barrel", "barrel_arbor", "barrel_lid",
                      "center_wheel", "third_wheel", "screws_barrel_bridge", "jewels_bridges", "winding_pinion",
                      "sliding_pinion", "stem", "setting_lever", "yoke", "yoke_spring", "train_bridge", "tourbillon_bridge"],
    "train_bridge": ["third_wheel", "fourth_wheel", "center_wheel", "screws_train_bridge", "jewels_bridges", "barrel",
                     "ratchet_wheel", "tourbillon_bridge"],
    "tourbillon_bridge": ["crown_wheel", "ratchet_wheel", "fourth_wheel", "screws_train_bridge", "caseback"],
    "dial": ["case_middle", "bezel", "crystal", "hour_wheel", "cannon_pinion", "minute_wheel", "intermediate_setting_wheel",
             "setting_wheel", "hand_hour", "hand_minute", "hand_seconds"],
    "fixed_wheel": ["fourth_wheel", "third_wheel", "jewels_plate"],
}
pose_mats_M, _ = pose_mats(theta_c=0.0)
apply_pose(pose_mats_M)
BASE = os.environ.get("G02_BASE", "")
base_objs = {}


def base_tree(n):
    if n not in base_objs:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(BASE, n + ".glb"))
        new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        V, P = [], []
        for o in new:
            mw = o.matrix_world
            o.data.calc_loop_triangles()
            k = len(V)
            V += [mw @ v.co for v in o.data.vertices]
            P += [tuple(k + i for i in t.vertices) for t in o.data.loop_triangles]
        for o in [o for o in bpy.data.objects if o not in before]:
            bpy.data.objects.remove(o, do_unlink=True)
        base_objs[n] = BVHTree.FromPolygons(V, P, epsilon=0.0)
    return base_objs[n]


nb_res = {}
for host, others in NEIGH.items():
    th = bvh(host)
    for o_ in others:
        if o_ not in parts:
            continue
        cnt = len(th.overlap(bvh(o_)))
        row = {"tris": cnt}
        if cnt and BASE and os.path.exists(os.path.join(BASE, host + ".glb")):
            row["solidPhase1"] = len(base_tree(host).overlap(bvh(o_)))
        nb_res["%s/%s" % (host, o_)] = row
OUT["remadeVsNeighbours"] = nb_res
worse = {k: v for k, v in nb_res.items() if v["tris"] and v.get("solidPhase1", 0) < v["tris"]}
print("[neighbours] %d pairs; non-zero: %s" % (len(nb_res), {k: v for k, v in nb_res.items() if v["tris"]}))
print("[neighbours] more contact than the solid phase-1 part:", worse or "none")

os.makedirs(os.path.join(REVIEW_DIR, "tmp"), exist_ok=True)
json.dump(OUT, open(os.path.join(REVIEW_DIR, "tmp", "assembly_g02.json"), "w"), indent=1, default=str)
print("[json]", os.path.join(REVIEW_DIR, "tmp", "assembly_g02.json"))

# ------------------------------------------------------------------ renders
if NO_RENDER:
    sys.exit(0)
ONLY = os.environ.get("G02_ONLY", "")
if ONLY in ("", "skel"):
    # ---------------------------------------------------------- skeleton revision shots (studio lighting)
    from _case_common import studio_shot
    SZ_S = int(os.environ.get("G02_SIZE", "1400"))
    SMP_S = int(os.environ.get("G02_SAMPLES", "64"))
    KEY = float(os.environ.get("G02_KEY", "0.6"))
    EXPO = float(os.environ.get("G02_EXPO", "-0.25"))
    # the web reads slot colours as sRGB (materials.ts lin()): match ruthenium so the plates read as dark as they will
    srgb2lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    for m_ in bpy.data.materials:
        if m_.name.split(".")[0] == "ruthenium" and m_.use_nodes:
            bsdf = next(nd for nd in m_.node_tree.nodes if nd.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Base Color"].default_value = (*[srgb2lin(c) for c in MATERIALS["ruthenium"][0]], 1)
    for n in ("crystal", "caseback_crystal"):
        if n in parts:
            parts[n]["obj"].visible_shadow = False
    CASE = {"crystal", "bezel", "case_middle", "strap_top", "strap_bottom", "caseback", "caseback_crystal"}
    HH, MM, SS = 10, 9, 36
    HAND_ANG = {"hand_hour": (HH + MM / 60 + SS / 3600) * 30, "hand_minute": (MM + SS / 60) * 6, "hand_seconds": SS * 6}

    def pose_time(t=None, theta_c=None):
        M, info = pose_mats(t=t, theta_c=theta_c)
        for h, a_ in HAND_ANG.items():
            if h in parts:
                M[h] = T(ARBXY[parts[h]["arbor"]]) @ Rz(-a_)
        apply_pose(M)
        return info

    def show(hide=()):
        for n, d in parts.items():
            d["obj"].hide_render = n in hide

    def shot(tag, look, eye, dist, up=(0, 1, 0), lens=100, key=KEY, expo=EXPO, size=SZ_S):
        studio_shot(os.path.join(REVIEW_DIR, "g02_skel_%s.png" % tag), look, eye, dist, lens=lens, size=size,
                    samples=SMP_S, up=up, key=key, exposure=expo)

    VIEWS_S = os.environ.get("G02_VIEWS", "cased_top,cased_34,dial_side,plate_side,back,movement_back,ap0,ap1").split(",")
    pose_time(t=EC.t_for(0, 0.35))
    if "cased_top" in VIEWS_S:
        show()
        shot("cased_top", (0, 0, 0), (0, -0.0001, 1), 190)
    if "cased_34" in VIEWS_S:
        show()
        shot("cased_34", (0.6, -2.0, -0.5), (0.38, -0.85, 1.15), 168, up=(0, 0, 1))
    if "dial_side" in VIEWS_S:          # uncased movement + dial + hands from the dial side
        show(CASE)
        shot("dial_side", (0, 0, 0), (0, -0.0001, 1), 150)
    if "plate_side" in VIEWS_S:         # uncased, no dial and hands: the skeleton plate from the dial side
        show(CASE | {"dial", "hand_hour", "hand_minute", "hand_seconds"})
        shot("plate_side", (0, 0, 0), (0.12, -0.3, 1.0), 150, up=(0, 1, 0))
    if "back" in VIEWS_S:               # cased, through the display back
        show()
        shot("back", (0, 0, -3), (0.0, -0.0001, -1.0), 190, up=(0, 1, 0))
    if "movement_back" in VIEWS_S:      # uncased bridge side, three-quarter
        show(CASE)
        shot("movement_back", (0, 0, -2.5), (0.3, -0.45, -1.0), 150, up=(0, 1, 0))
    for k, tc in enumerate((0.0, 47.0)):
        if "ap%d" % k not in VIEWS_S:
            continue
        pose_time(theta_c=tc)
        show(CASE - {"case_middle", "bezel"})
        shot("aperture_%03d" % int(tc), (CAGE_XY[0], CAGE_XY[1], -0.5), (0.22, -0.30, 1.0), 48, up=(0, 1, 0))
    show(CASE_HIDE)
    if ONLY == "skel":
        print("[done]")
        sys.exit(0)
for n in CASE_HIDE:
    if n in parts:
        parts[n]["obj"].hide_render = True
mv = [d["obj"] for n, d in parts.items() if n not in CASE_HIDE and n != "caseback"]
SZ = int(os.environ.get("G02_SIZE", "1200"))
SMP = int(os.environ.get("G02_SAMPLES", "48"))
ONLY_MESH = os.environ.get("G02_ONLY") == "mesh"
M, info = pose_mats(t=EC.t_for(0, 0.35))
apply_pose(M)
parts["caseback"]["obj"].hide_render = True
if not ONLY_MESH:
    review("g02_movement", target=mv, views=("bottom", (0.55, -0.75, -0.9)), size=SZ, samples=SMP)
C3 = (CAGE_XY[0], CAGE_XY[1])
for tag, J in ({} if ONLY_MESH else J_FOR).items():
    M, info = pose_mats(t=EC.t_for(J, 0.35))
    apply_pose(M)
    fr = frame((C3[0] - 6.4, C3[1] - 6.4, -4.1), (C3[0] + 6.4, C3[1] + 6.4, -1.0))
    review("g02_cage_%03d" % tag, target=[fr], views=("bottom", (0.45, -0.6, -1.0)), size=1000, samples=SMP)
    bpy.data.objects.remove(fr, do_unlink=True)
# side view through the stack (cage from the 3 o'clock side, low angle)
M, info = pose_mats(t=EC.t_for(0, 0.35))
apply_pose(M)
fr = frame((C3[0] - 6.0, C3[1] - 6.0, -4.3), (C3[0] + 6.0, C3[1] + 6.0, -0.6))
None if ONLY_MESH else review("g02_cage_side", target=[fr], views=((0.25, -1.0, -0.28),), size=1000, samples=SMP)
bpy.data.objects.remove(fr, do_unlink=True)
# mesh close-ups: only the two meshing parts (+ the cage for the fixed-wheel mesh), seen from the dial side (+Z)
for tc in (0.37, 100.0):
    M, info = pose_mats(theta_c=tc)
    apply_pose(M)
    for which, keep, p, box in (
            ("fixed_pinion", {"fixed_wheel", "escape_wheel", "tourbillon_cage"}, fix_mesh_pt(tc), (0.75, -1.9, -0.95)),
            ("fourth_cage", {"fourth_wheel", "tourbillon_cage"}, fourth_mesh_pt(tc), (0.9, -1.7, -1.1))):
        shown = {n: not d["obj"].hide_render for n, d in parts.items()}
        for n, d in parts.items():
            d["obj"].hide_render = n not in keep
        e = Vector(p) - Vector(CAGE_XY)
        e.normalize()
        h, z0_, z1_ = box
        fr = frame((p[0] - h, p[1] - h, z0_), (p[0] + h, p[1] + h, z1_))
        review("g02_mesh_%s_%03d" % (which, int(tc)), target=[fr], views=((e.x * 0.55, e.y * 0.55, 1.0),), size=900, samples=SMP)
        bpy.data.objects.remove(fr, do_unlink=True)
        for n, v in shown.items():
            parts[n]["obj"].hide_render = not v
print("[done]")
