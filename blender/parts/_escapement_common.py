"""Escapement group: shared design + the SPEC.md kinematics.

Pure python (math + json only) so the same file is imported by the Blender part
scripts and by an offline shapely sweep checker.  Nothing here touches bpy.

Frames
------
* Movement frame: SPEC.md (+Z dial side, +X 3 o'clock, +Y 12 o'clock).
* Canonical design frame: the three arbors E (escape), P (pallet), B (balance) are
  collinear; the design is done with E->P->B along +X.  ALPHA = heading of E->P in the
  movement frame (about -30.03 deg).  Every rotating mesh is authored in its canonical
  frame and then rotated by ALPHA ("baked heading") so that rotation 0 in the movement
  frame means:
    - fork:    lever points from P to the balance arbor          (local axis +X rotated by ALPHA)
    - balance: impulse jewel points from B towards the pallet    (local angle ALPHA + 180)
    - escape:  tooth 0 centred on local +X (gear convention); the club's centre is the
               tooth centre (toe at +A_TOE, heel at -A_TOE); ESCAPE_PHASE absorbs the rest.

Kinematics (SPEC.md, applied literally in pose()):
    theta_b = A sin(2 pi 2.5 t)
    S = sin(clamp(theta_b / BETA, -1, 1) pi / 2)
    fork = -FORK_HALF * S
    j = round(5 t); d = +1 if j even else -1; p = (1 + d S) / 2
    escape = PHI0 + 12 (j + smoothstep(0.25, 1, p))
Even beats start locked on the EXIT pallet (fork at +FORK_HALF), odd beats on ENTRY.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CALIBRE = os.environ.get("CALIBRE", "g01").strip().lower() or "g01"
# Under CALIBRE=g02 the escapement design is still the full-size G-01 one (the g02 spec keeps the
# G-01 escape/pallet/balance arbors and levels); the G-02 scripts scale it by cage.scale.
SPEC = json.load(open(os.path.join(ROOT, "spec", "movement.g02.json" if CALIBRE == "g02" else "movement.json")))

E_XY = tuple(SPEC["arbors"]["escape"]["xy"])
P_XY = tuple(SPEC["arbors"]["pallet"]["xy"])
B_XY = tuple(SPEC["arbors"]["balance"]["xy"])
ALPHA = math.atan2(P_XY[1] - E_XY[1], P_XY[0] - E_XY[0])          # rad, ~ -30.03 deg
D_EP = math.hypot(P_XY[0] - E_XY[0], P_XY[1] - E_XY[1])            # 2.7713
D_PB = math.hypot(B_XY[0] - P_XY[0], B_XY[1] - P_XY[1])            # 3.6000
AMP = float(SPEC["balanceAmplitudeDeg"])

# ----------------------------------------------------------------------------- design numbers
FORK_HALF = 8.0           # deg, banking to centre
LOCK_ANGLE = FORK_HALF / 2.0   # forced by the formula: wheel frozen for p < 0.25
BETA = 30.0               # deg, engageHalfAngleDeg (chosen to minimise slot shake under the sine law)
IMPULSE_R = 0.9           # impulse jewel radius on the roller
N_TEETH = 15
PITCH = 360.0 / N_TEETH   # 24 deg
R_HEEL = 2.4              # tip radius (outermost point of a tooth = the heel of the club)
R_TOE = 2.285             # locking corner radius (club rises towards the heel)
R_ROOT = 1.70             # root circle of the teeth
LOCK_DEG = 30.0           # lock points at +/-30 deg from the line of centres (2.5 teeth apart)
LOCK_CLEAR = 0.0015       # locking face stands this far off the toe's path (no coincident faces)
U2 = 0.78                 # impulse fraction at which the heel leaves the stone (rest = drop)
UNDERCUT = 22.0           # deg, lean of the tooth's locking face (only the toe touches the stone)
STONE_LEN = 0.66          # pallet stone length along its locking face
JEWEL_R = 0.13            # impulse jewel radius (D-shaped)
JEWEL_FLAT = 0.075        # flat of the D, measured from the jewel centre, facing the fork
SLOT_HALF = 0.171         # half width of the fork slot
SLOT_BOTTOM = 2.595       # slot bottom, distance from P
HORN_CLEAR = 0.035        # horn inner flank clearance to the jewel circle (banked fork)
HORN_TIP_X = 3.0          # horn tips, distance from P
GUARD_X = 2.955           # guard dart: centre of its rounded tip, distance from P
GUARD_R = 0.042           # tip radius of the guard dart
DART_ROOT_X = 2.30        # dart finger root (under the fork body)
DART_POST_X = 2.42        # rivet post joining the dart to the fork
GUARD_CLEAR = 0.03        # guard pin to safety roller at banking
SAFETY_CLEAR = 0.025      # crescent clearance
IMPULSE_ROLLER_R = 1.22

# z levels (mm, movement frame)
Z_WHEEL = tuple(SPEC["gears"]["escapeWheel"]["zRange"])            # (-1.78, -1.62)
Z_PINION = tuple(SPEC["gears"]["escapePinion"]["zRange"])          # (-2.8, -2.4)
Z_FORK = (-1.60, -1.46)       # lever / arms / horns (dial side of the escape wheel)
Z_STONE = (-1.84, -1.50)      # pallet stones hang down through the escape-wheel plane
# double roller: impulse roller on the DIAL side of the fork with the jewel hanging down into
# the fork plane; small safety roller + guard dart on the BRIDGE side, so the jewel and slot
# stay visible from the caseback.
Z_IMPULSE_ROLLER = (-1.42, -1.32)
Z_JEWEL = (-1.585, -1.39)
Z_SAFETY_ROLLER = (-1.755, -1.665)
Z_GUARD = (-1.745, -1.675)      # dart plate
Z_DART_POST = (-1.70, -1.48)
Z_RIM = tuple(SPEC["zLevels"]["balanceRim"])                       # (-3.0, -2.5)
Z_HAIRSPRING = tuple(SPEC["zLevels"]["hairspring"])                # (-3.38, -3.22)
Z_PALLET_BRIDGE = tuple(SPEC["zLevels"]["palletBridge"])           # (-2.25, -1.95)
Z_COCK = tuple(SPEC["zLevels"]["balanceCock"])                     # (-4.0, -3.5)

HAIRSPRING = dict(colletRadius=0.42, outerRadius=2.95, z=round(sum(Z_HAIRSPRING) / 2, 3),
                  studAngleDeg=50.0, turns=13)


# ----------------------------------------------------------------------------- small math
def rot(p, a):
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def mul(a, k):
    return (a[0] * k, a[1] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def norm(a):
    return math.hypot(a[0], a[1])


def unit(a):
    n = norm(a)
    return (a[0] / n, a[1] / n)


def polar(r, a_deg):
    a = math.radians(a_deg)
    return (r * math.cos(a), r * math.sin(a))


def ang_deg(p):
    return math.degrees(math.atan2(p[1], p[0]))


def line_x(p1, d1, p2, d2):
    """Intersection of two lines p + t d."""
    den = d1[0] * d2[1] - d1[1] * d2[0]
    t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
    return add(p1, mul(d1, t))


def arc(c, r, a0, a1, n):
    return [add(c, polar(r, a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def xform(pts, rot_rad=0.0, dx=0.0, dy=0.0):
    return [add(rot(p, rot_rad), (dx, dy)) for p in pts]


def smoothstep(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ss(u):
    return smoothstep(0.0, 1.0, u)


# ----------------------------------------------------------------------------- canonical arbors
E_C = (0.0, 0.0)
P_C = (D_EP, 0.0)
B_C = (D_EP + D_PB, 0.0)


# ----------------------------------------------------------------------------- escape tooth design
def _corner_path(side, n=240):
    """Path of the pallet's locking corner over the club during impulse, in the toe frame
    (toe at angle 0, radius R_TOE).  side +1 = exit (even beat), -1 = entry (odd beat).
    Returns [(u, angle_deg, r)]."""
    th = math.radians(FORK_HALF)
    lk = math.radians(LOCK_DEG * side)
    T = polar(R_TOE, LOCK_DEG * side)
    K = rot(sub(T, P_C), -side * th / 2)
    out = []
    for i in range(n + 1):
        u = i / n
        f = side * th * (0.5 - 1.5 * u)
        w = math.radians(PITCH / 2 * ss(u))
        Y = rot(add(P_C, rot(K, f)), -(lk + w))
        out.append((u, ang_deg(Y), norm(Y)))
    return out


def _interp_r(path, a):
    """r on a path (angles decreasing) at angle a."""
    for (u0, a0, r0), (u1, a1, r1) in zip(path, path[1:]):
        if a1 <= a <= a0:
            f = 0 if a0 == a1 else (a0 - a) / (a0 - a1)
            return r0 + (r1 - r0) * f
    return None


def club_sole():
    """Lower envelope of the exit and entry corner paths, from the toe to the heel
    (r = R_HEEL), as [(angle_deg, r)] in the toe frame.  Guarantees the club never cuts
    either pallet's locking corner; the corner rides it from unlock to the heel."""
    pe, pn = _corner_path(+1), _corner_path(-1)
    amin = max(pe[-1][1], pn[-1][1])
    sole = [(0.0, R_TOE)]
    a = 0.0
    while a > amin:
        a -= 0.02
        r = min(_interp_r(pe, a), _interp_r(pn, a))
        if r >= R_HEEL:
            # back-solve the exact crossing
            sole.append((a, R_HEEL))
            break
        sole.append((a, r))
    return sole


