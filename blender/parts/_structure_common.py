"""Shared layout + builders for the structure group (mainplate, bridges, screws, jewels, click).

The LAYOUT half (top of this file) is pure Python so the 2D plotter, every part script and the
assembly all read the same outlines, foot polygons, screw and jewel positions. The BUILD half
needs bpy/watchlib and is only usable inside Blender.

Frame: movement coordinates (+Z dial side, -Z bridge side, +X = 3 o'clock).
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CALIBRE = os.environ.get("CALIBRE", "g01").strip().lower() or "g01"
G02 = CALIBRE == "g02"          # tourbillon variant: layout overrides at the end of the layout half
SPEC_ = json.load(open(os.path.join(ROOT, "spec", "movement.g02.json" if G02 else "movement.json")))
ARB = {k: tuple(v["xy"]) for k, v in SPEC_["arbors"].items() if "xy" in v}
KO = SPEC_["keepOut"]
if G02:
    ARB["cage"] = tuple(KO["cageSwing"]["center"])      # g02 spec names arbor "cage" but does not list it
ZL = SPEC_["zLevels"]

# --------------------------------------------------------------------------- z levels (mm)
PLATE_Z = (-1.0, 0.0)
BR_TOP, BR_BOT = -4.0, -3.3          # bridge slab
FOOT_BOT = -1.0                       # feet land on the mainplate face
FOOT_TOP = -3.72                      # feet overlap up into the slab (hidden)
STEM_Z = SPEC_["arbors"]["stem"]["z"]
RIM_R = 17.75                         # bridge outer edge radius (plate r 18.3, step at 17.95)
GAP = 0.36                            # gap between barrel bridge and train bridge
ANGLAGE = 0.12
CORRIDOR = KO["stemCorridor"]


def tip_radius(g):
    if "tipRadius" in g:
        return g["tipRadius"]
    return g["z"] * g["m"] / 2 + (0.95 if g.get("pinion") else 1.3) * g["m"]


# every wheel/pinion that lives in the train space, as (name, xy, tip r, zRange)
TRAIN_SPACE = []
for _n, _g in SPEC_["gears"].items():
    _z0, _z1 = _g["zRange"]
    if _g.get("inCage") or (G02 and _g["arbor"] == "cage"):
        continue                    # G-02: everything on the cage axis is covered by cageSwing below
    if _z1 > -3.3 and _z0 < -1.0:
        TRAIN_SPACE.append((_n, ARB[_g["arbor"]], tip_radius(_g), (_z0, _z1)))
# things that are not gears but occupy the train space
TRAIN_SPACE += [
    ("barrelDrum", ARB["barrel"], SPEC_["gears"]["barrelTeeth"]["z"] * 0.2 / 2 + 0.26, tuple(ZL["barrelDrum"])),
]
if G02:
    TRAIN_SPACE += [("cageSwing", tuple(KO["cageSwing"]["center"]), KO["cageSwing"]["r"], tuple(KO["cageSwing"]["zRange"]))]
else:
    TRAIN_SPACE += [
        ("palletZone", ARB["pallet"], 3.0, (-2.25, -1.6)),          # pallet fork + pallet bridge (other agent)
        ("balanceSwing", tuple(KO["balanceSwing"]["center"]), KO["balanceSwing"]["r"], tuple(KO["balanceSwing"]["zRange"])),
    ]


# --------------------------------------------------------------------------- 2D geometry
def _ang(v):
    return math.atan2(v[1], v[0])


def belt(circles, max_deg=2.5, max_chord=0.22, line_step=0.3):
    """Smooth closed outline wrapped round a list of circles (cx, cy, r, s), CCW.
    s=+1: the outline goes round the circle with the circle inside the shape (convex lobe);
    s=-1: the circle is outside the shape (concave sweep). Consecutive circles are joined by
    common tangents, so the outline is G1 everywhere. Returns a list of (x, y)."""
    n = len(circles)
    tang = []
    for i in range(n):
        x1, y1, r1, s1 = circles[i]
        x2, y2, r2, s2 = circles[(i + 1) % n]
        p1, p2 = s1 * r1, s2 * r2
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        c = (p1 - p2) / L
        if abs(c) > 1:
            raise ValueError(f"no tangent between circle {i} and {(i + 1) % n}")
        a = math.atan2(dy, dx) - math.acos(c)
        nx, ny = math.cos(a), math.sin(a)
        tang.append(((x1 + p1 * nx, y1 + p1 * ny), (x2 + p2 * nx, y2 + p2 * ny)))
    pts = []
    for i in range(n):
        cx, cy, r, s = circles[i]
        pin = tang[i - 1][1]
        pout = tang[i][0]
        a0, a1 = _ang((pin[0] - cx, pin[1] - cy)), _ang((pout[0] - cx, pout[1] - cy))
        d = (a1 - a0) % (2 * math.pi) if s > 0 else -((a0 - a1) % (2 * math.pi))
        if abs(d) > 2 * math.pi - 1e-7:
            d = 0.0
        step = min(math.radians(max_deg), max_chord / max(r, 1e-6))
        k = max(1, int(math.ceil(abs(d) / step)))
        for j in range(k + 1):
            a = a0 + d * j / k
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        # tangent line to next circle
        q0, q1 = tang[i]
        L = math.hypot(q1[0] - q0[0], q1[1] - q0[1])
        m = int(L / line_step)
        for j in range(1, m):
            t = j / m
            pts.append((q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t))
    return dedupe(pts)


def dedupe(pts, eps=1e-4):
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < eps:
        out.pop()
    return out


def area(pts):
    return 0.5 * sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))


def ccw(pts):
    return pts if area(pts) > 0 else pts[::-1]


def cw(pts):
    return pts[::-1] if area(pts) > 0 else pts


def circ(c, r, n=None, phase=0.0):
    n = n or max(24, int(2 * math.pi * r / 0.12))
    n = min(n, 160)
    return [(c[0] + r * math.cos(phase + 2 * math.pi * i / n), c[1] + r * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)]


def inside(p, poly):
    x, y = p
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i - 1]
        x2, y2 = poly[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def poly_dist(p, poly):
    """Signed distance from p to polygon boundary (negative if inside)."""
    d = min(seg_dist(p, poly[i - 1], poly[i]) for i in range(len(poly)))
    return -d if inside(p, poly) else d


def circle_clear(poly, c, r):
    """Clearance between a polygon and a disc (negative = overlap)."""
    return poly_dist(c, poly) - r


def arc_pts(c, r, a0, a1, step_deg=1.0):
    k = max(2, int(abs(a1 - a0) / step_deg) + 1)
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / (k - 1))),
             c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / (k - 1)))) for i in range(k)]


def round_poly(pts, r, steps=5):
    """Fillet every corner of a closed polygon (quadratic Bezier approximation)."""
    out, n = [], len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        ax, ay = p0[0] - p1[0], p0[1] - p1[1]
        bx, by = p2[0] - p1[0], p2[1] - p1[1]
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        if la < 1e-9 or lb < 1e-9:
            continue
        cosang = max(-1, min(1, (ax * bx + ay * by) / (la * lb)))
        ang = math.acos(cosang)
        if math.pi - ang < 0.12:
            out.append(p1)
            continue
        d = min(r / math.tan(ang / 2), la * 0.45, lb * 0.45)
        s = (p1[0] + ax / la * d, p1[1] + ay / la * d)
        e = (p1[0] + bx / lb * d, p1[1] + by / lb * d)
        for k in range(steps + 1):
            t = k / steps
            out.append(((1 - t) ** 2 * s[0] + 2 * (1 - t) * t * p1[0] + t * t * e[0],
                        (1 - t) ** 2 * s[1] + 2 * (1 - t) * t * p1[1] + t * t * e[1]))
    return out


def rim_band(a0, a1, w, r_out=RIM_R, corner=0.35, step=0.8):
    """Foot wall along the rim: annular sector a0..a1 (deg), width w, rounded inner corners."""
    outer = arc_pts((0, 0), r_out, a0, a1, step)
    inner = arc_pts((0, 0), r_out - w, a1, a0, step)
    poly = outer + inner
    # round only the two inner corners (outer corners sit on the bridge outline)
    return ccw(round_poly(poly, corner, steps=4))


def polar(r, deg, c=(0.0, 0.0)):
    return (c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg)))


def rimc(deg, r):
    """Small convex corner circle internally tangent to the rim at angle deg."""
    x, y = polar(RIM_R - r + 1e-7, deg)
    return (x, y, r, +1)


# --------------------------------------------------------------------------- the layout
X_C = ARB["center"]
X_B = ARB["barrel"]
X_3 = ARB["third"]
X_4 = ARB["fourth"]
X_E = ARB["escape"]
X_P = ARB["pallet"]
X_BAL = ARB["balance"]
X_CW = ARB["crownWheel"]
BAL_R = KO["cageSwing"]["r"] if G02 else KO["balanceSwing"]["r"]
COCK = None if G02 else (tuple(KO["balanceCockFoot"]["center"]), KO["balanceCockFoot"]["r"])
WIND_X = SPEC_["stem"]["windingPinionX"]

LOBE_R = 3.05                     # barrel bridge lobe round the centre jewel
BAL_CLEAR = BAL_R + 0.06          # bridge edges hug the balance swing at this radius
SLOT = ((WIND_X, 0.0), 2.05)      # winding-pinion slot: circle cut out of the barrel bridge rim

THIRD_LOBE = 2.62                 # gap: barrel bridge concave round the third jewel ...
PILLAR = ((-3.6, -12.6), 1.4)
ESC_LOBE = 0.70                    # escape lobe radius (balance swing leaves 0.711)

BARREL_BRIDGE_CIRCLES = [
    (X_C[0], X_C[1], LOBE_R, +1),                         # lobe round the centre jewel
    (X_BAL[0], X_BAL[1], BAL_CLEAR + 0.3, -1),            # concave sweep above the balance
    (15.55, -3.05, 0.55, +1),                             # lower-right corner
    (SLOT[0][0], SLOT[0][1], SLOT[1], -1),                # winding pinion slot
    rimc(10.8, 0.45),                                     # corner back onto the rim
    (0.0, 0.0, RIM_R, +1),                                # rim, 3 o'clock round to 8 o'clock
    rimc(197.0, 0.5),                                     # rim corner at the gap
    (X_3[0], X_3[1], THIRD_LOBE, -1),                     # ... concave round the third jewel
]

TRAIN_BRIDGE_CIRCLES = [
    (X_3[0], X_3[1], THIRD_LOBE - GAP, +1),               # lobe round the third jewel
    rimc(201.6, 0.5),                                     # rim corner at the gap
    (0.0, 0.0, RIM_R, +1),                                # left foot arm on the rim
    rimc(224.0, 0.7),                                     # arm corner
    (-8.6, -15.6, 3.1, -1),                               # scallop under the arm
    (PILLAR[0][0], PILLAR[0][1], PILLAR[1], +1),          # pillar foot lobe
    (2.05, -9.7, 0.85, +1),                               # shoulder under the fourth jewel
    (X_BAL[0], X_BAL[1], BAL_CLEAR, -1),                  # hug the balance swing
    (X_E[0], X_E[1], ESC_LOBE, +1),                       # escape lobe
    (X_C[0], X_C[1], LOBE_R + GAP, -1),                   # gap round the centre lobe
]


def barrel_bridge_outline():
    return ccw(belt(BARREL_BRIDGE_CIRCLES))


def train_bridge_outline():
    return ccw(belt(TRAIN_BRIDGE_CIRCLES))


# feet (rim bands) and screws
FOOT_W = 1.75
SCREW_R = 16.62                       # screw circle radius on the rim feet
BARREL_FEET = [(21.0, 50.0), (101.0, 147.0), (156.0, 194.5)]
TRAIN_FEET = [(203.5, 222.0)]
BARREL_SCREWS = [polar(SCREW_R, 36.0), polar(SCREW_R, 124.0), polar(SCREW_R, 176.0)]
TRAIN_SCREWS = [polar(SCREW_R, 213.0), PILLAR[0]]

# jewels  (name, xy, jewel outer r, sink top r)
BRIDGE_JEWELS = {
    "barrel_bridge": [("center", X_C, 0.55, 1.05)],
    "train_bridge": [("third", X_3, 0.50, 0.98), ("fourth", X_4, 0.50, 0.98), ("escape", X_E, 0.38, 0.50)],
}
BARREL_ARBOR_HOLE_R = 0.95             # barrel arbor bridge journal r 0.90
BRIDGE_JEWEL_T = 0.28                 # bridge jewels: working face flush with the slab underside (-3.3)
BRIDGE_JEWEL_HOLE = {"center": 0.12, "third": 0.09, "fourth": 0.09, "escape": 0.075}


SCREW_HOLE_R = 0.80                   # bridge screw counterbore (head r 0.78)
SCREW_HEAD_R = 0.78
SCREW_SEAT_Z = -3.72                  # underside of the bridge-screw heads (top at -4.12)
CROWN_SCREW_HOLE_R = 0.40             # crown-wheel core screw, tapped into the barrel bridge
CHANNEL_X = (10.25, 17.6)             # barrel-bridge underside channel over the stem corridor
CHANNEL_Y = 1.68
CHANNEL_Z = -3.91                     # channel roof (corridor top is -3.9)
ENGRAVE_FONT = "/System/Library/Fonts/Supplemental/Copperplate.ttc"
ENGRAVING = [  # (text, size, xy, spacing)  -- raised gold, reads from the bridge side
    ("G-01", 1.25, (-10.7, 1.05), 1.05),
    ("SEVENTEEN  JEWELS", 0.46, (-10.7, -0.45), 1.08),
    ("UNADJUSTED", 0.40, (-10.7, -1.3), 1.15),
]

# click + click spring (on the barrel bridge top, at the ratchet's z)
RATCHET_TIP = 8.26
RATCHET_Z = 80
CLICK_Z = (-4.33, -4.03)
CLICK_SPRING_Z = (-4.27, -4.05)
CLICK_NOSE_DEG = (45 + 0.5) * 360.0 / RATCHET_Z         # a tooth gap at ratchet rotation 0
CLICK_PIVOT = polar(9.75, CLICK_NOSE_DEG - 17.0, X_B)
CLICK_SPRING_ROOT = polar(11.55, CLICK_NOSE_DEG - 21.0, X_B)
CLICK_SPRING_CONTACT_DEG = CLICK_NOSE_DEG - 4.5


def _bez(p0, p1, p2, n):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / n for i in range(n + 1)]]


def _click_outer_edge(n=16):
    B, th, P = X_B, CLICK_NOSE_DEG, CLICK_PIVOT
    ux, uy = P[0] - B[0], P[1] - B[1]
    L = math.hypot(ux, uy)
    q_out = (P[0] + ux / L * CLICK_BOSS_R, P[1] + uy / L * CLICK_BOSS_R)
    return _bez(polar(8.64, th + 0.9, B), polar(9.75, th - 5.5, B), q_out, n)


CLICK_BOSS_R = 0.72


def click_outline():
    B, th, P = X_B, CLICK_NOSE_DEG, CLICK_PIVOT
    pb = lambda r, d: polar(r, d, B)
    tip = pb(7.76, th)              # wolf-tooth gap root is r 7.67 at the nose angle
    lead = pb(8.34, th + 1.5)
    trail = pb(8.34, th - 1.5)
    outer = _click_outer_edge()
    a0 = math.degrees(math.atan2(P[1] - B[1], P[0] - B[0]))
    back = arc_pts(P, CLICK_BOSS_R, a0, a0 - 180.0, 6.0)
    inner = arc_pts(B, 8.36, th - 12.0, th - 1.5, 0.7)
    pts = [tip, lead] + outer + back[1:] + inner + [trail]
    return ccw(round_poly(dedupe(pts), 0.05, steps=3))


def click_spring_centerline():
    B = X_B
    oe = _click_outer_edge(40)
    k = int(len(oe) * 0.30)
    p, q = oe[k - 1], oe[k + 1]
    tx, ty = q[0] - p[0], q[1] - p[1]
    L = math.hypot(tx, ty)
    nx, ny = ty / L, -tx / L                    # right of travel = away from the ratchet
    if (oe[k][0] + nx - B[0]) ** 2 + (oe[k][1] + ny - B[1]) ** 2 < (oe[k][0] - B[0]) ** 2 + (oe[k][1] - B[1]) ** 2:
        nx, ny = -nx, -ny
    contact = (oe[k][0] + nx * 0.075, oe[k][1] + ny * 0.075)
    root = CLICK_SPRING_ROOT
    mx, my = (root[0] + contact[0]) / 2, (root[1] + contact[1]) / 2
    ox, oy = mx - B[0], my - B[1]
    ol = math.hypot(ox, oy)
    ctrl = (mx + ox / ol * 1.1, my + oy / ol * 1.1)
    return _bez(root, ctrl, contact, 40)[4:]          # blade starts inside the foot, clear of the screw


def click_spring_outline():
    cl = click_spring_centerline()
    n = len(cl)
    left, right = [], []
    for i, p in enumerate(cl):
        a = cl[max(0, i - 1)]
        b = cl[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, ty)
        nx, ny = -ty / L, tx / L
        t = i / (n - 1)
        w = 0.30 * (1 - t) + 0.13 * t
        left.append((p[0] + nx * w / 2, p[1] + ny * w / 2))
        right.append((p[0] - nx * w / 2, p[1] - ny * w / 2))
    # rounded tip pad
    tip = cl[-1]
    a = cl[-2]
    ang = math.degrees(math.atan2(tip[1] - a[1], tip[0] - a[0]))
    cap = arc_pts(tip, 0.065, ang - 90, ang + 90, 20)
    pts = left + cap[::-1] if False else left + list(reversed(arc_pts(tip, 0.065, ang + 90, ang - 90, 20))) + right[::-1]
    return ccw(dedupe(pts))


def click_spring_foot():
    """Wider root of the spring with its screw: a rounded pad round the root point."""
    return ccw(circ(CLICK_SPRING_ROOT, 0.62, 64))


def click_holes():
    return [(CLICK_PIVOT, 0.24), (CLICK_SPRING_ROOT, 0.24)]


def feet_polys(which):
    bands = BARREL_FEET if which == "barrel_bridge" else TRAIN_FEET
    out = [rim_band(a0, a1, FOOT_W) for a0, a1 in bands]
    if which == "train_bridge":
        out.append(ccw(circ(PILLAR[0], PILLAR[1], 96)))
    return out


STEM_BLOCK = dict(r_in=14.9, r_out=18.22, half_deg=13.5, chan=1.72, z=(-3.3, -0.8))
# stem pilot block: the stem's pilot (r 0.25, x 10.4..11.65) runs in a blind bore at z -2.6.
# Lower pedestal stays outside the setting wheel's lower teeth (r 1.695 about (12, 0), z -1.9..-1.42);
# the bored head overhangs them.
PILOT_BLOCK = dict(x_back=9.35, x_ped=10.2, x_front=11.2, half_w=0.85, z_top=-3.2, z_head=-1.98, bore_r=0.27)


def stem_block_cheeks():
    """Raised stem block on the plate's bridge side at 3 o'clock, below the stem corridor
    (y < -chan). The y > 0 side is left to the keyless setting lever and yoke. CCW outlines."""
    b = STEM_BLOCK
    a_in = math.degrees(math.asin(b["chan"] / b["r_in"]))
    a_out = math.degrees(math.asin(b["chan"] / b["r_out"]))
    pts = arc_pts((0, 0), b["r_out"], a_out, b["half_deg"], 0.8) + arc_pts((0, 0), b["r_in"], b["half_deg"], a_in, 0.8)
    pts = [(x, -y) for x, y in pts]
    return [ccw(round_poly(pts, 0.35))]


# mainplate features ------------------------------------------------------------------------
# plate jewels (name, xy, jewel r, hole r, dial-side sink top r)
PLATE_JEWELS = [
    ("center", X_C, 0.70, 0.41, 1.00),          # centre arbor plate journal r 0.38 passes through
    ("third", X_3, 0.45, 0.09, 0.80),
    ("fourth", X_4, 0.48, 0.12, 0.82),
    ("escape", X_E, 0.42, 0.08, 0.74),
    ("pallet", X_P, 0.42, 0.08, 0.74),
    ("balance", X_BAL, 0.50, 0.07, 0.95),
]
PLATE_JEWEL_T = 0.28                  # jewel thickness; working face flush with z -1.0
BARREL_BEARING_R = 0.64                # barrel arbor plate journal r 0.60
SETTING_HOLE_R = 0.60                  # bearing for the setting-wheel shank (r 0.55)
BARREL_RECESS_R = 8.15
DIAL_FEET = [polar(16.85, 97.0), polar(16.85, 283.0)]
MINUTE_POST_R, ISET_POST_R = 0.24, 0.29     # wheel bores 0.25 / 0.30
ISET_XY = (8.4, 0.0)                   # gears.json: (7.8, 0) does not mesh; post moved to (8.4, 0)
BANKING_PIN_HOLES = [(7.734, -7.2566), (7.3042, -8.0001)]   # escapement banking pins r 0.07
BANKING_PIN_HOLE_R = 0.075
KEYLESS_STUD_HOLES = [(12.5, 2.6), (14.875, 3.6), (10.35, 3.55)]   # keyless.json pivots
WINDING_POCKET = [(16.40, -1.2), (17.86, -1.2), (17.86, 1.2), (16.40, 1.2)]


def motion_recess():
    """Shallow dial-side recess under cannon pinion / hour wheel, minute wheel and the
    intermediate setting wheel, joined by concave waists."""
    m, i = ARB["minute"], ISET_XY
    w = [(1.7, -3.6, 0.6), (6.0, -3.5, 0.8), (10.0, -2.6, 0.6)]
    cs = [(0, 0, 3.35, +1), (w[0][0], w[0][1], w[0][2], -1), (m[0], m[1], 3.05, +1), (w[1][0], w[1][1], w[1][2], -1),
          (i[0], i[1], 2.45, +1), (w[2][0], w[2][1], w[2][2], -1), (12.0, 0.0, 2.25, +1),
          (w[2][0], -w[2][1], w[2][2], -1), (i[0], i[1], 2.45, +1), (w[1][0], -w[1][1], w[1][2], -1),
          (m[0], m[1], 3.05, +1), (w[0][0], -w[0][1], w[0][2], -1)]
    return ccw(belt(cs))


# --------------------------------------------------------------------------- G-02 (tourbillon) layout
# Overrides of the G-01 layout above, only when CALIBRE=g02 (spec/G02.md). The cage turns on the old
# balance axis; escape / pallet pivots, banking pins and the balance cock leave the plate and bridges.
X_CAGE = X_BAL
CAGE_R = BAL_R                       # keepOut.cageSwing r 5.6
PEDESTAL = dict(c=X_CAGE, r_in=0.78, r_out=2.25, z=(-1.12, -1.0))      # fixed-wheel seat on the plate
TB_Z = (-4.0, -3.5)                  # tourbillon bridge slab (cage.zLevels.tourbillonBridge)
TB_FOOT_R = 0.78
TB_FEET = []
if G02:
    PILLAR = ((-4.0, -12.85), 1.35)   # moved: the 84-tooth fourth wheel (tip 4.776, z -1.5..-1.36) passes 0.07 from the G-01 pillar
    TRAIN_BRIDGE_CIRCLES = [
        (X_3[0], X_3[1], THIRD_LOBE - GAP, +1),
        rimc(201.6, 0.5),
        (0.0, 0.0, RIM_R, +1),
        rimc(224.0, 0.7),
        (-8.6, -15.6, 3.1, -1),
        (PILLAR[0][0], PILLAR[0][1], PILLAR[1], +1),
        (2.05, -9.7, 0.85, +1),                           # shoulder under the fourth jewel
        (X_CAGE[0], X_CAGE[1], BAL_CLEAR, -1),            # hug the cage swing
        polar(BAL_CLEAR + 0.51, 149.97, X_BAL) + (0.5, +1),  # corner where the G-01 escape lobe was (tangent to the hug)
        (X_C[0], X_C[1], LOBE_R + GAP, -1),
    ]
    TRAIN_SCREWS = [polar(SCREW_R, 213.0), PILLAR[0]]
    BRIDGE_JEWELS = {
        "barrel_bridge": [("center", X_C, 0.55, 1.05)],
        "train_bridge": [("third", X_3, 0.50, 0.98), ("fourth", X_4, 0.50, 0.98)],
    }
    # cage lower pivot: jewel flush with the plate face, inside the pedestal ring; no cap jewel
    PLATE_JEWELS = [
        ("center", X_C, 0.70, 0.41, 1.00),
        ("third", X_3, 0.45, 0.09, 0.80),
        ("fourth", X_4, 0.48, 0.12, 0.82),
        ("cage", X_CAGE, 0.55, 0.10, 0.95),
    ]
    BANKING_PIN_HOLES = []
    ENGRAVING = [
        ("G-02", 1.25, (-10.7, 1.05), 1.05),
        ("NINETEEN  JEWELS", 0.46, (-10.7, -0.45), 1.08),
        ("UNADJUSTED", 0.40, (-10.7, -1.3), 1.15),
    ]
    TB_FEET = [polar(6.62, 219.0, X_CAGE), polar(6.62, 21.0, X_CAGE)]


def tourbillon_bridge_outline():
    """Slim bar across the cage: foot pads at TB_FEET, a round boss over the cage axis (chaton),
    concave waists on both sides of each arm. CCW, movement XY."""
    A, B, C = TB_FEET[0], TB_FEET[1], X_CAGE
    hub, foot = 1.02, TB_FOOT_R

    def waist(p, q, side, w=0.92, R=7.0):
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        ux, uy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(ux, uy)
        nx, ny = -uy / L * side, ux / L * side
        return (mx + nx * (R + w / 2), my + ny * (R + w / 2), R, -1)
    cs = [(A[0], A[1], foot, +1), waist(A, C, -1), (C[0], C[1], hub, +1), waist(C, B, -1), (B[0], B[1], foot, +1),
          waist(B, C, -1), (C[0], C[1], hub, +1), waist(C, A, -1)]
    return ccw(belt(cs))


def clearance_report(verbose=True):
    """Numeric checks: feet vs every wheel in the train space, bridge slabs vs keepOuts."""
    rows, ok = [], True
    for which in ("barrel_bridge", "train_bridge"):
        for k, poly in enumerate(feet_polys(which)):
            for name, c, r, zr in TRAIN_SPACE:
                d = circle_clear(poly, c, r)
                if d < 1.0:
                    rows.append((f"{which} foot{k}", name, round(d, 3)))
                    ok &= d >= 0.25
    outl = {"barrel_bridge": barrel_bridge_outline(), "train_bridge": train_bridge_outline()}
    for which, poly in outl.items():
        d = circle_clear(poly, X_BAL, BAL_R)
        rows.append((which, "balanceSwing", round(d, 3)))
        ok &= d >= 0.0
        if COCK:
            d = circle_clear(poly, COCK[0], COCK[1])
            rows.append((which, "balanceCockFoot", round(d, 3)))
            ok &= d >= 0.3
        for jn, jc, jr, sr in BRIDGE_JEWELS[which]:
            d = -poly_dist(jc, poly) - sr
            rows.append((which, f"jewel sink {jn} to edge", round(d, 3)))
            ok &= d >= 0.1
    # gap between the bridges
    a, b = outl["barrel_bridge"], outl["train_bridge"]
    gmin = min(poly_dist(p, b) for p in a)
    rows.append(("bridges", "min gap", round(gmin, 3)))
    ok &= gmin >= 0.25
    for which, scr in (("barrel_bridge", BARREL_SCREWS), ("train_bridge", TRAIN_SCREWS)):
        for s in scr:
            rows.append((which, f"screw {s[0]:.2f},{s[1]:.2f} to edge", round(-poly_dist(s, outl[which]), 3)))
    if verbose:
        for r in rows:
            print("  %-26s %-26s %s" % r)
        print("clearance", "OK" if ok else "FAIL")
    return ok, rows


# =========================================================================== BUILD (Blender only)
try:
    import bpy, bmesh
    from mathutils import Vector
    import watchlib as W
except ImportError:          # plain Python: layout only
    bpy = None

POLISH = "steel_polished"     # slot for polished anglage / sinks (see report: deviation)


def _inset(pts, d):
    """Offset a loop towards the material by d (material is on the LEFT of travel)."""
    if d == 0:
        return list(pts)
    n, out = len(pts), []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        e1 = (p1[0] - p0[0], p1[1] - p0[1])
        e2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1, l2 = math.hypot(*e1) or 1e-9, math.hypot(*e2) or 1e-9
        n1 = (-e1[1] / l1, e1[0] / l1)
        n2 = (-e2[1] / l2, e2[0] / l2)
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        ml = math.hypot(mx, my) or 1e-9
        mx, my = mx / ml, my / ml
        k = d / max(0.35, mx * n1[0] + my * n1[1])
        out.append((p1[0] + mx * k, p1[1] + my * k))
    return out


def loop(pts, lo=(0.0, 0.0), hi=(0.0, 0.0), lo_mat=0, hi_mat=0, wall_mat=0, hole=False):
    """Describe one boundary loop for prism(): lo/hi = (horizontal, vertical) chamfer at the
    z_lo / z_hi face; *_mat = material index of the chamfer / wall faces."""
    pts = cw(pts) if hole else ccw(pts)
    return dict(pts=pts, lo=lo, hi=hi, lo_mat=lo_mat, hi_mat=hi_mat, wall_mat=wall_mat)


def prism(name, loops, z_lo, z_hi, slots=("rhodium", POLISH), cap_mat=(0, 0)):
    """Solid between z_lo and z_hi from an outer loop + hole loops with PER-LOOP chamfers
    (a countersink is just a deep chamfer on a hole loop). Caps are filled with
    bmesh triangle_fill. Materials: slots[i]; caps use cap_mat (lo, hi)."""
    bm = bmesh.new()
    lo_edges, hi_edges = [], []
    for L in loops:
        pts = L["pts"]
        n = len(pts)
        rings = []          # (verts, material of the band ABOVE this ring towards the next)
        h, v = L["lo"]
        if h > 0 or v > 0:
            rings.append(([bm.verts.new((x, y, z_lo)) for x, y in _inset(pts, h)], L["lo_mat"]))
            rings.append(([bm.verts.new((x, y, z_lo + v)) for x, y in pts], L["wall_mat"]))
        else:
            rings.append(([bm.verts.new((x, y, z_lo)) for x, y in pts], L["wall_mat"]))
        h2, v2 = L["hi"]
        if h2 > 0 or v2 > 0:
            rings.append(([bm.verts.new((x, y, z_hi - v2)) for x, y in pts], L["hi_mat"]))
            rings.append(([bm.verts.new((x, y, z_hi)) for x, y in _inset(pts, h2)], 0))
        else:
            rings.append(([bm.verts.new((x, y, z_hi)) for x, y in pts], 0))
        for k in range(len(rings) - 1):
            a, b, m = rings[k][0], rings[k + 1][0], rings[k][1]
            for i in range(n):
                f = bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
                f.material_index = m
        for ring, store in ((rings[0][0], lo_edges), (rings[-1][0], hi_edges)):
            for i in range(n):
                e = bm.edges.get((ring[i], ring[(i + 1) % n]))
                store.append(e or bm.edges.new((ring[i], ring[(i + 1) % n])))
    for edges, m in ((lo_edges, cap_mat[0]), (hi_edges, cap_mat[1])):
        res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
        for f in res["geom"]:
            if isinstance(f, bmesh.types.BMFace):
                f.material_index = m
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for s in slots:
        ob.data.materials.append(W.mat(s))
    return W.shade(ob)


def lathe_at(name, profile, xy=(0.0, 0.0), seg=48, slot="steel_polished", rot=0.0):
    ob = W.lathe(name, profile, seg=seg, slot=slot)
    ob.rotation_euler.z = rot
    ob.location.x, ob.location.y = xy
    return W.apply(ob)


def jewel_profile(rj, t, rh, z_face, sgn, sink_r=None, sink_d=None):
    """Ruby doughnut. z_face = working (pivot-side) face; sgn = +1 if the oil sink faces +Z
    (plate jewels), -1 if it faces -Z (bridge jewels). Oil sink on the outer face, slight
    olive dome on the working face."""
    sink_r = sink_r or min(rj * 0.62, rh + 0.22)
    sink_d = sink_d or min(0.09, t * 0.35)
    c = min(0.03, rj * 0.08)
    pr = [(rh, 0.0), (rj - c, 0.0), (rj, c), (rj, t - c), (rj - c, t), (sink_r, t),
          (rh + 0.025, t - sink_d), (rh, t - sink_d - 0.02)]
    return [(r, z_face + sgn * z) for r, z in pr]


def jewel(name, xy, rj, t, rh, z_face, sgn, seg=48):
    return lathe_at(name, jewel_profile(rj, t, rh, z_face, sgn), xy, seg=seg, slot="ruby")


def screw(name, xy, seat_z, head_r=0.78, head_h=0.40, sgn=-1, slot_angle=0.0, shank=1.2, mat="blued_steel"):
    """Slotted watch screw. seat_z = underside of the head; the head rises towards sgn*Z.
    Chamfered head edge, polished flat top, slot across the top."""
    top = head_h
    pr = [(0, -shank), (0.30, -shank), (0.34, -shank + 0.05), (0.34, 0.0), (head_r - 0.03, 0.0),
          (head_r, 0.03), (head_r, top - 0.12), (head_r - 0.13, top - 0.01), (head_r - 0.16, top), (0, top)]
    pr = [(r, seat_z + sgn * z) for r, z in pr]
    ob = W.lathe(name, pr, seg=64, slot=mat)
    sw, sd = 0.17, 0.17
    zt = seat_z + sgn * top
    bpy.ops.mesh.primitive_cube_add(size=1)
    cut = bpy.context.active_object
    cut.scale = (head_r * 2.6, sw, sd * 2)
    cut.location = (0, 0, zt)
    W.apply(cut)
    W.boolean(ob, cut)
    ob.rotation_euler.z = slot_angle
    ob.location.x, ob.location.y = xy
    return W.apply(ob)


def text_mesh(body, size, xy, font="/System/Library/Fonts/Supplemental/Copperplate.ttc", z=-4.0, proud=0.022,
              rot_deg=0.0, spacing=1.0, slot="gold", from_below=True, res=3, bend=None):
    """Raised text as geometry, reading correctly when seen from -Z (bridge side) if
    from_below. bend=(centre, radius) wraps the line round an arc (text baseline on radius)."""
    cu = bpy.data.curves.new(body, "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size
    cu.space_character = spacing
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.resolution_u = res
    cu.extrude = (proud + 0.012) / 2
    ob = bpy.data.objects.new(body, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob = W.to_mesh(ob)
    me = ob.data
    for vt in me.vertices:
        x, y, zz = vt.co
        if from_below:
            x, zz = -x, -zz
        if bend:
            (cx, cy), R = bend
            a = math.radians(rot_deg) - x / R
            r = R + y
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        else:
            c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
            x, y = xy[0] + x * c - y * s, xy[1] + x * s + y * c
        zc = z - (proud - 0.012) / 2 if from_below else z + (proud - 0.012) / 2
        vt.co = (x, y, zc + zz)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    W.set_mat(ob, slot)
    return W.shade(ob, 40)


def report_tris(objs):
    for o in objs:
        print(f"  {o.name}: {W.tri_count(o)} tris")


def closeup(filename, center, radius, dirs, size=900, samples=48):
    """Close-up review render framed on a small invisible dummy around `center`."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=center, segments=8, ring_count=4)
    d = bpy.context.active_object
    d.hide_render = True
    paths = W.review(filename, target=[d], views=dirs, size=size, samples=samples, margin=1.0)
    bpy.data.objects.remove(d, do_unlink=True)
    return paths


