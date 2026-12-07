"""Assemble blender/escapement.blend from the exported parts.

    blender/run.sh blender/build_blend.py            build + save + review renders
    blender/run.sh blender/build_blend.py -- --norender
    blender/run.sh blender/build_blend.py -- --g02   Calibre G-02 (tourbillon) -> blender/tourbillon.blend

Inputs
    web/public/parts/<part>.glb   one mesh per part (built by blender/parts/<part>.py)
    blender/assembly.json         every part's placement in the assembled watch and the two
                                  springs as meshes (web/scripts/dump-pose.mjs writes it from the
                                  running web app, so this file matches the web model exactly)

The file it writes
    Scene "Assembled"    the whole watch. One object per part, named by part id, in one
                         collection per group. 1 unit = 1 mm, +Z = dial side, +X = 3 o'clock.
                         Every turning part has its origin on its own axis (local Z; the stem,
                         crown and the two stem pinions turn about local X).
    Scene "Exploded"     the same parts (linked mesh data) lifted apart along the watch axis.
    Scene "Components"   every part on its own, laid flat in rows by group, with a name label.
    Materials            real Principled BSDF materials (Cycles / Eevee), with procedural
                         finishes: Geneva stripes, perlage, circular graining, brushing.
    Each part in "Assembled" is marked as an asset, so the file works as an asset library.
"""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PARTS_DIR = os.path.join(ROOT, "web", "public", "parts")
CAL = "g02" if "--g02" in sys.argv else "g01"
OUT = os.path.join(HERE, "escapement.blend" if CAL == "g01" else "tourbillon.blend")
REVIEW = os.path.join(HERE, "review")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STEM_Z = -2.6

ASM = json.load(open(os.path.join(HERE, "assembly.json" if CAL == "g01" else "assembly.g02.json")))
# three.js (x, y, z) -> Blender (x, -z, y)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
CI = C.inverted()

GROUP_NAMES = {
    "case": "Case and strap", "crystal": "Crystal and bezel", "caseback": "Caseback", "dial": "Dial",
    "hands": "Hands", "motion": "Motion works", "keyless": "Keyless works", "plate": "Mainplate",
    "power": "Power (barrel and winding)", "train": "Going train", "escapement": "Escapement",
    "balance": "Balance", "bridges": "Bridges", "tourbillon": "Tourbillon",
}
GROUP_ORDER = list(GROUP_NAMES)


# ------------------------------------------------------------------------------ materials
def lin(c):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


# slot -> Principled settings (colours are sRGB, the same table as web/src/three/materials.ts)
SLOTS = {
    "steel_polished": dict(color=(0.80, 0.81, 0.82), metallic=1, roughness=0.07),
    "steel_brushed": dict(color=(0.76, 0.77, 0.78), metallic=1, roughness=0.26),
    "mainspring": dict(color=(0.72, 0.73, 0.75), metallic=1, roughness=0.36),
    "rhodium": dict(color=(0.82, 0.82, 0.83), metallic=1, roughness=0.16),
    "brass": dict(color=(0.95, 0.80, 0.55), metallic=1, roughness=0.18),
    "gold": dict(color=(1.0, 0.82, 0.52), metallic=1, roughness=0.10),
    "blued_steel": dict(color=(0.05, 0.10, 0.42), metallic=1, roughness=0.16, sheen=0.35, sheen_tint=(0.30, 0.16, 0.70)),
    "ruby": dict(color=(0.85, 0.03, 0.12), metallic=0, roughness=0.03, ior=1.76, transmission=1),
    "dial": dict(color=(0.95, 0.93, 0.87), metallic=0, roughness=0.5, coat=0.35, coat_roughness=0.18),
    "dial_print": dict(color=(0.02, 0.02, 0.024), metallic=0, roughness=0.6),
    "lume": dict(color=(0.86, 0.9, 0.8), metallic=0, roughness=0.65),
    "case_polished": dict(color=(0.80, 0.81, 0.82), metallic=1, roughness=0.045),
    "case_brushed": dict(color=(0.77, 0.78, 0.79), metallic=1, roughness=0.24),
    "sapphire": dict(color=(1, 1, 1), metallic=0, roughness=0.0, ior=1.77, transmission=1),
    "gasket": dict(color=(0.03, 0.03, 0.03), metallic=0, roughness=0.7),
    "ruthenium": dict(color=(0.17, 0.175, 0.19), metallic=1, roughness=0.3),
    "hand_ivory": dict(color=(0.95, 0.93, 0.86), metallic=0, roughness=0.4),
    "leather": dict(color=(0.13, 0.07, 0.04), metallic=0, roughness=0.6, sheen=0.35, sheen_tint=(0.35, 0.25, 0.2)),
}


