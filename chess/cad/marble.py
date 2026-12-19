"""Procedural marble veins: 2D shapes in millimetres (shapely).

A vein field is a few bold veins that cross the whole slab in roughly one
direction, thinner secondary veins, branches that split off and taper, and a
web of fine cracks. Every stroke is at least MIN_FEATURE wide so a 0.4 mm
nozzle can lay it down; `printable()` removes what clipping leaves behind
that is too thin to print.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union

from params import MIN_FEATURE, MIN_ISLAND


class Wave:
    """Smooth 1D noise: a sum of sines with random phase."""

    def __init__(self, rng, wavelengths, amps):
        wl = np.asarray(wavelengths, float) * rng.uniform(0.8, 1.25, len(wavelengths))
        self.f = 2 * math.pi / wl
        self.p = rng.uniform(0, 2 * math.pi, len(wl))
        self.a = np.asarray(amps, float)

    def __call__(self, s):
        s = np.asarray(s, float)[..., None]
        return (self.a * np.sin(self.f * s + self.p)).sum(-1)


def jag(rng, n, ds, mean_seg=4.0, spread=0.22, smooth=1.2):
    """Piecewise heading offsets: the kinks that make a vein read as a crack."""
    out = np.zeros(n)
    i = 0
    while i < n:
        k = max(2, int(rng.exponential(mean_seg) / ds))
        out[i:i + k] = rng.normal(0, spread)
        i += k
    w = max(1, int(smooth / ds))
    return np.convolve(out, np.ones(w) / w, mode="same")


def walk(rng, start, heading, length, ds=0.4, meander=1.0, crackle=1.0):
    n = max(3, int(length / ds))
    s = np.arange(n) * ds
    big = Wave(rng, [160, 80, 38], [0.30, 0.20, 0.10])
    h = heading + meander * big(s) + crackle * jag(rng, n, ds)
    step = np.stack([np.cos(h), np.sin(h)], 1) * ds
    pts = np.asarray(start, float) + np.vstack([[0, 0], np.cumsum(step, 0)[:-1]])
    return pts, h, s


def stroke(pts, widths):
    """Variable-width ribbon along a polyline, round ends."""
    d = np.gradient(pts, axis=0)
    t = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nrm = np.stack([-t[:, 1], t[:, 0]], 1) * (widths[:, None] / 2)
    ring = np.vstack([pts + nrm, (pts - nrm)[::-1]])
    g = shapely.make_valid(Polygon(ring))
    caps = [Point(pts[0]).buffer(widths[0] / 2, 8), Point(pts[-1]).buffer(widths[-1] / 2, 8)]
    return unary_union([g, *caps])


def width_profile(rng, s, w0, wmin, taper_from=None):
    wv = Wave(rng, [60, 24, 9], [0.45, 0.30, 0.15])
    w = w0 * (0.62 + 0.38 * np.clip(wv(s), -1, 1))
    if taper_from is not None:               # branch: thins to its tip
        L = s[-1] if len(s) else 1
        f = np.clip(1 - s / max(L, 1e-6), 0, 1) ** 0.8
        w = wmin + (w - wmin) * f
    return np.maximum(w, wmin)


def vein_field(width, height, seed, density=1.0, direction=38.0, bold=1.0,
               wmin=MIN_FEATURE, n_main=None):
    """Veins over a width x height rectangle centred on the origin.

    Modelled on Portoro marble: a few bold veins that cross the slab roughly
    parallel, each shadowed by sister veins that split off and rejoin, a
    network of branches growing from them, and fine cracks that start on an
    existing vein so the whole web hangs together.
    """
    rng = np.random.default_rng(seed)
    th0 = math.radians(direction)
    diag = math.hypot(width, height)
    shapes = []
    anchors = []                 # (point, heading, width) along every vein so far

    def keep(pts, hdg, w):
        idx = np.arange(0, len(pts), 8)
        anchors.extend(zip(pts[idx], hdg[idx], w[idx]))

    def branch(pts, hdg, s, w, depth, max_len, rate):
        if depth == 0 or len(pts) < 20:
            return
        nb = rng.poisson(density * rate * s[-1] / 100)
        for _ in range(nb):
            i = rng.integers(len(pts) // 12, len(pts) - 1)
            side = rng.choice([-1, 1])
            hb = hdg[i] + side * math.radians(rng.uniform(14, 48))
            L = rng.uniform(0.35, 1.0) * max_len
            bp, bh, bs = walk(rng, pts[i], hb, L, meander=0.8, crackle=1.3)
            bw = width_profile(rng, bs, max(w[i] * rng.uniform(0.45, 0.75), wmin * 1.4),
                               wmin, taper_from=0)
            shapes.append(stroke(bp, bw))
            keep(bp, bh, bw)
            branch(bp, bh, bs, bw, depth - 1, max_len * 0.55, rate * 1.3)

    def sisters(pts, hdg, s, w):
        """Thinner veins running beside a bold one, parting and rejoining."""
        for _ in range(rng.integers(1, 3)):
            side = rng.choice([-1, 1])
            gap = Wave(rng, [70, 30], [1.0, 0.6])(s)
            on = gap > rng.uniform(0.0, 0.5)
            off = side * (1.0 + np.clip(gap, 0, None) * rng.uniform(2.5, 5.5))
            nrm = np.stack([-np.sin(hdg), np.cos(hdg)], 1)
            sp = pts + nrm * (off * on + (w / 2) * on * side)[:, None]
            sw = np.maximum(w * rng.uniform(0.3, 0.5), wmin)
            # draw each stretch where the sister is apart from the main vein
            edges = np.flatnonzero(np.diff(on.astype(int)))
            bounds = np.r_[0, edges + 1, len(on)]
            for a, b in zip(bounds[:-1], bounds[1:]):
                if on[a] and b - a > 10:
                    seg = sp[a:b]
                    # pinch back onto the main vein at both ends
                    seg = np.vstack([pts[a], seg, pts[b - 1]])
                    shapes.append(stroke(seg, np.r_[sw[a], sw[a:b], sw[b - 1]]))

    # bold veins: cross the whole slab, roughly parallel
    perp = np.array([-math.sin(th0), math.cos(th0)])
    along = np.array([math.cos(th0), math.sin(th0)])
    if n_main is None:
        n_main = max(1, round(3.4 * density ** 0.5 * min(width, height) / 260 + 0.3))
        span = min(diag, max(width, height) * 1.1)
    else:                        # spread the given number across the slab
        span = abs(width * math.sin(th0)) + abs(height * math.cos(th0))
    offs = (np.arange(n_main) - (n_main - 1) / 2) * (span / (n_main + 0.4))
    for o in offs:
        o += rng.uniform(-0.18, 0.18) * span / (n_main + 1)
        hd = th0 + math.radians(rng.uniform(-10, 10))
        start = perp * o - along * diag * 0.6
        pts, hdg, s = walk(rng, start, hd, diag * 1.2, meander=1.0, crackle=0.9)
        w = width_profile(rng, s, rng.uniform(2.2, 3.4) * bold, wmin)
        shapes.append(stroke(pts, w))
        keep(pts, hdg, w)
        sisters(pts, hdg, s, w)
        branch(pts, hdg, s, w, 3, 80, 2.2)

    # secondary veins, mostly starting on an existing vein
    for _ in range(rng.poisson(4 * density * width * height / 260 ** 2) + 1):
        if anchors and rng.random() < 0.7:
            p, h, _ = anchors[rng.integers(len(anchors))]
            start, hd = p, h + rng.choice([-1, 1]) * math.radians(rng.uniform(10, 35))
        else:
            start = rng.uniform(-0.6, 0.6, 2) * [width, height]
            hd = th0 + math.radians(rng.normal(0, 20))
        L = rng.uniform(60, 180)
        pts, hdg, s = walk(rng, start, hd, L, meander=1.1, crackle=1.1)
        w = width_profile(rng, s, rng.uniform(1.0, 1.6) * bold, wmin)
        fade = np.minimum(1, (s[-1] - s) / 25)       # fades out at the far end
        w = wmin + (w - wmin) * fade
        shapes.append(stroke(pts, w))
        keep(pts, hdg, w)
        branch(pts, hdg, s, w, 2, 40, 2.0)

    # fine cracks, each hanging off a vein
    for _ in range(rng.poisson(32 * density * width * height / 260 ** 2)):
        p, h, _ = anchors[rng.integers(len(anchors))]
        hd = h + rng.choice([-1, 1]) * math.radians(rng.uniform(20, 65))
        pts, _, s = walk(rng, p, hd, rng.uniform(6, 22), meander=0.3, crackle=1.8)
        shapes.append(stroke(pts, np.full(len(pts), wmin * rng.uniform(1.0, 1.2))))

    return unary_union(shapes).intersection(box(-width / 2, -height / 2, width / 2, height / 2))


def printable(g, wmin=MIN_FEATURE, min_area=MIN_ISLAND):
    """Drop slivers narrower than wmin, fill black gaps narrower than wmin,
    and drop specks smaller than min_area."""
    r = wmin / 2 * 0.92
    g = g.buffer(-r, 8).buffer(r, 8)          # open: thin slivers go
    g = g.buffer(r, 8).buffer(-r, 8)          # close: hairline black gaps go
    parts = [p for p in getattr(g, "geoms", [g]) if p.area >= min_area]
    return unary_union(parts)
