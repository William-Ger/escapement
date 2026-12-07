"""Keyless group assembly: imports the seven GLBs (+ crown_wheel / setting_wheel if present),
applies the published wind->set transforms, checks clearances by numbers and renders
wind + set from the bridge side, the dial side and a three-quarter close-up, plus the mesh points."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _keyless_common import *

RENDER = "--no-render" not in sys.argv
write_meta()
reset()
PARTS = ["stem", "crown", "winding_pinion", "sliding_pinion", "setting_lever", "yoke", "yoke_spring"]
STEM_AXIS = {"stem", "crown", "winding_pinion", "sliding_pinion"}
obs, M0 = {}, {}


def grab(name, at=(0.0, 0.0)):
    new = import_part(name, at=at)
    mesh = [o for o in new if o.type == "MESH"][0]
    bpy.context.view_layer.update()
    return mesh


for p in PARTS:
    obs[p] = grab(p)
    M0[p] = obs[p].matrix_world.copy()

NB = {}
for nb, arbor in (("crown_wheel", "crownWheel"), ("setting_wheel", "setting")):
    if os.path.exists(os.path.join(PARTS_DIR, nb + ".glb")):
        NB[nb] = grab(nb, at=tuple(SPEC["arbors"][arbor]["xy"]))
        M0[nb] = NB[nb].matrix_world.copy()
STATIC = {}
for nb in ("mainplate", "barrel_bridge", "train_bridge", "barrel", "case_middle"):
    if os.path.exists(os.path.join(PARTS_DIR, nb + ".glb")):
        STATIC[nb] = grab(nb)
log("neighbours present:", list(NB), "static:", list(STATIC))
bpy.context.view_layer.update()


def zrot(nb, deg):
    c = Vector((*SPEC["arbors"]["crownWheel" if nb == "crown_wheel" else "setting"]["xy"], 0))
    return Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, "Z") @ Matrix.Translation(-c)


def pose(f, psi=0.0):
    """f: 0 wind .. 1 set.  psi: crown spin (deg about +X).  Neighbours are phased per keyless.json."""
    for p in PARTS:
        S = state_matrix(p, f)
        if p in STEM_AXIS and p != "winding_pinion":
            S = S @ spin_matrix(psi)
        if p == "winding_pinion" and f < 0.5:
            S = S @ spin_matrix(psi)                  # coupled through the Breguet teeth when winding
        obs[p].matrix_world = S @ M0[p]
    if "crown_wheel" in NB:
        NB["crown_wheel"].matrix_world = zrot("crown_wheel", (14 / 52) * (psi if f < 0.5 else 0.0)) @ M0["crown_wheel"]
    if "setting_wheel" in NB:
        NB["setting_wheel"].matrix_world = zrot("setting_wheel", -(14 / 20) * psi if f > 0.5 else 0.0) @ M0["setting_wheel"]
    bpy.context.view_layer.update()


def W(o):
    return Matrix.Identity(4)          # matrices are already in matrix_world


def numbers():
    # ----------------------------------------------------------------------------- numbers
    report = {}
    pairs = [(a, b) for i, a in enumerate(PARTS) for b in PARTS[i + 1:] if {a, b} != {"stem", "crown"}]
    for f in (0.0, 0.25, 0.5, 0.75, 1.0):
        pose(f)
        bad = [(a, b, overlap(obs[a], obs[b])) for a, b in pairs]
        bad = [x for x in bad if x[2]]
        report["overlap_f%.2f" % f] = bad
        log("state f=%.2f overlaps:" % f, bad or "none")

    checks = [("setting_lever", "stem"), ("yoke", "sliding_pinion"), ("setting_lever", "yoke"), ("yoke_spring", "yoke"),
              ("sliding_pinion", "winding_pinion"), ("stem", "winding_pinion"), ("stem", "sliding_pinion"),
              ("setting_lever", "sliding_pinion"), ("yoke_spring", "setting_lever")]
    for f in (0.0, 0.5, 1.0):
        pose(f)
        for a, b in checks:
            d = min_dist(obs[a], obs[b])
            report["dist_%s_%s_f%.1f" % (a, b, f)] = round(d, 4)
            log("f=%.1f  %-15s %-15s min dist %.4f" % (f, a, b, d))

    for f in (0.0, 0.5, 1.0):
        pose(f)
        for p in PARTS:
            for nb, o in STATIC.items():
                w = overlap_where(obs[p], o)
                if w:
                    log("f=%.1f STATIC OVERLAP %s x %s at %s" % (f, p, nb, w))
                report.setdefault("static_f%.1f" % f, []).append((p, nb, bool(w)))
    log("static neighbour sweep done")

    # published transforms move the engagement features by the right amounts
    pin_set = rot2(PIN, PS, ANG_S)
    fork_set = rot2(FORK, PY, ANG_Y)
    log("pin   wind %s -> set %s  dx %.4f (stem groove moves +%.1f)" % (PIN, tuple(round(c, 4) for c in pin_set), pin_set[0] - PIN[0], PULL))
    log("fork  wind %s -> set %s  dx %.4f (pinion groove moves -%.1f)" % (FORK, tuple(round(c, 4) for c in fork_set), fork_set[0] - FORK[0], PULL))

    # spin sweep: winding mesh (wind state) and setting mesh (set state)
    for f in (0.0, 1.0):
        hits = []
        for k in range(0, 53):
            psi = -k * 0.5
            pose(f, psi)
            for nb in NB:
                for p in ("winding_pinion", "sliding_pinion", "stem", "setting_lever", "yoke"):
                    n = overlap(obs[p], NB[nb])
                    if n:
                        hits.append((psi, p, nb, n))
            for a, b in pairs:
                if not ({a, b} & STEM_AXIS):
                    continue
                n = overlap(obs[a], obs[b])
                if n:
                    hits.append((psi, a, b, n))
        report["spin_hits_f%.0f" % f] = hits[:40]
        log("spin sweep f=%.0f: %d hits %s" % (f, len(hits), hits[:12]))
    for f in (0.0, 1.0):
        pose(f)
        for nb in NB:
            for p in ("winding_pinion", "sliding_pinion"):
                log("f=%.0f  %s - %s min dist %.4f" % (f, p, nb, min_dist(obs[p], NB[nb])))

    # keep-outs and envelope (vertex level, both states)
    ko = SPEC["keepOut"]
    bar = SPEC["arbors"]["barrel"]["xy"]
    for f in (0.0, 1.0):
        pose(f)
        for p in ("setting_lever", "yoke", "yoke_spring"):
            vs = [obs[p].matrix_world @ v.co for v in obs[p].data.vertices]
            lo = [round(min(v[i] for v in vs), 3) for i in range(3)]
            hi = [round(max(v[i] for v in vs), 3) for i in range(3)]
            dbar = min(math.hypot(v.x - bar[0], v.y - bar[1]) for v in vs if -2.7 <= v.z <= -1.1)
            dbal = min(math.hypot(v.x - ko["balanceSwing"]["center"][0], v.y - ko["balanceSwing"]["center"][1]) for v in vs)
            log("f=%.0f %-13s bbox %s .. %s  barrel-axis dist %.3f (>8.1)  balance-axis dist %.3f (>5.6)" % (f, p, lo, hi, dbar, dbal))
        for p in ("stem", "winding_pinion", "sliding_pinion"):
            vs = [obs[p].matrix_world @ v.co for v in obs[p].data.vertices]
            inside = [v for v in vs if v.x <= 18.3]
            log("f=%.0f %-14s x<=18.3: |y|max %.3f  z %.3f .. %.3f" % (
                f, p, max(abs(v.y) for v in inside), min(v.z for v in inside), max(v.z for v in inside)))

    json.dump(report, open(os.path.join(TMP, "keyless_assembly_report.json"), "w"), indent=1)



if "--render-only" not in sys.argv:
    numbers()

# ----------------------------------------------------------------------------- renders
def show(crown_wheel=True):
    for o in STATIC.values():
        o.hide_render = True
    if "crown_wheel" in NB:
        NB["crown_wheel"].hide_render = not crown_wheel


if RENDER:
    show(True)
    box = frame((9.6, -2.2, -4.5), (26.0, 4.6, -0.9))
    near = frame((10.2, -1.8, -4.2), (18.6, 4.5, -1.0))
    for f, tag in ((0.0, "wind"), (1.0, "set")):
        pose(f)
        show(False)
        review("keyless_asm_%s" % tag, target=box, views=("bottom", "top"), size=1100, margin=0.95)
        review("keyless_asm_%s_close" % tag, target=near, views=((0.55, -0.9, -1.0), (0.5, -1.0, 0.75)), size=1100, margin=0.9)
    show(True)
    pose(0.0, -6.0)
    review("keyless_mesh_winding", target=frame((16.3, -1.4, -4.6), (18.4, 1.4, -3.4)), views=((0.25, -1.0, -0.35), (-0.9, -0.6, -0.8)), size=1000, margin=0.9)
    review("keyless_breguet", target=frame((16.0, -1.4, -3.9), (17.4, 1.4, -1.3)), views=((0.1, -1.0, -0.25),), size=1000, margin=0.9)
    pose(1.0, -6.0)
    review("keyless_mesh_setting", target=frame((12.9, -1.5, -2.5), (14.4, 1.5, -1.1)), views=((0.2, -1.0, 0.35), (-0.4, -0.7, -0.9)), size=1000, margin=0.9)
    show(False)
    pose(0.0)
    review("keyless_levers_wind", target=frame((10.4, -0.2, -3.0), (16.0, 4.5, -2.4)), views=("bottom",), size=1100, margin=0.9)
    pose(1.0)
    review("keyless_levers_set", target=frame((10.4, -0.2, -3.0), (16.0, 4.5, -2.4)), views=("bottom",), size=1100, margin=0.9)