_SOLE = None


def sole():
    global _SOLE
    if _SOLE is None:
        _SOLE = club_sole()
    return _SOLE


def club_span():
    return -sole()[-1][0]           # deg, toe to heel


def a_toe():
    return club_span() / 2.0        # toe angle in the mesh (tooth centred on +X)


def _bez(p0, p1, p2, n):
    return [add(add(mul(p0, (1 - t) ** 2), mul(p1, 2 * (1 - t) * t)), mul(p2, t * t)) for t in (i / n for i in range(n + 1))]


def tooth_outline_toe_frame():
    """One tooth in the toe frame (toe at angle 0), CCW along the wheel outline, from the
    bottom of the gap behind it to the bottom of the gap ahead of it:
    gap bottom -> long concave back -> heel -> sole (heel to toe) -> toe -> straight undercut
    locking face -> root fillet -> next gap bottom.  Slender, forward-leaning."""
    s = sole()
    a_h = s[-1][0]
    toe = (R_TOE, 0.0)
    ufr = math.radians(UNDERCUT)
    dfront = (-math.cos(ufr), -math.sin(ufr))

    def on_front(rr):
        b = dot(toe, dfront)
        c = dot(toe, toe) - rr * rr
        return add(toe, mul(dfront, -b - math.sqrt(b * b - c)))
    F = on_front(1.90)
    Fc = on_front(1.74)
    a_F = ang_deg(F)
    g_ahead = polar(R_ROOT, a_F + 5.5)
    g_behind = polar(R_ROOT, a_F + 5.5 - PITCH)
    front = [on_front(R_TOE - (R_TOE - 1.90) * k / 5) for k in range(1, 6)]
    front += _bez(F, Fc, g_ahead, 6)[1:]
    # back: from the gap bottom behind, concave, to the club back just below the heel
    cb = polar(R_HEEL - 0.07, a_h - 0.5)
    leg_mid = polar(2.02, a_F - math.degrees(0.14 / 2.02) - 0.2)
    back = _bez(g_behind, polar(R_ROOT + 0.01, ang_deg(leg_mid) - 2.0), leg_mid, 7)
    back += _bez(leg_mid, polar(2.24, ang_deg(leg_mid) + 0.1), cb, 5)[1:]
    pts = back + [polar(R_HEEL, a_h)]
    pts += [polar(r, a) for (a, r) in reversed(s[1:-1])]
    pts.append(toe)
    pts += front[:-1]          # the gap-bottom point is the next tooth's first point
    return pts


