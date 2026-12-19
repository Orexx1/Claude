#!/usr/bin/env python3
"""Assemble the cabinet in the computer and check that nothing collides:
every pair of parts that touch must share no volume beyond a rounding
error. Pegs must land in holes, drawers must slide, pieces must sit in
their pockets."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "cad"), os.path.join(ROOT, "tools")]
from manifold3d import Manifold
from params import *
import board, cabinet
from build import union

TOL = 0.05   # mm³ of shared volume allowed (coincident faces)


def check(name, a, b):
    v = (a ^ b).volume()
    ok = v <= TOL
    print(f"{'ok ' if ok else 'BAD'} {name:44s} overlap {v:8.3f} mm³")
    return ok


def main():
    fr = cabinet.frame()
    bd = cabinet.place_board(union(board.board_parts().values()))
    sr = cabinet.place_side(union(board.side_panel_parts(101).values()), 1)
    sl = cabinet.place_side(union(board.side_panel_parts(102).values()), -1)
    dr = cabinet.drawer()
    tr = cabinet.tray().translate([0, 0, DRAWER_FLOOR])
    fw = union(board.front_panel_parts(201).values())
    res = []
    res.append(check("board / frame (pegs in holes)", bd, fr))
    res.append(check("side panels / frame (pegs in holes)", sr + sl, fr))
    res.append(check("side panels / board", sr + sl, bd))
    for pull in (0, 60, 120):
        d = cabinet.place_drawer(dr + tr, -1, pull) + cabinet.place_front(fw, -1, pull)
        res.append(check(f"White drawer pulled {pull} mm / frame", d, fr))
        res.append(check(f"White drawer pulled {pull} mm / board", d, bd))
        res.append(check(f"White drawer pulled {pull} mm / side panels", d, sr + sl))
    res.append(check("drawer front / drawer (pegs in holes)", cabinet.place_front(fw, -1),
                     cabinet.place_drawer(dr, -1)))
    res.append(check("tray / drawer", tr, dr))
    pcs = union(m for _, m in cabinet.layout())
    res.append(check("pieces / tray", pcs, tr))
    res.append(check("pieces / drawer", pcs, dr))
    top = pcs.bounding_box()[5] + FLOOR
    print(f"    tallest piece in a drawer reaches z = {top:.1f}; board underside at {FRAME_H:.1f}")
    res.append(top < FRAME_H)
    print("ALL OK" if all(res) else "FAILURES")
    return all(res)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
