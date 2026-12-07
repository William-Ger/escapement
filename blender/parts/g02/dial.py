"""G-02 skeleton dial: no solid disc. A ruthenium chapter ring (r 13.6..17.6, z 1.0..1.4) with applied
polished baton markers (double at 12), a fine printed minute track and the brand / TOURBILLON in a light
print (slot `lume`), a floating small-seconds ring at 6 (centre (0, -7.5), r 3.3..4.2) on two slim arms,
and the tourbillon aperture (centre (9.2, -8.6), r 5.0) cutting the ring between 4 and 5 o'clock, framed
by a polished bevelled rim that is filleted onto the ring and the small-seconds ring. Everything inside
the chapter ring is open. No marker or print inside the aperture (the 4 and 5 batons fall in it).
Movement coordinates, STATIC."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CALIBRE", "g02")
from _case_common import *               # noqa: F401,F403  (watchlib + case helpers)
import _structure_common as S
from _skel_layout import DIAL, dial_layout, CAGE, SUB_C
from _skel_build import loops_from, centroid, mean_r

assert G02
reset()
z0, z1 = CASE["dial_z0"], CASE["dial_z1"]              # 1.0, 1.4
PH = CASE["print_h"]
BR_FONT = "Didot.ttc"
SM_FONT = "Bodoni 72.ttc"
AP_KEEP = DIAL["ap_rim"] + 0.25                         # nothing printed / applied within this of the cage axis
SLOTS = ("ruthenium", "steel_polished")


def in_aperture(pts, margin=0.0):
    return any(math.hypot(p[0] - CAGE[0], p[1] - CAGE[1]) < AP_KEEP + margin for p in pts)


# ---------------------------------------------------------------- body
G, D = dial_layout()


def rule(h):
    c = centroid(h)
    if math.hypot(c[0] - CAGE[0], c[1] - CAGE[1]) < 0.3 and abs(mean_r(h, CAGE) - DIAL["ap_r"]) < 0.1:
        return dict(hi=(0.28, 0.22), hi_mat=1, wall_mat=1, lo=(0.03, 0.03), lo_mat=1)   # the polished aperture rim
    return None


loops, outers, holes = loops_from(G, D, outer=dict(hi=(0.04, 0.04), hi_mat=1),
                                  hole=dict(hi=(0.09, 0.09), hi_mat=1, lo=(0.02, 0.02), lo_mat=1), hole_rule=rule)
assert len(outers) == 1, len(outers)
print("[dial] loops: outer %d, windows %d" % (len(outers), len(holes)))
body = S.prism("dial_body", loops, z0, z1, slots=SLOTS)
parts = [body]

# ---------------------------------------------------------------- applied batons (polished, bevelled)
MR0, MR1 = DIAL["markers"]
ZM = (z1 - 0.01, z1 + 0.15)


def baton(name, ang_deg, w, r0=MR0, r1=MR1, off=0.0):
    a = math.radians(ang_deg)
    u, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    pts = [(u[0] * r + n[0] * (off + s * w / 2), u[1] * r + n[1] * (off + s * w / 2))
           for r, s in ((r0, -1), (r1, -1), (r1, 1), (r0, 1))]
    if in_aperture(pts):
        return None
    pts = S.round_poly(pts, 0.05, steps=3)
    return S.prism(name, [S.loop(pts, hi=(0.06, 0.06), hi_mat=1)], *ZM, slots=("steel_polished", "steel_polished"))


markers = []
for h in range(12):
    ang = 90.0 - 30.0 * h
    if h == 0:
        for k, off in enumerate((-0.27, 0.27)):
            markers.append(baton("m12_%d" % k, ang, 0.30, off=off))
    else:
        markers.append(baton("m%d" % h, ang, 0.40 if h % 3 else 0.48))
skipped = [h for h, m in zip([0, 0] + list(range(1, 12)), markers) if m is None]
markers = [m for m in markers if m is not None]
print("[dial] markers:", len(markers), "skipped (aperture):", skipped)
parts += markers

# ---------------------------------------------------------------- printed minute track (light print)
T0, T1 = DIAL["track"]


def tick(name, r0, r1, w, ang_deg, c=(0.0, 0.0), zb=z1):
    a = math.radians(ang_deg)
    u, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    pts = [(c[0] + u[0] * r + n[0] * s * w / 2, c[1] + u[1] * r + n[1] * s * w / 2) for r, s in ((r0, -1), (r1, -1), (r1, 1), (r0, 1))]
    if in_aperture(pts):
        return None
    return S.prism(name, [S.loop(pts)], zb - 0.006, zb + PH, slots=("lume", "lume"))


track = []
for i in range(60):
    ang = 90.0 - 6.0 * i
    t = tick("t%d" % i, T0 - (0.12 if i % 5 == 0 else 0.0), T1, 0.11 if i % 5 == 0 else 0.05, ang)
    if t:
        track.append(t)
parts.append(join("track", track))

# ---------------------------------------------------------------- small seconds ring ticks
sub_ticks = []
jn = math.degrees(math.atan2(CAGE[1] - SUB_C[1], CAGE[0] - SUB_C[0]))       # junction with the aperture rim
for i in range(60):
    ang = 90.0 - 6.0 * i
    if abs((ang - jn + 180) % 360 - 180) < 11:
        continue
    big = i % 5 == 0
    r0, r1 = (3.42, 3.98) if i % 15 == 0 else ((3.48, 3.92) if big else (3.62, 3.9))
    w = 0.12 if i % 15 == 0 else (0.075 if big else 0.035)
    t = tick("s%d" % i, r0, r1, w, ang, c=SUB_C)
    if t:
        sub_ticks.append(t)
parts.append(join("sub_track", sub_ticks))

# ---------------------------------------------------------------- brand + TOURBILLON (light print on the ring)
brand = text_mesh("GERSTUNG", BR_FONT, 0.50, z1, spacing=1.25, res=4, name="brand", slot="lume")
arc_wrap(brand, 13.86, top=True)
tb = text_mesh("TOURBILLON", SM_FONT, 0.36, z1, spacing=1.7, res=3, name="tourbillon", slot="lume")
arc_wrap(tb, 14.36, top=False)
parts += [brand, tb]

S.report_tris(parts)
ob = export_part("dial", parts, meta=dict(calibre="G-02", style="skeleton", chapterRing=list(DIAL["ring"]),
                                          subRing={"center": list(SUB_C), "r": list(DIAL["sub"])},
                                          aperture={"center": list(CAGE), "r": DIAL["ap_r"], "rimR": DIAL["ap_rim"]},
                                          markers={"r": list(DIAL["markers"]), "z": list(ZM), "skippedHours": sorted(set(skipped))},
                                          track={"r": list(DIAL["track"])}, z=[z0, z1], lightPrintSlot="lume"))
if os.environ.get("CASE_RENDER", "1") == "1":
    os.makedirs(os.path.join(REVIEW_DIR, "tmp"), exist_ok=True)
    studio_shot(os.path.join(REVIEW_DIR, "dial_top.png"), (0, 0, 1.2), (0, -0.0001, 1), 160,
                lens=100, size=1300, samples=48, up=(0, 1, 0), exposure=0.0)
    studio_shot(os.path.join(REVIEW_DIR, "dial_aperture.png"), (9.0, -9.0, 1.2), (0.2, -0.35, 1), 160,
                lens=300, size=1000, samples=48, up=(0, 1, 0), exposure=0.0)