def escape_outline():
    """Full toothed outline of the escape wheel in mesh-local coordinates (tooth 0 centred
    on +X: toe at +a_toe(), heel at -a_toe()).  CCW."""
    tooth = tooth_outline_toe_frame()
    out = []
    for k in range(N_TEETH):
        out += [rot(p, math.radians(a_toe() + k * PITCH)) for p in tooth]
    return out


# ----------------------------------------------------------------------------- pallet stones
def _lock_point(side):
    return polar(R_TOE, LOCK_DEG * side)


def stone_K(side):
    """Locking corner of a stone in the canonical fork frame."""
    th = math.radians(FORK_HALF)
    return rot(sub(_lock_point(side), P_C), -side * th / 2)


def heel_tooth_frame():
    a_h, r_h = sole()[-1]
    return polar(r_h, a_h)


def heel_path_fork(side, u0=0.0, u1=1.0, n=120):
    """Heel position in the fork frame during impulse (u from u0 to u1)."""
    th = math.radians(FORK_HALF)
    lk = math.radians(LOCK_DEG * side)
    H = heel_tooth_frame()
    out = []
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        f = side * th * (0.5 - 1.5 * u)
        w = math.radians(PITCH / 2 * ss(u))
        out.append((u, rot(sub(rot(H, lk + w), P_C), -f)))
    return out


