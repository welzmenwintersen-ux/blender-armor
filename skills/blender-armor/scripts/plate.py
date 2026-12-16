"""Editable tapered armor shells for Blender. Import from a project build script."""
from math import isfinite, pi, sin

import bpy
from mathutils import Vector


def _rail(points, t):
    """Catmull-Rom through the given cross sections, with clamped ends."""
    x = t * (len(points) - 1)
    i = min(int(x), len(points) - 2)
    f = x - i
    a, b, c, d = (points[max(i-1, 0)], points[i], points[i+1],
                  points[min(i+2, len(points)-1)])
    return b + (c-a + ((2*a-5*b+4*c-d) + (3*(b-c)+d-a)*f)*f) * (0.5*f)


def plate(name, sections, bulge, *, thickness, bevel=0, ridge=0.5, sharp=0.5,
          grid=(24, 24), material=None, parent=None, collection=None):
    """Return (shell, point). Sections are (left, right) in parent-local space.
    bulge points OUT. point(u, v) samples the original exterior in shell space.
    u runs across the plate and v along it. Keep both rails distinct at the tips.
    """
    rows = [(Vector(a), Vector(b)) for a, b in sections]
    q = Vector(bulge)
    nu, nv = grid
    if len(rows) < 2 or min(grid) < 2 or not 0 < ridge < 1 or not 0 <= sharp <= 1:
        raise ValueError("Need two or more sections, grid >= 2, 0 < ridge < 1, 0 <= sharp <= 1")
    if not 0 <= bevel < thickness/2 or not q.length:
        raise ValueError("Provide a nonzero outward bulge and 0 <= bevel < thickness/2")
    if any(len(p) != 3 or not all(map(isfinite, p)) for p in [q, *(v for row in rows for v in row)]):
        raise ValueError("Expected finite 3D coordinates")
    left, right = zip(*rows)

    def point(u, v):
        if not (0 <= u <= 1 and 0 <= v <= 1):
            raise ValueError("Plate parameters must be in [0, 1]")
        a, b = _rail(left, v), _rail(right, v)
        peak = min(u/ridge, (1-u)/(1-ridge))
        relief = (1-sharp)*sin(pi*u) + sharp*peak
        return a.lerp(b, u) + q * (relief * min(1., (a-b).length/(2*q.length)))

    du = point(.501, .5)-point(.499, .5)
    dv = point(.5, .501)-point(.5, .499)
    facing = du.cross(dv).normalized().dot(q.normalized())
    if abs(facing) < 1e-4:
        raise ValueError("Ambiguous exterior. Check the rails and outward bulge")
    vertices = [point(i/nu, j/nv) for j in range(nv+1) for i in range(nu+1)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            k = j*(nu+1)+i
            quad = (k, k+1, k+nu+2, k+nu+1)
            faces.append(quad if facing > 0 else quad[::-1])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    if any(not f.area > 0 for f in mesh.polygons):
        bpy.data.meshes.remove(mesh)
        raise ValueError("Degenerate face. Separate the rails and check section order")
    uv = mesh.uv_layers.new(name="Plate")
    for loop in mesh.loops:
        j, i = divmod(loop.vertex_index, nu+1)
        uv.data[loop.index].uv = (i/nu, j/nv)
    shell = bpy.data.objects.new(name, mesh)
    (collection if collection is not None else bpy.context.collection).objects.link(shell)
    shell.parent = parent
    if material is not None:
        mesh.materials.append(material)
    solid = shell.modifiers.new("向内加厚", 'SOLIDIFY')
    solid.thickness, solid.offset = thickness, -1
    if bevel:
        edge = shell.modifiers.new("磨圆边缘", 'BEVEL')
        edge.width, edge.segments = bevel, 3
        edge.limit_method, edge.use_clamp_overlap = 'ANGLE', True
    return shell, point


def trim(shell, point, name, path, radius, *, material=None, samples=64):
    """Sweep a round trim on point(*path(t)). Regenerate after changing the surface."""
    if radius <= 0 or samples < 2:
        raise ValueError("Provide a positive radius and at least two samples")
    coords = [point(*path(k/(samples-1))) for k in range(samples)]
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions, data.bevel_depth, data.bevel_resolution = '3D', radius, 2
    data.use_fill_caps = True
    line = data.splines.new('POLY')
    line.points.add(samples-1)
    for p, xyz in zip(line.points, coords):
        p.co = (*xyz, 1)
    obj = bpy.data.objects.new(name, data)
    shell.users_collection[0].objects.link(obj)
    obj.parent = shell
    if material is not None:
        data.materials.append(material)
    return obj