def finish_for(part, slot):
    if slot == "ruthenium":
        if part in ("barrel_bridge", "train_bridge"): return "geneva"
        if part == "mainplate": return "perlage"
        return None
    if slot == "case_brushed": return "brushed"
    if slot == "dial": return "dial"
    if slot == "leather": return "leather"
    if slot in ("ruby", "blued_steel", "sapphire", "dial_print"): return None
    if part in ("barrel_bridge", "train_bridge", "balance_cock", "tourbillon_bridge") and slot == "rhodium": return "geneva"
    if part == "fixed_wheel" and slot == "brass": return "circular"
    if part in ("mainplate", "pallet_bridge") and slot == "rhodium": return "perlage"
    if part in ("barrel", "barrel_lid", "ratchet_wheel"): return "snailing"
    if part == "crown_wheel": return "sunburst"
    if part in ("center_wheel", "third_wheel", "fourth_wheel", "minute_wheel", "hour_wheel",
                "intermediate_setting_wheel") and slot == "brass": return "circular"
    return None


def material(part, slot):
    if slot not in SLOTS:
        slot = "steel_polished"
    if CAL == "g02" and part in ("hand_hour", "hand_minute") and slot == "steel_polished":
        slot = "hand_ivory"  # as on the web: polished steel vanishes against the skeleton
    fin = finish_for(part, slot)
    name = slot if not fin else f"{slot}.{fin}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    p = SLOTS[slot]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    I = b.inputs
    I["Base Color"].default_value = lin(p["color"])
    I["Metallic"].default_value = p["metallic"]
    I["Roughness"].default_value = p["roughness"]
    if "ior" in p: I["IOR"].default_value = p["ior"]
    if p.get("transmission"): I["Transmission Weight"].default_value = p["transmission"]
    if p.get("coat"):
        I["Coat Weight"].default_value = p["coat"]
        I["Coat Roughness"].default_value = p["coat_roughness"]
    if p.get("sheen"):
        I["Sheen Weight"].default_value = p["sheen"]
        I["Sheen Tint"].default_value = lin(p["sheen_tint"])
    if slot == "lume":
        I["Emission Color"].default_value = lin((0.5, 0.7, 0.5))
        I["Emission Strength"].default_value = 0.02
    m.diffuse_color = lin(p["color"])  # viewport solid colour
    m.metallic = p["metallic"]
    m.roughness = p["roughness"]

    if p.get("transmission"):
        # Cycles has no caustics by default: let light pass straight through for shadow rays,
        # or everything under the crystal goes dark
        lp = N.new("ShaderNodeLightPath"); tr = N.new("ShaderNodeBsdfTransparent"); mix = N.new("ShaderNodeMixShader")
        if slot == "ruby": tr.inputs["Color"].default_value = lin((0.9, 0.25, 0.3))
        L.new(lp.outputs["Is Shadow Ray"], mix.inputs[0])
        L.new(b.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])

    if not fin:
        return m
    tc = N.new("ShaderNodeTexCoord")
    bump = N.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 1.0
    L.new(bump.outputs["Normal"], I["Normal"])

    def math_node(op, a=None, b_=None, v=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b_)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L.new(x, n.inputs[i])
        return n.outputs[0]

    def radial_tangent(rot=0.0, aniso=0.8):
        t = N.new("ShaderNodeTangent"); t.direction_type = "RADIAL"; t.axis = "Z"
        L.new(t.outputs[0], I["Tangent"])
        I["Anisotropic"].default_value = aniso
        I["Anisotropic Rotation"].default_value = rot

    if fin == "geneva":
        # Côtes de Genève: shallow scalloped bands 1.9 mm wide, running at 28° across the bridges.
        # Object space = movement space for static parts, so stripes line up across neighbours.
        mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(28))
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        sx = N.new("ShaderNodeSeparateXYZ"); L.new(mp.outputs[0], sx.inputs[0])
        t = math_node("FRACT", math_node("DIVIDE", sx.outputs["X"], 1.9))
        h = math_node("SINE", math_node("MULTIPLY", t, math.pi))
        # fine grinding lines along each band
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0
        ms = N.new("ShaderNodeMapping"); ms.inputs["Scale"].default_value = (2.0, 90.0, 2.0)
        L.new(mp.outputs[0], ms.inputs["Vector"]); L.new(ms.outputs[0], nz.inputs["Vector"])
        hh = math_node("ADD", math_node("MULTIPLY", h, 0.16), math_node("MULTIPLY", nz.outputs[0], 0.012))
        L.new(hh, bump.inputs["Height"])
        I["Roughness"].default_value = 0.2
        I["Anisotropic"].default_value = 0.6
    elif fin == "perlage":
        # overlapping polished spots ("pearling")
        vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "F1"; vo.inputs["Scale"].default_value = 1 / 1.3
        vo.inputs["Randomness"].default_value = 0.15
        L.new(tc.outputs["Object"], vo.inputs["Vector"])
        ring = math_node("SINE", math_node("MULTIPLY", vo.outputs["Distance"], 26.0))
        L.new(math_node("ADD", math_node("MULTIPLY", vo.outputs["Distance"], 0.10), math_node("MULTIPLY", ring, 0.006)), bump.inputs["Height"])
        I["Roughness"].default_value = 0.33
    elif fin in ("circular", "snailing", "brushed"):
        radial_tangent(0.0, 0.85 if fin == "circular" else 0.75)
        if fin != "brushed": I["Roughness"].default_value = 0.22
        # concentric tool marks
        sx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sx.inputs[0])
        r = math_node("SQRT", math_node("ADD", math_node("POWER", sx.outputs["X"], 2), math_node("POWER", sx.outputs["Y"], 2)))
        nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "1D"; nz.inputs["Scale"].default_value = 60.0
        L.new(r, nz.inputs["W"])
        L.new(math_node("MULTIPLY", nz.outputs[0], 0.008), bump.inputs["Height"])
    elif fin == "sunburst":
        radial_tangent(0.25, 0.8)
        I["Roughness"].default_value = 0.2
        N.remove(bump)
    elif fin == "dial":
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 30.0; nz.inputs["Detail"].default_value = 4
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        L.new(math_node("MULTIPLY", nz.outputs[0], 0.01), bump.inputs["Height"])
    elif fin == "leather":
        vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 2.2
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.2; nz.inputs["Detail"].default_value = 5
        add = N.new("ShaderNodeMixRGB"); add.blend_type = "ADD"; add.inputs[0].default_value = 0.35
        L.new(tc.outputs["Object"], add.inputs[1]); L.new(nz.outputs["Color"], add.inputs[2])
        L.new(add.outputs[0], vo.inputs["Vector"])
        crease = math_node("MINIMUM", math_node("DIVIDE", vo.outputs["Distance"], 0.09), 1.0)
        L.new(math_node("MULTIPLY", crease, 0.07), bump.inputs["Height"])
    return m


