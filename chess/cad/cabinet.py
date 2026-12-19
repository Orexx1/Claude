"""The cabinet under the board: frame, two drawers, and fitted piece trays.

World frame: centred on the origin, z = 0 on the table. White's drawer opens
toward -y, Black's toward +y; both drawers and both trays are the same part.

Drawer-local frame: x centred, y = 0 at the outside of the drawer's front
wall and rising toward the back, z = 0 under the drawer.
"""
import numpy as np
from manifold3d import CrossSection, Manifold, OpType

from params import *
from pieces import whole, PIECES
from board import (BOARD_PEGS, SIDE_PEGS, FRONT_PEGS, FRONT_W, FRONT_H, SIDE_LEN, SIDE_H,
                   pull_notch)
from geom import extrude


def cube(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def hole_x(x0, x1, y, z, d=PEG_HOLE_D):
    """Horizontal round hole along x."""
    return Manifold.cylinder(x1 - x0, d / 2, d / 2, 32).rotate([0, 90, 0]).translate([x0, y, z])


def hole_y(y0, y1, x, z, d=PEG_HOLE_D):
    return Manifold.cylinder(y1 - y0, d / 2, d / 2, 32).rotate([-90, 0, 0]).translate([x, y0, z])


# ------------------------------------------------------------------ frame
H = FRAME / 2                      # 127
IN = H - WALL                      # 122: inner face of the side walls


def frame():
    m = cube(-H, -H, 0, H, H, FLOOR)
    for s in (-1, 1):
        m += cube(min(s * IN, s * H), -H, 0, max(s * IN, s * H), H, FRAME_H)
    m += cube(-IN, -DIVIDER / 2, 0, IN, DIVIDER / 2, FRAME_H)
    depth = PEG_L + 0.6
    for x, y in BOARD_PEGS:                                    # board pegs, from above
        m -= Manifold.cylinder(depth + 0.01, PEG_HOLE_D / 2, PEG_HOLE_D / 2, 32) \
            .translate([x, y, FRAME_H - depth])
    for s in (-1, 1):                                          # side panel pegs
        for u, _ in SIDE_PEGS:
            x0 = H - depth if s > 0 else -H - 0.01
            m -= hole_x(x0, x0 + depth + 0.01, u, SIDE_H / 2)
    return m


# ------------------------------------------------------------------ drawer
DW = 2 * (IN - CLEAR)              # 243 wide
DD = H - DIVIDER / 2 - 1.0         # 124.5 deep
DH = DRAWER_H                      # 28.5 tall
FACE_Z = FACE_GAP - FLOOR          # bottom of the drawer front, drawer-local (-2.6)
PEG_Z = FACE_Z + FRONT_H / 2       # height of the front's pegs, drawer-local


def drawer_notch(depth):
    """The finger notch, as a solid running depth mm into the drawer from its front."""
    n = pull_notch(FRONT_W, FRONT_H)              # drawn in (x, z - centre)
    cs = CrossSection([np.asarray(p.exterior.coords)[:-1] for p in [n]])
    m = Manifold.extrude(cs, depth + 2)
    # (u, v, w) -> (x, y, z) = (u, w - 1, v + PEG_Z)
    return m.transform(np.array([[1, 0, 0, 0], [0, 0, 1, -1], [0, 1, 0, PEG_Z]], float))


def drawer():
    w = DW / 2
    m = cube(-w, 0, 0, w, DD, DH)
    m -= cube(-w + DRAWER_WALL, DRAWER_FRONT_WALL, DRAWER_FLOOR,
              w - DRAWER_WALL, DD - DRAWER_WALL, DH + 1)
    m -= drawer_notch(DRAWER_FRONT_WALL + 1)
    for x, _ in FRONT_PEGS:
        m -= hole_y(-0.01, PEG_L + 0.6, x, PEG_Z)
    return m


# ------------------------------------------------------------------ tray
TRAY_X = DW / 2 - DRAWER_WALL - 0.4               # half width of the tray
TRAY_Y0 = DRAWER_FRONT_WALL + 0.4
TRAY_Y1 = DD - DRAWER_WALL - 0.4
R_MAX = max(d for d, _ in PIECES.values()) / 2    # 11.5, the king's base
AXIS_Z = DRAWER_FLOOR + 1.0 + R_MAX + TRAY_CLEAR  # piece axes lie at this height
TRAY_TOP = AXIS_Z + 3.0                           # pieces sink 3 mm past their axis
CHANNEL_Y = 54.0                                  # finger channel between the rows
CHANNEL_W = 8.0

BACK_ROW = ["rook", "knight", "bishop", "queen", "king", "bishop", "knight", "rook"]


def lying(name, mirror=False):
    """A piece laid on its side, base toward +y, axis along y through the
    origin, the piece's front facing up. Knights lie on their flank."""
    m = whole(name)
    if name == "knight":
        m = m.rotate([0, 0, -90 if mirror else 90])
    # piece z (its height) -> -y, so the base sits at y = 0 and the head toward -y
    return m.rotate([90, 0, 0])


def layout():
    """[(name, Manifold lying in place, drawer-local)] for one side's 16 pieces."""
    out = []
    # back row: heads on the far side of the finger channel, bases toward the back
    row = [lying(n, mirror=(i > 3)) for i, n in enumerate(BACK_ROW)]
    widths = [r.bounding_box()[3] - r.bounding_box()[0] + 2 * TRAY_CLEAR for r in row]
    gap = (2 * TRAY_X - sum(widths)) / (len(row) + 1)
    x = -TRAY_X + gap
    head_y = CHANNEL_Y + CHANNEL_W / 2 - 3.0
    for n, r, wd in zip(BACK_ROW, row, widths):
        b = r.bounding_box()
        r = r.translate([x + wd / 2 - (b[0] + b[3]) / 2, head_y - b[1], AXIS_Z])
        out.append((n, r))
        x += wd + gap
    # pawn row: heads at the near side of the channel
    p = lying("pawn").rotate([0, 0, 180])          # head toward the back
    b = p.bounding_box()
    wd = b[3] - b[0] + 2 * TRAY_CLEAR
    gap = (2 * TRAY_X - 8 * wd) / 9
    head_y = CHANNEL_Y - CHANNEL_W / 2 + 3.0
    for i in range(8):
        cx = -TRAY_X + gap + wd / 2 + i * (wd + gap)
        out.append(("pawn", p.translate([cx - (b[0] + b[3]) / 2, head_y - b[4], AXIS_Z])))
    return out


def pocket(m, top, step=0.4, c=TRAY_CLEAR):
    """A pocket a lying piece drops straight into: at each height it holds
    the shadow of everything of the piece below that height, plus c."""
    b = m.bounding_box()
    z0, z1 = b[2], b[5]
    zs = np.arange(z0 + step / 2, top + step, step)
    acc = CrossSection()
    layers = []
    for i, z in enumerate(zs):
        if z < z1:
            acc = acc + m.slice(z)
        lo = z0 - c if i == 0 else zs[i - 1]
        hi = top + 1 if i == len(zs) - 1 else z
        layers.append(Manifold.extrude(acc.offset(c, quality=24), hi - lo).translate([0, 0, lo]))
    return Manifold.batch_boolean(layers, OpType.Add)


def tray():
    # the tray's z here is drawer-local; it sits on the drawer floor
    m = cube(-TRAY_X, TRAY_Y0, DRAWER_FLOOR, TRAY_X, TRAY_Y1, TRAY_TOP)
    cuts = [pocket(r, TRAY_TOP) for _, r in layout()]
    # finger channel across the drawer, between the heads of the two rows
    ch = Manifold.cylinder(2 * TRAY_X + 2, CHANNEL_W / 2, CHANNEL_W / 2, 48) \
        .rotate([0, 90, 0]).translate([-TRAY_X - 1, CHANNEL_Y, AXIS_Z])
    cuts.append(ch + cube(-TRAY_X - 1, CHANNEL_Y - CHANNEL_W / 2, AXIS_Z, TRAY_X + 1,
                          CHANNEL_Y + CHANNEL_W / 2, TRAY_TOP + 1))
    # room behind the drawer front for the fingers that pull it
    cuts.append(cube(-PULL_W / 2 - 2, TRAY_Y0 - 1, AXIS_Z - 3, PULL_W / 2 + 2, TRAY_Y0 + 10,
                     TRAY_TOP + 1))
    m -= Manifold.batch_boolean(cuts, OpType.Add)
    return m.translate([0, 0, -DRAWER_FLOOR])     # print frame: tray bottom on z = 0


# ------------------------------------------------------------------ placement
def place_drawer(m, side, pull=0.0):
    """Drawer-local -> world. side -1: White (front at -y), +1: Black."""
    m = m.translate([0, -H - pull, FLOOR])
    return m if side < 0 else m.rotate([0, 0, 180])


def place_front(m, side, pull=0.0):
    """Face-up panel (face at +z) -> world, as the front of a drawer."""
    t = np.array([[1, 0, 0, 0], [0, 0, -1, -H - pull], [0, 1, 0, FACE_GAP + FRONT_H / 2]], float)
    m = m.transform(t)
    return m if side < 0 else m.rotate([0, 0, 180])


def place_side(m, side):
    """Face-up panel -> world, on the +x (side 1) or -x (side -1) flank."""
    t = np.array([[0, 0, 1, H], [1, 0, 0, 0], [0, 1, 0, SIDE_H / 2]], float)
    m = m.transform(t)
    return m if side > 0 else m.rotate([0, 0, 180])


def place_board(m):
    return m.translate([0, 0, FRAME_H])
