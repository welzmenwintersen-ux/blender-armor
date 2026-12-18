"""Render a clay study from a disposable scene copy, keeping the camera and lights."""

import argparse
import math
from pathlib import Path
import sys

import bpy


def clay_material():
    clay = bpy.data.materials.new("Armor study | unpainted")
    if clay.node_tree is None:
        clay.use_nodes = True
    bsdf = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (.18, .173, .162, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = .52
    return clay


def render_study(source, out, *, camera=None, size=None, samples=48, ev=0.0):
    """Override a copy's view layers, leaving the source file and materials alone."""
    out = Path(out).expanduser().resolve()
    if out.suffix.lower() != ".png" or "#" in str(out):
        raise ValueError("Choose a PNG path without frame-number placeholders")
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    if camera is None:
        camera = source.camera
    if camera is None or camera.type != "CAMERA" or source.objects.get(camera.name) != camera:
        raise ValueError("Choose a camera in the source scene")
    if size is not None and (len(size) != 2 or not all(4 <= n <= 65536 for n in size)):
        raise ValueError("Each output dimension must be between 4 and 65536 pixels")
    if not 1 <= samples <= 65536 or not math.isfinite(ev):
        raise ValueError("Invalid sample count or exposure")
    if not any(layer.use for layer in source.view_layers):
        raise ValueError("Enable at least one render layer")
    out.parent.mkdir(parents=True, exist_ok=True)
    study = source.copy()
    clay = None
    original = bpy.context.window.scene if bpy.context.window else None
    try:
        # A camera bound to a marker would otherwise override --camera at render time.
        study.timeline_markers.clear()
        study.camera = camera
        clay = clay_material()
        for layer in study.view_layers:
            layer.material_override = clay
        r = study.render
        r.engine = "CYCLES"
        r.use_compositing = r.use_sequencer = False
        r.use_multiview = r.use_border = r.use_crop_to_border = False
        r.use_stamp = False
        if size is not None:
            r.resolution_x, r.resolution_y = size
            r.resolution_percentage = 100
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGB"
        r.image_settings.color_depth = "8"
        r.use_file_extension = False
        r.filepath = str(out)
        study.cycles.samples = samples
        study.cycles.use_adaptive_sampling = False
        study.cycles.use_denoising = True
        study.view_settings.exposure += ev
        result = bpy.ops.render.render(scene=study.name, write_still=True)
        if "FINISHED" not in result or not out.is_file():
            raise RuntimeError(f"Clay render did not finish: {out}")
    finally:
        if original and bpy.context.window.scene == study:
            bpy.context.window.scene = original
        bpy.data.scenes.remove(study)
        if clay is not None and not clay.users:
            bpy.data.materials.remove(clay)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New PNG path")
    parser.add_argument("--scene", help="Exact scene name, default is the active scene")
    parser.add_argument("--camera", help="Exact camera object name in this scene")
    parser.add_argument("--size", nargs=2, type=int, metavar=("WIDTH", "HEIGHT"))
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--ev", type=float, default=0.0, help="Exposure offset in stops")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.data.scenes[args.scene] if args.scene else bpy.context.scene
    camera = scene.objects[args.camera] if args.camera else scene.camera
    render_study(scene, args.out, camera=camera, size=args.size, samples=args.samples, ev=args.ev)


if __name__ == "__main__":
    main()
