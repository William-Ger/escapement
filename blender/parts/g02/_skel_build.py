"""Blender half of the G-02 skeleton toolkit: distance-field layouts -> chamfered prisms."""
import math
import _structure_common as S
from _skel import contour, area


def loops_from(G, D, outer=None, hole=None, hole_rule=None, tol=0.008, max_seg=0.3):
    """prism() loops from the zero contour of D. outer / hole: loop() kwargs; hole_rule(pts) may
    return per-window kwargs (e.g. a wide polished chamfer on one window)."""
    outer = outer or {}
    hole = hole or {}
    outers, holes = contour(G, D, tol=tol, max_seg=max_seg)
    L = [S.loop(o, **outer) for o in outers]
    for h in holes:
        kw = hole_rule(h) if hole_rule else None
        L.append(S.loop(h, hole=True, **(kw if kw is not None else hole)))
    return L, outers, holes


def centroid(pts):
    x = sum(p[0] for p in pts) / len(pts)
    y = sum(p[1] for p in pts) / len(pts)
    return x, y


def mean_r(pts, c):
    return sum(math.hypot(p[0] - c[0], p[1] - c[1]) for p in pts) / len(pts)


def is_circle(pts, c, r, tol=0.08):
    return all(abs(math.hypot(p[0] - c[0], p[1] - c[1]) - r) < tol for p in pts)


def seat_margin(G, D, c, r):
    """Metal left round a seat of radius r centred at c (min over the seat circle of -D - 0); < 0 = the
    seat breaks out of the metal."""
    vals = []
    for k in range(48):
        a = 2 * math.pi * k / 48
        x, y = c[0] + r * math.cos(a), c[1] + r * math.sin(a)
        ix = int(round((x - G.x[0]) / G.h))
        iy = int(round((y - G.y[0]) / G.h))
        vals.append(-float(D[iy, ix]))
    return min(vals)


def check_seats(G, D, seats, need=0.12, label=""):
    bad = []
    for name, c, r in seats:
        m = seat_margin(G, D, c, r)
        print("  [seat] %-14s %-22s r %.2f  metal round it %.3f" % (label, name, r, m))
        if m < need:
            bad.append((name, round(m, 3)))
    assert not bad, (label, bad)
