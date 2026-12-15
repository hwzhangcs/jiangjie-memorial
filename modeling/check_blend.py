"""Reopen the saved authoring file and verify internal resources offline."""

from meshlib import *
import bpy
from views import getviews

bpy.ops.wm.open_mainfile(filepath=str(OUTPUT / "jiangjie.blend"), load_ui=False, use_scripts=False)
sc = bpy.context.scene
report = dict(
    meshes=sum(o.type == "MESH" for o in sc.objects),
    materials=len(bpy.data.materials),
    lights=len(bpy.data.lights),
    cameras=len(bpy.data.cameras),
    defaultView=sc.camera.name,
    groups=sorted(c.name for c in sc.collection.children),
    packed=0,
    unpacked=[],
    broken=[],
    traces=[],
)
for im in bpy.data.images:
    if im.source != "FILE":
        continue
    if not im.packed_file:
        report["unpacked"].append(im.name)
    else:
        report["packed"] += 1
    if min(im.size[:]) < 1:
        report["broken"].append(im.name)
    if im.packed_file and im.packed_file.size < 36:
        report["broken"].append(im.name)
for o in sc.objects:
    if o.type != "MESH":
        continue
    if not o.data.polygons[:] or any(not m for m in o.data.materials):
        report["traces"].append(o.name)
# Compare to this revision's GLB, rather than a fixed obsolete atlas count.
with (OUTPUT / "jiangjie.glb").open("rb") as gl:
    gl.seek(12)
    n, kind = struct.unpack("<2I", gl.read(8))
    doc = json.loads(gl.read(n))
    report["expectedImages"] = 1 + len(doc["images"])
    report["expectedMeshes"] = 1 + len(doc["meshes"])
    report["expectedBoards"] = 157
    report["boards"] = sum(o.name.startswith("字版 ") and o.type == "MESH" for o in sc.objects)
report["ok"] = (
    not (report["unpacked"] or report["broken"] or report["traces"])
    and report["cameras"] == len(getviews())
    and report["packed"] == report["expectedImages"]
    and report["boards"] == report["expectedBoards"]
    and report["meshes"] == report["expectedMeshes"]
)
print(json.dumps(report, ensure_ascii=False))
(ROOT / "validation").mkdir(exist_ok=True)
(ROOT / "validation/blender-check.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
if not report["ok"]:
    sys.exit(1)
