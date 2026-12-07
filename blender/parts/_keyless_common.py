"""Shared helpers + layout for the keyless works (stem, crown, winding/sliding pinion,
setting lever, yoke, yoke spring).  All parts are authored in full movement coordinates
in the WIND state.  The layout below is the single source for every keyless script and is
also published to spec/meta/keyless.json by write_meta().
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from watchlib import *          # noqa: F401,F403  (bpy, bmesh, Vector, Matrix, SPEC, ...)
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

SZ = SPEC["arbors"]["stem"]["z"]            # -2.6, stem axis height
PULL = SPEC["stem"]["crownPull"]            # 0.8
WPX = SPEC["stem"]["windingPinionX"]        # 17.4624
TMP = os.path.join(REVIEW_DIR, "tmp")

# ----------------------------------------------------------------------------- stem budget (wind state, world x)
STEM = dict(
    x0=10.4, pilot_r=0.25, pilot_end=11.65,       # pilot runs in the plate bore
    collar_r=0.5, g0=11.90, g1=12.30, groove_r=0.22,   # groove for the setting-lever pin
    sq0=12.62, sq1=15.75, sq_half=0.33,           # square for the sliding pinion
    round_r=0.5,                                   # bearing for the winding pinion: sq1 .. thread
    neck0=21.20, th0=21.30, th1=23.45, end=23.50,  # thread M0.9 x 0.2, ends inside the crown
    th_major=0.45, th_minor=0.345, th_pitch=0.2,
)
# sliding pinion (wind state x).  Its square bore covers only sp.sq0..sp.sq1, the rest is a
# round counterbore, because the pinion moves 1.6 mm relative to the stem.
SP = dict(x0=14.3, face=14.6, gr0=15.05, gr1=15.5, br=16.55, x1=16.8, r=1.28, groove_r=0.85,
          sq0=14.36, sq1=15.6, crown_n=14, crown_r=(0.80, 1.28), bore_r=0.52)
# Breguet coupling: mating surface S(theta) in [BR_LO, BR_HI]
BR_N, BR_LO, BR_HI, BR_R = 12, 16.55, 16.80, (0.60, 1.15)
# winding pinion (fixed in x)
WP = dict(n=14, m=0.2, add=0.19, ded=0.30, t=0.27, x_teeth=(17.0, 17.98), bore=0.51, x1=18.15)
# crown
CROWN = dict(x0=22.0, x1=25.6, R=3.2, flutes=30, depth=0.20)

# lever plane (setting lever, yoke, yoke spring lie flat in it, at stem-axis height)
LZ = (-2.75, -2.45)
STUD_Z = (-2.95, -0.15)       # pivot studs: domed head on the bridge side ... foot in the plate
PLATE_FACE = -1.0
STUD_FOOT_R, STUD_FOOT_Z = 0.21, -0.15

# ----------------------------------------------------------------------------- lever layout
def rot2(p, c, deg):
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))


def d2(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


PIN = (round((STEM["g0"] + STEM["g1"]) / 2, 4), 0.43)     # setting-lever pin centre (wind)
PIN_R = 0.14
PS = (PIN[0] + PULL / 2, 2.6)                              # setting-lever pivot (symmetric arc)
ANG_S = 2 * math.degrees(math.atan2(PULL / 2, PS[1] - PIN[1]))      # +CCW seen from the dial
FORK = (round((SP["gr0"] + SP["gr1"]) / 2, 4), 1.08)       # yoke tongue tip-circle centre (wind)
FORK_R = 0.15
PY = (FORK[0] - PULL / 2, 3.6)                             # yoke pivot
ANG_Y = -2 * math.degrees(math.atan2(PULL / 2, PY[1] - FORK[1]))


def _solve_knobs():
    """Setting-lever beak knob A (radius r1) pushes yoke knob B (radius r2).  Choose them so
    the centre distance stays r1+r2 through the whole stroke (rolling about the pitch point)."""
    L = d2(PS, PY)
    u = ((PY[0] - PS[0]) / L, (PY[1] - PS[1]) / L)
    k = L * abs(ANG_Y) / (ANG_S + abs(ANG_Y))
    C = (PS[0] + u[0] * k, PS[1] + u[1] * k)
    n = (-u[1], u[0])
    best = None
    r1, r2 = 0.36, 0.32
    for sh in [i * 0.025 for i in range(-12, 13)]:
        for sn in [i * 0.025 for i in range(-10, 11)]:
            Cc = (C[0] + u[0] * sh + n[0] * sn, C[1] + u[1] * sh + n[1] * sn)
            A = (Cc[0] - n[0] * r1, Cc[1] - n[1] * r1)
            B = (Cc[0] + n[0] * r2, Cc[1] + n[1] * r2)
            errs = [d2(rot2(A, PS, ANG_S * f), rot2(B, PY, ANG_Y * f)) - (r1 + r2) for f in [i / 20 for i in range(21)]]
            m = max(errs) - min(errs) + 0.2 * abs(sh) * 0.01
            if best is None or m < best[0]:
                best = (m, A, B, errs)
    _, A, B, errs = best
    gap = 0.008 - min(errs)          # smallest gap in the stroke = 0.008 mm
    return A, r1, B, r2 - gap, [e + gap for e in errs]


KNOB_A, KNOB_A_R, KNOB_B, KNOB_B_R, KNOB_GAPS = _solve_knobs()

# yoke spring: screw at SPRING_S, tip knob presses down on the yoke knob B
SPRING_S = (10.35, 3.55)
SPRING_TIP_R = 0.12
SPRING_TIP_ANG = math.radians(140.0)          # tip sits upper-left of the knob, presses down-right


def _spring_tip(gap):
    dd = KNOB_B_R + SPRING_TIP_R + gap
    return (KNOB_B[0] + dd * math.cos(SPRING_TIP_ANG), KNOB_B[1] + dd * math.sin(SPRING_TIP_ANG))


def _solve_spring_for(tip, gap):
    """Smallest CCW rotation of the spring about its screw that puts the tip knob back on top
    of the yoke knob (moved to its SET position) with the same gap."""
    Bs = rot2(KNOB_B, PY, ANG_Y)
    want = KNOB_B_R + SPRING_TIP_R + gap
    g = 0.0
    while g < 30.0:
        p = rot2(tip, SPRING_S, g)
        if p[1] > Bs[1] and d2(p, Bs) >= want:
            return g
        g += 0.002
    raise RuntimeError("spring solve failed")


def _solve_spring():
    """End gap such that the tip-to-knob gap never drops below 0.004 mm while the runtime
    interpolates the yoke and the spring rotations linearly."""
    gap = 0.004
    while True:
        tip = _spring_tip(gap)
        ang = _solve_spring_for(tip, gap)
        m = min(d2(rot2(tip, SPRING_S, ang * f), rot2(KNOB_B, PY, ANG_Y * f / 1.0)) - KNOB_B_R - SPRING_TIP_R
                for f in [i / 40 for i in range(41)])
        if m >= 0.004:
            return tip, ang, gap, m
        gap += 0.001


SPRING_TIP, ANG_SPRING, SPRING_END_GAP, SPRING_MIN_GAP = _solve_spring()
FS = [i / 20 for i in range(21)]


def _unit(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    return dx / L, dy / L


def _pocket(own_c, own_r, other_path, other_r, margin=0.004, push=0.0):
    """Concave circle that lets a mating knob (moving along other_path in the own part's frame)
    leave the own knob without the outline crossing it: centred on the knob's most-downstream
    (largest CCW angle round own_c) position, pushed outward by `push`."""
    ref = math.atan2(other_path[len(other_path) // 2][1] - own_c[1], other_path[len(other_path) // 2][0] - own_c[0])
    def ang(p):
        a = math.atan2(p[1] - own_c[1], p[0] - own_c[0]) - ref
        return (a + math.pi) % (2 * math.pi) - math.pi
    p = max(other_path, key=ang)
    u = _unit(own_c, p)
    return (p[0] + u[0] * push, p[1] + u[1] * push, -(other_r + margin))


def setting_lever_circles():
    v = _unit(PIN, PS)
    rn = (v[1], -v[0])
    w = PIN_R
    along = lambda s, off: (PIN[0] + v[0] * s + rn[0] * off, PIN[1] + v[1] * s + rn[1] * off)
    ax, ay = KNOB_A
    # the yoke knob B as seen from the setting lever through the stroke
    Bpath = [rot2(rot2(KNOB_B, PY, ANG_Y * f), PS, -ANG_S * f) for f in FS]
    waist = ((PS[0] + ax) / 2 + 0.05, (PS[1] + ay) / 2 - 0.62)
    return [
        (PIN[0], PIN[1], w),                                    # pin end of the tongue
        (*along(0.62, w + 0.22), -0.22),                        # right fillet: tongue parallel up to here
        (waist[0], waist[1], -0.30),                            # waist under the beak arm
        (ax, ay, KNOB_A_R),                                     # beak knob (pushes the yoke)
        _pocket(KNOB_A, KNOB_A_R, Bpath, KNOB_B_R),             # room for the yoke knob
        (PS[0], PS[1], 0.62),                                   # pivot boss
        (PS[0] - 0.95, PS[1] + 0.05, 0.26),                     # tail
        (*along(0.95, -(w + 0.55)), -0.55),                     # long left fillet down to the tongue
    ]


def yoke_circles():
    v = _unit(FORK, PY)
    rn = (v[1], -v[0])
    w = FORK_R
    along = lambda s, off: (FORK[0] + v[0] * s + rn[0] * off, FORK[1] + v[1] * s + rn[1] * off)
    bx, by = KNOB_B
    Apath = [rot2(rot2(KNOB_A, PS, ANG_S * f), PY, -ANG_Y * f) for f in FS]
    return [
        (FORK[0], FORK[1], w),                                  # fork tip (in the pinion groove)
        (*along(0.62, w + 0.28), -0.28),                        # right fillet: tongue parallel up to here
        (PY[0] + 0.55, PY[1] - 0.25, 0.22),                     # heel behind the boss
        (PY[0], PY[1], 0.62),                                   # pivot boss
        (bx, by, KNOB_B_R),                                     # knob
        _pocket(KNOB_B, KNOB_B_R, Apath, KNOB_A_R),             # room for the setting-lever beak
        ((PY[0] + bx) / 2 + 0.05, by - 0.95, -0.40),            # throat under the nose arm
        (*along(0.70, -(w + 0.30)), -0.30),                     # left fillet down to the tongue
    ]


SPRING_PAD, SPRING_HW = 0.48, 0.075


def spring_circles():
    T, HW, PAD = SPRING_TIP, SPRING_HW, SPRING_PAD
    R0 = (SPRING_S[0] + 0.05, SPRING_S[1] - (PAD - HW + 0.035))
    Rb = 9.0
    mx, my = (R0[0] + T[0]) / 2, (R0[1] + T[1]) / 2
    dx, dy = T[0] - R0[0], T[1] - R0[1]
    L = math.hypot(dx, dy)
    px, py = -dy / L, dx / L
    hgt = math.sqrt(Rb * Rb - (L / 2) ** 2)
    Cb = (mx - px * hgt, my - py * hgt)
    Rt = math.hypot(T[0] - Cb[0], T[1] - Cb[1])
    R_up = Rt - 0.06 + HW
    RHO = 0.35
    # root fillet: circle tangent to the upper edge and the foot
    r1, r2 = R_up + RHO + 0.002, PAD + RHO + 0.002
    ddx, ddy = SPRING_S[0] - Cb[0], SPRING_S[1] - Cb[1]
    d = math.hypot(ddx, ddy)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(r1 * r1 - a * a, 0.0))
    qx, qy = Cb[0] + a * ddx / d, Cb[1] + a * ddy / d
    F = max(((qx + h * ddy / d, qy - h * ddx / d), (qx - h * ddy / d, qy + h * ddx / d)), key=lambda p: p[0])
    return [
        (SPRING_S[0], SPRING_S[1], PAD),                 # foot
        (Cb[0], Cb[1], -(Rt - 0.06 - HW)),               # lower edge of the blade (concave)
        (T[0], T[1], SPRING_TIP_R),                      # tip knob
        (Cb[0], Cb[1], R_up),                            # upper edge (convex)
        (F[0], F[1], -RHO),                              # root fillet back into the foot
    ]


def _seg_pt(p, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def poly_dist(P, Q, exclude=None, ex_r=0.0):
    """Min distance between two closed polygons (vertex-to-edge both ways); vertices within ex_r
    of `exclude` are ignored (a designed contact).  Negative if a vertex lies inside the other."""
    def inside(p, poly):
        c = False
        n = len(poly)
        for i in range(n):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
            if (y1 > p[1]) != (y2 > p[1]) and p[0] < x1 + (p[1] - y1) * (x2 - x1) / (y2 - y1):
                c = not c
        return c
    best = 1e9
    for A, B in ((P, Q), (Q, P)):
        n = len(B)
        for p in A:
            if exclude is not None and math.hypot(p[0] - exclude[0], p[1] - exclude[1]) < ex_r:
                continue
            d = min(_seg_pt(p, B[i], B[(i + 1) % n]) for i in range(n))
            if inside(p, B):
                d = -d
            best = min(best, d)
    return best


def rot_poly(P, c, deg):
    return [rot2(p, c, deg) for p in P]

# ----------------------------------------------------------------------------- state transforms
TRANSFORMS = {
    "stem":          dict(translate=[PULL, 0, 0], pivot=[0, 0, SZ], axis="x", angleDeg=0.0),
    "crown":         dict(translate=[PULL, 0, 0], pivot=[0, 0, SZ], axis="x", angleDeg=0.0),
    "winding_pinion": dict(translate=[0, 0, 0], pivot=[0, 0, SZ], axis="x", angleDeg=0.0),
    "sliding_pinion": dict(translate=[-PULL, 0, 0], pivot=[0, 0, SZ], axis="x", angleDeg=0.0),
    "setting_lever": dict(translate=[0, 0, 0], pivot=[PS[0], PS[1], 0], axis="z", angleDeg=round(ANG_S, 4)),
    "yoke":          dict(translate=[0, 0, 0], pivot=[PY[0], PY[1], 0], axis="z", angleDeg=round(ANG_Y, 4)),
    "yoke_spring":   dict(translate=[0, 0, 0], pivot=[SPRING_S[0], SPRING_S[1], 0], axis="z", angleDeg=round(ANG_SPRING, 4)),
}


def state_matrix(part, f=1.0):
    """World matrix taking the authored (wind) part to fraction f of the way to SET."""
    t = TRANSFORMS[part]
    T = Matrix.Translation(Vector(t["translate"]) * f)
    if t["angleDeg"]:
        p = Vector(t["pivot"])
        R = Matrix.Rotation(math.radians(t["angleDeg"] * f), 4, t["axis"].upper())
        return T @ Matrix.Translation(p) @ R @ Matrix.Translation(-p)
    return T


def spin_matrix(deg):
    """Spin about the stem line y=0, z=SZ (positive = right-handed about +X)."""
    p = Vector((0, 0, SZ))
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation(-p)


def write_meta():
    meta = {
        "note": ("Keyless works. Every part is authored in movement coordinates in the WIND state. "
                 "SET = apply translate, then rotate angleDeg about the line through pivot parallel to axis "
                 "(right-handed, movement frame; z rotations are as seen from the dial). Interpolate linearly "
                 "between wind (0) and set (1). Stem-axis parts (stem, crown, winding_pinion, sliding_pinion) "
                 "additionally spin about the line y=0, z=%.1f (axis +X)." % SZ),
        "states": ["wind", "set"],
        "wind": {k: dict(translate=[0, 0, 0], pivot=v["pivot"], axis=v["axis"], angleDeg=0.0) for k, v in TRANSFORMS.items()},
        "set": TRANSFORMS,
        "stemAxis": {"point": [0, 0, SZ], "dir": [1, 0, 0]},
        "spin": {
            "convention": "spin angle psi about +X (right-handed: +Y turns toward +Z). Crown, stem and sliding pinion share psi. "
                          "Winding = psi decreasing (crown turned clockwise seen from the crown end).",
            "windingPinion": {"teeth": WP["n"], "pitchRadius": WP["n"] * WP["m"] / 2, "module": WP["m"],
                              "phase": "at spin 0 teeth are centred on +Y and -Y; tooth spaces face -Z (toward the crown wheel) and +Z",
                              "crownWheelAngle": "theta_crownWheel = (14/52) * psi_windingPinion  (crown wheel tooth on +X meets the pinion's -Z space at 0/0)",
                              "drive": "turns with the stem only while psi decreases in the wind state (Breguet ratchet); otherwise stays put"},
            "slidingPinion": {"crownTeeth": SP["crown_n"], "crownPitchRadius": 1.05,
                              "phase": "at spin 0 crown teeth are centred on +Y and -Y; spaces face +Z (toward the setting wheel)",
                              "settingWheelAngle": "set state only: theta_settingWheel = -(14/20) * psi  (setting-wheel tooth on +X meets the +Z space at 0/0)",
                              "breguetTeeth": BR_N},
            "breguet": {"teeth": BR_N, "phase": "at spin 0 sliding- and winding-pinion Breguet teeth interlock; the vertical "
                                                "(driving) walls sit at angles k*30 deg from +Y",
                        "drivesWhen": "psi decreasing"},
        },
        "clutch": {
            "enterSet": "the sliding pinion meets the setting wheel at arbitrary phase: on reaching set, snap the stem spin psi "
                        "to the nearest value where theta_settingWheel = -(14/20) psi holds for the setting wheel's current angle "
                        "(the setting wheel is also driven by the motion works)",
            "enterWind": "on returning to wind, snap psi to the nearest Breguet interlock, psi = k * 30 deg relative to the winding pinion",
            "backWindSlip": "in wind, turning the crown with psi increasing makes the sliding pinion ride up the Breguet ramps: "
                            "translate it by -%.2f * frac(rel/30deg) in x (sawtooth, %.2f mm lift per tooth) and let the yoke follow "
                            "(rotate about its pivot by -%.2f deg per mm of lift) and the yoke spring follow the yoke (rotate by +%.3f deg per mm), or the yoke knob pierces the spring tip; the winding pinion stays put" % (
                                BR_HI - BR_LO, BR_HI - BR_LO, abs(ANG_Y) / PULL, ANG_SPRING / PULL),
        },
        "pivots": {"settingLever": [round(PS[0], 4), round(PS[1], 4)], "yoke": [round(PY[0], 4), round(PY[1], 4)],
                   "yokeSpringScrew": list(SPRING_S)},
        "forNeighbours": {
            "leverEnvelope": "setting lever, yoke and yoke spring lie flat at z %.2f..%.2f within x 9.87..15.65, y 0.29..4.22 (both states); "
                             "screw/stud heads to z -2.99; each pivot has a steel seat pillar r 0.40 from the lever down to the plate face "
                             "(z -1.0) and a foot r %.2f into the mainplate stud hole to z %.2f" % (LZ[0], LZ[1], STUD_FOOT_R, STUD_FOOT_Z),
            "settingLeverPin": "pin r %.2f at (%.2f, %.2f) wind -> (%.2f, %.2f) set, z %.2f..%.2f, in the stem groove (x %.2f..%.2f wind)" % (
                PIN_R, PIN[0], PIN[1], PIN[0] + PULL, PIN[1], LZ[0] - 0.05, LZ[1] + 0.05, STEM["g0"], STEM["g1"]),
            "windingPinionSweep": "r 1.59 about the stem axis, x 16.556..18.15: z -4.19..-1.01, |y| <= 1.59 (the plate face at -1.0 clears by 0.01)",
            "slidingPinionSweep": "r 1.28, x 14.3..16.8 wind / 13.5..16.0 set",
            "stemSweep": "r 0.5 (pilot r 0.25), x 10.4..23.5 wind / 11.2..24.3 set; thread M0.9x0.2 x 21.3..23.5 screwed into the crown",
            "crown": "x 22.0..25.6 wind (26.4 set), r 3.2; case-side recess r 1.42 x 0.6 deep for the case tube; pipe r 0.80",
        },
        "leverPlaneZ": list(LZ),
        "studZ": list(STUD_Z),
        "stemProfile": STEM,
    }
    os.makedirs(os.path.join(ROOT, "spec", "meta"), exist_ok=True)
    json.dump(meta, open(os.path.join(ROOT, "spec", "meta", "keyless.json"), "w"), indent=1)


# ----------------------------------------------------------------------------- geometry helpers
M_STEM = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, SZ), (0, 0, 0, 1)))


def to_stem(ob):
    """Map a part built about local Z (outline in XY) onto the stem axis:
    local (u, v, w) -> world (w, u, v + SZ).  Local +X becomes world +Y."""
    ob.data.transform(M_STEM)
    ob.data.update()
    return ob


def revolve_x(name, profile, seg=64, thetas=None, mod=None, slot="steel_polished", closed=True):
    """Revolve a closed (x, r) profile about the stem axis.  theta = 0 is +Y, 90 deg is +Z.
    mod(i, x, r, theta) -> (x, r) lets a profile point vary with angle (knurls, threads, face teeth).
    closed=False revolves an open profile (a surface strip)."""
    th = thetas if thetas is not None else [2 * math.pi * i / seg for i in range(seg)]
    n = len(th)
    bm = bmesh.new()
    rings = []
    for i, (x, r) in enumerate(profile):
        if r <= 1e-6:
            rings.append([bm.verts.new((x, 0, SZ))])
            continue
        ring = []
        for t in th:
            xx, rr = mod(i, x, r, t) if mod else (x, r)
            ring.append(bm.verts.new((xx, rr * math.cos(t), SZ + rr * math.sin(t))))
        rings.append(ring)
    for j in range(len(rings) if closed else len(rings) - 1):
        a, b = rings[j], rings[(j + 1) % len(rings)]
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(n):
            i2 = (i + 1) % n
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


def face_teeth(name, r_in, r_out, x_base, surf, thetas, slot="steel_polished"):
    """Ring of axial (face) teeth: an annulus r_in..r_out whose free face lies at x = surf(theta)
    and whose other face is x_base (buried in the parent body)."""
    prof = [(x_base, r_in), (x_base, r_out), (None, r_out), (None, r_in)]
    def mod(i, x, r, t):
        return (surf(t), r) if x is None else (x, r)
    prof2 = [(x if x is not None else 0.0, r) for x, r in prof]
    tops = {2, 3}
    def mod2(i, x, r, t):
        return (surf(t), r) if i in tops else (x, r)
    return flat_walls(revolve_x(name, prof2, thetas=thetas, mod=mod2, slot=slot))


def flat_walls(ob):
    """Flat-shade the cylindrical walls of a face-tooth ring: they carry sliver triangles at the
    tooth walls that smooth shading turns into dark lines."""
    for p in ob.data.polygons:
        if abs(p.normal.x) < 0.5:
            p.use_smooth = False
    return ob


def breguet_surface(t, shift=0.0):
    """Mating surface of the Breguet coupling (x as a function of angle).  Ramps fall with
    theta; the vertical driving wall is at theta = 2*pi*k/N, so the sliding pinion drives the
    winding pinion when it turns with theta DECREASING (winding direction)."""
    P = 2 * math.pi / BR_N
    u = ((t + shift) / P) % 1.0
    top, wall = 0.06, 0.012
    if u < top:
        f = 1.0
    elif u < 1 - top - wall:
        f = 1.0 - (u - top) / (1 - 2 * top - wall)
    elif u < 1 - wall:
        f = 0.0
    else:
        f = (u - (1 - wall)) / wall
    return BR_LO + (BR_HI - BR_LO) * f


def breguet_thetas(per=10):
    P = 2 * math.pi / BR_N
    us = [0.0, 0.06] + [0.06 + (0.94 - 0.012 - 0.06) * k / per for k in range(1, per + 1)] + [1 - 0.012]
    out = []
    for k in range(BR_N):
        for u in us:
            out.append((k + u) * P)
    return out


def crown_teeth_thetas(n, per=4):
    P = 2 * math.pi / n
    fr = [-0.5, -0.30, -0.16, -0.08, 0.0, 0.08, 0.16, 0.30]
    return [(k + f) * P for k in range(n) for f in fr]


def crown_teeth_height(t, n):
    """0 in the space, 1 on the tooth top; teeth centred on theta = 2*pi*k/n (k=0 is +Y)."""
    P = 2 * math.pi / n
    f = abs(((t / P + 0.5) % 1.0) - 0.5)
    if f <= 0.16:
        return 1.0
    if f >= 0.30:
        return 0.0
    return 1.0 - (f - 0.16) / 0.14


def belt(circles, step=0.035):
    """Closed tangent-continuous outline round a chain of circles listed in CCW order.
    (cx, cy, r): r > 0 wraps the outside of the circle (convex), r < 0 is a concave fillet."""
    n = len(circles)
    tang = []
    for i in range(n):
        c1, c2 = circles[i], circles[(i + 1) % n]
        dx, dy = c2[0] - c1[0], c2[1] - c1[1]
        L = math.hypot(dx, dy)
        k = (c1[2] - c2[2]) / L
        assert abs(k) < 1, ("belt circles overlap", i, c1, c2)
        phi = math.atan2(dy, dx) - math.acos(k)
        tang.append(phi)
    pts = []
    for i in range(n):
        cx, cy, r = circles[i]
        a0, a1 = tang[i - 1], tang[i]
        if r > 0:
            d = (a1 - a0) % (2 * math.pi)
        else:
            d = -((a0 - a1) % (2 * math.pi))
        m = max(1, int(abs(d) * abs(r) / step) + 1)
        for k in range(m + 1):
            a = a0 + d * k / m
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if not pts or math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) > 1e-4:
                pts.append(p)
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-4:
        pts.pop()
    return pts


def two_tone(ob, flat="steel_brushed", edge="steel_polished", thresh=0.97):
    """Flats get the grained slot, flanks and chamfers the polished slot."""
    me = ob.data
    me.materials.clear()
    me.materials.append(mat(flat))
    me.materials.append(mat(edge))
    for p in me.polygons:
        p.material_index = 0 if abs(p.normal.z) > thresh else 1
    return ob


def stud(name, c, slot="steel_polished"):
    """Shouldered pivot stud, rotationally symmetric so it can ride with its lever: domed head on
    the bridge side, shank through the lever, a seat pillar down to the plate face (z -1.0) and a
    foot pressed into the mainplate's stud hole (r 0.22, to z -0.10)."""
    z0 = STUD_Z[0]
    prof = [(0, z0), (0.16, z0 + 0.004), (0.30, z0 + 0.03), (0.39, z0 + 0.08), (0.42, z0 + 0.13),
            (0.42, LZ[0] - 0.01), (0.27, LZ[0] - 0.01), (0.27, LZ[1] + 0.005),
            (0.40, LZ[1] + 0.005), (0.40, PLATE_FACE - 0.033), (0.37, PLATE_FACE - 0.003),
            (STUD_FOOT_R, PLATE_FACE - 0.003), (STUD_FOOT_R, STUD_FOOT_Z + 0.03), (STUD_FOOT_R - 0.03, STUD_FOOT_Z), (0, STUD_FOOT_Z)]
    ob = lathe(name, prof, seg=48, slot=slot, chamfer=0.0)
    ob.location.x, ob.location.y = c
    return apply(ob)


# ----------------------------------------------------------------------------- checks
def bvh(ob, M=None):
    me = ob.data
    M = (M or Matrix.Identity(4)) @ ob.matrix_world
    verts = [M @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    return BVHTree.FromPolygons(verts, polys, all_triangles=False), verts


def overlap(a, b, Ma=None, Mb=None):
    ta, _ = bvh(a, Ma)
    tb, _ = bvh(b, Mb)
    return len(ta.overlap(tb))


def overlap_where(a, b):
    """Bounding box of the polygon centres of a that intersect b (world)."""
    ta, va = bvh(a)
    tb, _ = bvh(b)
    pairs = ta.overlap(tb)
    if not pairs:
        return None
    pts = []
    for ia, _ in pairs:
        poly = a.data.polygons[ia]
        c = sum((va[i] for i in poly.vertices), Vector()) / len(poly.vertices)
        pts.append(c)
    return ([round(min(p[i] for p in pts), 3) for i in range(3)], [round(max(p[i] for p in pts), 3) for i in range(3)])


def min_dist(a, b, Ma=None, Mb=None, stride=1):
    """Smallest distance from a's vertices to b's surface (and vice versa)."""
    ta, va = bvh(a, Ma)
    tb, vb = bvh(b, Mb)
    best = 1e9
    for v in va[::stride]:
        r = tb.find_nearest(v)
        if r[0] is not None:
            best = min(best, r[3])
    for v in vb[::stride]:
        r = ta.find_nearest(v)
        if r[0] is not None:
            best = min(best, r[3])
    return best


def frame(lo, hi):
    """Invisible box used as a review() target to frame a close-up on a region."""
    me = bpy.data.meshes.new("frame")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("frame", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = [(a + b) / 2 for a, b in zip(lo, hi)]
    ob.scale = [max(b - a, 1e-3) for a, b in zip(lo, hi)]
    ob.hide_render = True
    bpy.context.view_layer.update()
    return [ob]


def log(*a):
    print("[keyless]", *a)
