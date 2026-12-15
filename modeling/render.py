"""Create the packed authoring file, camera stills."""

from lighting import *
from views import getviews
import argparse, subprocess, time


def prepare():
    sc = setup(OUTPUT / "jiangjie.glb")
    sc.name = "江姐纪念馆 · 空间研究"
    sc.unit_settings.system = "METRIC"
    # Top-level assembly plus modelling subgroups. Retain the imported hierarchy.
    for o in list(sc.objects):
        name = ancestor(o)
        c = group(name)
        if c not in o.users_collection[:]:
            for old in o.users_collection[:]:
                old.objects.unlink(o)
            c.objects.link(o)
    for c in list(bpy.data.collections):
        if not c.objects[:] and not c.children[:]:
            bpy.data.collections.remove(c)
    sky(sc, 1.553, 2.285)
    interior_rig()
    tune_outside(sc, 0.416)
    cams = {}
    for item in getviews():
        i = item["id"]
        cam = camera(f"{i:02}  {item['title']}", item["eye"], item["target"], item["fov"])
        if i in [1, 21]:
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = 59.8 if i == 1 else 62.7
        cams[i] = cam
    sc.camera = cams[3]
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.53))
    plane = bpy.context.active_object
    plane.name = "总览图背景纸"
    mat = bpy.data.materials.new("象牙纸")
    mat.use_nodes = True
    main = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    main.inputs["Base Color"].default_value = (0.69, 0.652, 0.574, 1.0)
    main.inputs["Roughness"].default_value = 0.985
    plane.data.materials.append(mat)
    for c in plane.users_collection[:]:
        c.objects.unlink(plane)
    group("轴测图用纸").objects.link(plane)
    plane.hide_render = True
    plane.hide_viewport = True
    bpy.ops.object.select_all(action="DESELECT")
    for obj in sc.objects:
        if obj.type == "EMPTY":
            obj.empty_display_size = 0.14
    for name in ("展厅灯光", "取景", "自然光"):
        group(name).hide_viewport = True
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.clip_start = 0.026
            space.clip_end = 840
            rv = space.region_3d
            rv.view_distance = 40.5
            rv.view_location = (0.2, 10.298, 1.781)
            rv.view_rotation = cams[1].rotation_euler.to_quaternion()
            rv.view_perspective = "ORTHO"
            space.overlay.show_overlays = False
            space.shading.color_type = "TEXTURE"
            space.shading.light = "STUDIO"
            space.shading.show_cavity = True
            space.shading.cavity_type = "WORLD"
    return sc, cams, plane


def note(sc):
    t = bpy.data.texts.new("README - Scene Guide")
    t.write("""Jiangjie Memorial at Sichuan University

The scene uses metres with Z up. Positive Y points into the courtyard.
This interpretive reconstruction uses the online museum, field imagery and panorama references.
Dimensions are estimates. Do not use this model for surveying or construction.

Collections 01 to 14 are independently editable. Collection 08 includes roofs, ceiling panels
and fixtures. Collection 12 represents the surroundings. Exhibit labels remain in Chinese.
The two halls contain 157 separate exhibit panels. The J and Y IDs match the exhibit index.

Camera 03 faces the courtyard statue. For axonometric views 01 and 21, hide collection 12
and enable the paper backdrop for rendering. For view 21, also hide 08 and the tall trees.
Lights and cameras are hidden in the viewport. Textures and environment lighting are packed.
The default Cycles configuration uses the CPU.

The rights holders retain their rights to the original exhibits and media. See MEDIA.md.
""")



def store(sc, args):
    config(sc, 2160, 1296, 40, "CPU", 97)
    sc.render.filepath = "//renders/courtyard"
    sc.render.use_persistent_data = False
    bpy.ops.file.pack_all()
    for image in bpy.data.images:
        if image.packed_file:
            image.filepath_raw = "//textures/" + Path(image.filepath).name
            for packed in image.packed_files:
                packed.filepath = image.filepath_raw
    note(sc)
    path = OUTPUT / "jiangjie.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)
    print("Packed authoring file:", path, path.stat().st_size, "bytes", flush=True)


def overview(sc, plane, kind):
    plane.hide_render = not kind
    for obj in sc.objects:
        if obj.type != "MESH" or obj == plane:
            continue
        grp = ancestor(obj)
        obj.hide_render = bool(
            kind
            and grp.startswith("12 ")
            or kind == 21
            and (
                grp.startswith("08 ")
                or grp.startswith("07 ")
                and obj.parent
                and ("沿阶草" not in obj.parent.name)
            )
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", action="store_true")
    ap.add_argument("--no-stills", action="store_true")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--width", type=int)
    ap.add_argument("--samples", type=int)
    ap.add_argument("--device", default="METAL" if sys.platform == "darwin" else "CPU")
    ap.add_argument("numbers", nargs="*", type=int)
    args = ap.parse_args()
    start = time.monotonic()
    sc, cams, plane = prepare()
    if args.pack:
        store(sc, args)
    samples = args.samples or (6 if args.test else 36)
    x = args.width or (850 if args.test else 2160)
    config(sc, x, 2 * round(x * 0.3), samples, args.device, 97)
    if not args.no_stills:
        for i in args.numbers or [i for i in cams if i not in (1, 21)] + [1, 21]:
            overview(sc, plane, i if i in (1, 21) else None)
            sc.camera = cams[i]
            out = WORK / f"proof/{i:02}.jpg" if args.test else ROOT / getviews()[i - 1]["path"]
            render(sc, out)
            print("Shot", i, out.name, "elapsed", round(time.monotonic() - start, 1), flush=True)


if __name__ == "__main__":
    main()
