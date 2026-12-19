"""Render a set of coloured parts to PNG with three.js in headless Chromium.

Each item is (name, mesh) where the name contains its colour: gold, black,
white, grey, felt; anything else is drawn as matte dark plastic.
"""
import json, os, subprocess, tempfile
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))


def render(items, out, eye, target, w=1600, h=1000, fov=30, scale=2, bg="#d9d4cb", floor_z=0):
    scene = trimesh.Scene()
    for i, (name, mesh) in enumerate(items):
        if not isinstance(mesh, trimesh.Trimesh):
            from geom import to_trimesh
            mesh = to_trimesh(mesh)
        scene.add_geometry(mesh, node_name=f"{name}_{i}", geom_name=f"{name}_{i}")
    with tempfile.TemporaryDirectory() as d:
        glb = os.path.join(d, "scene.glb")
        scene.export(glb)
        p = dict(w=w, h=h, eye=list(map(float, eye)), target=list(map(float, target)),
                 fov=fov, scale=scale, bg=bg, floorZ=floor_z)
        subprocess.run(["node", os.path.join(HERE, "render", "render.mjs"), glb, out, json.dumps(p)],
                       check=True)
    return out
