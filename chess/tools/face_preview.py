#!/usr/bin/env python3
"""Draw the board's top face (or a panel face) as a flat colour image."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch
import numpy as np

COLOURS = {"black": "#151515", "white": "#ece7dc", "gold": "#cfa64a", "grey": "#9a9a9a"}


def patch(g, colour):
    verts, codes = [], []
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.is_empty:
            continue
        for ring in [p.exterior, *p.interiors]:
            c = np.asarray(ring.coords)
            verts += c.tolist(); codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), facecolor=colour, edgecolor="none", lw=0) if verts else None


def draw(face, w, h, path, px_per_mm=8):
    fig = plt.figure(figsize=(w * px_per_mm / 100, h * px_per_mm / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(-w / 2, w / 2); ax.set_ylim(-h / 2, h / 2); ax.axis("off")
    for k in ["white", "grey", "black", "gold"]:
        if k in face and (pp := patch(face[k], COLOURS[k])):
            ax.add_patch(pp)
    fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    from board import board_face, panel_face, FRONT_W, FRONT_H, SIDE_LEN, SIDE_H
    from params import BOARD, VEIN_SEED
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else VEIN_SEED
    out = sys.argv[1] if len(sys.argv) > 1 else "face.png"
    t = time.time()
    face = board_face(seed=seed)
    print("built in %.1fs" % (time.time() - t))
    blk = face["black"].area; gd = face["gold"].area
    print("gold share of stone: %.1f%%" % (100 * gd / (blk + gd)))
    draw(face, BOARD, BOARD, out)