def _densify(pts, step=0.004, closed=False):
    out = []
    seq = pts + ([pts[0]] if closed else [])
    for a, b in zip(seq, seq[1:]):
        n = max(1, int(norm(sub(b, a)) / step))
        for i in range(n):
            out.append(add(a, mul(sub(b, a), i / n)))
    if not closed:
        out.append(seq[-1])
    return out


_FACE = {}


def stone_impulse_face(side, nbins=90, clearance=0.0004):
    """Impulse face of a stone (canonical fork frame), from the locking corner K to the
    let-off corner L: the envelope of the whole tooth swept through the SPEC motion
    (heel path + sole), so the tooth touches it and never cuts it."""
    if side in _FACE:
        return _FACE[side]
    th = math.radians(FORK_HALF)
    lk = math.radians(LOCK_DEG * side)
    K = stone_K(side)
    hp = heel_path_fork(side, 0.0, U2, 400)
    L0 = hp[-1][1]
    sdir = unit(sub(L0, K))
    nrm = (-sdir[1], sdir[0])
    u_out = rot(unit(K), -side * math.pi / 2)
    if dot(nrm, u_out) < 0:                 # n points into the stone body
        nrm = mul(nrm, -1)
    sL = dot(sub(L0, K), sdir)
    tooth = _densify(tooth_outline_toe_frame(), 0.003)
    hmax = [-1e9] * (nbins + 1)
    for i in range(601):
        u = U2 * i / 600
        f = side * th * (0.5 - 1.5 * u)
        w = math.radians(PITCH / 2 * ss(u))
        for p in tooth:
            q = rot(sub(rot(p, lk + w), P_C), -f)
            d = sub(q, K)
            s_ = dot(d, sdir)
            if -1e-9 <= s_ <= sL:
                b = int(round(s_ / sL * nbins))
                h = dot(d, nrm)
                if h > hmax[b]:
                    hmax[b] = h
    # also the heel path itself (exact)
    for (u, q) in hp:
        d = sub(q, K)
        s_ = dot(d, sdir)
        if 0 <= s_ <= sL:
            b = int(round(s_ / sL * nbins))
            hmax[b] = max(hmax[b], dot(d, nrm))
    # fill holes, keep K exact
    for b in range(nbins + 1):
        if hmax[b] < -1e8:
            hmax[b] = hmax[b - 1]
    hmax[0] = 0.0
    face = [add(add(K, mul(sdir, sL * b / nbins)), mul(nrm, hmax[b] + (clearance if b else 0.0))) for b in range(nbins + 1)]
    _FACE[side] = face
    return face


