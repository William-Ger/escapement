"""Escapement group assembly + kinematic phase strip.

Imports the six escapement GLBs, places escape wheel / pallet fork / balance at their
arbors and drives them with EXACTLY the SPEC.md formulas (EC.pose(t)), for 9 phases
across beat 0 (exit pallet), 3 phases of beat 1 (entry pallet) and 2 frames with the
balance far out on its supplementary arc.  For each phase:
  * renders a close-up from the bridge side (-Z, X mirrored) and from the dial side (+Z);
  * runs a 3D triangle-overlap test (BVH) between every pair of parts.
Then renders the whole group (top / bottom / three-quarter) with cock and pallet bridge and
prints the bounding boxes for the z-clearance check.

    blender/run.sh blender/parts/_escapement_assembly.py [--quick]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from watchlib import *
import _escapement_common as EC

QUICK = "--quick" in sys.argv
reset()


def load(name, xy=(0.0, 0.0)):
    objs = [o for o in import_part(name) if o.type == "MESH"]
    ob = objs[0]
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.rotation_mode = "XYZ"
    ob.location = (xy[0], xy[1], 0.0)
    ob.name = name
    return ob


esc = load("escape_wheel", EC.E_XY)
fork = load("pallet_fork", EC.P_XY)
bal = load("balance_wheel", EC.B_XY)
bridge = load("pallet_bridge")
cock = load("balance_cock")
pins = load("banking_pins")

# a cut-down copy of the balance (rollers + lower staff only) so the close-ups see the action
bal_low = bal.copy()
bal_low.data = bal.data.copy()
bal_low.name = "balance_lower"
bpy.context.scene.collection.objects.link(bal_low)
bm = bmesh.new()
bm.from_mesh(bal_low.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -2.3], context="VERTS")
bm.to_mesh(bal_low.data)
bm.free()

for o in bpy.data.objects:
    if o.type == "MESH":
        print("[bbox] %-15s" % o.name, [round(min((o.matrix_world @ Vector(c))[i] for c in o.bound_box), 3) for i in range(3)],
              "..", [round(max((o.matrix_world @ Vector(c))[i] for c in o.bound_box), 3) for i in range(3)])


def set_pose(q):
    esc.rotation_euler = (0, 0, math.radians(q["escape"]))
    fork.rotation_euler = (0, 0, math.radians(q["fork"]))
    bal.rotation_euler = (0, 0, math.radians(q["balance"]))
    bal_low.rotation_euler = (0, 0, math.radians(q["balance"]))
    bpy.context.view_layer.update()


def bvh(o):
    """BVH in WORLD space (FromObject would be object-local)."""
    mw = o.matrix_world
    me = o.data
    verts = [mw @ v.co for v in me.vertices]
    return BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in me.polygons], epsilon=0.0)


PAIRS = [("escape_wheel", "pallet_fork"), ("pallet_fork", "balance_wheel"), ("pallet_fork", "banking_pins"),
         ("pallet_fork", "pallet_bridge"), ("balance_wheel", "pallet_bridge"), ("balance_wheel", "balance_cock"),
         ("escape_wheel", "pallet_bridge"), ("escape_wheel", "balance_wheel"), ("pallet_fork", "balance_cock"),
         ("balance_wheel", "banking_pins"), ("escape_wheel", "banking_pins")]


def overlaps():
    trees = {n: bvh(bpy.data.objects[n]) for n in {a for p in PAIRS for a in p}}
    return {"%s/%s" % p: len(trees[p[0]].overlap(trees[p[1]])) for p in PAIRS}


phases = [(0, p) for p in (0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0)] + [(1, p) for p in (0.25, 0.5, 0.75)]
times = [("b%d_p%03d" % (j, round(p * 1000)), EC.t_for(j, min(max(p, 1e-6), 1 - 1e-6))) for (j, p) in phases]
times += [("far_out_a", 0.07), ("far_out_b", 0.16)]

S = bpy.context.scene
if "--sweep" in sys.argv:
    worst = {}
    N = 400
    for i in range(N + 1):
        t = -0.1 + 0.4 * i / N
        q = EC.pose(t)
        set_pose(q)
        for k, v in overlaps().items():
            if v:
                worst.setdefault(k, []).append(round(t, 4))
    print("[sweep] %d samples over two beats incl. supplementary arcs; overlapping pairs:" % (N + 1), worst or "none")
def diag_mat(name, rgb, metal=0.6, rough=0.3):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m


def recolour(ob, m):
    """Review-only: swap every non-ruby slot to m (the GLBs keep their real slots)."""
    saved = [s.material for s in ob.material_slots]
    for sl in ob.material_slots:
        if sl.material and not sl.material.name.startswith("ruby"):
            sl.material = m
    return saved


def restore(ob, saved):
    for sl, m in zip(ob.material_slots, saved):
        sl.material = m


pc = EC.P_XY
slot_c = EC.fork_to_movement((2.75, 0.0))
fr_pal = EC.bl_frame((pc[0] - 1.75, pc[1] - 1.7, -1.9), (pc[0] + 0.9, pc[1] + 1.55, -1.4), "fr_pal")
fr_rol = EC.bl_frame((slot_c[0] - 0.75, slot_c[1] - 0.75, -1.8), (slot_c[0] + 0.75, slot_c[1] + 0.75, -1.3), "fr_rol")
sv = []
if not QUICK:
    sv = [(esc, recolour(esc, diag_mat("diag_wheel", (0.85, 0.62, 0.25)))),
          (fork, recolour(fork, diag_mat("diag_fork", (0.12, 0.25, 0.6)))),
          (bal_low, recolour(bal_low, diag_mat("diag_bal", (0.75, 0.75, 0.78), 0.9, 0.2)))]
    for o in (bal, bridge, cock):
        o.hide_render = True
    bal_low.hide_render = False
for tag, t in times:
    q = EC.pose(t)
    set_pose(q)
    ov = overlaps()
    bad = {k: v for k, v in ov.items() if v}
    print("[phase] %-10s t=%+.5f j=%d p=%.3f balance=%+8.2f fork=%+6.3f escape=%8.3f  overlaps=%s"
          % (tag, t, q["j"], q["p"], q["balance"], q["fork"], q["escape"], bad or "none"))
    if QUICK:
        continue
    review("esc_phase_%s" % tag, target=[fr_pal], views=("bottom", "top"), size=720, samples=20, margin=0.92)
    review("esc_roller_%s" % tag, target=[fr_rol], views=("bottom",), size=560, samples=20, margin=0.9)
for o, m in sv:
    restore(o, m)

# --- whole group
for o in (bal, bridge, cock):
    o.hide_render = False
bal_low.hide_render = True
q = EC.pose(EC.t_for(0, 0.0))
set_pose(q)
if not QUICK:
    review("esc_group", target=[esc, fork, bal, bridge, cock, pins], views=("top", "bottom", "three_quarter_back"), size=1000, samples=40)
    fr2 = EC.bl_frame((5.0, -9.6, -2.6), (9.6, -5.6, -1.0), "fr2")
    review("esc_group_close", target=[fr2], views=((0.55, -0.75, -0.75),), size=1000, samples=40)
print("[done]")