# =========================================================================== published meta
def _r(p, n=3):
    return [round(p[0], n), round(p[1], n)]


def write_meta(path=None):
    path = path or os.path.join(ROOT, "spec", "meta", "g02" if G02 else "", "structure.json")
    bb, tb = barrel_bridge_outline(), train_bridge_outline()
    meta = {
        "note": "Structure group (mainplate, bridges, screws, jewels, click). Movement coordinates, mm. "
                "Outlines are CCW point lists of the bridge slab silhouette (before anglage).",
        "zLevels": {"plate": list(PLATE_Z), "bridgeSlab": [BR_TOP, BR_BOT], "feet": [BR_BOT, FOOT_BOT],
                    "screwHeads": [SCREW_SEAT_Z, SCREW_SEAT_Z - 0.40]},
        "anglage": ANGLAGE,
        "barrelBridge": {
            "outline": [_r(p) for p in bb],
            "feet": [{"rimArcDeg": list(a), "width": FOOT_W, "rOuter": RIM_R} for a in BARREL_FEET]
                    + [{"stemBlockCheeks": "the slab also rests on the mainplate stem-block cheeks, see mainplate.stemBlock"}],
            "screws": [_r(s, 4) for s in BARREL_SCREWS],
            "barrelArborHole": {"xy": _r(X_B, 4), "r": BARREL_ARBOR_HOLE_R,
                                "note": "barrel arbor upper journal must be <= r 1.0 between z -4.0 and -3.3; ratchet sits on the slab top z -4.0"},
            "crownWheelPost": {"xy": _r(X_CW, 4), "seatZ": BR_TOP, "screwHoleR": CROWN_SCREW_HOLE_R,
                               "note": "crown wheel sits on the slab top (z -4.0); its core + screw (gears group) screw into this hole. "
                                       "Under it the slab is only 0.09 thick: underside channel over the stem corridor."},
            "stemCorridorChannel": {"x": list(CHANNEL_X), "y": [-CHANNEL_Y, CHANNEL_Y], "roofZ": CHANNEL_Z},
            "windingPinionSlot": {"circle": {"xy": _r(SLOT[0], 4), "r": SLOT[1]},
                                  "note": "full-thickness cut-out at the 3 o'clock edge (open to the rim) so the winding pinion "
                                          "(stem z -2.6, pitch r 1.4) reaches the crown wheel rim"},
            "centerJewel": {"xy": [0, 0], "r": BRIDGE_JEWELS["barrel_bridge"][0][2], "hole": BRIDGE_JEWEL_HOLE["center"],
                            "z": [BR_BOT - BRIDGE_JEWEL_T, BR_BOT]},
            "engraving": [{"text": t, "size": sz, "xy": list(xy)} for t, sz, xy, sp in ENGRAVING],
        },
        "trainBridge": {
            "outline": [_r(p) for p in tb],
            "feet": [{"rimArcDeg": list(a), "width": FOOT_W, "rOuter": RIM_R} for a in TRAIN_FEET]
                    + [{"pillar": {"xy": _r(PILLAR[0]), "r": PILLAR[1]}}],
            "screws": [_r(s, 4) for s in TRAIN_SCREWS],
            "jewels": {n: {"xy": _r(c, 4), "r": jr, "sinkTopR": sr, "hole": BRIDGE_JEWEL_HOLE[n], "z": [BR_BOT - BRIDGE_JEWEL_T, BR_BOT]}
                       for n, c, jr, sr in BRIDGE_JEWELS["train_bridge"]},
            "balanceClearance": "outline stays >= %.2f from the balance axis (keepOut r %.1f)" % (BAL_CLEAR, BAL_R),
        },
        "gap": GAP,
        "mainplate": {
            "radius": 18.3, "rimStep": {"r": 17.95, "z": -0.75}, "rimChamferDial": 0.12,
            "plateJewels": {n: {"xy": _r(c, 4), "r": jr, "hole": rh, "z": [PLATE_Z[0], PLATE_Z[0] + PLATE_JEWEL_T],
                                "dialSinkTopR": sr} for n, c, jr, rh, sr in PLATE_JEWELS},
            "barrelBearing": {"xy": _r(X_B, 4), "r": BARREL_BEARING_R},
            "settingWheelCut": {"xy": _r(ARB["setting"]), "r": SETTING_HOLE_R},
            "barrelRecess": {"xy": _r(X_B, 4), "r": BARREL_RECESS_R, "floorZ": -0.92},
            "windingPinionPocket": {"poly": [list(p) for p in WINDING_POCKET], "floorZ": -0.92},
            "motionWorksRecess": {"floorZ": -0.08, "outline": [_r(p) for p in motion_recess()[::3]]},
            "dialFeetHoles": [{"xy": _r(d), "r": 0.38, "depthToZ": -0.90} for d in DIAL_FEET],
            "posts": {"minute": {"xy": _r(ARB["minute"]), "r": MINUTE_POST_R, "z": [0.0, 0.82]},
                      "intermediateSetting": {"xy": _r(ISET_XY), "r": ISET_POST_R, "z": [0.0, 0.45], "note": "at (8.4, 0) per gears.json, not the spec (7.8, 0)"}},
            "stemBlock": {"cheek": [_r(p) for p in stem_block_cheeks()[0]], "z": list(STEM_BLOCK["z"]),
                          "note": "raised block at the 3 o'clock rim below the stem corridor (y < -1.72); it is also a "
                                  "support for the barrel bridge. y > 0 is left to the keyless setting lever / yoke."},
            "stemPilotBlock": {"x": [PILOT_BLOCK["x_back"], PILOT_BLOCK["x_front"]], "halfWidthY": PILOT_BLOCK["half_w"],
                               "z": [PILOT_BLOCK["z_top"], -1.0], "headZ": [PILOT_BLOCK["z_top"], PILOT_BLOCK["z_head"]],
                               "pedestalX": [PILOT_BLOCK["x_back"], PILOT_BLOCK["x_ped"]],
                               "bore": {"axis": "x", "y": 0.0, "z": STEM_Z, "r": PILOT_BLOCK["bore_r"], "x": [PILOT_BLOCK["x_ped"], PILOT_BLOCK["x_front"]]},
                               "note": "blind bore for the stem pilot (r 0.25, x 10.4..11.65); the head overhangs the setting wheel's lower teeth"},
            "bankingPinHoles": [{"xy": list(h), "r": BANKING_PIN_HOLE_R, "fromZ": -1.0, "toZ": -0.10} for h in BANKING_PIN_HOLES],
            "keylessStudHoles": [{"xy": list(h), "r": 0.22, "fromZ": -1.0, "toZ": -0.10} for h in KEYLESS_STUD_HOLES],
            "balanceCockFoot": "left flat (no features inside keepOut.balanceCockFoot)",
        },
        "click": {"pivot": _r(CLICK_PIVOT, 4), "noseDeg": round(CLICK_NOSE_DEG, 3), "noseR": 7.76, "z": list(CLICK_Z),
                  "note": "nose sits in the ratchet tooth gap at %.2f deg about the barrel arbor with the ratchet at rotation 0; "
                          "ratchet winding (+) lifts it, (-) is blocked" % CLICK_NOSE_DEG},
        "clickSpring": {"root": _r(CLICK_SPRING_ROOT, 4), "z": list(CLICK_SPRING_Z)},
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(meta, open(path, "w"), indent=1)
    return path
