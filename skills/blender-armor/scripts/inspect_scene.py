"""Read-only camera, geometry and dependency checks. Run via blender -b file.blend -P ... -- ..."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def renderable(layer):
    """Collections excluded in the active view layer do not contribute."""
    if layer.exclude or layer.collection.hide_render:
        return
    for obj in layer.collection.objects:
        if not obj.hide_render:
            yield obj
    for child in layer.children:
        yield from renderable(child)


def points(obj, deps):
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()
    try:
        xyz = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", xyz.ravel())
        mw = np.asarray(ev.matrix_world)
        return xyz @ mw[:3, :3].T + mw[:3, 3]
    finally:
        ev.to_mesh_clear()


def measure(name, objects, deps, camera, render):
    cam = camera.evaluated_get(deps)
    if cam.data.type not in {'ORTHO', 'PERSP'}:
        raise ValueError("Only PERSP and ORTHO cameras are supported")
    proj = np.asarray(cam.calc_matrix_camera(
        deps, x=render.resolution_x, y=render.resolution_y,
        scale_x=render.pixel_aspect_x, scale_y=render.pixel_aspect_y))
    view = np.asarray(cam.matrix_world.normalized().inverted())
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    lower, upper = np.full(2, np.inf), np.full(2, -np.inf)
    count = clipped = used = 0
    for obj in objects:
        world = points(obj, deps)
        if not len(world):
            continue
        if not np.isfinite(world).all():
            raise ValueError("Non-finite vertex in " + obj.name)
        used += 1
        count += len(world)
        lo, hi = np.minimum(lo, world.min(0)), np.maximum(hi, world.max(0))
        loc = world @ view[:3, :3].T + view[:3, 3]
        depth = -loc[:, 2]
        good = (depth >= cam.data.clip_start) & (depth <= cam.data.clip_end)
        clipped += int((~good).sum())
        if good.any():
            xyzw = loc[good] @ proj[:, :3].T + proj[:, 3]
            xy = .5 + .5*xyzw[:, :2]/xyzw[:, 3:4]
            lower, upper = np.minimum(lower, xy.min(0)), np.maximum(upper, xy.max(0))
    if not count:
        raise ValueError(f"No visible evaluated mesh/curve vertices for {name}")
    margins = None if clipped == count else [lower[0], 1-upper[0], lower[1], 1-upper[1]]
    return dict(target=name, objects=used, vertices=count, world_min=lo.tolist(),
                world_max=hi.tolist(), depth_clipped=clipped, margins_LRBT=margins)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--object', action='append', default=[])
    parser.add_argument('--collection', action='append', default=[])
    parser.add_argument('--margin', type=float, help='Require a fraction of the full frame at each edge')
    parser.add_argument('--report', type=Path, help='New JSON file, parent directory must exist')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if args.margin is not None and not (0 <= args.margin < .5 and (args.object or args.collection)):
        raise ValueError("A margin requires a target and a value in [0, 0.5)")
    scene = bpy.context.scene
    r = scene.render
    camera = scene.camera
    images = [i for i in bpy.data.images if i.source in {'FILE', 'TILED', 'SEQUENCE', 'MOVIE'}]
    external = [i.name for i in images if not i.packed_files]
    report = dict(scene=scene.name, scene_count=len(bpy.data.scenes),
                  camera=camera.name if camera else None,
                  resolution=[r.resolution_x, r.resolution_y, r.resolution_percentage],
                  border=r.use_border, root_collections=[c.name for c in scene.collection.children],
                  packed_images=len(images)-len(external), external_images=external,
                  libraries=[lib.name for lib in bpy.data.libraries], targets=[])
    if args.object or args.collection:
        if not camera:
            raise ValueError("Select a scene with an active camera")
        if r.use_border and args.margin is not None:
            raise ValueError("Render border enabled. Check the full frame before requiring margins.")
        deps = bpy.context.evaluated_depsgraph_get()
        eligible = set(renderable(bpy.context.view_layer.layer_collection))
        geometry = {o for o in eligible if o.type in {'MESH', 'CURVE', 'SURFACE', 'FONT'}}
        groups = [('object: '+key, {scene.objects[key]}) for key in args.object]
        groups.extend(('collection: '+key, set(bpy.data.collections[key].all_objects))
                      for key in args.collection)
        for label, members in groups:
            candidates = members & geometry
            visible = {o for o in candidates if o.visible_get()}
            summary = measure(label, visible, deps, camera, r)
            summary['hidden_in_viewport'] = sorted(o.name for o in candidates - visible)
            summary['instancers'] = sorted(o.name for o in members & eligible if o.is_instancer)
            report['targets'].append(summary)
    result = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    print(result, flush=True)
    if args.report:
        with args.report.open('x', encoding='utf-8') as out:
            out.write(result + '\n')
    if args.margin is not None:
        for group in report['targets']:
            if group['hidden_in_viewport'] or group['instancers']:
                raise ValueError("Cannot certify margin with unmeasured hidden geometry or instances in "
                                 + group['target'])
            if group['depth_clipped'] or min(group['margins_LRBT']) < args.margin:
                raise ValueError("Clipped or below requested frame margin for " + group['target'])


if __name__ == "__main__":
    main()
