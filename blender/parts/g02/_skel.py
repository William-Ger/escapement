"""G-02 skeleton toolkit: 2D signed-distance layouts (pure numpy, runs in Blender's bundled python
too) -> contour loops for _structure_common.prism().

A layout is a signed distance field on a grid (negative = metal). Primitives: discs, rings, arc
bands, variable-width strokes, polygons. Smooth union (smin) leaves real fillets where arms meet
bosses; smooth subtraction (smax) rounds the cut corners. contour() runs marching squares at 0,
chains the segments into closed loops, simplifies them (Douglas-Peucker) and says which loop is
the outer edge and which are windows.

preview_png() writes a quick top-view PNG (dial side up, +X right) with overlays, for laying out
by eye before anything is built in Blender.
"""
import math, struct, zlib
import numpy as np


class Grid:
    def __init__(self, x0, y0, x1, y1, h=0.02):
        self.h = h
        self.x = np.arange(x0, x1 + h * 0.5, h)
        self.y = np.arange(y0, y1 + h * 0.5, h)
        self.X, self.Y = np.meshgrid(self.x, self.y)      # [iy, ix]


# ------------------------------------------------------------------ primitives (negative inside)
def disc(G, c, r):
    return np.hypot(G.X - c[0], G.Y - c[1]) - r


def ring(G, c, r0, r1):
    d = np.hypot(G.X - c[0], G.Y - c[1])
    return np.abs(d - (r0 + r1) / 2) - (r1 - r0) / 2


def _wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def arc_band(G, c, R, w, a0, a1, caps="round"):
    """Band of width w on the circle (c, R) from a0 to a1 (degrees, CCW). Round or flat caps."""
    dx, dy = G.X - c[0], G.Y - c[1]
    d = np.hypot(dx, dy)
    a0r, a1r = math.radians(a0), math.radians(a1)
    span = (a1r - a0r) % (2 * math.pi) or 2 * math.pi
    t = (np.arctan2(dy, dx) - a0r) % (2 * math.pi)
    inside = t <= span
    band = np.abs(d - R) - w / 2
    e0 = (c[0] + R * math.cos(a0r), c[1] + R * math.sin(a0r))
    e1 = (c[0] + R * math.cos(a1r), c[1] + R * math.sin(a1r))
    if caps == "round":
        cap = np.minimum(np.hypot(G.X - e0[0], G.Y - e0[1]), np.hypot(G.X - e1[0], G.Y - e1[1])) - w / 2
    else:
        cap = np.full_like(band, 1e3)
    return np.where(inside, band, cap)


