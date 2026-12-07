"""Calibre G-02 (tourbillon): shared layout, kinematics and builders for the cage group.

Run every G-02 script with CALIBRE=g02:   CALIBRE=g02 blender/run.sh blender/parts/g02/<part>.py
(the scripts set it themselves if it is missing, before watchlib is imported).

Frames (spec/G02.md)
--------------------
* Movement frame: SPEC.md.
* Cage frame: origin on the cage axis (= G-01 balance arbor, CAGE_XY), axes parallel to the movement
  frame at cage angle 0. The in-cage escapement is the G-01 one scaled uniformly by 0.6 about the
  balance arbor: xy' = 0.6 (xy - B), z' = 0.6 z - 0.73 (fixed point z = -1.825), which puts the
  balance rim at -2.53..-2.23, the hairspring at -2.71 and the escape wheel plane at -1.75.

The LAYOUT half is pure python; the BUILD half needs bpy.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(PARTS))
os.environ.setdefault("CALIBRE", "g02")
assert os.environ["CALIBRE"].lower() == "g02", "G-02 scripts must run with CALIBRE=g02"
for p in (PARTS, os.path.dirname(PARTS)):
    if p not in sys.path:
        sys.path.insert(0, p)
import _escapement_common as EC          # noqa: E402  (full-size G-01 escapement design)

SPEC = json.load(open(os.path.join(ROOT, "spec", "movement.g02.json")))
CAGE = SPEC["cage"]
SC = CAGE["scale"]                       # 0.6
Z_FIX = -1.825                           # z fixed point of the scaling
CAGE_XY = tuple(SPEC["keepOut"]["cageSwing"]["center"])     # (9.2, -8.6) = G-01 balance arbor
FOURTH_XY = tuple(SPEC["arbors"]["fourth"]["xy"])
B = EC.B_XY


def zmap(z):
    return SC * z + (1 - SC) * Z_FIX     # = 0.6 z - 0.73


def to_cage(p):
    """G-01 movement XY (escapement) -> cage frame."""
    return ((p[0] - B[0]) * SC, (p[1] - B[1]) * SC)


def rot(p, a):
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def polar(r, deg, c=(0.0, 0.0)):
    return (c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg)))


E_C = to_cage(EC.E_XY)                   # escape arbor, cage frame
P_C = to_cage(EC.P_XY)                   # pallet arbor
assert math.dist(E_C, CAGE["escapeXY"]) < 2e-4 and math.dist(P_C, CAGE["palletXY"]) < 2e-4, (E_C, P_C)
ESC_DIR = math.degrees(math.atan2(E_C[1], E_C[0]))         # ~150.03: B -> P -> E line, cage frame

# ----------------------------------------------------------------------------- gears
G = SPEC["gears"]
M_CAGE = G["cageWheel"]["m"]             # 0.1103, 84 teeth, also the fourth wheel
M_FIX = G["fixedWheel"]["m"]             # 0.09929, fixed wheel 70 / escape pinion 7
WW_THICK = 1.38                          # wheel-on-wheel (84:84) tooth thickness in m (G-01 setting pairs)
Z_CAGE_PLATE = tuple(G["cageWheel"]["zRange"])          # (-1.50, -1.36)
Z_FIXED = tuple(G["fixedWheel"]["zRange"])              # (-1.24, -1.12)
Z_ESC_PINION = tuple(G["escapePinion"]["zRange"])       # (-1.30, -1.08)
Z_FOURTH = tuple(G["fourthWheel"]["zRange"])            # (-1.50, -1.36)


def pitch_r(z, m):
    return z * m / 2


def tip_r(z, m, pinion=False):
    return z * m / 2 + (0.95 if pinion else 1.30) * m


def root_r(z, m, pinion=False):
    return z * m / 2 - (1.65 if pinion else 1.55) * m


CAGE_TIP = tip_r(84, M_CAGE)             # 4.776
CAGE_ROOT = root_r(84, M_CAGE)           # 4.462
FIX_TIP = tip_r(70, M_FIX)               # 3.604
FIX_ROOT = root_r(70, M_FIX)
PIN_TIP = tip_r(7, M_FIX, True)          # 0.442
PIN_ROOT = root_r(7, M_FIX, True)

# ----------------------------------------------------------------------------- in-cage z levels (as built)
Z_WHEEL = tuple(zmap(z) for z in EC.Z_WHEEL)            # (-1.798, -1.702)
Z_PAL_COCK = tuple(zmap(z) for z in EC.Z_PALLET_BRIDGE)  # (-2.08, -1.90)
Z_RIM = tuple(zmap(z) for z in EC.Z_RIM)                # (-2.53, -2.23)
Z_HS = round(zmap(EC.HAIRSPRING["z"]), 4)               # -2.71
Z_BAR = tuple(CAGE["zLevels"]["upperBar"])              # (-3.30, -3.05)
Z_ESC_COCK = (-2.12, -1.96)
Z_TB = tuple(CAGE["zLevels"]["tourbillonBridge"])       # (-4.0, -3.5)
JEWEL_FACE_LO = Z_CAGE_PLATE[0]                          # -1.50: lower in-cage jewels flush with the plate's bridge face

# ----------------------------------------------------------------------------- cage frame layout
PILLAR_R = 4.12                          # pillar circle
PILLAR_ANG = (90.0, 210.0, 330.0)
PILLAR_SHAFT = 0.16
PILLAR_COLLAR = 0.24
PAD_R = 0.36                             # pads round the pillars (plate lobes, bar ends)
RIM_IN = 3.92                            # inner edge of the toothed rim
HUB_R = 0.95
SPOKE_ANG = (ESC_DIR - 120.0, ESC_DIR + 120.0)         # two plain spokes; the escapement platform is the third
SPOKE_W = 0.40
ESC_FOOT = polar(4.12, 180.0)            # escape cock foot on the rim
ESC_FOOT_R = 0.27
STUD_ANG = 330.0                         # hairspring stud: under the upper-bar arm to the 330 deg pillar
HAIRSPRING = dict(colletRadius=round(EC.HAIRSPRING["colletRadius"] * SC, 4),
                  outerRadius=round(EC.HAIRSPRING["outerRadius"] * SC, 4),
                  z=Z_HS, studAngleDeg=STUD_ANG, turns=EC.HAIRSPRING["turns"])
STUD_RC = HAIRSPRING["outerRadius"] + 0.10               # stud centre radius
PAL_FEET = [to_cage(f) for f in EC.pallet_bridge_feet_xy()]
PAL_FOOT_R = EC.FOOT_R * SC
BANK_PINS = [to_cage(p) for p in EC.banking_pins_xy()]
BANK_R = EC.BANK_R * SC
Z_BANK = (-1.45, zmap(-1.585))
CAGE_PIVOT_LO = dict(r=0.095, tip=-0.92, shoulder=-1.15, body_r=0.2, boss_r=0.32)
CAGE_PIVOT_HI = dict(r=0.10, tip=-3.62, shoulder=-3.44, body_r=0.22)


# ----------------------------------------------------------------------------- 2D outlines (cage frame)
import _structure_common as S2D          # noqa: E402  (pure-python belt / polygon helpers)

EPS = 1e-6
P_LOBE = 1.12                            # platform lobe round the pallet arbor (covers the pallet-cock feet)
RC = 0.16                                # window corner fillet
RIM_FILLET = 0.14                        # fillet where a pad meets the rim edge


def _line_circle(q, u, R):
    """Points t on the line q + t u (|u| = 1) with |q + t u| = R; returns the larger t first."""
    b = q[0] * u[0] + q[1] * u[1]
    c = q[0] ** 2 + q[1] ** 2 - R * R
    d = b * b - c
    assert d >= 0, ("no intersection", q, u, R)
    s = math.sqrt(d)
    return (-b + s, -b - s)


def _corner(along_dir, lat, rc, R, which, side):
    """Corner fillet circle (+1) in a window, tangent to a flank line parallel to direction along_dir at
    lateral offset lat (side +1 = CCW side of the line) and to the circle |x| = R.
    which='rim': inside the rim (|F| = R - rc); which='hub': outside the hub (|F| = R + rc)."""
    a = math.radians(along_dir)
    u = (math.cos(a), math.sin(a))
    n = (-u[1] * side, u[0] * side)
    q = (n[0] * (lat + rc), n[1] * (lat + rc))
    RR = R - rc + 1e-7 if which == "rim" else R + rc + 1e-7
    t = _line_circle(q, u, RR)[0]
    return (q[0] + u[0] * t, q[1] + u[1] * t, rc, +1)


def _rim_fillets(pad_c, pad_r, rf=RIM_FILLET, R=RIM_IN):
    """The two fillet circles (+1) joining the rim edge (|x| = R, window inside) to a pad (-1) at pad_c.
    Returned in CCW order (smaller polar angle first)."""
    d1, d2 = R - rf + 1e-7, pad_r + rf + 2e-7          # |F| and |F - pad_c|
    L = math.hypot(*pad_c)
    x = (d1 * d1 - d2 * d2 + L * L) / (2 * L)
    h = math.sqrt(max(0.0, d1 * d1 - x * x))
    ex = (pad_c[0] / L, pad_c[1] / L)
    ey = (-ex[1], ex[0])
    f1 = (ex[0] * x - ey[0] * h, ex[1] * x - ey[1] * h)
    f2 = (ex[0] * x + ey[0] * h, ex[1] * x + ey[1] * h)
    return (f1[0], f1[1], rf, +1), (f2[0], f2[1], rf, +1)


def _pads_between(a0, a1):
    """Pads (centre, r) whose angle lies in (a0, a1) going CCW, sorted by angle."""
    pads = [(polar(PILLAR_R, a), PAD_R) for a in PILLAR_ANG] + [(ESC_FOOT, ESC_FOOT_R + 0.10)]
    out = []
    for c, r in pads:
        a = math.degrees(math.atan2(c[1], c[0]))
        if (a - a0) % 360 < (a1 - a0) % 360:
            out.append(((a - a0) % 360, c, r))
    return [(c, r) for _, c, r in sorted(out)]


def _rim_run(a0, a1):
    """Belt circles along the rim from just after a0 to just before a1 (CCW), with pads."""
    cs = [(0.0, 0.0, RIM_IN, +1)]
    for c, r in _pads_between(a0, a1):
        f1, f2 = _rim_fillets(c, r)
        cs += [f1, (c[0], c[1], r, -1), f2, (0.0, 0.0, RIM_IN, +1)]
    return cs


def window_outlines():
    """The three windows of the cage's lower plate (cage frame, CCW). Spokes: plain ones at
    SPOKE_ANG, the escapement platform along ESC_DIR (hull of the hub and P_LOBE round the pallet
    arbor, narrowing to PLAT_RIM_HALF where it meets the rim at the escape arbor)."""
    PLAT_RIM_HALF = 0.50
    s_lo, s_hi = SPOKE_ANG[0] % 360, SPOKE_ANG[1] % 360       # ~30, ~270
    e = ESC_DIR % 360                                           # ~150
    hw = SPOKE_W / 2
    hub = (0.0, 0.0, HUB_R, -1)
    plob = (P_C[0], P_C[1], P_LOBE, -1)
    wins = []
    # W1: spoke s_lo -> platform
    w = [_corner(s_lo, hw, RC, RIM_IN, "rim", +1)] + _rim_run(s_lo, e) + [_corner(e, PLAT_RIM_HALF, RC, RIM_IN, "rim", -1), plob, hub,
                                                                          _corner(s_lo, hw, RC, HUB_R, "hub", +1)]
    wins.append(w)
    # W2: platform -> spoke s_hi
    w = [_corner(e, PLAT_RIM_HALF, RC, RIM_IN, "rim", +1)] + _rim_run(e, s_hi) + [_corner(s_hi, hw, RC, RIM_IN, "rim", -1),
                                                                                  _corner(s_hi, hw, RC, HUB_R, "hub", -1), hub, plob]
    wins.append(w)
    # W3: spoke s_hi -> spoke s_lo
    w = [_corner(s_hi, hw, RC, RIM_IN, "rim", +1)] + _rim_run(s_hi, s_lo) + [_corner(s_lo, hw, RC, RIM_IN, "rim", -1),
                                                                             _corner(s_lo, hw, RC, HUB_R, "hub", -1), hub,
                                                                             _corner(s_hi, hw, RC, HUB_R, "hub", +1)]
    wins.append(w)
    return [S2D.ccw(S2D.belt(c, max_deg=2.0, max_chord=0.06, line_step=0.12)) for c in wins]


BAR_HUB, BAR_NECK, BAR_PAD = 0.66, 0.205, 0.30     # upper bar: hub left round the axis, arm half-width at its neck, end pads
BAR_CONC_R = (math.cos(math.radians(30)) * BAR_HUB - BAR_NECK) / (1 - math.cos(math.radians(30)))   # concave flank radius


def upper_bar_outline():
    cs = []
    for k, a in enumerate(PILLAR_ANG):
        c = polar(PILLAR_R, a)
        cs.append((c[0], c[1], BAR_PAD, +1))
        mid = a + 60.0
        m = polar(BAR_HUB + BAR_CONC_R, mid)
        cs.append((m[0], m[1], BAR_CONC_R, -1))
    return S2D.ccw(S2D.belt(cs, max_deg=2.0, max_chord=0.06, line_step=0.12))


ESC_BOSS = 0.34


def escape_cock_outline():
    A, Bp = ESC_FOOT, E_C
    ux, uy = Bp[0] - A[0], Bp[1] - A[1]
    L = math.hypot(ux, uy)
    nx, ny = -uy / L, ux / L
    mx, my = (A[0] + Bp[0]) / 2, (A[1] + Bp[1]) / 2
    R, hw = 2.2, 0.16                    # waist: concave flanks leave a 0.32 neck
    cs = [(A[0], A[1], ESC_BOSS, +1), (mx - nx * (R + hw), my - ny * (R + hw), R, -1),
          (Bp[0], Bp[1], ESC_BOSS, +1), (mx + nx * (R + hw), my + ny * (R + hw), R, -1)]
    return S2D.ccw(S2D.belt(cs, max_deg=2.0, max_chord=0.05, line_step=0.1))


def pallet_cock_outline():
    return [to_cage(p) for p in EC.pallet_bridge_outline()]


def pallet_cock_notch():
    c, r = EC.pallet_bridge_notch()
    return to_cage(c), r * SC


# ----------------------------------------------------------------------------- kinematics (spec/G02.md)
def fixed_wheel_phase_deg():
    """phi: clocking of the fixed wheel such that at cage angle 0 and escape angle = escapePhaseDeg
    the SPEC meshing formula holds (fixed wheel apparent angle phi - theta_c, 70 -> 7)."""
    a = math.atan2(E_C[1], E_C[0])
    te = math.radians(EC.escape_phase())
    return math.degrees(a + (a + math.pi + math.pi / 7 - te) / 10.0)


FW_SCREW_R = 1.25                        # G-02 skeleton: fixed-wheel screws into the polished hub of the plate bar


def fixed_wheel_screw_angles():
    """Movement-frame angles (deg, about the cage axis) of the three fixed-wheel screws."""
    return [fixed_wheel_phase_deg() + 30.0 + 120.0 * k for k in range(3)]


def cage_angle_deg(theta_e_deg, phi_deg=None):
    """theta_c from the escape angle (cage frame): solves G02.md's formula."""
    phi = math.radians(fixed_wheel_phase_deg() if phi_deg is None else phi_deg)
    a = math.atan2(E_C[1], E_C[0])
    te = math.radians(theta_e_deg)
    # te = a + pi + pi/7 - ((phi - tc) - a) * 10   ->   tc = phi - a - (a + pi + pi/7 - te)/10
    return math.degrees(phi - a - (a + math.pi + math.pi / 7 - te) / 10.0)


