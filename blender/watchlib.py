"""watchlib — shared helpers for every Calibre G-01 part script.

Run a part script headless:   blender/run.sh blender/parts/<name>.py
Units: 1 Blender unit = 1 mm.  Frame: +Z dial side, -Z bridge side, +X = 3 o'clock.

Rules every part obeys (see spec/SPEC.md):
  * Geometry is authored at its true movement Z.
  * Rotating parts are authored with their axis on the local Z axis through the origin
    (export_part(pivot=arbor_xy) is NOT needed if you author them at the origin already).
  * Static parts are authored in full movement coordinates, origin = movement origin.
  * Gear convention: at rotation 0 a tooth (wheel) / leaf (pinion) is centred on local +X.
  * Materials are SLOT NAMES from MATERIALS only. The web runtime owns the real shading.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Calibre switch: CALIBRE=g02 reads spec/movement.g02.json, exports to web/public/parts/g02/,
# publishes meta to spec/meta/g02/ and renders to blender/review/g02/. Unset = G-01, unchanged.
CALIBRE = os.environ.get("CALIBRE", "g01").strip().lower() or "g01"
G02 = CALIBRE == "g02"
G01_PARTS_DIR = os.path.join(ROOT, "web", "public", "parts")
PARTS_DIR = os.path.join(G01_PARTS_DIR, "g02") if G02 else G01_PARTS_DIR
REVIEW_DIR = os.path.join(ROOT, "blender", "review", "g02") if G02 else os.path.join(ROOT, "blender", "review")
META_DIR = os.path.join(ROOT, "spec", "meta", "g02") if G02 else os.path.join(ROOT, "spec", "meta")
SPEC = json.load(open(os.path.join(ROOT, "spec", "movement.g02.json" if G02 else "movement.json")))
if G02:   # movement.g02.json names arbor "cage" in its gears but does not list it: alias to the cage axis
    SPEC["arbors"].setdefault("cage", {"xy": list(SPEC["keepOut"]["cageSwing"]["center"])})
# G-01 parts that do not exist in G-02 (import_part never falls back to them under CALIBRE=g02)
G02_DROPPED = ("balance_cock", "pallet_bridge", "banking_pins")

# slot name -> (base colour, metallic, roughness, transmission) used ONLY for review renders
MATERIALS = {
    "steel_polished": ((0.78, 0.79, 0.80), 1.0, 0.12, 0),
    "steel_brushed":  ((0.70, 0.71, 0.72), 1.0, 0.35, 0),
    "rhodium":        ((0.80, 0.80, 0.79), 1.0, 0.28, 0),   # plates and bridges
    "ruthenium":      ((0.17, 0.175, 0.19), 1.0, 0.30, 0),  # G-02 skeleton: dark anthracite plates, bridges, chapter ring
    "brass":          ((0.86, 0.66, 0.30), 1.0, 0.22, 0),   # gilt train wheels
    "gold":           ((1.00, 0.77, 0.34), 1.0, 0.15, 0),   # balance, chatons, engraving fill
    "blued_steel":    ((0.05, 0.10, 0.45), 1.0, 0.18, 0),   # screws, hands, hairspring
    "ruby":           ((0.75, 0.02, 0.08), 0.0, 0.05, 0.6),
    "dial":           ((0.93, 0.92, 0.88), 0.0, 0.55, 0),
    "dial_print":     ((0.03, 0.03, 0.04), 0.0, 0.50, 0),
    "lume":           ((0.80, 0.90, 0.75), 0.0, 0.60, 0),
    "case_polished":  ((0.80, 0.80, 0.81), 1.0, 0.08, 0),
    "case_brushed":   ((0.72, 0.72, 0.73), 1.0, 0.38, 0),
    "sapphire":       ((1.00, 1.00, 1.00), 0.0, 0.00, 1.0),
    "gasket":         ((0.02, 0.02, 0.02), 0.0, 0.70, 0),
    "leather":        ((0.09, 0.05, 0.03), 0.0, 0.65, 0),
}


# ----------------------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "NONE"
    return s


def mat(slot):
    assert slot in MATERIALS, f"unknown material slot {slot!r}; use one of {list(MATERIALS)}"
    m = bpy.data.materials.get(slot)
    if m:
        return m
    col, metal, rough, trans = MATERIALS[slot]
    m = bpy.data.materials.new(slot)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
        b.inputs["IOR"].default_value = 1.77
    return m


def set_mat(obj, slot):
    obj.data.materials.clear()
    obj.data.materials.append(mat(slot))
    return obj


# ----------------------------------------------------------------------------- 2D outlines
def circle(r, n=64, cx=0.0, cy=0.0, phase=0.0):
    return [(cx + r * math.cos(phase + 2 * math.pi * i / n), cy + r * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)]


def gear_outline(z, m, pinion=False, addendum=None, dedendum=None, thickness=None, tip_pts=5):
    """Horological (cycloidal-style) tooth outline, CCW, a tooth centred on +X.
    Wheels: ogival tip, radial flanks. Pinions: thinner leaves, round tip, deeper root.
    Pitch radius = z*m/2."""
    rp = z * m / 2
    add = addendum if addendum is not None else (0.95 * m if pinion else 1.30 * m)
    ded = dedendum if dedendum is not None else (1.65 * m if pinion else 1.55 * m)
    t = thickness if thickness is not None else ((1.15 if pinion else 1.50) * m)
    half = (t / 2) / rp
    rr, rt = rp - ded, rp + add
    pitch = 2 * math.pi / z
    e = 2.0 if pinion else 1.55
    pts = []
    for i in range(z):
        c = i * pitch
        # root arc from previous gap centre side to this tooth's trailing flank
        gap0, gap1 = c - pitch + half, c - half
        fillet = min(0.35 * (gap1 - gap0), 0.5 * (gap1 - gap0))
        for k in range(4):                         # rounded root
            f = k / 3
            a = gap0 + (gap1 - gap0) * f
            lift = 0.22 * ded * (abs(2 * f - 1) ** 3)
            pts.append(((rr + lift) * math.cos(a), (rr + lift) * math.sin(a)))
        pts.append((rp * math.cos(c - half), rp * math.sin(c - half)))
        for k in range(1, tip_pts * 2):            # tip, trailing side -> leading side
            s = k / tip_pts - 1.0                   # -1..1 across the tip
            rad = rp + add * (1 - abs(s) ** e)
            a = c + half * s
            pts.append((rad * math.cos(a), rad * math.sin(a)))
        pts.append((rp * math.cos(c + half), rp * math.sin(c + half)))
    return pts


def spoke_windows(r_in, r_out, n=5, spoke=0.5, corner=0.25, phase=0.0, seg=14):
    """n wedge-shaped cut-outs between hub radius r_in and rim radius r_out, leaving
    straight spokes of width `spoke`. Returns a list of outlines (holes)."""
    holes = []
    for i in range(n):
        a0 = phase + 2 * math.pi * i / n
        a1 = a0 + 2 * math.pi / n
        d_in = math.asin(min(0.99, (spoke / 2) / r_in))
        d_out = math.asin(min(0.99, (spoke / 2) / r_out))
        pts = []
        for k in range(seg + 1):
            a = (a0 + d_out) + (a1 - d_out - (a0 + d_out)) * k / seg
            pts.append((r_out * math.cos(a), r_out * math.sin(a)))
        for k in range(seg + 1):
            a = (a1 - d_in) + ((a0 + d_in) - (a1 - d_in)) * k / seg
            pts.append((r_in * math.cos(a), r_in * math.sin(a)))
        holes.append(round_corners(pts, corner))
    return holes


def round_corners(pts, r, steps=4, min_angle=0.35):
    """Fillet the sharp corners of a closed polygon by radius r (approximate)."""
    if r <= 0:
        return pts
    out, n = [], len(pts)
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        a, b = (p0 - p1), (p2 - p1)
        if a.length < 1e-9 or b.length < 1e-9:
            continue
        ang = a.angle(b)
        if math.pi - ang < min_angle:
            out.append(tuple(p1))
            continue
        d = min(r / math.tan(ang / 2), a.length * 0.45, b.length * 0.45)
        s, e = p1 + a.normalized() * d, p1 + b.normalized() * d
        for k in range(steps + 1):
            t = k / steps
            q = (1 - t) ** 2 * s + 2 * (1 - t) * t * p1 + t ** 2 * e
            out.append((q.x, q.y))
    return out


def transform2d(pts, dx=0.0, dy=0.0, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    return [(x * c - y * s + dx, x * s + y * c + dy) for x, y in pts]


# ----------------------------------------------------------------------------- solids
def extrude(name, outline, z0, z1, holes=(), chamfer=0.02, slot="brass"):
    """Prism from a 2D outline (+ holes, even-odd) between z0 and z1 with chamfered edges.
    The chamfer is cut INTO the outline (the silhouette is not inflated)."""
    lo, hi = min(z0, z1), max(z0, z1)
    chamfer = max(0.0, min(chamfer, (hi - lo) * 0.3))
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    for loop in [outline, *holes]:
        sp = cu.splines.new("POLY")
        sp.points.add(len(loop) - 1)
        for p, (x, y) in zip(sp.points, loop):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    cu.extrude = (hi - lo) / 2 - chamfer
    cu.bevel_depth = chamfer
    cu.bevel_resolution = 0
    cu.offset = -chamfer
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location.z = (lo + hi) / 2
    ob = to_mesh(ob)
    set_mat(ob, slot)
    return shade(ob)


def lathe(name, profile, seg=72, slot="steel_polished", chamfer=0.0):
    """Revolve a closed (r, z) profile about the Z axis. Give the profile in order going
    round the cross-section; points with r=0 lie on the axis."""
    if chamfer > 0:
        profile = chamfer_profile(profile, chamfer)
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    n = len(rings)
    for j in range(n):
        a, b = rings[j], rings[(j + 1) % n]
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(seg):
            i2 = (i + 1) % seg
            try:
                if len(a) == 1:
                    bm.faces.new((a[0], b[i2], b[i]))
                elif len(b) == 1:
                    bm.faces.new((a[i], a[i2], b[0]))
                else:
                    bm.faces.new((a[i], a[i2], b[i2], b[i]))
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    set_mat(ob, slot)
    return shade(ob)


def chamfer_profile(profile, c):
    out, n = [], len(profile)
    for i in range(n):
        p0, p1, p2 = Vector(profile[i - 1]), Vector(profile[i]), Vector(profile[(i + 1) % n])
        a, b = p0 - p1, p2 - p1
        if p1.x <= 1e-6 or a.length < 1e-6 or b.length < 1e-6 or abs(a.angle(b) - math.pi) < 0.2:
            out.append(tuple(p1))
            continue
        d = min(c, a.length * 0.4, b.length * 0.4)
        out.append(tuple(p1 + a.normalized() * d))
        out.append(tuple(p1 + b.normalized() * d))
    return out


def cylinder(name, r, z0, z1, slot="steel_polished", chamfer=0.02, seg=48, cx=0.0, cy=0.0):
    ob = lathe(name, [(0, z0), (r, z0), (r, z1), (0, z1)], seg=seg, slot=slot, chamfer=chamfer)
    ob.location.x, ob.location.y = cx, cy
    return apply(ob)


def tube(name, r_in, r_out, z0, z1, slot="steel_polished", chamfer=0.02, seg=64, cx=0.0, cy=0.0):
    ob = lathe(name, [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)], seg=seg, slot=slot, chamfer=chamfer)
    ob.location.x, ob.location.y = cx, cy
    return apply(ob)


def gear(name, z, m, z0, z1, pinion=False, bore=0.0, windows=None, slot="brass", chamfer=0.015, **kw):
    """Spur gear prism. windows = dict(r_in, r_out, n, spoke) for a spoked wheel."""
    holes = []
    if bore > 0:
        holes.append(circle(bore, 32))
    if windows:
        holes += spoke_windows(**windows)
    return extrude(name, gear_outline(z, m, pinion=pinion, **kw), z0, z1, holes=holes, chamfer=chamfer, slot=slot)


# ----------------------------------------------------------------------------- mesh utilities
def to_mesh(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.view_layer.objects.active
    apply(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def apply(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def shade(ob, angle=32.0):
    """Smooth shading with hard edges wherever faces meet at more than `angle` degrees."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    lim = math.radians(angle)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) < lim
        else:
            e.smooth = False
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    return ob


