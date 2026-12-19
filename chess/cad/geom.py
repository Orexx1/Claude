"""Small bridge between shapely (2D) and manifold3d (3D), plus export."""
import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold
from shapely.geometry.polygon import orient


def to_cs(g):
    """shapely (Multi)Polygon -> manifold CrossSection."""
    rings = []
    for p in getattr(g, "geoms", [g]):
        if p.is_empty or p.geom_type != "Polygon":
            continue
        p = orient(p, 1.0)
        rings.append(np.asarray(p.exterior.coords)[:-1])
        rings += [np.asarray(i.coords)[:-1] for i in p.interiors]
    return CrossSection(rings) if rings else CrossSection()


def extrude(g, z0, z1):
    cs = g if isinstance(g, CrossSection) else to_cs(g)
    return Manifold.extrude(cs, z1 - z0).translate([0, 0, z0])


def revolve(profile, segs=96):
    """profile: list of (r, z) points, closed implicitly, r >= 0."""
    return Manifold.revolve(CrossSection([np.asarray(profile, float)]), segs)


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3],
                           np.asarray(mesh.tri_verts), process=False)


def save_stl(m, path):
    t = to_trimesh(m)
    t.export(path)
    return t


def flip_for_print(m):
    """Turn a part over (face down on the bed) and rest it on z = 0."""
    m = m.rotate([180, 0, 0])
    return m.translate([0, 0, -m.bounding_box()[2]])
