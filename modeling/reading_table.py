"""The fixed bronze reading-group ensemble at the entrance corner.
The tops, books, folded newspapers, mug centres and detached lid are registered
to zhuozi / Object016 in scene 02. Rebuilt joinery and turned enamel cups match
the exterior walk near 00:53 and the reverse view of panorama 09. No video UVs.
"""

from forms import *
from fasteners import parts
from scipy.interpolate import CubicSpline

TOP = 0.883
WOOD = "铸铜原色"
EDGE = "打磨铜棱"
GLAZE = "白瓷釉"
PAPERS = [
    ("国立四川大学校刊", 0, [335, 565, 664, 1020], "报头采用旧式横排，原图中的纸张中缝与折角保留。"),
    (
        "折页报纸",
        1,
        [3, 550, 325, 1020],
        "原馆报页一角顺着桌沿垂下。小字号和报头均未可靠辨明，保留版面原貌。",
    ),
    ("黎明歌唱集", 5, [28, 188, 242, 511], "封面可见“川大等校歌咏团编”字样。"),
    ("川大文摘", 6, [345, 206, 560, 529], "封面按原件从右向左读。保留原有竖排目录、印记和插图。"),
]


def slab(s, tag, at, w, d, h, edge=0.004):
    # Plane with a bevel rather than six razor-sharp edges.
    x, y, z = at
    cut = [(a, b) for a, b in [(1, 1), (-1, 1), (-1, -1), (1, -1)]]
    loops = []
    for height, e in [(z - h, edge), (z - h + edge, 0), (z - edge, 0), (z, edge)]:
        loops.append([[x + a * (w * 0.5 - e), y + b * (d * 0.5 - e), height] for a, b in cut])
    for j in range(3):
        a, b = loops[j : j + 2]
        q = np.stack([a, np.roll(a, -1, axis=0), np.roll(b, -1, axis=0), b], axis=1)
        s.quads(tag, WOOD if j == 1 else EDGE, q)
    s.quads(tag, WOOD, loops[0], flip=True)
    s.quads(tag, WOOD, loops[-1])


def table(s):
    # A waist rail, flush mortises, an inset upper border and lower stretchers.
    with local(s, (7.975, 0.421, 0), group="铜制看报方桌"):
        slab(s, "方桌面", (0, 0, TOP), 1.406, 1.327, 0.068, 0.006)
        for i in (-1, 1):
            for j in (-1, 1):
                x, y = 0.647 * i, 0.604 * j
                frustum(s, "方桌腿", WOOD, (x, y, 0.019), 0.084, 0.084, 0.112, 0.112, TOP - 0.086)
                s.box("铜包脚", EDGE, (x, y, 0.046), (0.09, 0.09, 0.057))
                for v in [-1, 1]:
                    s.rod(
                        "圆榫头",
                        EDGE,
                        (x + i * 0.051, y, 0.73 + v * 0.019),
                        (x + i * 0.058, y, 0.73 + v * 0.019),
                        0.008,
                        sides=10,
                    )
            for z, h in [(0.628, 0.056), (0.792, 0.063)]:
                s.box("长枨", WOOD, (0, i * 0.604, z), (1.282, 0.071, h))
                s.box("短枨", WOOD, (i * 0.647, 0, z), (0.071, 1.205, h))
            s.box("牙口铜线", EDGE, (0, i * 0.641, 0.771), (1.19, 0.005, 0.005))
            s.box("牙口铜线", EDGE, (i * 0.684, 0, 0.771), (0.005, 1.1, 0.005))
            s.box("板面嵌缝", "墨铜", (i * 0.615, 0, TOP + 0.00025), (0.0021, 1.31, 0.0005))
            s.box("板面嵌缝", "墨铜", (0, i * 0.588, TOP + 0.00025), (1.23, 0.0021, 0.0005))
    with local(s, group="四面铜条凳"):
        # An A-frame at each end of each of the four cast bench seats.
        for x, y, a in [(6.892, 0.433, pi / 2), (7.964, 1.497, 0), (7.967, -0.626, 0), (9.113, 0.43, pi / 2)]:
            with local(s, (x, y, 0), a):
                slab(s, "凳面", (0, 0, 0.537), 1.441, 0.252, 0.045)
                for j in [-1, 1]:
                    with local(s, (j * 0.56, 0, 0)):
                        for k in [-1, 1]:
                            beam(
                                s, "外撇凳脚", WOOD, (0, k * 0.19, 0.026), (0, k * 0.066, 0.499), 0.054, 0.056
                            )
                            s.box("脚套", EDGE, (0, k * 0.188, 0.038), (0.061, 0.061, 0.035))
                            s.rod(
                                "凳榫",
                                EDGE,
                                (j * 0.026, k * 0.127, 0.267),
                                (j * 0.031, k * 0.127, 0.267),
                                0.007,
                                sides=10,
                            )
                        s.box("凳腿横枨", WOOD, (0, 0, 0.267), (0.046, 0.262, 0.033))
                        s.box("穿带", WOOD, (0, 0, 0.473), (0.064, 0.234, 0.048))
                s.box("凳面托枨", WOOD, (0, 0, 0.477), (1.146, 0.035, 0.04))


def lid(s, at, light):
    count = 24 if light else 46
    with local(s, at):
        s.lathe(
            "杯盖",
            GLAZE,
            (0, 0, 0),
            [(0, 0.078), (0.009, 0.078), (0.014, 0.074), (0.016, 0.056), (0.02, 0.034), (0.021, 0.003)],
            count,
        )
        torus(s, "杯盖滚边", "搪瓷蓝", (0, 0, 0.003), 0.078, 0.0024, count, 6)
        s.lathe(
            "盖钮",
            GLAZE,
            (0, 0, 0.019),
            [(0, 0.009), (0.012, 0.008), (0.019, 0.017), (0.026, 0.015), (0.03, 0.007), (0.0305, 0.0005)],
            count // 2,
        )


