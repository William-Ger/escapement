"""Sliding (clutch) pinion, wind state x 14.3 .. 16.8 on the stem square.
Inner face: 14 crown (contrate) teeth for the setting wheel.  Middle: groove for the yoke.
Outer face: 12 Breguet ratchet teeth that drive the winding pinion.

The crown teeth are nominal trapezoids, additionally relieved by the envelope of the setting
wheel's lower teeth swept through the published ratio (theta_sw = -(14/20) psi, set state), so
no setting-wheel tooth passes through them at any spin angle.  The relief uses the gears group's
own outline (_gears_common.outline_for("settingWheel")) and lowerTeethZ from setting_wheel.json."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _keyless_common import *
import numpy as np
from _gears_common import outline_for

reset()
S = SP
r, gr = S["r"], S["groove_r"]
body = revolve_x("sp_body", [
    (S["face"], S["bore_r"]), (S["face"], r - 0.04), (S["face"] + 0.04, r),
    (S["gr0"] - 0.03, r), (S["gr0"], r - 0.03), (S["gr0"], gr + 0.03), (S["gr0"] + 0.03, gr),
    (S["gr1"] - 0.03, gr), (S["gr1"], gr + 0.03), (S["gr1"], r - 0.03), (S["gr1"] + 0.03, r),
    (S["br"] - 0.04, r), (S["br"], r - 0.05), (S["br"], S["bore_r"]),
], seg=112)

# square bush (the only part of the bore that is square)
h = 0.345
hole = round_corners([(h, h), (-h, h), (-h, -h), (h, -h)], 0.085, steps=3, min_angle=0.1)
bush = extrude("sp_bush", circle(0.62, 64), S["sq0"], S["sq1"], holes=[hole], chamfer=0.02, slot="steel_polished")
to_stem(bush)

# ---------------------------------------------------------------- crown teeth: nominal + envelope relief
n = S["crown_n"]
P = 2 * math.pi / n
SWC = np.array(SPEC["arbors"]["setting"]["xy"])
swj = os.path.join(PARTS_DIR, "setting_wheel.json")
SWZ = json.load(open(swj))["meta"].get("lowerTeethZ", [-1.9, -1.42]) if os.path.exists(swj) else [-1.9, -1.42]
pts = np.array(outline_for("settingWheel"))
ang = np.mod(np.arctan2(pts[:, 1], pts[:, 0]), 2 * np.pi)
rad = np.hypot(pts[:, 0], pts[:, 1])
o = np.argsort(ang, kind="stable")
ang, rad = ang[o], rad[o]
ang = np.concatenate([ang - 2 * np.pi, ang, ang + 2 * np.pi])
rad = np.concatenate([rad, rad, rad])

SHIFT = -PULL                                  # set-state x = authored x + SHIFT
X_TIP, X_FACE = S["x0"] + SHIFT, S["face"] + SHIFT      # 13.5, 13.8 in the set state
CLR = 0.02
NT, NR = 48, 9
th = np.arange(NT) * P / NT                    # one pitch, pinion frame, starting on a tooth centre
rr = np.linspace(S["crown_r"][0], S["crown_r"][1] - 0.01, NR)
TH, RR = np.meshgrid(th, rr, indexing="ij")    # (NT, NR)
xs = np.linspace(X_TIP - 0.25, X_FACE, 106)
env = np.full(TH.shape, -1e9)
for psi_deg in np.arange(30.0 - math.degrees(P) - 2, 152.0, 0.25):
    psi = math.radians(psi_deg)
    phi = -(14.0 / 20.0) * psi                 # setting-wheel rotation at this spin
    thw = TH + psi
    y = RR * np.cos(thw)
    z = SZ + RR * np.sin(thw)
    m = (z >= SWZ[0]) & (z <= SWZ[1])
    if not m.any():
        continue
    # setting-wheel local frame (rotate world by -phi about its axis)
    X = xs[None, None, :] - SWC[0]
    Y = (y - SWC[1])[:, :, None]
    c, s_ = math.cos(-phi), math.sin(-phi)
    lx, ly = c * X - s_ * Y, s_ * X + c * Y
    rho = np.hypot(lx, ly)
    a = np.mod(np.arctan2(ly, lx), 2 * np.pi)
    inside = rho < np.interp(a, ang, rad)
    xin = np.where(inside, xs[None, None, :], -1e9).max(axis=2)
    env = np.maximum(env, np.where(m, xin, -1e9))


def nominal(t):
    return X_FACE - (X_FACE - X_TIP) * crown_teeth_height(t, n)


NOM = np.vectorize(nominal)(TH)
TOP = np.maximum(NOM, env + CLR)
# removal-only smoothing of the relief (never adds material back)
for _ in range(2):
    avg = (np.roll(TOP, 1, 0) + TOP + np.roll(TOP, -1, 0)) / 3
    TOP = np.maximum(TOP, avg)
floor_hit = int((TOP > X_FACE - 0.005).sum() - (NOM > X_FACE - 0.005).sum())
TOP = np.minimum(TOP, X_FACE - 0.005)
# tooth-top width that survives at mid radius
mid = NR // 2
w_top = (np.isclose(TOP[:, mid], X_TIP)).sum() * (P / NT) * rr[mid]
log("crown teeth: setting-wheel lowerTeethZ", SWZ, "relief samples", int((TOP > NOM + 1e-6).sum()),
    "floor hits", floor_hit, "tooth-top width at r %.2f: %.3f mm" % (rr[mid], w_top))
assert w_top > 0.05, "crown tooth tops paper-thin"

thetas = [k * P + t for k in range(n) for t in th]
prof = [(X_FACE + 0.02 - SHIFT, S["crown_r"][0]), (X_FACE + 0.02 - SHIFT, rr[-1])] + [(0.0, rk) for rk in rr[::-1]]
jmap = {round(t, 9): j % NT for j, t in enumerate(thetas)}


def crown_mod(i, x, r_, t):
    if i < 2:
        return (x, r_)
    k = NR - 1 - (i - 2)
    return (float(TOP[jmap[round(t, 9)], k]) - SHIFT, r_)


ct = flat_walls(revolve_x("sp_crown", prof, thetas=thetas, mod=crown_mod))

# Breguet teeth on the outer face (sliding side of the mating surface)
bt = face_teeth("sp_breguet", BR_R[0], BR_R[1], S["br"] - 0.02, lambda t: breguet_surface(t) - 0.006, breguet_thetas())

export_part("sliding_pinion", [body, bush, ct, bt],
            meta={"crownTeethRelief": {"settingWheelOutline": "_gears_common.outline_for('settingWheel')",
                                       "lowerTeethZ": SWZ, "ratio": "theta_sw = -(14/20) psi", "clearance": CLR}})
review("keyless_sliding_pinion", views=((-1.0, -0.8, 0.6), (1.0, -0.7, 0.5)), size=900, margin=1.05)
review("keyless_sliding_pinion_axial", views=((-1.0, 0.0, 0.001),), size=900, margin=1.0)
