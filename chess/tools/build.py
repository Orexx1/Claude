#!/usr/bin/env python3
"""Export every printable part to stl/ (in print orientation) and render the
preview images in docs/img/.

Usage: python3 tools/build.py [--no-render] [--no-stl]
Needs: manifold3d, shapely, trimesh, matplotlib; renders also need Node,
Playwright's Chromium and `npm install` in tools/render.
"""
import json, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from manifold3d import Manifold
from params import *
import board, cabinet, pieces
from geom import to_trimesh

STL = os.path.join(ROOT, "stl")
IMG = os.path.join(ROOT, "docs", "img")
SEEDS = {"side_right": 101, "side_left": 102, "front_white": 201, "front_black": 202}
ORDER = ["pawn", "rook", "knight", "bishop", "queen", "king"]


def union(ms):
    out = Manifold()
    for m in ms:
        out += m
    return out


def face_down(parts):
    """Turn a multi-part object over as one, so the parts stay registered."""
    parts = {k: v.rotate([180, 0, 0]) for k, v in parts.items()}
    z0 = union(parts.values()).bounding_box()[2]
    return {k: v.translate([0, 0, -z0]) for k, v in parts.items()}


def build_parts():
    t = time.time()
    P = {}
    P["board"] = board.board_parts()
    P["side_right"] = board.side_panel_parts(SEEDS["side_right"])
    P["side_left"] = board.side_panel_parts(SEEDS["side_left"])
    P["front_white"] = board.front_panel_parts(SEEDS["front_white"])
    P["front_black"] = board.front_panel_parts(SEEDS["front_black"])
    # test tile: the a1 corner of the board (2 x 2 squares and the border), no pegs
    clip = Manifold.cube([72, 72, 20]).translate([-BOARD / 2 - 1, -BOARD / 2 - 1, -1])
    P["test_tile"] = {k: v ^ clip for k, v in board.colour_slab(
        board.board_face(), BOARD, BOARD, BOARD_T).items()}
    P["frame"] = {"frame": cabinet.frame()}
    P["drawer"] = {"frame": cabinet.drawer()}
    P["tray"] = {"felt": cabinet.tray()}
    for n in ORDER:
        P[n] = pieces.piece(n)
    print("geometry built in %.0fs" % (time.time() - t))
    return P


def export(P):
    os.makedirs(STL, exist_ok=True)
    info = {}
    for obj, parts in P.items():
        if obj in ("board", "test_tile") or obj.startswith(("side", "front")):
            parts = face_down(parts)
        for colour, m in parts.items():
            # drop zero-volume slivers boolean cuts can leave behind
            m = union(c for c in m.decompose() if c.volume() > 0.5).simplify(0.005)
            name = obj if colour in ("frame", "felt") else f"{obj}_{colour}" if obj not in ORDER \
                else f"{obj}_{'body' if colour == 'body' else 'gold'}"
            tm = to_trimesh(m)
            assert tm.is_watertight, name
            tm.export(os.path.join(STL, name + ".stl"))
            b = m.bounding_box()
            info[name] = {"object": obj, "colour": colour,
                          "size_mm": [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)],
                          "volume_cm3": round(m.volume() / 1000, 1), "bodies": len(m.decompose())}
            assert max(info[name]["size_mm"]) <= 270, name
    with open(os.path.join(STL, "parts.json"), "w") as f:
        json.dump(info, f, indent=1)
    print("exported %d STLs" % len(info))


# ------------------------------------------------------------------ renders
def colour_of(obj_colour, set_colour=None):
    return {"body": set_colour}.get(obj_colour, obj_colour)


def on_board():
    """Both armies standing in their starting squares (world frame)."""
    items = []
    z = FRAME_H + BOARD_T
    back = ["rook", "knight", "bishop", "queen", "king", "bishop", "knight", "rook"]
    for side, set_c, rank_back, rank_pawn, turn in ((-1, "white", 0, 1, 0), (1, "black", 7, 6, 180)):
        for f in range(8):
            x = -105 + 30 * f
            for name, rank in ((back[f], rank_back), ("pawn", rank_pawn)):
                for k, m in pieces.piece(name).items():
                    items.append((colour_of(k, set_c), m.rotate([0, 0, turn]).translate([x, -105 + 30 * rank, z])))
    return items


def in_drawer(side, pull, set_c):
    items = []
    for name, m in cabinet.layout():
        items.append((set_c, cabinet.place_drawer(m, side, pull)))
    return items


def cabinet_items(P, pull_white=0.0, pull_black=0.0, with_board=True):
    items = []
    if with_board:
        items += [(k, cabinet.place_board(m)) for k, m in P["board"].items()]
    items += [(k, cabinet.place_side(m, 1)) for k, m in P["side_right"].items()]
    items += [(k, cabinet.place_side(m, -1)) for k, m in P["side_left"].items()]
    for side, key, pull in ((-1, "front_white", pull_white), (1, "front_black", pull_black)):
        items += [(k, cabinet.place_front(m, side, pull)) for k, m in P[key].items()]
        items.append(("frame", cabinet.place_drawer(P["drawer"]["frame"], side, pull)))
        items.append(("felt", cabinet.place_drawer(P["tray"]["felt"].translate([0, 0, DRAWER_FLOOR]), side, pull)))
    items.append(("frame", P["frame"]["frame"]))
    return items


def renders(P):
    from render import render
    from face_preview import draw
    os.makedirs(IMG, exist_ok=True)
    draw(board.board_face(), BOARD, BOARD, os.path.join(IMG, "board_face.png"), px_per_mm=6)

    render(cabinet_items(P) + on_board(), os.path.join(IMG, "hero.png"),
           eye=[330, -560, 430], target=[0, 0, 40], w=1600, h=1100, fov=30)

    items = cabinet_items(P, pull_white=105) + in_drawer(-1, 105, "white")
    render(items, os.path.join(IMG, "drawer_open.png"),
           eye=[-260, -560, 380], target=[0, -130, 20], w=1600, h=1100, fov=30)

    items = cabinet_items(P)
    render(items, os.path.join(IMG, "cabinet_front.png"),
           eye=[0, -700, 160], target=[0, 0, 20], w=1600, h=700, fov=24)

    items = []
    for i, n in enumerate(ORDER):
        for set_c, dy, turn in (("white", -16, 200), ("black", 18, 200)):
            rot = turn - 120 if n == "knight" else turn
            for k, m in pieces.piece(n).items():
                items.append((colour_of(k, set_c), m.rotate([0, 0, rot]).translate([i * 32 - 80, dy, 0])))
    render(items, os.path.join(IMG, "pieces.png"),
           eye=[40, -280, 120], target=[0, 0, 26], w=1800, h=900, fov=26)


if __name__ == "__main__":
    P = build_parts()
    if "--no-stl" not in sys.argv:
        export(P)
    if "--no-render" not in sys.argv:
        renders(P)
