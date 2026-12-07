"""Gears group assembly + verification.

Imports every gears GLB at its arbor XY, phases it with the SPEC meshing formula from a
non-trivial driver angle, then checks:
  1. tooth phase on the imported meshes (catches export / Y-up / mirror errors)
  2. 2D tooth-interference sweep over one pitch for every meshing pair
  3. z-sliced radial envelopes: non-coaxial clearances, coaxial bore/journal fits,
     plate and bridge slabs (hole radii needed), keepOuts
and renders overview + mesh-point close-ups. Results -> blender/review/tmp/gears_assembly.json.
The intermediate setting wheel is placed at the proposed fix (8.4, 0); the sweep also reports
the spec position (7.8, 0) so the failure is on record.
"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gears_common import *
import numpy as np

reset()
FIX_XY = {"intermediateSetting": (8.4, 0.0)}
OUT = {}


def axy(arbor, fixed=True):
    if fixed and arbor in FIX_XY:
        return FIX_XY[arbor]
    return tuple(A[arbor]["xy"])


def mesh_theta(kA, kB, thA, pA, pB):
    alpha = math.atan2(pB[1] - pA[1], pB[0] - pA[0])
    return alpha + math.pi + math.pi / G[kB]["z"] - (thA - alpha) * G[kA]["z"] / G[kB]["z"]


# ------------------------------------------------------------------ kinematic chain
th = {}
th["drum"] = 0.37
th["center"] = mesh_theta("barrelTeeth", "centerPinion", th["drum"], axy("barrel"), axy("center"))
th["third"] = mesh_theta("centerWheel", "thirdPinion", th["center"], axy("center"), axy("third"))
th["fourth"] = mesh_theta("thirdWheel", "fourthPinion", th["third"], axy("third"), axy("fourth"))
th["escape"] = mesh_theta("fourthWheel", "escapePinion", th["fourth"], axy("fourth"), axy("escape"))
th["ratchet"] = 0.21
th["crown"] = mesh_theta("ratchetWheel", "crownWheel", th["ratchet"], axy("barrel"), axy("crownWheel"))
th["cannon"] = th["center"]
th["minute"] = mesh_theta("cannonPinion", "minuteWheel", th["cannon"], axy("center"), axy("minute"))
th["hour"] = mesh_theta("minutePinion", "hourWheel", th["minute"], axy("minute"), axy("center"))
th["inter"] = mesh_theta("minuteWheel", "intermediateSettingWheel", th["minute"], axy("minute"), axy("intermediateSetting"))
th["setting"] = mesh_theta("intermediateSettingWheel", "settingWheel", th["inter"], axy("intermediateSetting"), axy("setting"))

PARTS = {
    "barrel": ("barrel", th["drum"]), "barrel_lid": ("barrel", th["drum"]),
    "barrel_arbor": ("barrel", th["ratchet"]), "ratchet_wheel": ("barrel", th["ratchet"]),
    "center_wheel": ("center", th["center"]), "cannon_pinion": ("center", th["cannon"]),
    "hour_wheel": ("center", th["hour"]), "third_wheel": ("third", th["third"]),
    "fourth_wheel": ("fourth", th["fourth"]), "crown_wheel": ("crownWheel", th["crown"]),
    "minute_wheel": ("minute", th["minute"]),
    "intermediate_setting_wheel": ("intermediateSetting", th["inter"]),
    "setting_wheel": ("setting", th["setting"]),
}
PART_GEARS = {"barrel": ["barrelTeeth"], "center_wheel": ["centerPinion", "centerWheel"],
              "third_wheel": ["thirdPinion", "thirdWheel"], "fourth_wheel": ["fourthPinion", "fourthWheel"],
              "ratchet_wheel": ["ratchetWheel"], "crown_wheel": ["crownWheel"], "cannon_pinion": ["cannonPinion"],
              "minute_wheel": ["minuteWheel", "minutePinion"], "hour_wheel": ["hourWheel"],
              "intermediate_setting_wheel": ["intermediateSettingWheel"], "setting_wheel": ["settingWheel"],
              "escape_standin": ["escapePinion"]}
MESHES = [tuple(m) for m in SPEC["meshes"]]

# ------------------------------------------------------------------ import + phase check
objs, phase = {}, {}
for name, (arbor, t) in PARTS.items():
    new = [o for o in import_part(name) if o.type == "MESH"]
    assert len(new) == 1, (name, new)
    ob = new[0]
    V = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
    for k in PART_GEARS.get(name, []):
        z0, z1 = G[k]["zRange"]
        rt = tip_radius(k)
        sel = V[(V[:, 2] > z0 + 1e-3) & (V[:, 2] < z1 - 1e-3)]
        r = np.hypot(sel[:, 0], sel[:, 1])
        tipv = sel[r > rt - 0.003]
        ang = np.arctan2(tipv[:, 1], tipv[:, 0])
        pitch = 2 * math.pi / G[k]["z"]
        off = ang - np.round(ang / pitch) * pitch
        teeth = len(set(np.round(ang / pitch).astype(int) % G[k]["z"]))
        if OUTLINE.get(k, {}).get("kind") == "wolf":
            half = (WOLF["t"] * G[k]["m"] / 2) / (G[k]["z"] * G[k]["m"] / 2)
            expect = -WOLF["lean"] * half
        else:
            expect = 0.0
        phase[k] = {"part": name, "teethFound": teeth, "teethSpec": G[k]["z"], "tipR": round(float(r.max()), 4),
                    "tipRExpected": round(rt, 4), "apexOffsetDeg": round(math.degrees(float(np.median(off))), 3),
                    "expectedDeg": round(math.degrees(expect), 3),
                    "maxDevDeg": round(math.degrees(float(np.abs(off - expect).max())), 3),
                    "ok": bool(teeth == G[k]["z"] and abs(float(np.median(off)) - expect) < math.radians(0.3))}
    x, y = axy(arbor)
    ob.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(t, 4, "Z") @ ob.matrix_world
    objs[name] = ob
OUT["phase"] = phase

# escape pinion stand-in (escapement group owns the real one; not exported)
esc = gear("escape_standin", 7, 0.11, -2.8, -2.4, pinion=True, slot="steel_polished", chamfer=0.02)
ex, ey = axy("escape")
esc.matrix_world = Matrix.Translation((ex, ey, 0)) @ Matrix.Rotation(th["escape"], 4, "Z")
objs["escape_standin"] = esc
PARTS["escape_standin"] = ("escape", th["escape"])
bpy.context.view_layer.update()

# ------------------------------------------------------------------ 2D interference sweep
def seg_dist(P, S0, S1):
    d = S1 - S0
    L2 = np.maximum((d ** 2).sum(1), 1e-12)
    t = np.clip(((P[:, None, :] - S0[None]) * d[None]).sum(2) / L2[None], 0, 1)
    Q = S0[None] + t[..., None] * d[None]
    return np.sqrt(((P[:, None, :] - Q) ** 2).sum(2)).min(1)


def polar(outline):
    o = np.array(outline)
    a = np.unwrap(np.arctan2(o[:, 1], o[:, 0]))
    return o, a, np.hypot(o[:, 0], o[:, 1])


def inside(q, a, r):
    """q in local frame of a star-shaped outline (angles a non-decreasing, radii r)."""
    phi = np.arctan2(q[:, 1], q[:, 0])
    phi = a[0] + np.mod(phi - a[0], 2 * math.pi)
    R = np.interp(phi, a, r)
    return np.hypot(q[:, 0], q[:, 1]) < R


def rot(p, t):
    c, s = math.cos(t), math.sin(t)
    return p @ np.array([[c, s], [-s, c]])


def sweep(kA, kB, pA, pB, thA0, steps=90):
    oA, aA, rA = polar(outline_for(kA))
    oB, aB, rB = polar(outline_for(kB))
    pA, pB = np.array(pA), np.array(pB)
    alpha = math.atan2(*(pB - pA)[::-1])
    rpA = G[kA]["z"] * G[kA]["m"] / 2
    P = pA + rpA * np.array([math.cos(alpha), math.sin(alpha)])
    win = 4.5 * max(G[kA]["m"], G[kB]["m"])
    pen, clear = 0.0, 9.0
    for i in range(steps):
        tA = thA0 + i * (2 * math.pi / G[kA]["z"]) / steps
        tB = mesh_theta(kA, kB, tA, tuple(pA), tuple(pB))
        WA = rot(oA, tA) + pA
        WB = rot(oB, tB) + pB
        nA = np.where(np.hypot(*(WA - P).T) < win)[0]
        nB = np.where(np.hypot(*(WB - P).T) < win)[0]
        if len(nA) < 2 or len(nB) < 2:
            continue
        eA = np.array([j for j in nA if (j + 1) % len(oA) in set(nA)])
        eB = np.array([j for j in nB if (j + 1) % len(oB) in set(nB)])
        for W1, n1, Wo, e2, o2, a2, r2, t2, p2 in ((WA, nA, WB, eB, oB, aB, rB, tB, pB), (WB, nB, WA, eA, oA, aA, rA, tA, pA)):
            pts = W1[n1]
            ins = inside(rot(pts - p2, -t2), a2, r2)
            d = seg_dist(pts, Wo[e2], Wo[(e2 + 1) % len(o2)])
            if ins.any():
                pen = max(pen, float(d[ins].max()))
            if (~ins).any():
                clear = min(clear, float(d[~ins].min()))
    return {"maxPenetration": round(pen, 4), "minClearance": round(clear, 4), "ok": pen < 0.002}


MESH_ARBOR = {"barrelTeeth": "barrel", "centerPinion": "center", "centerWheel": "center", "thirdPinion": "third",
              "thirdWheel": "third", "fourthPinion": "fourth", "fourthWheel": "fourth", "escapePinion": "escape",
              "ratchetWheel": "barrel", "crownWheel": "crownWheel", "cannonPinion": "center", "minuteWheel": "minute",
              "minutePinion": "minute", "hourWheel": "center", "intermediateSettingWheel": "intermediateSetting",
              "settingWheel": "setting"}
ARB_TH = {"barrel": th["drum"], "center": th["center"], "third": th["third"], "fourth": th["fourth"],
          "escape": th["escape"], "crownWheel": th["crown"], "minute": th["minute"],
          "intermediateSetting": th["inter"], "setting": th["setting"]}
sw = {}
for kA, kB in MESHES:
    aA, aB = MESH_ARBOR[kA], MESH_ARBOR[kB]
    t0 = th["ratchet"] if kA == "ratchetWheel" else (th["cannon"] if kA == "cannonPinion" else ARB_TH[aA])
    sw[f"{kA}->{kB}"] = sweep(kA, kB, axy(aA), axy(aB), t0)
    if "intermediateSetting" in (aA, aB):
        d = math.dist(axy(aA, False), axy(aB, False))
        need = (G[kA]["z"] * G[kA]["m"] + G[kB]["z"] * G[kB]["m"]) / 2
        sw[f"{kA}->{kB}"]["atSpecXY"] = {"centreDistance": round(d, 4), "needed": need,
                                         "tipOverlapOrGap": round(tip_radius(kA) + tip_radius(kB) - d, 4)}
        # positive control for the sweep itself: the same pair at the spec XY must fail
        sw[f"{kA}->{kB}"]["sweepAtSpecXY"] = sweep(kA, kB, axy(aA, False), axy(aB, False), t0)
OUT["sweep"] = sw

# ------------------------------------------------------------------ z-sliced envelopes
Z0, DZ, NS = -4.8017, 0.01, 720
ZC = Z0 + (np.arange(NS) + 0.5) * DZ


def envelope(ob, c):
    me = ob.data
    me.calc_loop_triangles()
    M = ob.matrix_world
    V = np.array([M @ v.co for v in me.vertices])
    T = np.array([t.vertices[:] for t in me.loop_triangles])
    rel = V[:, :2] - np.array(c)
    R = np.hypot(rel[:, 0], rel[:, 1])
    tz, tr = V[T][:, :, 2], R[T]
    zmin, zmax, rmax, rmin = tz.min(1), tz.max(1), tr.max(1), tr.min(1)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    cen = rel[T].mean(1)
    inward = (n[:, 0] * cen[:, 0] + n[:, 1] * cen[:, 1]) < 0
    i0 = np.ceil((zmin - Z0) / DZ - 0.5).astype(int)
    i1 = np.floor((zmax - Z0) / DZ - 0.5).astype(int)
    keep = (zmax - zmin > 1e-6) & (i1 >= i0)
    i0, i1, rmax, rmin, inward = i0[keep], i1[keep], rmax[keep], rmin[keep], inward[keep]
    cnt = i1 - i0 + 1
    idx = np.repeat(i0, cnt) + (np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt))
    hi = np.full(NS, -1.0)
    lo = np.full(NS, 99.0)
    np.maximum.at(hi, idx, np.repeat(rmax, cnt))
    np.minimum.at(lo, idx, np.repeat(rmin, cnt))
    rr, inw = np.repeat(rmin, cnt), np.repeat(inward, cnt)
    bore = np.zeros(NS, bool)
    m = np.isclose(rr, lo[idx])
    bore[idx[m & inw]] = True
    lo = np.where(bore, lo, 0.0)
    present = hi >= 0
    return {"hi": hi, "lo": lo, "present": present}


ENV = {n: envelope(o, axy(PARTS[n][0])) for n, o in objs.items()}


def ranges(mask, val=None):
    out, i = [], 0
    while i < NS:
        if mask[i]:
            j = i
            while j + 1 < NS and mask[j + 1]:
                j += 1
            r = [round(float(ZC[i] - DZ / 2), 3), round(float(ZC[j] + DZ / 2), 3)]
            if val is not None:
                r.append(round(float(val[i:j + 1].max()), 4))
            out.append(r)
            i = j + 1
        else:
            i += 1
    return out


def mesh_pair(a, b):
    for ka in PART_GEARS.get(a, []):
        for kb in PART_GEARS.get(b, []):
            if (ka, kb) in MESHES or (kb, ka) in MESHES:
                return ka, kb
    return None


EXPECTED_COAX = {("barrel_arbor", "ratchet_wheel"): "square keyed fit (non-round, rotate together) and the ratchet screw threads onto the arbor stub"}
names = list(objs)
pairs = []
for i, a in enumerate(names):
    for b in names[i + 1:]:
        ca, cb = np.array(axy(PARTS[a][0])), np.array(axy(PARTS[b][0]))
        d = float(np.linalg.norm(ca - cb))
        Ea, Eb = ENV[a], ENV[b]
        both = Ea["present"] & Eb["present"]
        if d > 1e-3:
            depth = Ea["hi"] + Eb["hi"] - d
            mask = both & (depth > 1e-4)
            if not mask.any():
                continue
            rec = {"a": a, "b": b, "dist": round(d, 4), "overlaps": ranges(mask, np.where(mask, depth, 0))}
            mp = mesh_pair(a, b)
            if mp:
                ka, kb = mp
                zlo = max(G[ka]["zRange"][0], G[kb]["zRange"][0]) - 0.011
                zhi = min(G[ka]["zRange"][1], G[kb]["zRange"][1]) + 0.011
                allow = tip_radius(ka) + tip_radius(kb) - d + 0.005
                ok = all(zlo <= r0 and r1 <= zhi and dep <= allow for r0, r1, dep in rec["overlaps"])
                rec["status"] = "mesh (expected)" if ok else "COLLISION (beyond mesh zone)"
                rec["meshAllowance"] = round(allow, 4)
            else:
                rec["status"] = "COLLISION"
            pairs.append(rec)
        else:
            lo_ = np.maximum(Ea["lo"], Eb["lo"])
            hi_ = np.minimum(Ea["hi"], Eb["hi"])
            mask = both & (hi_ - lo_ > 1e-4)
            if not mask.any():
                continue
            rec = {"a": a, "b": b, "coaxial": True, "overlaps": ranges(mask, np.where(mask, hi_ - lo_, 0))}
            rec["status"] = ("by design: " + EXPECTED_COAX[(a, b)]) if (a, b) in EXPECTED_COAX else "COLLISION"
            pairs.append(rec)
OUT["pairs"] = pairs

# slabs: radius each part needs as a hole through the plate / bridges
slabs = {}
for n, E in ENV.items():
    for slab, (s0, s1) in (("plate", SPEC["zLevels"]["plate"]), ("bridges", SPEC["zLevels"]["bridges"])):
        m = E["present"] & (ZC > s0) & (ZC < s1)
        if m.any():
            slabs.setdefault(n, {})[slab] = {"xy": axy(PARTS[n][0]), "z": ranges(m), "holeR": round(float(E["hi"][m].max()), 4)}
OUT["slabs"] = slabs

# keepOuts
KO = SPEC["keepOut"]
ko = []
for n, E in ENV.items():
    c = np.array(axy(PARTS[n][0]))
    bs = KO["balanceSwing"]
    m = E["present"] & (ZC > bs["zRange"][0]) & (ZC < bs["zRange"][1])
    intr = E["hi"] + bs["r"] - np.linalg.norm(c - np.array(bs["center"]))
    mm = m & (intr > 0)
    if mm.any():
        ko.append({"part": n, "keepOut": "balanceSwing", "z": ranges(mm, np.where(mm, intr, 0))})
    bf = KO["balanceCockFoot"]
    intr = E["hi"] + bf["r"] - np.linalg.norm(c - np.array(bf["center"]))
    mm = E["present"] & (ZC < 0) & (intr > 0)
    if mm.any():
        ko.append({"part": n, "keepOut": "balanceCockFoot", "z": ranges(mm, np.where(mm, intr, 0))})
    sc = KO["stemCorridor"]
    q = np.array([min(max(c[0], sc["x"][0]), sc["x"][1]), min(max(c[1], sc["y"][0]), sc["y"][1])])
    dq = np.linalg.norm(c - q)
    mm = E["present"] & (ZC > sc["z"][0]) & (ZC < sc["z"][1]) & (E["hi"] > dq)
    if mm.any():
        ko.append({"part": n, "keepOut": "stemCorridor", "z": ranges(mm, np.where(mm, E["hi"] - dq, 0))})
OUT["keepOuts"] = ko
OUT["theta"] = {k: round(v, 5) for k, v in th.items()}
OUT["bbox"] = {n: {"min": [round(float(min((o.matrix_world @ Vector(c))[i] for c in o.bound_box)), 4) for i in range(3)],
                   "max": [round(float(max((o.matrix_world @ Vector(c))[i] for c in o.bound_box)), 4) for i in range(3)]}
               for n, o in objs.items()}
OUT["tris"] = {n: tri_count(o) for n, o in objs.items()}

os.makedirs(os.path.join(REVIEW_DIR, "tmp"), exist_ok=True)
json.dump(OUT, open(os.path.join(REVIEW_DIR, "tmp", "gears_assembly.json"), "w"), indent=1)
print("[phase]", all(p["ok"] for p in phase.values()), {k: (v["apexOffsetDeg"], v["expectedDeg"], v["teethFound"]) for k, v in phase.items() if not v["ok"]})
for k, v in sw.items():
    print("[sweep]", k, v)
for p in pairs:
    print("[pair]", p)
for k, v in slabs.items():
    print("[slab]", k, v)
for k in ko:
    print("[keepout]", k)

# ------------------------------------------------------------------ renders
if os.environ.get("GEARS_NO_RENDER"):
    sys.exit(0)
ALL = list(objs.values())


def show(only=None):
    for n, o in objs.items():
        o.hide_render = only is not None and n not in only


SZ = int(os.environ.get("GEARS_SIZE", "1100"))
ONLY_MOTION = os.environ.get("GEARS_RENDER") == "motion"
show()
if not ONLY_MOTION:
    review("gears_assembly", target=ALL, views=("top", "bottom", "three_quarter", "three_quarter_back"), size=SZ, samples=64)
show([n for n in objs if n not in ("ratchet_wheel", "crown_wheel")])
if not ONLY_MOTION:
    review("gears_assembly_train", target=ALL, views=("bottom", (0.35, -0.9, -0.75)), size=SZ, samples=64)
mw = ["cannon_pinion", "minute_wheel", "hour_wheel", "intermediate_setting_wheel", "setting_wheel", "center_wheel"]
show(mw)
review("gears_assembly_motion", target=[objs[n] for n in mw[:-1]], views=((0.3, -0.8, 0.9),), size=SZ, samples=64)

CLOSE = [("barrelTeeth", "centerPinion", "barrel", "center_wheel", +1),
         ("centerWheel", "thirdPinion", "center_wheel", "third_wheel", -1),
         ("thirdWheel", "fourthPinion", "third_wheel", "fourth_wheel", -1),
         ("fourthWheel", "escapePinion", "fourth_wheel", "escape_standin", -1),
         ("ratchetWheel", "crownWheel", "ratchet_wheel", "crown_wheel", -1),
         ("cannonPinion", "minuteWheel", "cannon_pinion", "minute_wheel", +1),
         ("minutePinion", "hourWheel", "minute_wheel", "hour_wheel", +1),
         ("minuteWheel", "intermediateSettingWheel", "minute_wheel", "intermediate_setting_wheel", +1),
         ("intermediateSettingWheel", "settingWheel", "intermediate_setting_wheel", "setting_wheel", +1)]
for kA, kB, pa, pb, side in CLOSE:
    if ONLY_MOTION and side < 0 or ONLY_MOTION and kA == "barrelTeeth":
        continue
    show([pa, pb] + (["barrel_arbor"] if pa == "ratchet_wheel" else []))
    A_, B_ = np.array(axy(MESH_ARBOR[kA])), np.array(axy(MESH_ARBOR[kB]))
    al = math.atan2(*(B_ - A_)[::-1])
    P = A_ + (G[kA]["z"] * G[kA]["m"] / 2) * np.array([math.cos(al), math.sin(al)])
    zm = (max(G[kA]["zRange"][0], G[kB]["zRange"][0]) + min(G[kA]["zRange"][1], G[kB]["zRange"][1])) / 2
    span = 9 * max(G[kA]["m"], G[kB]["m"])
    d = (-math.sin(al) * 0.45, math.cos(al) * 0.45, side * 1.0)
    close_up(f"gears_mesh_{kA}_{kB}", (float(P[0]), float(P[1]), zm), span, views=(d,), size=800, samples=48)
show()
