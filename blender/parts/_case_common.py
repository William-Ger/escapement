"""_case_common — shared numbers and helpers for the case group
(dial, hands, case_middle, bezel, crystal, caseback, caseback_crystal, strap stubs).

Every interface number between case parts lives in CASE below so no part hard-codes its own.
Import from a part script with:
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _case_common import *
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
from watchlib import *

FONT_DIRS = ["/System/Library/Fonts/Supplemental", "/System/Library/Fonts"]

Z = SPEC["zLevels"]
SUB = tuple(SPEC["dial"]["subSeconds"]["center"])          # (0, -7.5) == arbors.fourth

CASE = dict(
    # dial
    dial_r=SPEC["dial"]["radius"], dial_z0=Z["dial"][0], dial_z1=Z["dial"][1],
    dial_hole_c=1.0, dial_hole_sub=0.35, sub_r=SPEC["dial"]["subSeconds"]["r"],
    sub_floor=1.27,                                          # recessed sub-seconds floor
    print_h=0.025,                                           # print proud of the surface
    # case middle
    case_in=SPEC["case"]["innerRadius"], case_out=SPEC["case"]["outerRadius"],
    case_z0=-5.0, case_z1=2.2,
    # rehaut (polished cone, part of case_middle): lower inner edge just above the dial
    reh_r0=17.15, reh_z0=1.43, reh_r1=17.95,                 # reh_z1 = case_z1
    seat_r=17.70,                                            # wall beside the dial edge
    # bezel / crystal
    bez_out=21.0, crys_r=18.25, crys_seat_r=17.95, crys_z0=Z["crystalInner"], crys_top=3.6,
    crys_edge_top=3.30, bez_top=3.33,
    # caseback
    cb_out=20.4, cb_z_out=-6.2, cb_win=15.0, cb_crys_r=15.8, cb_crys_z=(-5.95, -5.25),
    # lugs + strap (22 mm strap)
    lug_in=11.05, lug_out=14.15, lug_root=15.1, lug_tip=26.0, springbar_y=23.9,
    springbar_r=0.55, strap_w=22.0,
    # crown tube (crown itself is the keyless group's: x 22.0..25.6, r 3.2)
    stem_z=SPEC["arbors"]["stem"]["z"], crown_tube_r_in=1.05, crown_tube_r_out=1.55, crown_tube_x1=21.85,
    # hands (blade bottom z; see report re. hour/seconds stack at the sub-dial)
    hour_z=1.72, minute_z=2.0, seconds_z=1.60,
)


# ------------------------------------------------------------------ profile helpers for lugs
def lug_top(y):
    """Top surface z of a lug at |y| (root -> tip): flows from the case top chamfer down."""
    s = max(0.0, min(1.0, (y - 16.0) / (CASE["lug_tip"] - 16.0)))
    return 1.95 - 2.40 * s ** 2.1


def lug_bot(y):
    s = max(0.0, min(1.0, (y - 16.0) / (CASE["lug_tip"] - 16.0)))
    return -4.80 + 1.50 * s ** 0.9


def springbar_z():
    y = CASE["springbar_y"]
    return 0.5 * (lug_top(y) + lug_bot(y)) - 0.15


# ------------------------------------------------------------------ materials per face
def add_slots(ob, slots):
    ob.data.materials.clear()
    for s in slots:
        ob.data.materials.append(mat(s))
    return ob


def assign_by(ob, fn):
    """fn(center: Vector, normal: Vector) -> slot name. Builds the material list as needed."""
    names = [m.name for m in ob.data.materials]
    idx = {}
    res = []
    for p in ob.data.polygons:
        s = fn(Vector(p.center), Vector(p.normal))
        res.append(s)
        if s not in idx:
            if s not in names:
                ob.data.materials.append(mat(s))
                names.append(s)
            idx[s] = names.index(s)
    for p, s in zip(ob.data.polygons, res):
        p.material_index = idx[s]
    return ob


# ------------------------------------------------------------------ lathe with a slot per segment
def lathe_multi(name, prof, seg=128, cx=0.0, cy=0.0, closed=True):
    """prof = [(r, z, slot), ...]: slot applies to the segment from this point to the next.
    Points with r == 0 are on the axis. Returns a mesh object with per-face slots."""
    bm = bmesh.new()
    rings = []
    for r, z, _ in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((cx, cy, z))])
        else:
            rings.append([bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    slots = []
    for s in [p[2] for p in prof]:
        if s not in slots:
            slots.append(s)
    n = len(rings)
    for j in range(n if closed else n - 1):
        a, b = rings[j], rings[(j + 1) % n]
        si = slots.index(prof[j][2])
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(seg):
            i2 = (i + 1) % seg
            try:
                if len(a) == 1:
                    f = bm.faces.new((a[0], b[i2], b[i]))
                elif len(b) == 1:
                    f = bm.faces.new((a[i], a[i2], b[0]))
                else:
                    f = bm.faces.new((a[i], a[i2], b[i2], b[i]))
                f.material_index = si
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for s in slots:
        ob.data.materials.append(mat(s))
    return shade(ob, 30)


def round_profile(pts, i, r, steps=4):
    """Replace the corner at pts[i] (r, z, slot) with a fillet of radius r (slot of the corner kept)."""
    p0, p1, p2 = Vector(pts[i - 1][:2]), Vector(pts[i][:2]), Vector(pts[(i + 1) % len(pts)][:2])
    a, b = (p0 - p1), (p2 - p1)
    ang = a.angle(b)
    d = min(r / math.tan(ang / 2), a.length * 0.45, b.length * 0.45)
    s, e = p1 + a.normalized() * d, p1 + b.normalized() * d
    out = []
    for k in range(steps + 1):
        t = k / steps
        q = (1 - t) ** 2 * s + 2 * (1 - t) * t * p1 + t ** 2 * e
        out.append((q.x, q.y, pts[i][2]))
    return pts[:i] + out + pts[i + 1:]


# ------------------------------------------------------------------ text as geometry
_font_cache = {}


def font(name):
    """name: file name like 'Didot.ttc' (searched in the system font dirs) or a full path."""
    if name in _font_cache:
        return _font_cache[name]
    path = name if os.path.isabs(name) else next(os.path.join(d, name) for d in FONT_DIRS if os.path.exists(os.path.join(d, name)))
    f = bpy.data.fonts.load(path, check_existing=True)
    _font_cache[name] = f
    return f


def _text_obj(body, fnt, size, spacing, res, depth, align="CENTER"):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.font = font(fnt)
    cu.body = body
    cu.size = size
    cu.space_character = spacing
    cu.align_x = align
    cu.align_y = "BOTTOM_BASELINE"
    cu.resolution_u = res
    cu.extrude = depth / 2
    cu.fill_mode = "BOTH"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def text_mesh(body, fnt, height, z0, depth=None, spacing=1.0, res=3, ref="H", slot="dial_print",
              drop_bottom=True, align="CENTER", center_y=False, name="txt", embed=0.006):
    """Flat text mesh with its glyph height for `ref` == height (mm), baseline at y=0
    (or vertically centred on y=0 when center_y). Bottom at z0 - embed, top at z0 + depth.
    Bottom caps are dropped (print sits on a surface). Returns the mesh object."""
    depth = CASE["print_h"] if depth is None else depth
    # measure ref height at size 1
    key = (fnt, ref)
    if key not in _font_cache:
        o = _text_obj(ref, fnt, 1.0, 1.0, 4, 0.01)
        o = to_mesh(o)
        zs = [v.co.y for v in o.data.vertices]
        _font_cache[key] = max(zs) - min(zs)
        bpy.data.objects.remove(o, do_unlink=True)
    size = height / _font_cache[key]
    ob = _text_obj(body, fnt, size, spacing, res, depth + embed, align)
    ob.location.z = z0 - embed + (depth + embed) / 2
    ob = to_mesh(ob)
    ob.name = name
    me = ob.data
    if drop_bottom:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context="FACES")
        bm.to_mesh(me)
        bm.free()
    if center_y and len(me.vertices):
        ys = [v.co.y for v in me.vertices]
        dy = -(max(ys) + min(ys)) / 2
        for v in me.vertices:
            v.co.y += dy
    set_mat(ob, slot)
    return shade(ob, 40)


def text_width(ob):
    xs = [v.co.x for v in ob.data.vertices]
    return (max(xs) - min(xs)) if xs else 0.0


def xform(ob, fn):
    """fn((x, y, z)) -> (x, y, z) applied to every vertex."""
    for v in ob.data.vertices:
        v.co = Vector(fn(tuple(v.co)))
    ob.data.update()
    return ob


def place(ob, x=0.0, y=0.0, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    return xform(ob, lambda p: (p[0] * c - p[1] * s + x, p[0] * s + p[1] * c + y, p[2]))


def arc_wrap(ob, R, top=True, angle=0.0):
    """Wrap flat text (x along, y up, baseline y=0) onto a circle of baseline radius R.
    top=True: reads clockwise, tops outward, centred at 12; top=False: reads left->right along
    the bottom, tops inward, centred at 6. Then rotated by `angle` (rad, CCW)."""
    c, s = math.cos(angle), math.sin(angle)

    def f(p):
        x, y, z = p
        a = x / R
        if top:
            vx, vy = (R + y) * math.sin(a), (R + y) * math.cos(a)
        else:
            vx, vy = (R - y) * math.sin(a), -(R - y) * math.cos(a)
        return (vx * c - vy * s, vx * s + vy * c, z)
    return xform(ob, f)


# ------------------------------------------------------------------ hands
def hand_blade(name, stations, z0, t_edge, t_mid, nu=7, slot="blued_steel", ridge=0.0):
    """Symmetric hand blade along +Y. stations = [(y, halfwidth), ...] root -> tip (tip halfwidth
    may be ~0). Cross-section: flat bottom at z0, domed top from z0+t_edge at the edges to
    z0+t_mid on the centre line (ridge>0 mixes in a sharp facet ridge). Closed mesh."""
    bm = bmesh.new()
    rings = []
    for (y, w) in stations:
        w = max(w, 0.004)
        ring = [bm.verts.new((w, y, z0))]
        for k in range(nu):
            u = 1 - 2 * k / (nu - 1)                    # 1 .. -1
            dome = (1 - u * u) ** 0.6
            facet = 1 - abs(u)
            h = t_edge + (t_mid - t_edge) * ((1 - ridge) * dome + ridge * facet)
            ring.append(bm.verts.new((w * u, y, z0 + h)))
        ring.append(bm.verts.new((-w, y, z0)))
        rings.append(ring)
    m = len(rings[0])
    for j in range(len(rings) - 1):
        a, b = rings[j], rings[j + 1]
        for i in range(m):
            i2 = (i + 1) % m
            bm.faces.new((a[i], a[i2], b[i2], b[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    set_mat(ob, slot)
    return shade(ob, 50)


def leaf_stations(y0, L, W, neck, n=40, a=1.45, b=0.85, y_neck=None):
    """Leaf (feuille) outline half-widths from y0 to tip L: narrow neck, widest ~60 %, sharp tip."""
    out = []
    for i in range(n + 1):
        t = i / n
        y = y0 + (L - y0) * t
        w = neck * (1 - t) ** 2 + W * (math.sin(math.pi * t ** a)) ** b
        out.append((y, w))
    return out


# ------------------------------------------------------------------ sweep (lugs, straps)
def loft(name, sections, cap0=True, cap1=True, slot="case_brushed"):
    """sections: list of closed loops of 3D points (same count each). Quads between loops."""
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]
    m = len(rings[0])
    for j in range(len(rings) - 1):
        a, b = rings[j], rings[j + 1]
        for i in range(m):
            i2 = (i + 1) % m
            try:
                bm.faces.new((a[i], a[i2], b[i2], b[i]))
            except ValueError:
                pass
    if cap0:
        bm.faces.new(list(reversed(rings[0])))
    if cap1:
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    set_mat(ob, slot)
    return shade(ob, 35)


def mirror_copy(ob, mx=False, my=False, name=None):
    """Duplicate a mesh object mirrored in X and/or Y (normals fixed)."""
    me = ob.data.copy()
    o2 = bpy.data.objects.new(name or ob.name + "_m", me)
    bpy.context.scene.collection.objects.link(o2)
    sx, sy = (-1 if mx else 1), (-1 if my else 1)
    me.transform(Matrix.Diagonal((sx, sy, 1, 1)))
    if sx * sy < 0:
        me.flip_normals()
    me.update()
    return o2


# ------------------------------------------------------------------ hero renders (case group)
def studio_shot(path, look_at, eye_dir, dist, lens=90, size=1200, samples=96, hdri="studio.exr",
                hdri_strength=0.9, hdri_rot=0.6, bg=(0.035, 0.037, 0.042), lights=True, key=1.0,
                up=None, exposure=0.0):
    """Product-style render: HDRI world for reflections (camera sees a dark backdrop),
    two soft area lights, Cycles CPU. look_at/eye_dir are Vectors (movement frame)."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 10
    s.cycles.transmission_bounces = 10
    s.cycles.glossy_bounces = 6
    s.render.resolution_x = s.render.resolution_y = size
    s.view_settings.view_transform = "AgX"
    s.view_settings.exposure = exposure
    w = bpy.data.worlds.new("case_w")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    import glob
    hp = glob.glob("/Applications/Blender.app/Contents/Resources/*/datafiles/studiolights/world/" + hdri)[0]
    env.image = bpy.data.images.load(hp, check_existing=True)
    mapn = nt.nodes.new("ShaderNodeMapping")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapn.inputs["Rotation"].default_value = (0, 0, hdri_rot)
    nt.links.new(tc.outputs["Generated"], mapn.inputs["Vector"])
    nt.links.new(mapn.outputs["Vector"], env.inputs["Vector"])
    bge = nt.nodes.new("ShaderNodeBackground")
    bge.inputs["Strength"].default_value = hdri_strength
    # reflection world = HDRI + a soft studio sweep (bright above, dim below) so polished steel reads
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Incoming"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.55, (0.0, 0.0, 0.0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.95, (0.55, 0.55, 0.54, 1)
    mapr = nt.nodes.new("ShaderNodeMapRange")       # incoming points towards the viewer: -z = sky
    under = Vector(eye_dir).z < 0                  # underside shots: the "sky" is below
    mapr.inputs["From Min"].default_value, mapr.inputs["From Max"].default_value = (-1.0, 1.0) if under else (1.0, -1.0)
    nt.links.new(sep.outputs["Z"], mapr.inputs["Value"])
    nt.links.new(mapr.outputs["Result"], ramp.inputs["Fac"])
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    add.inputs["Factor"].default_value = 1.0
    nt.links.new(env.outputs["Color"], add.inputs[6])
    nt.links.new(ramp.outputs["Color"], add.inputs[7])
    nt.links.new(add.outputs[2], bge.inputs["Color"])
    bgc = nt.nodes.new("ShaderNodeBackground")
    bgc.inputs["Color"].default_value = (*bg, 1)
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bge.outputs["Background"], mix.inputs[1])
    nt.links.new(bgc.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    look_at = Vector(look_at)
    d = Vector(eye_dir).normalized()
    cam_d = bpy.data.cameras.new("case_cam")
    cam_d.lens = lens
    cam = bpy.data.objects.new("case_cam", cam_d)
    s.collection.objects.link(cam)
    s.camera = cam
    cam.location = look_at + d * dist
    upv = Vector(up) if up else (Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((0, 1, 0)))
    cam.rotation_euler = (look_at - cam.location).to_track_quat("-Z", "Y").to_euler()
    if up:
        # roll so that `up` is up in frame
        m = Matrix.Identity(3)
        fwd = (look_at - cam.location).normalized()
        right = fwd.cross(upv).normalized()
        u2 = right.cross(fwd)
        m.col[0], m.col[1], m.col[2] = right, u2, -fwd
        cam.rotation_euler = m.to_euler()
    cam_d.clip_start, cam_d.clip_end = dist * 0.01, dist * 10
    added = [cam]
    if lights:
        # big overhead softbox + two strip lights: polished steel needs something bright to reflect
        for loc, sz, en, shape in (((0, 30, 160), (150, 110), 9000 * key, "RECTANGLE"),
                                   ((-150, -40, 60), (25, 160), 2500 * key, "RECTANGLE"),
                                   ((150, 20, 70), (25, 160), 2500 * key, "RECTANGLE")):
            ld = bpy.data.lights.new("case_sb", "AREA")
            ld.shape = shape
            ld.size, ld.size_y = sz
            ld.energy = en
            lo = bpy.data.objects.new("case_sb", ld)
            s.collection.objects.link(lo)
            lv = Vector(loc)
            if under:
                lv.z = -lv.z
            lo.location = look_at + lv
            lo.rotation_euler = (look_at - lo.location).to_track_quat("-Z", "Y").to_euler()
            added.append(lo)
        upw = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((0, 1, 0))
        right = d.cross(upw).normalized()
        u2 = right.cross(d).normalized()
        for off, power, sz in (((right * 1.0 + u2 * 1.4 + d * 0.8), 2600 * key, 40), ((-right * 1.5 + u2 * 0.2 + d * 0.6), 900 * key, 60)):
            ld = bpy.data.lights.new("case_l", "AREA")
            ld.energy = power
            ld.size = sz
            lo = bpy.data.objects.new("case_l", ld)
            s.collection.objects.link(lo)
            lo.location = look_at + off * 90
            lo.rotation_euler = (look_at - lo.location).to_track_quat("-Z", "Y").to_euler()
            added.append(lo)
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for o in added:
        bpy.data.objects.remove(o, do_unlink=True)
    print("[shot]", path)
    return path


# ------------------------------------------------------------------ hand assemblies
def leaf_hand(name, z, tip, W, neck, hole, boss_r, collar=None, t_edge=0.07, t_mid=0.17):
    """Blade bottom at z. collar = (r_out, z_bottom) for a pipe reaching down the wheel tube."""
    st = leaf_stations(boss_r * 0.55, tip, W, neck, n=48, a=1.55, b=0.82)
    blade = hand_blade(name + "_blade", st, z, t_edge, t_mid, nu=9, ridge=0.35)
    top = z + t_mid + 0.03
    prof = [(hole, z - 0.02)]
    if collar:
        cr, cz = collar
        prof = [(hole, cz), (cr, cz), (cr, z - 0.02)]
    prof += [(boss_r, z - 0.02), (boss_r, z + t_edge + 0.02), (boss_r * 0.82, top), (hole + 0.08, top + 0.03), (hole, top)]
    boss = lathe(name + "_boss", prof, seg=64, slot="blued_steel", chamfer=0.025)
    return [blade, boss]


def seconds_hand(name, z, tip, tail, hole):
    """Needle with a short tail ending in a small round counterweight. Kept thin (0.08) so it
    stays below the hour hand blade where the hour hand sweeps over the sub-dial."""
    th = 0.08
    st = [(-tail + 0.25, 0.12), (-0.6, 0.09), (0.0, 0.10), (0.6, 0.085), (tip * 0.6, 0.055), (tip - 0.15, 0.025), (tip, 0.004)]
    blade = hand_blade(name + "_blade", st, z, th * 0.7, th, nu=5, ridge=0.5)
    cw = lathe(name + "_cw", [(0, z), (0.34, z), (0.34, z + th * 0.8), (0.26, z + th), (0, z + th)], seg=40, slot="blued_steel", chamfer=0.02)
    cw.location.y = -tail
    apply(cw)
    boss = lathe(name + "_boss", [(hole, z - 0.08), (0.36, z - 0.08), (0.36, z + th), (0.28, z + th + 0.01), (hole, z + th + 0.01)],
                 seg=40, slot="blued_steel", chamfer=0.02)
    return [blade, cw, boss]


# ------------------------------------------------------------------ strap stub
def strap_stub(name, length=14.0, back=5.6, theta0=-10.0, bend=22.0):
    """Leather stub for the +Y side (mirror for -Y). Centre line starts at the spring bar and bends
    gently down; the case end is cut concave to follow the case flank (r case_out + 0.35).
    Rounded-rectangle padded section, raised stitch dashes along both edges."""
    C = CASE
    y0, z0 = C["springbar_y"], springbar_z()
    k = -math.radians(bend) / length
    th0 = math.radians(theta0)

    def centre(s):
        # integrate a constant-curvature arc (closed form)
        if abs(k) < 1e-9:
            return y0 + s * math.cos(th0), z0 + s * math.sin(th0), th0
        th = th0 + k * s
        return y0 + (math.sin(th) - math.sin(th0)) / k, z0 - (math.cos(th) - math.cos(th0)) / k, th

    def width(s):
        t = max(0.0, min(1.0, (s - 1.5) / (length - 1.5)))
        return (C["strap_w"] - 0.15) - 1.4 * t

    def thick(s):
        t = max(0.0, min(1.0, (s - 1.0) / (length - 1.0)))
        return 3.0 - 0.45 * t

    NSEC = 36

    def section(s, shrink=0.0):
        y, z, th = centre(s)
        nrm = Vector((0, -math.sin(th), math.cos(th)))     # up, perpendicular to the centre line
        W, T = width(s) / 2 - shrink, thick(s) / 2 - shrink
        pts = []
        for i in range(NSEC):
            a = 2 * math.pi * i / NSEC
            ca, sa = math.cos(a), math.sin(a)
            u = math.copysign(abs(ca) ** (2 / 7), ca)          # superellipse n = 7
            v = math.copysign(abs(sa) ** (2 / 3.2), sa)
            x = W * u
            h = T * v
            if h > 0:
                h *= 0.86 + 0.14 * (1 - (x / max(W, 1e-6)) ** 2)   # padded crown
            pts.append(Vector((x, y, z)) + nrm * h)
        return pts

    s0, s1 = -back, length
    n = 44
    secs = [section(s0 + (s1 - s0) * i / n) for i in range(n + 1)]
    secs.append(section(s1 + 0.12, shrink=0.18))                 # rounded far end
    ob = loft(name, secs, slot="leather")
    # concave case end
    cut = cylinder("strapcut", C["case_out"] + 0.35, -12, 8, slot="leather", chamfer=0, seg=160)
    ob = boolean(ob, cut)
    # stitch dashes along both edges on the top surface
    dashes = []
    s = 0.7
    while s < length - 0.6:
        for side in (-1, 1):
            y, z, th = centre(s + 0.42)
            W, T = width(s) / 2, thick(s) / 2
            xs = side * (W - 1.05)
            nrm = Vector((0, -math.sin(th), math.cos(th)))
            tan = Vector((0, math.cos(th), math.sin(th)))
            q = abs(xs / W)
            htop = T * (1 - q ** 7) ** (1 / 3.2) * (0.86 + 0.14 * (1 - q * q))
            base = Vector((xs, y, z)) + nrm * (htop - 0.03)
            d = lathe("stitch", [(0, -0.05), (0.11, -0.05), (0.11, 0.03), (0.07, 0.075), (0, 0.075)], seg=8, slot="leather")
            d.scale = (1, 3.6, 1)
            apply(d)
            rot = Matrix.Rotation(th, 4, "X")
            d.data.transform(rot)
            d.data.transform(Matrix.Translation(base))
            dashes.append(d)
        s += 1.25
    return [ob] + dashes