def stroke(G, pts, w0, w1=None, wfun=None):
    """Variable-width stroke along a polyline: width w0 at the start .. w1 at the end (linear in
    arc length), or wfun(t) for t in 0..1. Round ends."""
    pts = np.asarray(pts, float)
    seg = np.hypot(*(pts[1:] - pts[:-1]).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    L = s[-1]
    w1 = w0 if w1 is None else w1
    wf = wfun or (lambda t: w0 + (w1 - w0) * t)
    out = np.full(G.X.shape, 1e3)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ab = b - a
        l2 = max(ab @ ab, 1e-12)
        tt = np.clip(((G.X - a[0]) * ab[0] + (G.Y - a[1]) * ab[1]) / l2, 0, 1)
        qx, qy = a[0] + tt * ab[0], a[1] + tt * ab[1]
        tg = (s[i] + tt * seg[i]) / L
        dd = np.hypot(G.X - qx, G.Y - qy) - wf(tg) / 2
        out = np.minimum(out, dd)
    return out


def bezier(p0, p1, p2, n=40, p3=None):
    """Quadratic (or cubic with p3) Bezier as a point list."""
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = np.array(p0, float), np.array(p1, float), np.array(p2, float)
    if p3 is None:
        return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
    p3 = np.array(p3, float)
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3


def arc(c, R, a0, a1, n=60):
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([c[0] + R * np.cos(a), c[1] + R * np.sin(a)], 1)


def polygon(G, pts):
    """Signed distance to a closed polygon (negative inside)."""
    P = np.asarray(pts, float)
    d = np.full(G.X.shape, 1e9)
    inside = np.zeros(G.X.shape, bool)
    n = len(P)
    for i in range(n):
        a, b = P[i - 1], P[i]
        ab = b - a
        l2 = max(ab @ ab, 1e-12)
        tt = np.clip(((G.X - a[0]) * ab[0] + (G.Y - a[1]) * ab[1]) / l2, 0, 1)
        d = np.minimum(d, np.hypot(G.X - a[0] - tt * ab[0], G.Y - a[1] - tt * ab[1]))
        cond = (a[1] > G.Y) != (b[1] > G.Y)
        xint = (b[0] - a[0]) * (G.Y - a[1]) / np.where(np.abs(b[1] - a[1]) < 1e-12, 1e-12, b[1] - a[1]) + a[0]
        inside ^= cond & (G.X < xint)
    return np.where(inside, -d, d)


# ------------------------------------------------------------------ combinators
def smin(a, b, k):
    """Polynomial smooth minimum (union with a fillet of about k)."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def union(*fs, k=0.0):
    out = fs[0]
    for f in fs[1:]:
        out = smin(out, f, k)
    return out


def cut(a, b, k=0.0):
    """a minus b (b negative inside), rounded with k."""
    return -smin(-a, b, k)


def intersect(a, b, k=0.0):
    return -smin(-a, -b, k)


# ------------------------------------------------------------------ contours
def contour(G, D, tol=0.004, max_seg=0.2):
    """Loops of D = 0. Returns (outers, holes): lists of CCW / CW point lists (metal on the left of
    travel for outers, i.e. holes are CW so prism() gets them as hole loops after loop(hole=True))."""
    D = np.where(np.abs(D) < 1e-9, 1e-9, D)
    ny, nx = D.shape
    x, y = G.x, G.y
    # crossing points on horizontal edges (iy, ix)-(iy, ix+1) and vertical edges (iy, ix)-(iy+1, ix)
    def hpt(iy, ix):
        a, b = D[iy, ix], D[iy, ix + 1]
        t = a / (a - b)
        return (x[ix] + t * G.h, y[iy])

    def vpt(iy, ix):
        a, b = D[iy, ix], D[iy + 1, ix]
        t = a / (a - b)
        return (x[ix], y[iy] + t * G.h)

    neg = D < 0
    code = (neg[:-1, :-1] * 1) | (neg[:-1, 1:] * 2) | (neg[1:, 1:] * 4) | (neg[1:, :-1] * 8)
    cells = np.argwhere((code != 0) & (code != 15))
    # edge ids: ('h', iy, ix) bottom=(iy,ix) top=(iy+1,ix) ; ('v', iy, ix) left=(iy,ix) right=(iy,ix+1)
    nxt = {}
    # oriented segments with metal (neg) on the LEFT: for each cell, standard table
    for iy, ix in cells:
        c = code[iy, ix]
        B, R, T, L = ("h", iy, ix), ("v", iy, ix + 1), ("h", iy + 1, ix), ("v", iy, ix)
        # corners: 1 = bottom-left, 2 = bottom-right, 4 = top-right, 8 = top-left
        tab = {1: [(B, L)], 2: [(R, B)], 3: [(R, L)], 4: [(T, R)], 6: [(T, B)], 7: [(T, L)],
               8: [(L, T)], 9: [(B, T)], 11: [(R, T)], 12: [(L, R)], 13: [(B, R)], 14: [(L, B)]}
        if c in tab:
            segs = tab[c]
        else:   # saddles 5 / 10: decide by the centre value
            ctr = D[iy:iy + 2, ix:ix + 2].mean() < 0
            if c == 5:
                segs = [(B, L), (T, R)] if not ctr else [(T, L), (B, R)]
            else:
                segs = [(R, B), (L, T)] if not ctr else [(R, T), (L, B)]
        for a, b in segs:
            nxt[a] = b
    loops = []
    seen = set()
    for start in list(nxt.keys()):
        if start in seen:
            continue
        lp, e = [], start
        while e not in seen:
            seen.add(e)
            lp.append(e)
            e = nxt.get(e)
            if e is None:
                break
        if len(lp) < 6:
            continue
        pts = [hpt(k[1], k[2]) if k[0] == "h" else vpt(k[1], k[2]) for k in lp]
        loops.append(pts)
    outers, holes = [], []
    for pts in loops:
        pts = simplify(pts, tol, max_seg)
        a = area(pts)
        # metal on the left of travel: CCW loop = outer boundary, CW loop = window
        (outers if a > 0 else holes).append(pts)
    return outers, holes


def area(pts):
    return 0.5 * sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))


def _dp(P, tol):
    if len(P) < 3:
        return P
    a, b = P[0], P[-1]
    ab = b - a
    L = np.hypot(*ab)
    if L < 1e-12:
        d = np.hypot(*(P - a).T)
    else:
        d = np.abs(ab[0] * (P[:, 1] - a[1]) - ab[1] * (P[:, 0] - a[0])) / L
    i = int(np.argmax(d))
    if d[i] > tol:
        return np.vstack([_dp(P[:i + 1], tol)[:-1], _dp(P[i:], tol)])
    return np.vstack([a, b])


def simplify(pts, tol=0.004, max_seg=0.2):
    P = np.asarray(pts, float)
    # split the closed loop at two far points
    i0 = 0
    i1 = int(np.argmax(np.hypot(*(P - P[0]).T)))
    A = _dp(P[i0:i1 + 1], tol)
    B = _dp(np.vstack([P[i1:], P[:1]]), tol)
    Q = np.vstack([A[:-1], B[:-1]])
    out = []
    for i in range(len(Q)):
        p, q = Q[i], Q[(i + 1) % len(Q)]
        n = max(1, int(math.ceil(np.hypot(*(q - p)) / max_seg)))
        for k in range(n):
            out.append(tuple(p + (q - p) * k / n))
    return out


def loop_min_width(G, D):
    """Rough minimum metal width: 2 * max inscribed distance along thin parts is not cheap; instead
    report the smallest local maximum of -D along metal ridges (half-width) via a 3x3 test."""
    M = -D
    core = M[1:-1, 1:-1]
    ridge = (core > 0)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                ridge &= core >= M[1 + dy:M.shape[0] - 1 + dy, 1 + dx:M.shape[1] - 1 + dx]
    vals = core[ridge]
    return 2 * float(vals.min()) if vals.size else None


# ------------------------------------------------------------------ preview PNG
def _png(path, img):
    h, w, _ = img.shape
    raw = b"".join(b"\x00" + img[i].tobytes() for i in range(h))
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


class Canvas:
    """Top view, dial side up. layers drawn in order."""
    def __init__(self, x0, y0, x1, y1, px=1100, bg=(20, 22, 26)):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.s = px / (x1 - x0)
        self.w, self.h = px, int(round((y1 - y0) * self.s))
        self.img = np.zeros((self.h, self.w, 3), np.float32)
        self.img[:] = bg
        jx = np.arange(self.w) + 0.5
        iy = np.arange(self.h) + 0.5
        self.X = x0 + jx[None, :] / self.s
        self.Y = y1 - iy[:, None] / self.s
        self.X = np.broadcast_to(self.X, (self.h, self.w))
        self.Y = np.broadcast_to(self.Y, (self.h, self.w))

    def field(self, G, D, col, alpha=1.0, edge=None):
        ix = np.clip(np.round((self.X - G.x[0]) / G.h).astype(int), 0, len(G.x) - 1)
        iy = np.clip(np.round((self.Y - G.y[0]) / G.h).astype(int), 0, len(G.y) - 1)
        v = D[iy, ix]
        inb = (self.X >= G.x[0]) & (self.X <= G.x[-1]) & (self.Y >= G.y[0]) & (self.Y <= G.y[-1])
        m = (v < 0) & inb
        self.img[m] = self.img[m] * (1 - alpha) + np.array(col, np.float32) * alpha
        if edge is not None:
            e = (np.abs(v) < 0.9 / self.s * 1.2) & inb
            self.img[e] = edge

    def circle(self, c, r, col, w=1.2, fill=None, alpha=0.35):
        d = np.hypot(self.X - c[0], self.Y - c[1])
        if fill is not None:
            m = d < r
            self.img[m] = self.img[m] * (1 - alpha) + np.array(fill, np.float32) * alpha
        m = np.abs(d - r) < w / self.s
        self.img[m] = col

    def poly(self, pts, col, w=1.0):
        P = np.asarray(pts, float)
        for i in range(len(P)):
            a, b = P[i - 1], P[i]
            ab = b - a
            l2 = max(ab @ ab, 1e-12)
            x0, x1 = min(a[0], b[0]) - 0.1, max(a[0], b[0]) + 0.1
            y0, y1 = min(a[1], b[1]) - 0.1, max(a[1], b[1]) + 0.1
            j0, j1 = max(0, int((x0 - self.x0) * self.s)), min(self.w, int((x1 - self.x0) * self.s) + 1)
            i0, i1 = max(0, int((self.y1 - y1) * self.s)), min(self.h, int((self.y1 - y0) * self.s) + 1)
            if j1 <= j0 or i1 <= i0:
                continue
            X, Y = self.X[i0:i1, j0:j1], self.Y[i0:i1, j0:j1]
            t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / l2, 0, 1)
            d = np.hypot(X - a[0] - t * ab[0], Y - a[1] - t * ab[1])
            sub = self.img[i0:i1, j0:j1]
            sub[d < w / self.s] = col

    def save(self, path):
        _png(path, np.clip(self.img, 0, 255).astype(np.uint8))


def thin_spots(G, D, w=0.8, core=0.15):
    """Where is the metal narrower than w? Morphological opening by a disc of radius w/2 (erode = SDF
    threshold, dilate = FFT convolution); metal lost by the opening and lying more than `core` inside
    the edge is a thin arm (corner rounding stays within ~0.12 of the edge). Returns [(x, y, width)]."""
    r = w / 2
    M = -D
    E = (M > r).astype(np.float64)
    n = int(math.ceil(r / G.h))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    K = ((xx * xx + yy * yy) * G.h * G.h <= r * r).astype(np.float64)
    sh = (E.shape[0] + K.shape[0] - 1, E.shape[1] + K.shape[1] - 1)
    C = np.fft.irfft2(np.fft.rfft2(E, sh) * np.fft.rfft2(K, sh), sh)[n:n + E.shape[0], n:n + E.shape[1]]
    opened = C > 0.5
    lost = (M > core) & ~opened
    out = []
    if lost.any():
        iy, ix = np.nonzero(lost)
        # one report per ~0.5 mm cell: the narrowest (2 * max inscribed there ~ 2 * M on the ridge)
        cells = {}
        for a, b in zip(iy, ix):
            key = (int(G.y[a] // 0.5), int(G.x[b] // 0.5))
            if key not in cells or M[a, b] > cells[key][2]:
                cells[key] = (float(G.x[b]), float(G.y[a]), float(M[a, b]))
        out = [(round(x, 2), round(y, 2), round(2 * m, 3)) for x, y, m in cells.values()]
    return out
