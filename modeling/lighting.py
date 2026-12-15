"""An editable daylight rig for the architectural study, in Blender 4.5."""

from meshlib import *
import bpy
from mathutils import Vector, Matrix
from math import radians


def group(name):
    existing = bpy.data.collections.get(name)
    if existing:
        return existing
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def camera(name, a, b, fov, shift=0):
    cam = bpy.data.cameras.new(name)
    view = bpy.data.objects.new(name, cam)
    group("取景").objects.link(view)
    view.location = a
    view.rotation_euler = (Vector(b) - view.location).to_track_quat("-Z", "Y").to_euler()
    cam.lens = 18 / math.tan(math.radians(fov / 2))
    cam.shift_y = shift
    cam.clip_start = 0.017
    cam.clip_end = 282
    bpy.context.scene.camera = view
    return view


def light(name, kind, a, b, c, power, s0=0.1, s1=None):
    m = bpy.data.lights.new(name, kind)
    m.color = c
    m.energy = power
    if kind == "AREA":
        m.size = s0
        if s1:
            m.shape = "RECTANGLE"
            m.size_y = s1
    elif kind == "SUN":
        m.angle = radians(s0)
    elif kind == "SPOT":
        m.spot_size = radians(s0)
        m.spot_blend = 0.84
        m.shadow_soft_size = s1 or 0.06
    else:
        m.shadow_soft_size = s0
    obj = bpy.data.objects.new(name, m)
    group("自然光" if kind == "SUN" else "展厅灯光").objects.link(obj)
    obj.location = a
    obj.rotation_euler = (Vector(b) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def sky(sc, intensity=1.0, sun=2.25, rotation=124):
    world = bpy.data.worlds.new("阴天 · 林下散射")
    world.use_nodes = True
    tab = world.node_tree
    node = tab.nodes.new
    link = tab.links.new
    bg = tab.nodes.get("Background")
    env = node("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(TEX / "rainforest_trail_hdri.hdr"), check_existing=True)
    env.location = (-855, 166)
    coord = node("ShaderNodeTexCoord")
    coord.location = (-1371, 110)
    mp = node("ShaderNodeMapping")
    mp.location = (-1144, 128)
    mp.inputs["Rotation"].default_value[2] = radians(rotation)
    link(coord.outputs["Generated"], mp.inputs[0])
    link(mp.outputs[0], env.inputs[0])
    hue = node("ShaderNodeHueSaturation")
    hue.location = (-595, 166)
    hue.inputs["Saturation"].default_value = 0.39
    link(env.outputs[0], hue.inputs["Color"])
    # Mix cool sky fill with the diffuse texture
    mix = node("ShaderNodeMixRGB")
    mix.location = (-356, 133)
    link(hue.outputs[0], mix.inputs[1])
    mix.inputs[0].default_value = 0.29
    mix.inputs[2].default_value = (0.608, 0.72, 0.89, 1)
    link(mix.outputs[0], bg.inputs[0])
    bg.inputs["Strength"].default_value = intensity
    out = tab.nodes.get("World Output")
    lp = node("ShaderNodeLightPath")
    lp.location = (-38, -156)
    cam = node("ShaderNodeBackground")
    cam.location = (97, -317)
    cam.inputs[0].default_value = (1.79, 1.963, 2.21, 1)
    cam.inputs[1].default_value = 1.85
    combine = node("ShaderNodeMixShader")
    combine.location = (387, 125)
    link(lp.outputs["Is Camera Ray"], combine.inputs[0])
    link(bg.outputs[0], combine.inputs[1])
    link(cam.outputs[0], combine.inputs[2])
    link(combine.outputs[0], out.inputs[0])
    out.location = (641, 126)
    sc.world = world
    light("穿林日光", "SUN", (16, -11, 26), (0, 5, 0), (1, 0.863, 0.705), sun, 9.2)


def config(sc, rx, ry, samples, device="CPU", quality=95):
    sc.render.engine = "CYCLES"
    if device == "METAL":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        dev = prefs.get_devices_for_type("METAL")
        for d in dev:
            d.use = d.type == "METAL"
        if dev:
            sc.cycles.device = "GPU"
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 6 if samples >= 24 else 4
    sc.cycles.transparent_max_bounces = 18
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.sample_clamp_indirect = 4.0
    sc.cycles.adaptive_threshold = 0.018 if samples > 40 else 0.035
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.2
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = quality
    sc.render.use_persistent_data = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 7


def render(sc, path):
    path.parent.mkdir(exist_ok=True, parents=True)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def setup(file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(file))
    return sc


def ancestor(o):
    while o.parent:
        o = o.parent
    return o.name


def tune_outside(sc, exposure=0.46):
    sc.view_settings.exposure = exposure
    for o in sc.objects:
        if o.type == "MESH" and any(k in ancestor(o) for k in ["12 周边"]):
            if any(m and m.name in ("桂叶", "皂荚叶") for m in o.data.materials):
                o.visible_shadow = False
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        tab = m.node_tree
        node = tab.nodes.new
        link = tab.links.new
        if m.name in ["皂荚叶", "桂叶"]:
            principal = next((n for n in tab.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not principal:
                continue
            alpha = principal.inputs["Alpha"]
            if alpha.links:
                sock = alpha.links[0].from_socket
                lp = node("ShaderNodeLightPath")
                lp.location = (-890, -883)
                mix = node("ShaderNodeMixRGB")
                mix.location = (-471, -817)
                mix.blend_type = "MULTIPLY"
                link(lp.outputs["Is Shadow Ray"], mix.inputs[0])
                link(sock, mix.inputs[1])
                mix.inputs[2].default_value = (0.184, 0.184, 0.184, 1)
                link(mix.outputs[0], alpha)
            for n in [n for n in tab.nodes if n.type == "TEX_IMAGE"]:
                tex = n.outputs["Color"]
                links = [l.to_socket for l in tex.links]
                hue = node("ShaderNodeHueSaturation")
                hue.location = (n.location.x + 234, n.location.y + 121)
                hue.inputs["Saturation"].default_value = 0.65
                hue.inputs["Value"].default_value = 1.13
                link(tex, hue.inputs["Color"])
                for v in links:
                    link(hue.outputs[0], v)
    for x, y, h, power, sx, sy in [
        (0, -5, 5.57, 372, 7.85, 4.97),
        (0, 5, 5.782, 643, 12.8, 6.5),
        (-14.0, 11.152, 5.16, 610, 5.58, 11.22),
        (13.846, 11.82, 5.354, 397, 2.5, 13.71),
        (0.64, 17.941, 4.595, 446, 20.61, 2.52),
        (-8.0, 2.414, 5.03, 280, 8, 5),
    ]:
        obj = light("散射补光", "AREA", (x, y, h), (x, y, 0), (0.886, 0.911, 1.0), power, sx, sy)
        obj.data.specular_factor = 0.136

        obj.visible_glossy = False


def interior_rig():
    from fixtures import tracks, ceiling_fills

    for i, (x, y, z, dx, dy, power) in enumerate(ceiling_fills()):
        w = (1.0, 0.778, 0.553) if i < 13 else (1.0, 0.843, 0.651)
        l = light("顶棚柔光", "AREA", (x, y, z), (x, y, 0.32), w, power, dx, dy)
        l.visible_glossy = False
    for zone, start, end, fittings in tracks():
        for p, q in fittings:
            p = p.copy()
            p[2] -= 0.114 if zone == "江姐展厅" else -0.344
            u = (q - p) / np.linalg.norm(q - p)
            light(zone + " · 射灯", "SPOT", p + u * 0.125, q, (1, 0.814, 0.59), 11.1, 58, 0.036)
    for i, (a, b) in enumerate(
        [
            ((-9.601, 10.183, 1.946), (-9.448, 13.11, 1.143)),
            ((-9.561, 16.728, 1.932), (-9.71, 15.242, 1.299)),
            ((-9.661, 19.11, 1.981), (-9.545, 21.357, 1.17)),
            ((-16.011, 19.112, 1.912), (-16.937, 21.964, 1.338)),
        ]
    ):
        obj = light("入口散射", "AREA", a, b, (0.846, 0.89, 1), 19 if i != 3 else 31, 1.237, 2.14)
        obj.visible_glossy = False
    for x, y in [(-4.321, 13.246), (-3.891, 14.469)]:
        l = light("展柜内衬", "AREA", (x, y, 1.286), (x, y, 1.06), (1.0, 0.826, 0.601), 1.84, 0.428, 0.408)
        l.visible_glossy = False
    l = light(
        "投影散射", "AREA", (0.38, 13.58, 2.684), (-0.85, 13.57, 1.703), (1.0, 0.87, 0.725), 16, 1.21, 1.41
    )
    l.visible_glossy = False
    l = light(
        "门楣洗墙",
        "AREA",
        (-1.755, 13.532, 3.646),
        (-1.064, 13.53, 3.656),
        (1.0, 0.851, 0.692),
        31,
        1.775,
        0.283,
    )
    l.visible_glossy = False
    l = light(
        "侧院漫射",
        "AREA",
        (13.554, 17.999, 2.604),
        (15.68, 18.01, 1.54),
        (0.942, 0.936, 1.0),
        133,
        3.238,
        2.193,
    )
    l.visible_glossy = False