def cups(s, light):
    s.mat(GLAZE, "f7f3e9", rough=0.284, metal=0.131, emit=0.059)
    s.mat("搪瓷蓝", "2a4144", rough=0.28, metal=0.31)
    count = 24 if light else 54
    with local(s, group="三只带盖搪瓷杯"):
        for x, y, a, closed in [
            (7.568, 0.138, -2.527, False),
            (8.317, 0.047, -1.682, True),
            (8.363, 0.913, 0.803, True),
        ]:
            with local(s, (x, y, TOP + 0.0005), a):
                s.lathe(
                    "搪瓷杯身",
                    GLAZE,
                    (0, 0, 0),
                    [
                        (0, 0.055),
                        (0.002, 0.067),
                        (0.006, 0.073),
                        (0.013, 0.074),
                        (0.146, 0.074),
                        (0.154, 0.076),
                        (0.156, 0.075),
                        (0.154, 0.07),
                        (0.014, 0.07),
                        (0.009, 0.065),
                        (0.009, 0.0005),
                    ],
                    count,
                )
                torus(s, "杯口滚边", "搪瓷蓝", (0, 0, 0.154), 0.0737, 0.0031, count, 7)
                torus(s, "杯底滚边", GLAZE, (0, 0, 0.006), 0.071, 0.0027, count, 6)
                path = np.array(
                    [
                        [0.071, 0, 0.127],
                        [0.097, 0, 0.13],
                        [0.123, 0, 0.117],
                        [0.124, 0, 0.063],
                        [0.102, 0, 0.039],
                        [0.07, 0, 0.034],
                    ]
                )
                v = CubicSpline(np.arange(len(path)), path, axis=0)(np.linspace(0, 5, 14 if light else 26))
                pipe(s, "杯耳", GLAZE, v, 0.008, 7 if light else 12)
                if closed:
                    lid(s, (0, 0, 0.156), light)
        lid(s, (7.601, -0.041, TOP + 0.0003), light)


def papers(s, p, texture, light):
    # Keep the four native UV faces and the overhang. Give each publication
    # its own object and model the edge, spine and creases of the folded pages.
    face_id, points = parts(p)
    from stories import assets

    assert texture.name == "Object016VRayCompleteMap.jpg"
    mat = s.mat("原馆书报印迹", "f3eee1", assets() / "reading-group-newspapers.png", rough=0.76, metal=0.073, emit=0.05)
    s.mat("书芯", "dacbb4", rough=0.73)
    s.mat("报刊压痕", "8b7763", rough=0.71)
    with local(s, group="桌面报刊"):
        for num, (title, idx, _, _) in enumerate(PAPERS, 1):
            name = "报刊 " + str(num).zfill(2) + " · " + title
            with local(s, group=name):
                raw = points[idx]
                center = (raw.min(0) + raw.max(0)) / 2
                sel = face_id == idx
                idxs = p.f[sel]
                v = p.v[idxs]
                a = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
                top = (a[:, 2] > 0) if num != 2 else ((a[:, 2] > 0) & (a[:, 1] > -0.02)) | (a[:, 1] > 0.05)
                new = p.v.copy()
                new[:, 2] += TOP - 0.950 + 0.0006
                if num == 2:
                    new[:, 2] += 0.0115
                p.emit(s, mat, title + " · 原版", sel=np.flatnonzero(sel)[top], override=new)
                p.emit(s, "书芯", title + " · 切口", sel=np.flatnonzero(sel)[~top], override=new)
                if num >= 3:
                    ang = 0.004 if num == 3 else 0.122
                    dx, dy = (0.255, 0.383) if num == 3 else (0.371, 0.247)
                    thick = 0.02396 if num == 3 else 0.02942
                    with local(s, (*center[:2], TOP + 0.001), ang):
                        for i in [-1, 1]:
                            for j in range(1, 5 if light else 9):
                                z = j * thick / (5 if light else 9)
                                s.box(
                                    "纸页线", "报刊压痕", (0, i * dy / 2, z), (dx - 0.001, 0.00165, 0.00042)
                                )
                        if num == 3:
                            s.box("装订书脊", "书芯", (-dx / 2, 0, thick * 0.5), (0.0028, dy + 0.0002, thick))
                        else:
                            s.box("装订书脊", "书芯", (0, dy / 2, thick * 0.5), (dx, 0.0028, thick))
    assert len(points) == 13


def reading_group(s, pcs, mats, light):
    s.set("06 院中展陈/读书会")
    s.mat(
        WOOD,
        "524137",
        TEX / "plaster.jpg",
        rough=0.405,
        metal=0.623,
        normal=TEX / "white_plaster_02_nor_gl.jpg",
        normal_scale=0.16,
    )
    s.mat(EDGE, "846e53", rough=0.372, metal=0.676)
    s.mat("墨铜", "30261f", rough=0.48, metal=0.62)
    native = next(p for p in pcs if p.name == "zhuozi")
    assert np.max(np.abs(native.v.max(0) - [9.36, 1.74, 0.95])) < 0.02
    table(s)
    cups(s, light)
    pub = next(p for p in pcs if p.name == "Object016")
    papers(s, pub, mats[pub.mat]["tex"], light)
