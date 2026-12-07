"""Shared helpers for the gears group (barrel, train, winding wheels, motion works).

Every part script does:
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _gears_common import *
"""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
from watchlib import *          # noqa: F401,F403  (reset, gear_outline, extrude, lathe, ...)

G = SPEC["gears"]
A = SPEC["arbors"]

# --------------------------------------------------------------------------- tooth outlines
# Winding wheels (ratchet, crown): "wolf" style. The loaded (steep) flank is on the -theta side
# of every tooth in the wheel's own frame. Ratchet winds +, click blocks -: the steep face is
# the one that meets the click under - rotation, and the face the crown wheel (turning -)
# pushes on. At and below the pitch circle the tooth is symmetric about its centre (centred on
# +X at rotation 0, centre = midpoint of the pitch-circle thickness); only the addendum leans.
WOLF = dict(add=1.10, ded=1.45, t=1.32, lean=0.42, steep_e=4.0, gentle_e=1.45, tip_pts=7)


def wolf_outline(z, m, add=None, ded=None, t=None, lean=None, steep_e=None, gentle_e=None, tip_pts=None):
    P = dict(WOLF)
    for k, v in dict(add=add, ded=ded, t=t, lean=lean, steep_e=steep_e, gentle_e=gentle_e, tip_pts=tip_pts).items():
        if v is not None:
            P[k] = v
    rp = z * m / 2
    ad, de, th = P["add"] * m, P["ded"] * m, P["t"] * m
    half = (th / 2) / rp
    rr = rp - de
    pitch = 2 * math.pi / z
    n = P["tip_pts"]
    pts = []
    for i in range(z):
        c = i * pitch
        gap0, gap1 = c - pitch + half, c - half
        for k in range(5):                                   # rounded root
            f = k / 4
            a = gap0 + (gap1 - gap0) * f
            lift = 0.25 * de * (abs(2 * f - 1) ** 3)
            pts.append(((rr + lift) * math.cos(a), (rr + lift) * math.sin(a)))
        apex = c - P["lean"] * half
        lo, hi = c - half, c + half
        pts.append((rp * math.cos(lo), rp * math.sin(lo)))
        for k in range(1, n + 1):                            # steep (-theta) side, s: -1 -> 0
            s = -1 + k / n
            a = apex + (apex - lo) * s
            rad = rp + ad * (1 - abs(s) ** P["steep_e"])
            pts.append((rad * math.cos(a), rad * math.sin(a)))
        for k in range(1, 2 * n):                            # gentle (+theta) side, s: 0 -> 1
            s = k / (2 * n)
            a = apex + (hi - apex) * s
            rad = rp + ad * (1 - s ** P["gentle_e"])
            pts.append((rad * math.cos(a), rad * math.sin(a)))
        pts.append((rp * math.cos(hi), rp * math.sin(hi)))
    return pts


# Outline recipe per gear in movement.json, shared by part scripts and the assembly sweep.
# kw are extra kwargs for gear_outline / wolf_outline.
OUTLINE = {
    "barrelTeeth":  dict(kind="std", kw={}),
    "centerPinion": dict(kind="std", kw={}),
    "centerWheel":  dict(kind="std", kw={}),
    "thirdPinion":  dict(kind="std", kw={}),
    "thirdWheel":   dict(kind="std", kw={}),
    "fourthPinion": dict(kind="std", kw={}),
    "fourthWheel":  dict(kind="std", kw={}),
    "ratchetWheel": dict(kind="wolf", kw={}),
    "crownWheel":   dict(kind="wolf", kw={}),
    "cannonPinion": dict(kind="std", kw={}),
    # wheel-on-wheel setting pairs: thinner teeth for backlash (see assembly sweep)
    "minuteWheel":  dict(kind="std", kw=dict(thickness_m=1.38)),
    "minutePinion": dict(kind="std", kw={}),
    "hourWheel":    dict(kind="std", kw={}),
    "intermediateSettingWheel": dict(kind="std", kw=dict(thickness_m=1.38)),
    "settingWheel": dict(kind="std", kw=dict(thickness_m=1.38)),
}


def outline_for(key, tip_pts=8):
    g = G[key]
    rec = OUTLINE.get(key, dict(kind="std", kw={}))
    kw = dict(rec["kw"])
    if rec["kind"] == "wolf":
        return wolf_outline(g["z"], g["m"], **kw)
    if "thickness_m" in kw:
        kw["thickness"] = kw.pop("thickness_m") * g["m"]
    kw["tip_pts"] = tip_pts
    return gear_outline(g["z"], g["m"], pinion=bool(g.get("pinion")), **kw)


def tip_radius(key):
    g = G[key]
    rp = g["z"] * g["m"] / 2
    if OUTLINE.get(key, {}).get("kind") == "wolf":
        return rp + WOLF["add"] * g["m"]
    return rp + (0.95 if g.get("pinion") else 1.30) * g["m"]


def root_radius(key):
    g = G[key]
    rp = g["z"] * g["m"] / 2
    if OUTLINE.get(key, {}).get("kind") == "wolf":
        return rp - WOLF["ded"] * g["m"]
    return rp - (1.65 if g.get("pinion") else 1.55) * g["m"]


