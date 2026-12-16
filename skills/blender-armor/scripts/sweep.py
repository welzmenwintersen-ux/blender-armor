"""在 Blender 中抽样检查刚性部件绕单个枢轴转动时的表面相交。

使用当前视图层的求值几何，调用方需显式列出要检查的子件，排除有意搭接的部件。
只查两组之间的三角面相交。有限采样可能漏掉角度之间的碰撞和完全包裹。
贴面接触也可能被计入。结果不代表连续无碰撞、最小间隙或实际形变。
"""
import math

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree


def _geometry(obj, deps, origin):
    if obj.type not in {'MESH', 'CURVE'} or not obj.visible_get():
        raise ValueError(f'需要当前视图层内可见的网格或曲线对象，收到 {obj.name}')
    evaluated = obj.evaluated_get(deps)
    mesh = evaluated.to_mesh()
    try:
        if mesh is None or not mesh.polygons:
            raise ValueError(f'{obj.name} 求值后没有面，检查曲线倒角或网格')
        matrix = evaluated.matrix_world.copy()
        matrix.translation -= origin
        points = [matrix @ v.co for v in mesh.vertices]
        if not all(math.isfinite(p.length_squared) for p in points):
            raise ValueError(f'{obj.name} 有非有限坐标')
        mesh.calc_loop_triangles()
        faces = [tuple(t.vertices) for t in mesh.loop_triangles]
        if not any((points[j] - points[i]).cross(points[k] - points[i]).length_squared > 0
                   for i, j, k in faces):
            raise ValueError(f'{obj.name} 没有有效三角面')
        return obj.name, points, faces
    finally:
        evaluated.to_mesh_clear()


def sweep(pivot, moving, fixed, degrees, axis='Z', steps=31):
    """从 0 到带符号的 degrees，含两端，沿 pivot 的局部 X/Y/Z 轴按右手定则旋转。

    不改姿势、不保存文件。返回 steps 和 hits，每条命中记录给出 angle_deg、
    moving、fixed、triangle_pairs。一个角度的每对对象各占一条。
    """
    moving, fixed = list(moving), list(fixed)
    if not moving or not fixed:
        raise ValueError('活动组和固定组都至少需要一个对象')
    if len(set(moving + fixed)) != len(moving) + len(fixed):
        raise ValueError('组内或组间存在重复对象')
    if not isinstance(steps, int) or steps < 2 or not math.isfinite(degrees):
        raise ValueError('steps 必须是至少 2 的整数，degrees 必须有限')
    degrees = float(degrees)
    if axis not in ('X', 'Y', 'Z'):
        raise ValueError('axis 仅支持 X、Y 或 Z')
    if pivot is None or pivot.name not in bpy.context.view_layer.objects:
        raise ValueError('当前视图层中找不到枢轴对象')
    deps = bpy.context.evaluated_depsgraph_get()
    frame = pivot.evaluated_get(deps).matrix_world
    origin = frame.translation.copy()
    direction = frame.to_3x3().col['XYZ'.index(axis)].copy()
    if not math.isfinite(direction.length) or not direction.length:
        raise ValueError('枢轴方向无效，请检查缩放')
    direction.normalize()
    parts = [_geometry(o, deps, origin) for o in moving]
    targets = []
    for obj in fixed:
        name, points, faces = _geometry(obj, deps, origin)
        targets.append((name, BVHTree.FromPolygons(points, faces, all_triangles=True)))
    hits = []
    for index in range(steps):
        angle = degrees * (index / (steps - 1))
        turn = Matrix.Rotation(math.radians(angle), 3, direction)
        for name, points, faces in parts:
            tree = BVHTree.FromPolygons([turn @ p for p in points], faces, all_triangles=True)
            for other, target in targets:
                count = len(tree.overlap(target))
                if count:
                    hits.append(dict(angle_deg=angle, moving=name, fixed=other, triangle_pairs=count))
    return dict(steps=steps, hits=hits)