def boolean(a, b, op="DIFFERENCE", keep=False):
    """a = a (op) b, applied. Exact solver."""
    md = a.modifiers.new("b", "BOOLEAN")
    md.operation = op
    md.object = b
    md.solver = "EXACT"
    bpy.ops.object.select_all(action="DESELECT")
    a.select_set(True)
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.modifier_apply(modifier=md.name)
    if not keep:
        bpy.data.objects.remove(b, do_unlink=True)
    return shade(a)


def bevel(ob, width=0.03, segments=2, angle=35.0):
    md = ob.modifiers.new("bev", "BEVEL")
    md.width, md.segments, md.limit_method, md.angle_limit = width, segments, "ANGLE", math.radians(angle)
    md.harden_normals = False
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=md.name)
    return shade(ob)


def join(name, objs):
    objs = [o for o in objs if o is not None]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def planar_uv(ob, span=40.0):
    """UV = local XY in mm mapped so the origin is (0.5, 0.5) and `span` mm covers 0..1.
    The runtime builds finishing textures (snailing, sunburst, stripes, perlage) on this."""
    me = ob.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        co = me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (co.x / span + 0.5, co.y / span + 0.5)


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# ----------------------------------------------------------------------------- export + review
def export_part(name, objs, pivot=(0.0, 0.0), meta=None):
    """Join objs into one mesh named `name`, move `pivot` (movement XY) to the origin and
    write web/public/parts/<name>.glb plus <name>.json (stats + your meta dict).
    For rotating parts authored at the origin leave pivot at (0, 0)."""
    ob = join(name, objs if isinstance(objs, (list, tuple)) else [objs])
    ob.location.x -= pivot[0]
    ob.location.y -= pivot[1]
    apply(ob)
    planar_uv(ob)
    os.makedirs(PARTS_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(PARTS_DIR, name + ".glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True,
                              export_materials="EXPORT", export_normals=True, export_texcoords=True,
                              export_animations=False, export_cameras=False, export_lights=False)
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    info = {"name": name, "tris": tri_count(ob),
            "bboxMin": [round(min(v[i] for v in bb), 4) for i in range(3)],
            "bboxMax": [round(max(v[i] for v in bb), 4) for i in range(3)],
            "materials": [m.name for m in ob.data.materials], "meta": meta or {}}
    json.dump(info, open(os.path.join(PARTS_DIR, name + ".json"), "w"), indent=1)
    print(f"[export] {name}: {info['tris']} tris  bbox {info['bboxMin']} .. {info['bboxMax']}")
    return ob


def import_part(name, at=(0.0, 0.0)):
    """Bring an already-exported part back in (for assembly/clearance review renders)."""
    before = set(bpy.data.objects)
    path = os.path.join(PARTS_DIR, name + ".glb")
    if G02 and not os.path.exists(path):          # G-02: everything not re-made comes from G-01
        assert name not in G02_DROPPED, f"{name} is not part of G-02"
        path = os.path.join(G01_PARTS_DIR, name + ".glb")
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.parent is None:
            o.location.x += at[0]
            o.location.y += at[1]
    return new


def review(filename, target=None, views=("three_quarter", "top"), size=900, samples=48, margin=1.0, floor=True):
    """Render a studio review sheet per view to blender/review/<filename>_<view>.png.
    views: three_quarter, top (from -Z... see below), bottom, front, side, or (x, y, z) eye
    directions. 'top' looks at the dial side (+Z towards you); 'bottom' the bridge side."""
    s = bpy.context.scene
    objs = target or [o for o in s.objects if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr, rad = (lo + hi) / 2, max((hi - lo).length / 2, 0.5)
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"        # Metal hangs in a sandboxed headless run; CPU is fine at this size
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.resolution_x = s.render.resolution_y = size
    s.view_settings.view_transform = "AgX"
    w = s.world or bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.22, 0.23, 0.25, 1)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bg.inputs["Strength"].default_value = 1.0
    rig = []
    dirs = {"three_quarter": (0.9, -1.0, 0.85), "three_quarter_back": (0.9, -1.0, -0.85), "top": (0.0, -0.001, 1.0),
            "bottom": (0.0, -0.001, -1.0), "front": (0, -1, 0.05), "side": (1, 0, 0.05)}
    cam_d = bpy.data.cameras.new("rc")
    cam_d.lens = 85
    cam = bpy.data.objects.new("rc", cam_d)
    s.collection.objects.link(cam)
    s.camera = cam
    rig.append(cam)
    paths = []
    for v in views:
        d = Vector(dirs[v] if isinstance(v, str) else v).normalized()
        tag = v if isinstance(v, str) else "custom%d" % views.index(v)
        dist = rad * margin / math.tan(cam_d.angle / 2)
        cam.location = ctr + d * dist
        cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam_d.clip_start, cam_d.clip_end = dist * 0.01, dist * 10
        lights = []
        up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((0, 1, 0))
        right = d.cross(up).normalized()
        upv = right.cross(d).normalized()
        for off, power, sz in (((right * 1.2 + upv * 1.3 + d * 0.9), 60, 1.6), ((-right * 1.6 + upv * 0.3 + d * 0.5), 25, 2.4), ((upv * 0.4 - d * 1.2 + right * 0.5), 30, 1.2)):
            ld = bpy.data.lights.new("rl", "AREA")
            ld.energy = power * rad * rad * 14
            ld.size = sz * rad
            lo_ = bpy.data.objects.new("rl", ld)
            s.collection.objects.link(lo_)
            lo_.location = ctr + off * rad * 2.2
            lo_.rotation_euler = (ctr - lo_.location).to_track_quat("-Z", "Y").to_euler()
            lights.append(lo_)
        os.makedirs(REVIEW_DIR, exist_ok=True)
        path = os.path.join(REVIEW_DIR, f"{filename}_{tag}.png")
        s.render.filepath = path
        bpy.ops.render.render(write_still=True)
        paths.append(path)
        for l in lights:
            bpy.data.objects.remove(l, do_unlink=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    print("[review]", *paths)
    return paths