# ------------------------------------------------------------------------------ parts
def new_collection(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def load_part(p):
    """One object for the part, mesh in part-local Blender coords, untouched transform."""
    if p["file"]:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(PARTS_DIR, p["file"] + ".glb"))
        new = [o for o in bpy.data.objects if o not in before]
        meshes = [o for o in new if o.type == "MESH"]
        for o in meshes:
            o.data.transform(o.matrix_world)
            o.parent = None
            o.matrix_world = Matrix.Identity(4)
        ob = meshes[0]
        if len(meshes) > 1:
            with bpy.context.temp_override(active_object=ob, selected_editable_objects=meshes):
                bpy.ops.object.join()
        for o in new:
            if o.type != "MESH":
                bpy.data.objects.remove(o)
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        slots = [(s.material.name.split(".")[0] if s.material else "steel_polished") for s in ob.material_slots]
    else:
        pos = p["positions"]
        verts = [C @ Vector(pos[i:i + 3]) for i in range(0, len(pos), 3)]
        idx = p["index"]
        faces = [idx[i:i + 3] for i in range(0, len(idx), 3)]
        me = bpy.data.meshes.new(p["id"])
        me.from_pydata(verts, [], faces)
        me.update()
        ob = bpy.data.objects.new(p["id"], me)
        me.materials.append(None)
        slots = ["blued_steel" if p["id"] == "hairspring" else "mainspring"]
    ob.name = ob.data.name = p["id"]
    for i, s in enumerate(slots):
        old = ob.data.materials[i]
        ob.data.materials[i] = material(p["id"], s)
        if old and old.users == 0 and old.name not in SLOTS and "." in old.name and old.name.split(".")[1].isdigit():
            bpy.data.materials.remove(old)
    return ob


