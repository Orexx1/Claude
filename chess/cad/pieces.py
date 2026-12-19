"""Medieval chess pieces.

Each piece is built standing on z = 0, centred on the z axis, facing +y,
and split into a 'body' and a 'gold' part (crowns, the bishop's cross, the
knight's chanfron). Every surface that faces downward slopes at 45 degrees
or steeper, so the pieces print upright with no supports.
"""
import functools
import math
import numpy as np
from manifold3d import CrossSection, Manifold

from params import PIECES, PLINTH_H, WEIGHT_POCKET, POCKET
from geom import revolve

SEG = 96


def check_profile(name, prof):
    """Fail loudly if a turned profile overhangs more than 45 degrees."""
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z1 > z0 + 1e-9 and r1 - r0 > (z1 - z0) * 1.05 + 1e-6:
            raise ValueError(f"{name}: overhang between {(r0, z0)} and {(r1, z1)}")
        if z1 < z0 - 1e-9 and r1 > r0 + 1e-9:
            raise ValueError(f"{name}: profile turns downward at {(r1, z1)}")


def plinth(R):
    """Moulded base: chamfered foot, a cove and a bead, PLINTH_H tall."""
    return [(0, 0), (R - 0.5, 0), (R, 0.5), (R, 1.9), (R - 0.9, 2.8),
            (R - 0.9, 3.2), (R - 0.5, 3.6), (R - 0.5, 4.1), (R - 1.4, PLINTH_H)]


def turned(name, R, body):
    prof = plinth(R) + body
    check_profile(name, prof)
    return revolve(prof, SEG)


def box(sx, sy, sz, cx=0, cy=0, cz=0):
    return Manifold.cube([sx, sy, sz], center=True).translate([cx, cy, cz])


def ball(r, x=0, y=0, z=0):
    return Manifold.sphere(r, 32).translate([x, y, z])


def ccw(poly):
    """CrossSection of a point list, whichever way round it was drawn."""
    a = np.asarray(poly, float)
    area = np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1])
    return CrossSection([a if area > 0 else a[::-1]])


def prism_yz(poly, x0, x1):
    """Extrude a polygon drawn in the (y, z) plane across x0..x1."""
    cs = poly if isinstance(poly, CrossSection) else ccw(poly)
    m = Manifold.extrude(cs, x1 - x0)
    # (u, v, w) -> (x, y, z) = (w + x0, u, v)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def prism_xz(poly, y0, y1):
    """Extrude a polygon drawn in the (x, z) plane across y0..y1."""
    m = Manifold.extrude(ccw(poly), y1 - y0)
    # (u, v, w) -> (x, y, z) = (u, w + y0, v)
    return m.transform(np.array([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0]], float))


def split_at(m, z):
    """(below z, above z) of a solid."""
    lo = box(200, 200, z + 50, cz=(z - 50) / 2)
    return m ^ lo, m - lo


def tine(r, z0, h, w, t=1.0, ang=0.0):
    """A crown point: a pointed blade standing on a circlet of radius r."""
    tri = [(-w / 2, z0 - 0.4), (w / 2, z0 - 0.4), (0, z0 + h)]
    return prism_xz(tri, r - t / 2, r + t / 2).rotate([0, 0, ang])


# ------------------------------------------------------------------ pawn
def pawn():
    R = PIECES["pawn"][0] / 2
    body = [(6.4, 5.4), (6.0, 6.4), (5.5, 9.5), (5.0, 13.0), (5.4, 13.4), (5.4, 14.4),
            (4.7, 15.0), (4.5, 17.0), (5.3, 19.4), (5.4, 20.4), (4.4, 21.6), (2.6, 22.4),
            (2.6, 23.0), (3.4, 24.0), (3.6, 25.2),
            # kettle helmet: the brim flares out at 45 degrees
            (5.0, 26.6), (5.0, 27.2), (3.9, 27.8), (3.7, 29.6), (3.1, 31.4),
            (2.0, 32.8), (0.9, 33.6), (0, 33.8)]
    m = turned("pawn", R, body)
    # kite shield on the chest, with a cross cut into it
    kite = [(-3.4, 16.6), (3.4, 16.6), (3.6, 14.6), (0, 7.6), (-3.6, 14.6)]
    shield = prism_xz(kite, 0, 6.6)
    cross = box(0.8, 1.0, 6.5, 0, 6.6, 12.2) + box(4.4, 1.0, 0.9, 0, 6.6, 14.2)
    m = m + (shield - cross)
    return {"body": m}


