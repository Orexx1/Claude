"""The board top and the marble cladding panels.

Each part is split by colour into separate bodies that share one
coordinate frame, so they load into the slicer as one multi-part object.
The parts print face down: the coloured face is the first 1.6 mm on the bed,
the plain backing above it, so tool changes happen only in those layers.
"""
import math
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate, scale
from shapely.ops import unary_union
from manifold3d import Manifold, CrossSection

import os
from params import *
from marble import vein_field, printable
from geom import extrude, to_cs

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = FontProperties(fname=os.path.join(HERE, "Cinzel.ttf"))


# ------------------------------------------------------------------ text
def text_shape(s, cap_h, cx, cy, angle=0.0, grow=0.12):
    """Outline of a string, its capital height cap_h, centred on (cx, cy)."""
    ref = TextPath((0, 0), "H", size=100, prop=FONT).get_extents()
    size = 100 * cap_h / ref.height
    tp = TextPath((0, 0), s, size=size, prop=FONT)
    g = Polygon()
    for ring in tp.to_polygons():
        if len(ring) >= 3:
            g = g.symmetric_difference(Polygon(ring).buffer(0))
    x0, y0, x1, y1 = g.bounds
    # centre horizontally on the glyph box, vertically on the cap height
    g = translate(g, -(x0 + x1) / 2, -cap_h / 2)
    g = rotate(g, angle, origin=(0, 0))
    return translate(g, cx, cy).buffer(grow, 6)


# ------------------------------------------------------------------ board face
def square(i, j):
    x0 = -4 * SQUARE + i * SQUARE
    y0 = -4 * SQUARE + j * SQUARE
    return box(x0, y0, x0 + SQUARE, y0 + SQUARE)


def board_face(seed=VEIN_SEED, grey=GREY_VEINS):
    """2D colour regions of the board's top face: dict colour -> geometry."""
    half = BOARD / 2
    field = 4 * SQUARE
    outer = box(-half, -half, half, half)
    dark = unary_union([square(i, j) for i in range(8) for j in range(8) if (i + j) % 2 == 0])
    light = unary_union([square(i, j) for i in range(8) for j in range(8) if (i + j) % 2 == 1])
    border = outer.difference(box(-field, -field, field, field))

    # gold line around the field
    a = field + RIM_GAP
    rim = box(-a - RIM_W, -a - RIM_W, a + RIM_W, a + RIM_W).difference(box(-a, -a, a, a))

    # notation: files along White's and Black's edges, ranks along both sides,
    # each turned to read from the nearest seat
    mid = field + RIM_GAP + RIM_W + (BORDER - RIM_GAP - RIM_W) / 2
    labels = []
    for k in range(8):
        c = -field + SQUARE * (k + 0.5)
        f, r = "abcdefgh"[k], str(k + 1)
        labels += [text_shape(f, LABEL_H, c, -mid, 0), text_shape(f, LABEL_H, c, mid, 180),
                   text_shape(r, LABEL_H, -mid, c, 0), text_shape(r, LABEL_H, mid, c, 180)]
    labels = unary_union(labels)

    stone = dark.union(border)
    veins = vein_field(BOARD, BOARD, seed)
    veins = veins.intersection(stone).difference(labels.buffer(1.0)).difference(rim.buffer(0.01))
    veins = printable(veins)
    gold = unary_union([veins, rim, labels]).intersection(outer)

    black = stone.difference(gold)
    # any black sliver too thin to print joins the gold beside it
    r = MIN_FEATURE / 2 * 0.92
    black_ok = black.buffer(-r, join_style='mitre', mitre_limit=5).buffer(
        r, join_style='mitre', mitre_limit=5).intersection(black)
    gold = stone.difference(black_ok)
    out = {"black": black_ok, "gold": gold, "white": light}

    if grey:
        gv = printable(vein_field(BOARD, BOARD, seed + 101, density=0.45, bold=0.45,
                                  direction=-30).intersection(light.buffer(-0.01)))
        out["grey"] = gv
        out["white"] = light.difference(gv)
    return out