# --------------------------------------------------------------------------- wheel features
def tapered_windows(r_in, r_out, n=5, w_in=0.5, w_out=0.35, corner=0.2, phase=0.0, seg=24, corner_in=None):
    """n cut-outs between hub radius r_in and rim radius r_out leaving straight spokes that
    taper from w_in at the hub to w_out at the rim. Spokes are centred on phase + 2*pi*i/n."""
    holes = []
    for i in range(n):
        a0 = phase + 2 * math.pi * i / n
        a1 = a0 + 2 * math.pi / n
        d_in = math.asin(min(0.99, (w_in / 2) / r_in))
        d_out = math.asin(min(0.99, (w_out / 2) / r_out))
        rim = [(r_out * math.cos(a), r_out * math.sin(a)) for a in
               [(a0 + d_out) + (a1 - a0 - 2 * d_out) * k / seg for k in range(seg + 1)]]
        nh = max(6, seg // 3)
        hub = [(r_in * math.cos(a), r_in * math.sin(a)) for a in
               [(a1 - d_in) - (a1 - a0 - 2 * d_in) * k / nh for k in range(nh + 1)]]
        pts = rim + hub
        holes.append(round_corners(pts, corner, steps=6))
    return holes


def square(half, corner=0.06, rot=0.0):
    pts = [(half, -half), (half, half), (-half, half), (-half, -half)]
    pts = round_corners(pts, corner, steps=4)
    return transform2d(pts, rot=rot)


def toothed(name, key, z0=None, z1=None, holes=(), chamfer=0.02, slot="brass", windows=None, bore=0.0):
    zr = G[key]["zRange"]
    z0 = zr[0] if z0 is None else z0
    z1 = zr[1] if z1 is None else z1
    hl = list(holes)
    if bore > 0:
        hl.append(circle(bore, 48))
    if windows:
        hl += tapered_windows(**windows)
    return extrude(name, outline_for(key), z0, z1, holes=hl, chamfer=chamfer, slot=slot)


def turned(name, profile, seg=48, slot="steel_polished", chamfer=0.012):
    """Lathe an (r, z) profile listed from the low-z axis point round to the high-z axis point."""
    return lathe(name, profile, seg=seg, slot=slot, chamfer=chamfer)


def pivot_tip(r, z_end, direction):
    """Points for a domed pivot end. direction=-1: tip at low z (profile starts here);
    +1: tip at high z (profile ends here). Returns points ordered from axis outwards for -1,
    from the pivot radius to the axis for +1."""
    d = 0.6 * r
    if direction < 0:
        return [(0, z_end), (r * 0.55, z_end + d * 0.12), (r * 0.85, z_end + d * 0.45), (r, z_end + d)]
    return [(r, z_end - d), (r * 0.85, z_end - d * 0.45), (r * 0.55, z_end - d * 0.12), (0, z_end)]


def slotted_head(name, r, z_seat, h, dome=0.06, slot_w=0.2, slot_d=0.12, slot="blued_steel",
                 slot_angle=0.0, seg=72, chamfer=0.03):
    """Screw head sitting on z_seat and rising towards -Z by h (bridge side is -Z)."""
    zt = z_seat - h
    prof = [(0, z_seat), (r, z_seat), (r, zt + dome + 0.02), (r * 0.82, zt + dome * 0.25), (r * 0.45, zt), (0, zt)]
    ob = lathe(name, prof, seg=seg, slot=slot, chamfer=chamfer)
    L = 2 * r + 0.4
    cut = extrude(name + "_slot", transform2d([(-L / 2, -slot_w / 2), (L / 2, -slot_w / 2), (L / 2, slot_w / 2),
                                               (-L / 2, slot_w / 2)], rot=slot_angle),
                  zt - 0.3, zt + slot_d, chamfer=0.0, slot=slot)
    ob = boolean(ob, cut)
    return bevel(ob, width=0.012, segments=2, angle=50.0)     # soften the slot's 90 deg edges


def proxy(name, center, size):
    """Invisible framing target for close-up review renders."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = center
    ob.scale = (size, size, size * 0.5)
    ob.hide_render = True
    bpy.context.view_layer.update()
    return ob


def close_up(filename, center, span, views, **kw):
    p = proxy("_frame", center, span)
    paths = review(filename, target=[p], views=views, **kw)
    bpy.data.objects.remove(p, do_unlink=True)
    return paths


def mesh_objs():
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render]


def clay_review(filename, views, target=None, close=None, **kw):
    """Render-only form check: swap every material for a matte clay, render, restore.
    (Polished steel in the uniform studio world hides steps and chamfers.)
    close = (center, span) frames a close-up via an invisible proxy."""
    clay = bpy.data.materials.get("_clay") or bpy.data.materials.new("_clay")
    clay.use_nodes = True
    b = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.62, 0.60, 0.57, 1)
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Roughness"].default_value = 0.55
    saved = []
    for o in mesh_objs():
        saved.append((o, [m for m in o.data.materials]))
        for i in range(len(o.data.materials)):
            o.data.materials[i] = clay
    try:
        if close:
            paths = close_up(filename, close[0], close[1], views=views, **kw)
        else:
            paths = review(filename, target=target, views=views, **kw)
    finally:
        for o, mats in saved:
            for i, m in enumerate(mats):
                o.data.materials[i] = m
    return paths


def stepped_face(disk, r_rim, r_ring_out, r_ring_in, r_floor, z_face, z_field=-4.27, z_ring=-4.33, z_floor=-4.16,
                 seg=192):
    """Cut the showpiece face of a winding wheel (face at z_face, material towards +Z):
    rim -> 45 deg polished bevel down to the field -> 45 deg up to a raised ring ->
    45 deg countersink down to the screw-recess floor. Returns the cut object, re-shaded tight."""
    d_rim = z_field - z_face                    # depth of the field below the face (positive)
    ext = 0.1
    prof = [(0, z_face - ext), (r_rim + ext, z_face - ext), (r_rim - d_rim, z_field),
            (r_ring_out, z_field), (r_ring_out - (z_field - z_ring), z_ring), (r_ring_in, z_ring),
            (r_ring_in - (z_floor - z_ring), z_floor), (0, z_floor)]
    cut = lathe("stepcut", prof, seg=seg, slot="steel_polished")
    disk = boolean(disk, cut)
    return shade(disk, 22.0)