# ------------------------------------------------------------------ rook
def rook():
    R = PIECES["rook"][0] / 2
    body = [(8.4, 5.4), (8.2, 6.4), (7.6, 31.0), (9.0, 32.4), (9.0, 40.0),
            (6.8, 40.0), (6.8, 37.0), (0, 37.0)]
    m = turned("rook", R, body)
    # crenellations: six gaps in the parapet
    for k in range(6):
        m -= box(3.2, 6, 3.8, 0, 8.5, 38.2).rotate([0, 0, 30 + 60 * k])
    # masonry courses and staggered joints
    zs = np.arange(9.5, 31, 4.0)
    for i, z in enumerate(zs):
        r = 8.2 - (z - 6.4) * (0.6 / 24.6)
        ring = (Manifold.cylinder(0.5, r + 1, r + 1, SEG) -
                Manifold.cylinder(0.5, r - 0.4, r - 0.4, SEG)).translate([0, 0, z - 0.25])
        m -= ring
        if z + 4 < 31:
            for k in range(10):
                a = 36 * k + (18 if i % 2 else 0)
                m -= box(0.45, 1.0, 3.6, 0, r, z + 2).rotate([0, 0, a])
    # arched door facing front, arrow slits elsewhere
    door = [(-2.6, 5.2), (2.6, 5.2), (2.6, 10.5), (1.3, 12.6), (0, 13.4), (-1.3, 12.6), (-2.6, 10.5)]
    m -= prism_xz(door, 7.2, 10)
    slit = [(-0.6, 0), (0.6, 0), (0.6, 4.6), (0, 5.4), (-0.6, 4.6)]
    for a in (60, 180, 300):
        m -= prism_xz([(x, z + 19) for x, z in slit], 6.6, 10).rotate([0, 0, a])
    return {"body": m}


# ------------------------------------------------------------------ knight
KNIGHT = [  # side profile (y forward, z up), horse facing +y, head pitched down
    (6.6, 4.0), (7.8, 9.0), (7.8, 13.0), (6.6, 17.0), (6.0, 19.0),       # chest, throat
    (8.8, 21.8), (11.4, 24.4), (12.2, 25.4), (13.4, 26.8), (13.6, 28.0),  # jaw, lips, muzzle
    (12.0, 30.6), (9.4, 33.6), (6.6, 36.8), (4.4, 39.2),                  # nose, forehead
    (2.8, 41.4), (1.6, 46.4), (0.4, 42.6), (-1.0, 41.6),                  # ear
    (-3.6, 39.6), (-5.8, 36.0), (-7.2, 31.0), (-8.0, 25.0),               # arched crest
    (-8.4, 18.0), (-8.2, 11.0), (-7.6, 4.0)]
KNIGHT_T = 10.0
KNIGHT_ROUND = 2.4


def knight_narrow(y, z):
    """Width factor: the head thins toward the muzzle."""
    return 1 - 0.34 * min(max((y - 1) / 12, 0), 1) * min(max((z - 18) / 10, 0), 1)


def knight():
    R = PIECES["knight"][0] / 2
    m = turned("knight", R, [(R - 1.4, PLINTH_H), (0, PLINTH_H)])
    prof = ccw(KNIGHT)
    foot = prof ^ CrossSection.square([40, 4.6]).translate([-20, 4.0])   # full width at the base
    T, e = KNIGHT_T, KNIGHT_ROUND
    head = Manifold()
    for th in np.linspace(0, math.pi / 2, 10):
        d = e * (1 - math.cos(th))
        t = T / 2 - e + e * math.sin(th)
        head += prism_yz(prof.offset(-d, quality=24) + foot, -t, t)
    # mane: a thin crest along the back of the neck, combed into slanting tufts
    crest = (prof.offset(1.2, quality=24) - prof) ^ \
        CrossSection([np.array([(-12, 4.0), (-1.4, 4.0), (-1.4, 41.0), (-12, 41.0)])])
    mane = prism_yz(crest, -1.7, 1.7)
    for z in np.arange(7, 42, 2.2):
        mane -= box(6, 5, 0.55).rotate([-35, 0, 0]).translate([0, -9.2, z])
    head += mane
    head = head.refine_to_length(1.2).warp(lambda v: [v[0] * knight_narrow(v[1], v[2]), v[1], v[2]])
    # eyes, nostrils, and a groove for the mouth
    for sx in (-1, 1):
        head -= ball(1.15, sx * (T / 2 * knight_narrow(4.6, 35.2) + 0.35), 4.6, 35.2)
        head -= ball(0.8, sx * 1.9, 13.6, 27.4)
    head -= box(8, 3.0, 0.6).rotate([-35, 0, 0]).translate([0, 13.4, 25.9])
    m += head
    # chanfron: the armour plate down the horse's face, in gold, with a spike
    face = (prof.offset(0.7, quality=24) - prof.offset(-1.0, quality=24)) ^ \
        CrossSection([np.array([(4.0, 29.2), (16, 29.2), (16, 40.0), (4.0, 40.0)])])
    plate = prism_yz(face, -2.4, 2.4)
    plate += ball(0.5, 0, 8.9, 34.8) + ball(0.5, 0, 6.3, 37.8)        # rivets
    return {"body": m - plate, "gold": plate}