def chamfered_block(w, h, t, c):
    """w x h x t slab with a c chamfer round its top edge."""
    a = CrossSection.square([w, h], center=True)
    lower = Manifold.extrude(a, t - c)
    top = Manifold.hull(Manifold.extrude(a, 0.01).translate([0, 0, t - c - 0.01]) +
                        Manifold.extrude(CrossSection.square([w - 2 * c, h - 2 * c], center=True),
                                         0.01).translate([0, 0, t - 0.01]))
    return lower + top


def colour_slab(face, w, h, t, backing="black", pegs=()):
    """Colour bodies of a face-up slab: face regions in the top COLOR_T,
    backing colour below, optional pegs (x, y) hanging under z = 0."""
    block = chamfered_block(w, h, t, EDGE_CHAMFER)
    parts = {}
    for colour, g in face.items():
        if g.is_empty:
            continue
        parts[colour] = extrude(g, t - COLOR_T, t) ^ block
    back = Manifold.extrude(CrossSection.square([w, h], center=True), t - COLOR_T)
    for x, y in pegs:
        back += Manifold.cylinder(PEG_L + 0.01, PEG_D / 2, PEG_D / 2, 32).translate([x, y, -PEG_L])
    parts[backing] = parts.get(backing, Manifold()) + back
    return parts


BOARD_PEGS = [(sx * (FRAME / 2 - WALL / 2), sy * 80) for sx in (-1, 1) for sy in (-1, 1)]


def board_parts(**kw):
    return colour_slab(board_face(**kw), BOARD, BOARD, BOARD_T, pegs=BOARD_PEGS)


# ------------------------------------------------------------------ cladding
SIDE_LEN = BOARD                         # side panels run the full depth
SIDE_H = FRAME_H
FRONT_W = FRAME - 2 * FACE_GAP
FRONT_H = FRAME_H - 2 * FACE_GAP
SIDE_PEGS = [(u, 0) for u in (-90, 0, 90)]   # panel-local (u, v from centre)
FRONT_PEGS = [(-80, 0), (80, 0)]


def pull_notch(w, h):
    """Half-oval finger notch centred on the top edge of a w x h panel."""
    n = scale(Polygon([(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, 72)]),
              PULL_W / 2, PULL_D, origin=(0, 0))
    return translate(n, 0, h / 2)


def panel_face(w, h, seed, notch=False):
    outer = box(-w / 2, -h / 2, w / 2, h / 2)
    veins = vein_field(w, h, seed, density=0.45, bold=0.8, direction=9, n_main=2).intersection(outer)
    gold = printable(veins)
    if notch:
        n = pull_notch(w, h)
        trim = n.buffer(RIM_W, 16).difference(n)
        gold = unary_union([gold.difference(n.buffer(RIM_W + 1.0)), trim]).intersection(outer)
    black = outer.difference(gold)
    if notch:
        black = black.difference(pull_notch(w, h))
    r = MIN_FEATURE / 2 * 0.92
    black_ok = black.buffer(-r, join_style='mitre', mitre_limit=5).buffer(
        r, join_style='mitre', mitre_limit=5).intersection(black)
    gold = outer.difference(black_ok)
    if notch:
        gold = gold.difference(pull_notch(w, h))
    return {"black": black_ok, "gold": gold}


def panel_parts(w, h, seed, notch=False, pegs=()):
    face = panel_face(w, h, seed, notch)
    parts = colour_slab(face, w, h, PANEL_T, pegs=pegs)
    if notch:
        cut = extrude(pull_notch(w, h), -PEG_L - 1, PANEL_T + 1)
        parts = {k: v - cut for k, v in parts.items()}
    return parts


def side_panel_parts(seed):
    return panel_parts(SIDE_LEN, SIDE_H, seed, pegs=SIDE_PEGS)


def front_panel_parts(seed):
    return panel_parts(FRONT_W, FRONT_H, seed, notch=True, pegs=FRONT_PEGS)