def escape_angle_deg(theta_c_deg, phi_deg=None):
    phi = math.radians(fixed_wheel_phase_deg() if phi_deg is None else phi_deg)
    a = math.atan2(E_C[1], E_C[0])
    tc = math.radians(theta_c_deg)
    return math.degrees(a + math.pi + math.pi / 7 - ((phi - tc) - a) * 10.0)


def fourth_angle_deg(theta_c_deg, cage_phase_deg=0.0):
    """Fourth wheel from the cage wheel, SPEC meshing formula, z 84:84 (movement frame)."""
    a = math.atan2(FOURTH_XY[1] - CAGE_XY[1], FOURTH_XY[0] - CAGE_XY[0])
    tc = math.radians(theta_c_deg + cage_phase_deg)
    return math.degrees(a + math.pi + math.pi / 84 - (tc - a))


# ============================================================================= BUILD (Blender only)
try:
    import bpy, bmesh
    from mathutils import Vector, Matrix
    import watchlib as W
    import _structure_common as S
except ImportError:
    bpy = None


def capture(script):
    """Run a G-01 part script with export_part / review stubbed out; return ({name: obj}, meta) of
    exactly the objects it would have exported. Everything else it created is deleted."""
    import runpy
    got = {}
    orig = (W.export_part, W.review)

    def fake_export(name, objs, pivot=(0.0, 0.0), meta=None):
        objs = list(objs) if isinstance(objs, (list, tuple)) else [objs]
        got["objs"], got["meta"] = objs, meta
        return objs[0]
    W.export_part, W.review = fake_export, (lambda *a, **k: [])
    try:
        runpy.run_path(os.path.join(PARTS, script), run_name="__g01_capture__")
    finally:
        W.export_part, W.review = orig
    keep = set(got["objs"])
    for o in list(bpy.data.objects):
        if o not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    return {o.name: o for o in got["objs"]}, got["meta"]


def scale_in_place(objs):
    """xy *= 0.6 about the part's own axis (the origin), z -> 0.6 z - 0.73."""
    M = Matrix.Translation((0, 0, (1 - SC) * Z_FIX)) @ Matrix.Diagonal((SC, SC, SC, 1.0))
    for o in objs:
        o.matrix_world = M @ o.matrix_world
        W.apply(o)
    return objs


def remove(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


def at(ob, xy):
    ob.location.x += xy[0]
    ob.location.y += xy[1]
    return W.apply(ob)


def frame(lo, hi, name="frame"):
    return EC.bl_frame(lo, hi, name)