def stone_outline(side):
    """Pallet stone in the canonical fork frame (CCW).  Impulse face = envelope of the
    tooth under the SPEC motion; locking face = arc about P over the lock travel (no draw,
    the formula has no recoil), continuing straight along its tangent."""
    th = math.radians(FORK_HALF)
    K = stone_K(side)
    face = stone_impulse_face(side)
    L = face[-1]
    # locking face: exact arc from K to a bit past the full-lock point, then tangent line
    a_end = -side * (th / 2 + math.radians(0.6))
    kr = mul(unit(K), norm(K) + side * LOCK_CLEAR)       # 1.5 um off the toe path (exit body outside, entry inside)
    lock_arc = [rot(kr, a_end * i / 6) for i in range(7)]
    tip = lock_arc[-1]
    tdir = unit(rot(tip, -side * math.pi / 2))                 # tangent, away from the wheel
    u_out = tdir
    k_top = add(tip, mul(tdir, STONE_LEN - norm(sub(tip, K))))
    l_top = add(L, mul(u_out, dot(sub(k_top, L), u_out)))
    pts = list(reversed(lock_arc[1:])) + face + [l_top]
    pts = [k_top] + pts
    if _signed_area(pts) < 0:
        pts = pts[::-1]
    return pts


# ----------------------------------------------------------------------------- fork body
def jewel_outline_bal():
    """D-shaped impulse jewel in the canonical balance frame (B at origin, jewel at 180 deg,
    flat facing the fork)."""
    c = (-IMPULSE_R, 0.0)
    a_f = math.degrees(math.acos(JEWEL_FLAT / JEWEL_R))      # flat chord half-angle
    pts = []
    # flat faces -X (towards the fork); circle part on the +X side
    for i in range(29):
        a = (180 - a_f) - (360 - 2 * a_f) * i / 28   # from upper flat end round the back to lower flat end
        pts.append(add(c, polar(JEWEL_R, a)))
    return pts[::-1] if _signed_area(pts) < 0 else pts


def _signed_area(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))


def jewel_reach():
    """Max distance of the jewel from the balance axis."""
    return max(norm(p) for p in jewel_outline_bal())


