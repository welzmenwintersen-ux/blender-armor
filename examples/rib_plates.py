"""Generate a three-plate study from an empty Blender background session."""
import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "skills" / "blender-armor" / "scripts"))
from plate import plate, trim
from sweep import sweep


def material(name, color, metallic, roughness):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    mat.diffuse_color = (*color, 1)
    return mat


def uv_grid(mat):
    """Show the Plate UV directions with a 12 by 5 grid on the study pieces."""
    tree = mat.node_tree
    uv = tree.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "Plate"
    uv.location = (-760, 250)
    grid = tree.nodes.new("ShaderNodeTexBrick")
    grid.location = (-540, 250)
    grid.offset = 0
    grid.inputs["Scale"].default_value = 1
    grid.inputs["Brick Width"].default_value = 1/12
    grid.inputs["Row Height"].default_value = 1/5
    grid.inputs["Mortar Size"].default_value = .0023
    grid.inputs["Mortar Smooth"].default_value = .65
    for slot in ("Color1", "Color2"):
        grid.inputs[slot].default_value = (.206, .262, .355, 1)
    grid.inputs["Mortar"].default_value = (.025, .046, .071, 1)
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    tree.links.new(uv.outputs["UV"], grid.inputs["Vector"])
    tree.links.new(grid.outputs["Color"], shader.inputs["Base Color"])


def make_stack(scene, name, offset, spacing, finish, brass=None):
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    root = bpy.data.objects.new(name, None)
    group.objects.link(root)
    root.empty_display_size = .025
    root.location = offset
    shells = []
    for i in range(3):
        width = .120 + i * .013
        y, z = -i * .013, i * spacing
        section_sizes = [(width-.013, 0, 0), (width-.003, .002, .034),
                         (width, .006, .066), (width-.003, .006, .085)]
        rows = [((-w, y+dy, z+dz), (w, y+dy, z+dz)) for w, dy, dz in section_sizes]
        shell, point = plate(f"{name} {i+1}", rows, (0, -.053, -.038),
                             thickness=.004, bevel=.0008, sharp=.5, grid=(80, 32),
                             collection=group, parent=root, material=finish)
        shells.append(shell)
        for face in shell.data.polygons:
            face.use_smooth = True
        shell.modifiers[-1].harden_normals = True
        if brass is None:
            continue
        trim(shell, point, "Hem", lambda t: (.039+.922*t, .078),
             .00155, samples=161, material=brass)
        trim(shell, point, "Chevron", lambda t: (.34+.32*t, .19+.115*abs(2*t-1)),
             .00085, samples=81, material=brass)
        for u in (.039, .961):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12,
                                               radius=.0034, location=point(u, .078))
            pin = bpy.context.object
            pin.name = "Rivet"
            pin.parent = shell
            pin.data.materials.append(brass)
            for face in pin.data.polygons:
                face.use_smooth = True
            for old in list(pin.users_collection):
                old.objects.unlink(pin)
            group.objects.link(pin)
    return root, shells


def studio(scene):
    target = Vector((0, -.025, .086))

    def place(data, position):
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        obj.location = position
        obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
        return obj

    camera = bpy.data.cameras.new("Study")
    camera.type = "ORTHO"
    camera.ortho_scale = .735
    camera.clip_start = .005
    scene.camera = place(camera, (.345, -.83, .19))
    scene.world = bpy.data.worlds.new("Studio")
    if scene.world.node_tree is None:
        scene.world.use_nodes = True
    bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (.008, .014, .026, 1)
    lights = [
        ("Softbox", (-.51, -.50, .63), 11, .48, .56, (.86, .91, 1)),
        ("Rim", (.55, .06, .52), 16, .18, .42, (1, .79, .59)),
        ("Right", (.68, -.18, .28), 4, .12, .50, (.6, .78, 1)),
        ("Strip", (.135, -.53, .09), 4, .07, .56, (.82, .93, 1)),
        ("Top", (0, .21, .66), 10, .64, .19, (.65, .78, 1)),
    ]
    for name, pos, power, width, height, rgb in lights:
        lamp = bpy.data.lights.new(name, "AREA")
        lamp.shape = "RECTANGLE"
        lamp.size, lamp.size_y = width, height
        lamp.energy, lamp.color = power, rgb
        place(lamp, pos)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=ROOT / "build")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run in background with --factory-startup and no project open.")
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    blend, jpg = output / "rib_plates.blend", output / "rib_plates.jpg"
    if blend.exists() or jpg.exists():
        raise FileExistsError("Choose a new directory with -- --out <path>.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    matte = material("UV study", (.206, .262, .355), .18, .5)
    uv_grid(matte)
    steel = material("Blackened steel", (.023, .031, .052), .84, .32)
    brass = material("Brass", (.65, .375, .123), .94, .26)
    # Translate along the camera's horizontal axis to keep the two views aligned.
    x = Vector((.83, .345, 0)).normalized() * .175
    make_stack(scene, "Separated", -x - Vector((0, 0, .045)), .107, matte)
    pivot, parts = make_stack(scene, "Assembled", x, .062, steel, brass)
    studio(scene)
    bpy.context.view_layer.update()
    # A zero-angle sweep tests the shell surfaces at rest, without their trims.
    for a, b in zip(parts, parts[1:]):
        result = sweep(pivot, [a], [b], 0, steps=2)
        if result["hits"]:
            raise RuntimeError(result["hits"])
    print("Adjacent shells at rest: no surface intersections detected")
    bpy.ops.object.select_all(action="DESELECT")
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.use_stamp = False
    scene.render.use_stamp_filename = False
    scene.render.filepath = "//rib_plates.jpg"
    if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(blend)):
        raise RuntimeError("Could not save the study")
    if "FINISHED" not in bpy.ops.render.render(write_still=True) or not jpg.exists():
        raise RuntimeError("Could not render the study")
    print(blend, jpg, sep="\n")


if __name__ == "__main__":
    main()

