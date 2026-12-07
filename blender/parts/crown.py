"""Crown (wind state), x 22.0 .. 25.6 on the stem axis.  Fluted flank whose flutes run out
through the chamfers, domed polished end with a turned ring, case-side recess for the case tube
and a threaded inner pipe that the stem screws into."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _keyless_common import *

reset()
C = CROWN
x0, x1, R, N, D = C["x0"], C["x1"], C["R"], C["flutes"], C["depth"]
W = 0.31                     # flute half-width as a fraction of the flute pitch


def flute_r(t):
    """Outer radius vs angle: flat polished lands with round-bottomed flutes."""
    u = (t * N / (2 * math.pi)) % 1.0
    d = abs(u - 0.5)
    if d >= W:
        return R
    s = d / W
    return R - D * (1 - s ** 2) ** 0.5


def dense(a, b, n, incl_end=False):
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + (1 if incl_end else 0))]


def outward(ob):
    """Open revolved strips: make normals point away from the stem axis."""
    me = ob.data
    s = 0.0
    for p in me.polygons:
        c = p.center
        s += p.normal.y * c.y + p.normal.z * (c.z - SZ)
    if s < 0:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    return ob


# --- fluted band: from just below the flute root on the case side to just below it on the dome side
A0, A1 = (x0 + 0.35, 2.98), (x0 + 0.54, R)
B0, B1 = (24.72, R), (24.95, 2.95)
band_prof = dense(A0, A1, 12) + dense(A1, B0, 14) + dense(B0, B1, 14, incl_end=True)
# flute-aligned angular samples: land centre, land edges, then a round flute bottom
us = [0.0, 0.5 - W - 0.004, 0.5 - W + 0.004] + [0.5 + W * math.sin(math.pi / 2 * k / 4) * s for s in (-1,) for k in (3, 2, 1)] \
     + [0.5] + [0.5 + W * math.sin(math.pi / 2 * k / 4) for k in (1, 2, 3)] + [0.5 + W - 0.004, 0.5 + W + 0.004]
us = sorted(set(round(u, 6) for u in us))
thetas = [2 * math.pi * (k + u) / N for k in range(N) for u in us]
band = revolve_x("crown_band", band_prof, thetas=thetas, closed=False, slot="case_polished",
                 mod=lambda i, x, r, t: (x, min(r, flute_r(t))))
outward(band)
shade(band, angle=40)

# --- body: case-side face, recess, threaded pipe, the unfluted chamfer and the dome
dome = []
for k in range(0, 25):
    a = (math.pi / 2) * k / 24
    r = 2.95 * math.cos(a)
    x = 24.95 + (x1 - 24.95) * math.sin(a)
    if 1.47 < r < 1.63:                      # shallow turned ring on the dome
        x -= 0.025 * (1 - abs(r - 1.55) / 0.08)
    dome.append((x, r))
body_prof = ([(23.70, 0.0), (23.55, 0.44), (22.25, 0.44), (22.2, 0.49), (22.2, 0.75), (22.25, 0.80),
              (22.6, 0.80), (22.6, 1.38), (x0 + 0.04, 1.42), (x0, 1.46), (x0, 2.56), (x0 + 0.05, 2.62)]
             + dense((x0 + 0.05, 2.62), A0, 4, incl_end=True))
body = revolve_x("crown_body", body_prof, seg=120, closed=False, slot="case_polished")
outward(body)
cap = revolve_x("crown_cap", dome, seg=120, closed=False, slot="case_polished")
outward(cap)
shade(body, angle=40)
shade(cap, angle=40)

export_part("crown", [band, body, cap])
review("keyless_crown", views=((0.8, -1.0, 0.55), (-0.6, -1.0, 0.3)), size=900, margin=1.05)
review("keyless_crown_flutes", target=frame((24.2, -1.0, SZ + 2.2), (25.3, 1.0, SZ + 3.3)), views=((0.6, -1.0, 0.8),), size=900)
