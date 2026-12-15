"""Render inspection views of the original galleries at their published camera locations."""

from meshlib import *
from source import names
import bpy, mathutils

cams = {
    2: ((3180, 15, -956), (1930, 105, -956), 65),
    1: ((150, 20, 60), (10, 35, -245), 68),
    3: ((1087, 5, 14), (1000, 20, -900), 66),
    4: ((210, -10, 630), (90, -24, 780), 78),
}


def render(i):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(SRC / "GLB" / (names[i] + ".glb")))
    sc.world = bpy.data.worlds.new("室外天光")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.53, 0.6, 0.63, 1)
    cam = bpy.data.cameras.new("Camera")
    view = bpy.data.objects.new("镜头", cam)
    sc.collection.objects.link(view)
    a, b, fov = cams[i]
    view.location = orig(a)
    view.rotation_euler = (mathutils.Vector(orig(b)) - view.location).to_track_quat("-Z", "Y").to_euler()
    cam.lens = 18 / math.tan(math.radians(fov / 2))
    cam.clip_start = 0.015
    cam.clip_end = 120
    sc.camera = view
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 4
    sc.cycles.max_bounces = 2
    sc.cycles.transparent_max_bounces = 20
    sc.cycles.use_denoising = False
    sc.render.resolution_x = 1280
    sc.render.resolution_y = 820
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    sc.render.filepath = str(SRC / "previews" / f"{i}.jpg")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    for i in [int(v) for v in sys.argv[1:]] or [4, 3, 1, 2]:
        render(i)