def horn_arc(upper, n=10):
    """Inner flank of a horn: circle about the balance axis as seen from the fork banked
    towards that horn, radius = jewel reach + HORN_CLEAR.  From the slot mouth to the tip."""
    th = math.radians(FORK_HALF)
    rc = jewel_reach() + HORN_CLEAR
    sg = 1 if upper else -1
    c = rot((D_PB, 0.0), -sg * th)
    y0 = sg * SLOT_HALF
    x0 = c[0] - math.sqrt(rc * rc - (y0 - c[1]) ** 2)
    yt = c[1] + sg * math.sqrt(rc * rc - (HORN_TIP_X - c[0]) ** 2)
    a0 = math.atan2(y0 - c[1], x0 - c[0])
    a1 = math.atan2(yt - c[1], HORN_TIP_X - c[0])
    return [add(c, polar(rc, math.degrees(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


HW0, HW1, X_HEAD = 0.175, 0.112, 2.12


def lever_half_width(x):
    return HW0 + (HW1 - HW0) * x / X_HEAD


def fork_head():
    """Head with horns and slot: from the lower lever edge at X_HEAD, round the tip, to the
    upper lever edge (CCW)."""
    lo, up = horn_arc(False), horn_arc(True)
    tl, tu = lo[-1], up[-1]
    sh = 0.40
    head = [(X_HEAD, -HW1), (2.36, -sh), (2.66, -sh + 0.012), (tl[0] - 0.13, tl[1] - 0.05), tl]
    head += list(reversed(lo[:-1]))
    head += [(SLOT_BOTTOM, -SLOT_HALF), (SLOT_BOTTOM, SLOT_HALF)]
    head += up[:-1]
    head += [tu, (tu[0] - 0.13, tu[1] + 0.05), (2.66, sh - 0.012), (2.36, sh), (X_HEAD, HW1)]
    return head


def arm_holder(side):
    """Stone holder at the end of an arm: block over the outer part of the stone.
    Corners c0 (near K, locking side), c1 (near K, back side), c2 (far, back), c3 (far, locking)."""
    st = stone_outline(side)
    K = stone_K(side)
    Kh = unit(K)
    u_out = rot(Kh, -side * math.pi / 2)
    w_dir = mul(Kh, side)
    width = max(dot(sub(p, K), w_dir) for p in st)
    m = 0.075
    a0, a1 = 0.30, STONE_LEN + 0.06
    return [add(add(K, mul(u_out, a0)), mul(w_dir, -m)),
            add(add(K, mul(u_out, a0)), mul(w_dir, width + m)),
            add(add(K, mul(u_out, a1)), mul(w_dir, width + m)),
            add(add(K, mul(u_out, a1)), mul(w_dir, -m))]


def fork_body_outline():
    """Lever + head + hub + two curved arms with stone holders, one CCW loop, canonical fork
    frame (P at origin, lever along +X).  Corners are filleted by fork_final_outline()."""
    cx, cn = arm_holder(+1), arm_holder(-1)
    hw = lever_half_width(0.95)
    loop = fork_head()
    loop += _bez((0.95, hw), (0.16, 0.24), cx[3], 10)
    loop += [cx[2], cx[1]]
    loop += _bez(cx[0], (-0.36, 0.52), polar(0.36, 125), 8)
    loop += [polar(0.36, a) for a in (140, 160, 180, 200, 220)]
    loop += _bez(polar(0.36, 235), (-0.38, -0.52), cn[1], 8)
    loop += [cn[0], cn[3]]
    loop += _bez(cn[2], (0.16, -0.24), (0.95, -hw), 10)
    if _signed_area(loop) < 0:
        loop = loop[::-1]
    return loop


# ----------------------------------------------------------------------------- balance rollers
def guard_center_fork():
    return (GUARD_X, 0.0)


def safety_roller_radius():
    th = math.radians(FORK_HALF)
    bf = rot((D_PB, 0.0), th)
    return norm(sub(bf, guard_center_fork())) - GUARD_R - GUARD_CLEAR


def safety_roller_outline(n=360):
    """Safety roller with its crescent, canonical balance frame (B at origin, jewel at 180).
    The crescent is carved by the guard pin swept through every SPEC pose."""
    Rs = safety_roller_radius()
    rmax = [Rs] * n
    rp = GUARD_R + SAFETY_CLEAR
    for i in range(2001):
        tb = -AMP + 2 * AMP * i / 2000
        f = -FORK_HALF * math.sin(max(-1, min(1, tb / BETA)) * math.pi / 2)
        # guard pin centre in the balance frame
        g_c = add(P_C, rot(guard_center_fork(), math.radians(f)))       # canonical, E origin
        g_b = rot(sub(g_c, B_C), -math.radians(tb))
        rho, psi = norm(g_b), math.atan2(g_b[1], g_b[0])
        for k in range(n):
            phi = 2 * math.pi * k / n
            sd = rho * math.sin(phi - psi)
            if abs(sd) < rp and math.cos(phi - psi) > 0:
                r = rho * math.cos(phi - psi) - math.sqrt(rp * rp - sd * sd)
                if r < rmax[k]:
                    rmax[k] = r
    return [polar(rmax[k], 360.0 * k / n) for k in range(n)]


# ----------------------------------------------------------------------------- kinematics
def js_round(x):
    return math.floor(x + 0.5)


def escape_phase():
    """escapePhaseDeg: at j = 0, p = 0 the toe of tooth 0 sits locked on the exit stone,
    i.e. at canonical angle +LOCK_DEG.  canonical = movement - ALPHA."""
    phi = LOCK_DEG + math.degrees(ALPHA) - a_toe()
    phi = (phi + PITCH / 2) % PITCH - PITCH / 2
    return phi


def pose(t, beta=None, fork_half=None, phi0=None):
    """The SPEC.md formulas, literally.  Degrees, movement frame."""
    beta = BETA if beta is None else beta
    fh = FORK_HALF if fork_half is None else fork_half
    phi0 = escape_phase() if phi0 is None else phi0
    tb = AMP * math.sin(2 * math.pi * 2.5 * t)
    S = math.sin(max(-1.0, min(1.0, tb / beta)) * math.pi / 2)
    fork = -fh * S
    j = js_round(5 * t)
    d = 1 if j % 2 == 0 else -1
    p = (1 + d * S) / 2
    esc = phi0 + 12.0 * (j + smoothstep(0.25, 1.0, p))
    return dict(t=t, balance=tb, fork=fork, escape=esc, S=S, j=j, d=d, p=p)


def t_for(j, p):
    """Invert the formulas: the time inside beat j at which progress p is reached
    (p in (0,1); p=0/1 are the beat ends where S = -+1, taken at |theta_b| = BETA)."""
    d = 1 if j % 2 == 0 else -1
    S = d * (2 * p - 1)
    x = math.asin(max(-1, min(1, S))) * 2 / math.pi       # theta_b / BETA
    tb = x * BETA
    # theta_b = A sin(2 pi 2.5 t) ; beat j is centred on t = j/5 with sign of motion d*(-1)^? :
    # at t = j/5, sin(pi j) = 0 and the slope has sign cos(pi j) = (-1)^j = d
    s = math.asin(tb / AMP) / (2 * math.pi * 2.5)
    return j / 5.0 + d * s


def meta():
    return {"forkHalfAngleDeg": FORK_HALF, "engageHalfAngleDeg": BETA, "impulseRadius": IMPULSE_R,
            "escapePhaseDeg": round(escape_phase(), 4),
            "hairspring": {"colletRadius": HAIRSPRING["colletRadius"], "outerRadius": HAIRSPRING["outerRadius"],
                           "z": HAIRSPRING["z"], "studAngleDeg": HAIRSPRING["studAngleDeg"],
                           "turns": HAIRSPRING["turns"]}}


# ----------------------------------------------------------------------------- static neighbours of the fork
BANK_X = 1.70             # banking pins touch the lever sides this far from P
BANK_R = 0.07
FOOT_R = 0.30             # pallet-bridge feet
FOOT_POLAR = ((1.40, 57.0), (1.40, -57.0))     # (r, deg) in the canonical fork frame


def fork_to_movement(p):
    """Canonical fork-frame point (fork at rotation 0) -> movement XY."""
    return add(rot(p, ALPHA), P_XY)


def balance_to_movement(p):
    return add(rot(p, ALPHA), B_XY)


def banking_pins_xy():
    """Two pin centres (movement XY): the lever side touches pin 0 at fork +FORK_HALF and
    pin 1 at fork -FORK_HALF."""
    d = unit((X_HEAD, HW1 - HW0))
    out = []
    for sg in (1, -1):
        nrm = (-d[1] * sg, d[0] * sg) if sg > 0 else (d[1], -d[0])
        nrm = unit((-(HW1 - HW0), X_HEAD)) if sg > 0 else unit((-(HW1 - HW0), -X_HEAD))
        edge = (BANK_X, sg * lever_half_width(BANK_X))
        c = add(edge, mul(nrm, BANK_R))
        out.append(fork_to_movement(rot(c, math.radians(sg * FORK_HALF))))
    return out


def pallet_bridge_feet_xy():
    return [fork_to_movement(polar(r, a)) for (r, a) in FOOT_POLAR]


# ----------------------------------------------------------------------------- Blender helpers (lazy bpy)
def bl_radial_screw(name, angle_deg, r0, r1, z, head_r, slot="gold", slot_w=0.03, seg=20):
    """Screw head lying radially (axis along angle_deg) from radius r0 to r1 at height z,
    with a screwdriver slot across its outer end."""
    import bpy
    import watchlib as W
    h = W.lathe(name, [(0, 0), (head_r, 0), (head_r, r1 - r0), (0, r1 - r0)], seg=seg, slot=slot, chamfer=head_r * 0.35)
    cut = W.extrude(name + "_cut", [(-slot_w / 2, -head_r * 1.5), (slot_w / 2, -head_r * 1.5), (slot_w / 2, head_r * 1.5), (-slot_w / 2, head_r * 1.5)],
                    (r1 - r0) - head_r * 0.45, (r1 - r0) + 0.05, chamfer=0.0, slot=slot)
    W.boolean(h, cut)
    h.rotation_euler = (0.0, math.pi / 2, math.radians(angle_deg))
    h.location = (r0 * math.cos(math.radians(angle_deg)), r0 * math.sin(math.radians(angle_deg)), z)
    return W.apply(h)


def bl_screw(name, xy, z_top, head_r, head_h, slot="blued_steel", slot_angle=0.0, slot_w=None, facing=-1, shank_len=0.0, shank_r=None):
    """Slotted cheese-head screw at xy.  facing=-1: head faces -Z (bridge side), its outer
    face at z_top; the head extends towards +Z by head_h, the shank further."""
    import watchlib as W
    slot_w = slot_w or head_r * 0.22
    zo, zi = z_top, z_top - facing * head_h
    prof = [(0, zo), (head_r * 0.92, zo), (head_r, zo - facing * head_h * 0.25), (head_r, zi), (0, zi)]
    if facing < 0:
        prof = prof[::-1]
    h = W.lathe(name, prof, seg=40, slot=slot, chamfer=0.0)
    depth = head_h * 0.45
    za, zb = (zo - 0.05, zo + depth) if facing < 0 else (zo - depth, zo + 0.05)
    cut = W.extrude(name + "_cut", rotate_pts([(-slot_w / 2, -head_r * 1.4), (slot_w / 2, -head_r * 1.4), (slot_w / 2, head_r * 1.4), (-slot_w / 2, head_r * 1.4)], slot_angle),
                    min(za, zb), max(za, zb), chamfer=0.0, slot=slot)
    W.boolean(h, cut)
    objs = [h]
    if shank_len > 0:
        sr = shank_r or head_r * 0.5
        objs.append(W.cylinder(name + "_sh", sr, min(zi, zi - facing * shank_len), max(zi, zi - facing * shank_len), slot=slot, chamfer=0.01, seg=24))
    for o in objs:
        o.location.x += xy[0]
        o.location.y += xy[1]
        W.apply(o)
    return objs


def rotate_pts(pts, a_deg):
    return [rot(p, math.radians(a_deg)) for p in pts]


def bl_frame(lo, hi, name="frame"):
    """Invisible 2-vertex mesh whose bbox frames a review() close-up."""
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(lo), tuple(hi)], [], [])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.hide_render = True
    return ob


def round_corners2(pts, r, steps=4, min_angle=0.35):
    """Same as watchlib.round_corners, pure python."""
    if r <= 0:
        return pts
    out, n = [], len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        a, b = sub(p0, p1), sub(p2, p1)
        la, lb = norm(a), norm(b)
        if la < 1e-9 or lb < 1e-9:
            continue
        ang = math.acos(max(-1, min(1, dot(a, b) / (la * lb))))
        if math.pi - ang < min_angle:
            out.append(p1)
            continue
        d = min(r / math.tan(ang / 2), la * 0.45, lb * 0.45)
        s_, e_ = add(p1, mul(a, d / la)), add(p1, mul(b, d / lb))
        for k in range(steps + 1):
            t = k / steps
            q = add(add(mul(s_, (1 - t) ** 2), mul(p1, 2 * (1 - t) * t)), mul(e_, t * t))
            out.append(q)
    return out


def fork_final_outline():
    """Fork body outline as meshed: filleted, mesh-local (heading baked: lever towards B)."""
    return xform(round_corners2(fork_body_outline(), 0.045, steps=5), ALPHA)


def convex_hull(points):
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def pallet_bridge_outline():
    """Boomerang bridge (movement XY): hull of the two feet and the jewel boss, with a
    concave flank facing the balance."""
    pts = []
    for (c, r) in [((0.0, 0.0), 0.56)] + [(polar(rr, a), 0.46) for (rr, a) in FOOT_POLAR]:
        pts += [add(c, polar(r, 360 * i / 72)) for i in range(72)]
    hull = convex_hull([(round(x, 6), round(y, 6)) for x, y in pts])
    return [fork_to_movement(p) for p in hull]


def pallet_bridge_notch():
    """Centre + radius (movement XY) of the concave cut facing the balance."""
    return fork_to_movement((2.18, 0.0)), 1.32



def dart_outline():
    """Guard dart (canonical fork frame): a thin finger along the lever axis under the slot,
    rounded tip of radius GUARD_R centred at (GUARD_X, 0)."""
    r = GUARD_R
    pts = [(DART_ROOT_X, -0.075), (GUARD_X - 0.25, -r)]
    pts += [add((GUARD_X, 0.0), polar(r, a)) for a in range(-90, 91, 15)]
    pts += [(GUARD_X - 0.25, r), (DART_ROOT_X, 0.075)]
    pts += [add((DART_ROOT_X, 0.0), polar(0.075, a)) for a in range(90, 271, 30)][1:-1]
    return pts