def place(ob, p):
    M3 = Matrix([p["matrix"][i::4] for i in range(4)])  # column-major -> rows
    W = C @ M3 @ CI
    if p["motion"]["type"] == "stem":
        # put the origin on the stem axis (y = 0, z = STEM_Z); the part turns about local X
        T = Matrix.Translation((0, 0, STEM_Z))
        ob.data.transform(T.inverted() @ W)
        W = T
    ob.matrix_world = W
    ob["part_id"] = p["id"]
    ob["label"] = p["label"]
    ob["group"] = p["group"]
    ob["motion"] = p["motion"]["type"]
    if "arbor" in p["motion"]: ob["arbor"] = p["motion"]["arbor"]
    ob["explode_lift_mm"] = p["lift"]
    ob["explode_slide_x_mm"] = p["slideX"]


def linked_copy(ob, coll):
    d = ob.copy()  # shares the mesh
    d.asset_clear()
    coll.objects.link(d)
    return d


# ------------------------------------------------------------------------------ studio
def look_at(ob, eye, target):
    ob.location = eye
    ob.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def camera(name, coll, eye, target, lens=85, ortho=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens; cd.clip_start = 1; cd.clip_end = 5000; cd.sensor_width = 36
    if ortho:
        cd.type = "ORTHO"; cd.ortho_scale = ortho
    ob = bpy.data.objects.new(name, cd)
    coll.objects.link(ob)
    look_at(ob, eye, target)
    return ob


def softbox(name, coll, eye, target, size, strength, color=(1, 1, 1)):
    """An emissive card: metals need something to reflect, not just light arriving."""
    me = bpy.data.meshes.new(name)
    w, h = size[0] / 2, size[1] / 2
    me.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    look_at(ob, eye, target)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(next(n for n in N if n.type == "BSDF_PRINCIPLED"))
    e = N.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1); e.inputs["Strength"].default_value = strength
    L.new(e.outputs[0], next(n for n in N if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    me.materials.append(m)
    ob.visible_camera = False
    return ob


def studio(coll, flip=1.0, spread=1.0, gain=1.0):
    """Softboxes on the +Z side (flip=-1 mirrors them to the bridge side)."""
    s = spread
    softbox("Softbox.Key", coll, (-120 * s, 60 * s, 160 * s * flip), (0, 0, 0), (160 * s, 110 * s), 14 * gain, (1.0, 0.96, 0.9))
    softbox("Softbox.Fill", coll, (150 * s, -40 * s, 90 * s * flip), (0, 0, 0), (120 * s, 160 * s), 5 * gain, (0.9, 0.94, 1.0))
    softbox("Softbox.Rim", coll, (30 * s, 170 * s, 60 * s * flip), (0, 0, 0), (220 * s, 50 * s), 9 * gain)
    softbox("Softbox.Top", coll, (0, -20 * s, 220 * s * flip), (0, 0, 0), (120 * s, 120 * s), 4 * gain)


def world():
    w = bpy.data.worlds.new("Studio")
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = next(n for n in N if n.type == "BACKGROUND")
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); ramp = N.new("ShaderNodeValToRGB")
    mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1
    L.new(tc.outputs["Generated"], sx.inputs[0]); L.new(sx.outputs["Z"], mr.inputs[0]); L.new(mr.outputs[0], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (0.012, 0.010, 0.009, 1)
    ramp.color_ramp.elements[1].color = (0.11, 0.10, 0.09, 1)
    L.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    return w


def setup_scene(s, w):
    s.world = w
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 96
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 12
    s.cycles.transmission_bounces = 12
    s.cycles.glossy_bounces = 6
    s.render.resolution_x, s.render.resolution_y = 1600, 1200
    s.render.film_transparent = False
    try: s.view_settings.look = "AgX - Medium High Contrast"
    except TypeError: pass


# ------------------------------------------------------------------------------ build
bpy.ops.wm.read_factory_settings(use_empty=True)
W = world()

# ---- Assembled
asm = bpy.context.scene
asm.name = "Assembled"
setup_scene(asm, W)
watch = new_collection("Watch", asm.collection)
gcoll = {g: new_collection(GROUP_NAMES[g], watch) for g in GROUP_ORDER}
objs = {}
for p in ASM["parts"]:
    ob = load_part(p)
    place(ob, p)
    gcoll[p["group"]].objects.link(ob)
    ob.asset_mark()
    ob.asset_data.description = f'{p["label"]} — Calibre {"G-01" if CAL == "g01" else "G-02"}, {GROUP_NAMES[p["group"]].lower()}. 1 unit = 1 mm.'
    ob.asset_data.author = "Escapement (escapement.willgerstung.com)"
    objs[p["id"]] = (ob, p)
# imported slot materials that were replaced
for m in list(bpy.data.materials):
    if m.users == 0:
        bpy.data.materials.remove(m)

st = new_collection("Studio", asm.collection)
studio(st)
cam_dial = camera("Camera.Dial", st, (55, -150, 150), (0, -4, 0), lens=85)
cam_move = camera("Camera.Movement", st, (60, -120, -150), (0, 0, 0), lens=85)
# softboxes for the bridge side live in their own collection so either view can be lit
stb = new_collection("Studio.BridgeSide", asm.collection)
studio(stb, flip=-1.0, gain=0.5)
cam_move.rotation_euler.rotate_axis("Z", math.pi)  # 12 o'clock at the top when seen from the back
asm.camera = cam_dial

# ---- Exploded
exp = bpy.data.scenes.new("Exploded")
setup_scene(exp, W)
ew = new_collection("Watch (exploded)", exp.collection)
egc = {g: new_collection(GROUP_NAMES[g] + " (exploded)", ew) for g in GROUP_ORDER}
K = 1.6  # the web lifts are tuned for a moving camera; a still wants more air
for pid, (ob, p) in objs.items():
    d = linked_copy(ob, egc[p["group"]])
    d.location.z += p["lift"] * K
    d.location.x += p["slideX"] * K
est = new_collection("Studio (exploded)", exp.collection)
studio(est, spread=1.6)
studio(est, flip=-1.0, spread=1.6)
exp.camera = camera("Camera.Exploded", est, (150, -330, 110), (4, 0, -6), lens=85)
exp.render.resolution_x, exp.render.resolution_y = 1400, 1800

# ---- Components
cmp_ = bpy.data.scenes.new("Components")
setup_scene(cmp_, W)
cw = new_collection("Components", cmp_.collection)
labels = new_collection("Labels", cmp_.collection)
ink = bpy.data.materials.new("label_ink")
ink.use_nodes = True
bi = next(n for n in ink.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs
bi["Base Color"].default_value = (0.75, 0.72, 0.66, 1); bi["Roughness"].default_value = 0.8
paper = bpy.data.materials.new("backdrop")
paper.use_nodes = True
bp = next(n for n in paper.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs
bp["Base Color"].default_value = (0.022, 0.020, 0.018, 1); bp["Roughness"].default_value = 0.55


def text(body, x, y, size, coll, align="CENTER"):
    cu = bpy.data.curves.new(body, "FONT")
    cu.body = body; cu.size = size; cu.align_x = align; cu.align_y = "TOP"
    cu.materials.append(ink)
    ob = bpy.data.objects.new("Label." + body, cu)
    ob.location = (x, y, 0.02)
    coll.objects.link(ob)
    return ob


GAP, ROW_GAP, BLOCK_GAP, MAX_W = 6.0, 12.0, 16.0, 330.0


def footprint(ob):
    bb = [Vector(c) for c in ob.bound_box]  # local: the part lies flat, dial side up
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    return mn, mx


# each group is a block (heading + its parts in a row); blocks flow left to right and wrap
blocks = []
for g in GROUP_ORDER:
    members = [(ob, p) for ob, p in objs.values() if p["group"] == g]
    if not members: continue
    cells = []
    for ob, p in members:
        mn, mx = footprint(ob)
        cells.append((ob, p, mn, mx, max(mx.x - mn.x, 17.0), mx.y - mn.y))
    bw = sum(c[4] for c in cells) + GAP * (len(cells) - 1)
    bh = 7.0 + max(c[5] for c in cells) + 7.5
    blocks.append((g, cells, max(bw, 40.0), bh))
x = 0.0; y = 0.0; row_h = 0.0; extent = [0.0, 0.0]
for g, cells, bw, bh in blocks:
    if x > 0 and x + bw > MAX_W:
        y -= row_h + ROW_GAP; x = 0.0; row_h = 0.0
    gc = new_collection(GROUP_NAMES[g] + " (parts)", cw)
    text(GROUP_NAMES[g].upper(), x, y, 3.0, labels, "LEFT")
    cx_ = x
    for ob, p, mn, mx, w, h in cells:
        d = linked_copy(ob, gc)
        d.matrix_world = Matrix.Translation((cx_ + w / 2 - (mn.x + mx.x) / 2, y - 7.0 - mx.y, -mn.z))
        text(p["label"] + "\n" + p["id"], cx_ + w / 2, y - 7.0 - h - 1.6, 1.5, labels)
        cx_ += w + GAP
    x += bw + BLOCK_GAP
    row_h = max(row_h, bh)
    extent[0] = max(extent[0], x - BLOCK_GAP)
    extent[1] = min(extent[1], y - row_h)
# backdrop
me = bpy.data.meshes.new("Backdrop")
pad = 14
me.from_pydata([(-pad, pad, 0), (extent[0] + pad, pad, 0), (extent[0] + pad, extent[1] - pad, 0), (-pad, extent[1] - pad, 0)], [], [(3, 2, 1, 0)])
me.materials.append(paper)
bd = bpy.data.objects.new("Backdrop", me)
bd.location.z = -0.01
cmp_.collection.objects.link(bd)
cst = new_collection("Studio (components)", cmp_.collection)
cx, cy = extent[0] / 2, extent[1] / 2
span = max(extent[0], -extent[1]) + 2 * pad
softbox("Softbox.C.Key", cst, (cx - span * 0.5, cy + span * 0.3, span * 0.8), (cx, cy, 0), (span * 0.9, span * 0.6), 9, (1.0, 0.96, 0.9))
softbox("Softbox.C.Fill", cst, (cx + span * 0.7, cy - span * 0.2, span * 0.5), (cx, cy, 0), (span * 0.6, span * 0.9), 3.5, (0.9, 0.94, 1.0))
softbox("Softbox.C.Top", cst, (cx, cy, span * 1.2), (cx, cy, 0), (span * 0.8, span * 0.8), 2.5)
cmp_.camera = camera("Camera.Components", cst, (cx, cy, 800), (cx, cy, 0), ortho=max(extent[0], -extent[1]) + 2 * pad)  # ortho scale spans the longer image side
cmp_.camera.rotation_euler = (0, 0, 0)
aspect = (-extent[1] + 2 * pad) / (extent[0] + 2 * pad)
cmp_.render.resolution_x = 3000
cmp_.render.resolution_y = int(3000 * aspect)

# millimetre display units, set last: the glTF importer rescales by the scene unit scale
for s_ in (asm, exp, cmp_):
    s_.unit_settings.system = "METRIC"
    s_.unit_settings.scale_length = 0.001
    s_.unit_settings.length_unit = "MILLIMETERS"
d_ = objs["case_middle"][0].dimensions
print(f"[blend] case_middle dimensions {d_.x:.1f} x {d_.y:.1f} x {d_.z:.1f} mm; materials: {sorted(m.name for m in bpy.data.materials)}")
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
tris = sum(len(ob.data.loop_triangles) if ob.data.calc_loop_triangles() is None else 0 for ob, _ in objs.values())
print(f"[blend] {len(objs)} parts, {tris} triangles, {len(bpy.data.materials)} materials -> {OUT} ({os.path.getsize(OUT) / 1e6:.1f} MB)")

# ------------------------------------------------------------------------------ review renders
if "--norender" not in ARGS:
    os.makedirs(REVIEW, exist_ok=True)

    def render(scene, name, cam=None, hide=(), samples=64, scale=60):
        if cam: scene.camera = cam
        for c in bpy.data.collections:
            if c.name in ("Studio", "Studio.BridgeSide"):
                c.hide_render = c.name in hide
        scene.cycles.samples = samples
        scene.render.resolution_percentage = scale
        scene.render.filepath = os.path.join(REVIEW, f"blend_{name}.png" if CAL == "g01" else f"blend_g02_{name}.png")
        bpy.ops.render.render(scene=scene.name, write_still=True)
        print("[render]", scene.render.filepath)

    only = [a for a in ARGS if not a.startswith("--")]
    jobs = {
        "assembled_dial": lambda: render(asm, "assembled_dial", cam_dial, hide=("Studio.BridgeSide",)),
        "assembled_movement": lambda: render(asm, "assembled_movement", cam_move, hide=("Studio",)),
        "exploded": lambda: render(exp, "exploded"),
        "components": lambda: render(cmp_, "components", scale=100, samples=48),
    }
    if CAL == "g02":
        cam_cage = camera("Camera.Cage", st, (9.2 + 14, -8.6 - 30, -34), (9.2, -8.6, -2.4), lens=85)
        cam_cage.rotation_euler.rotate_axis("Z", math.pi)

        def cage_shot():
            hidden = [objs[k][0] for k in ("caseback", "caseback_crystal")]
            for o in hidden: o.hide_render = True
            render(asm, "cage", cam_cage, hide=("Studio",), samples=96, scale=75)
            for o in hidden: o.hide_render = False
            asm.camera = cam_dial
        jobs["cage"] = cage_shot
    for k, f in jobs.items():
        if not only or k in only:
            f()