# ------------------------------------------------------------------ bishop
def bishop():
    R = PIECES["bishop"][0] / 2
    body = [(8.4, 5.4), (7.8, 7.0), (6.8, 11.0), (5.8, 16.0), (5.0, 22.0), (4.4, 28.0),
            (4.4, 29.0), (5.8, 30.4), (5.8, 31.4), (4.0, 32.4), (3.0, 33.0), (3.4, 35.0),
            (4.3, 36.0), (4.6, 37.0), (4.8, 39.0), (4.7, 41.0), (4.2, 43.5), (3.2, 45.6),
            (1.8, 47.2), (0.6, 48.2), (0, 48.5)]
    m = turned("bishop", R, body)
    # the mitre's cleft, steep enough to print
    m -= box(12, 1.1, 9).rotate([-38, 0, 0]).translate([0, 2.4, 45.0])
    # cross on top, gold
    cross = box(1.2, 1.2, 3.8, 0, 0, 49.6) + box(3.4, 1.2, 1.1, 0, 0, 50.0) + ball(0.9, 0, 0, 48.4)
    gold = cross - m
    return {"body": m, "gold": gold}


# ------------------------------------------------------------------ queen
def queen():
    R = PIECES["queen"][0] / 2
    body = [(9.2, 5.4), (8.6, 7.0), (7.6, 11.0), (6.4, 17.0), (5.4, 23.0), (4.6, 29.0),
            (4.0, 32.0), (4.6, 35.0), (5.0, 37.0), (6.4, 38.4), (6.4, 39.4), (3.2, 40.4),
            (2.6, 41.0), (3.6, 42.6), (3.9, 44.2), (3.6, 45.6),
            (4.6, 46.6), (4.6, 48.5), (3.6, 48.5), (3.4, 50.5), (2.4, 52.5), (1.2, 53.5),
            (0, 53.8)]
    m = turned("queen", R, body)
    for k in range(8):
        m += tine(4.25, 48.5, 4.0, 2.4, 0.9, 45 * k) + ball(0.75, 0, 4.25, 53.0).rotate([0, 0, 45 * k])
    m += ball(1.3, 0, 0, 54.8)
    body, gold = split_at(m, 45.6)
    ruff = box(30, 30, 1.6, cz=38.9)
    return {"body": body - ruff, "gold": gold + (body ^ ruff)}


# ------------------------------------------------------------------ king
def king():
    R = PIECES["king"][0] / 2
    body = [(9.6, 5.4), (9.0, 7.0), (8.0, 11.0), (6.8, 18.0), (5.8, 25.0), (5.0, 31.0),
            (5.6, 31.6), (5.6, 32.8), (4.8, 33.4), (4.8, 36.0), (5.2, 38.0), (6.4, 39.4),
            (6.6, 40.4), (3.4, 41.6), (3.0, 42.2), (4.0, 44.0), (4.2, 45.6), (3.9, 47.0),
            (5.0, 48.1), (5.0, 50.8), (3.8, 50.8), (3.8, 52.5), (3.2, 54.5), (2.0, 55.8),
            (0.8, 56.3), (0, 56.4)]
    m = turned("king", R, body)
    for k in range(8):
        big = k % 2 == 0
        m += tine(4.6, 50.8, 3.4 if big else 2.0, 3.2 if big else 2.0, 1.0, 45 * k)
    m += ball(1.5, 0, 0, 57.6)
    m += box(1.3, 1.3, 4.4, 0, 0, 60.4) + box(4.0, 1.3, 1.3, 0, 0, 60.9)
    body, gold = split_at(m, 47.6)
    belt = box(30, 30, 1.8, cz=32.2)
    return {"body": body - belt, "gold": gold + (body ^ belt)}


BUILDERS = {"pawn": pawn, "rook": rook, "knight": knight,
            "bishop": bishop, "queen": queen, "king": king}


@functools.cache
def piece(name):
    parts = BUILDERS[name]()
    if WEIGHT_POCKET:
        d, h = POCKET.get(name, POCKET["default"])
        cut = Manifold.cylinder(h, d / 2, d / 2, 64).translate([0, 0, -0.01])
        parts = {k: v - cut for k, v in parts.items()}
    return {k: v for k, v in parts.items() if not v.is_empty()}


def whole(name):
    p = piece(name)
    out = Manifold()
    for v in p.values():
        out += v
    return out
