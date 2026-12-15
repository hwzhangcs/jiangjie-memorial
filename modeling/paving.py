"""Wet setts, architectural base and planting bed definitions shared with vegetation."""

from forms import *
from shapely.ops import unary_union
from scipy.ndimage import gaussian_filter


def rounded(a, b, c, d, r):
    return rectangle(a + r, b + r, c - r, d - r).buffer(r, quad_segs=6)


def beds():
    return [
        rounded(-8.76, 8.48, -1.393, 10.327, 0.294),
        rounded(1.468, 8.48, 9.766, 10.316, 0.312),
        rounded(-13.41, 8.525, -10.662, 11.618, 0.36),
        rounded(-8.83, 16.703, -2.11, 17.292, 0.137),
        rounded(-8.89, 18.446, 1.79, 19.153, 0.129),
        rounded(-1.01, 16.7, 5.628, 18.026, 0.132),
        rounded(2.812, 18.482, 11.999, 19.198, 0.159),
        rounded(6.82, 16.67, 10.705, 17.722, 0.104),
        rounded(11.89, 9.028, 12.978, 15.876, 0.215),
        rounded(12.327, 2.457, 15.839, 3.311, 0.13),
        rounded(12.28, 17.985, 15.33, 19.64, 0.12),
        Point(-4.426, 2.057).buffer(0.502, quad_segs=12),
        Point(-7.621, 2.086).buffer(0.497, quad_segs=12),
        Point(-12.137, 0.697).buffer(0.581, quad_segs=12),
        Point(10.856, -0.732).buffer(0.579, quad_segs=12),
    ]


RINGS = [(-14.346, 17.216, 1.235, 0.381), (5.043, 4.308, 1.365, 0.238)]


def blocks(s, name, xa, xb, ya, yb, dx=0.607, dy=0.325, seed=9, wet=True, old=False, light=False, z=0.019):
    rng = np.random.default_rng(seed)
    count = math.ceil((yb - ya) / dy)
    dy = (yb - ya) / count
    cs = []
    sz = []
    tint = []
    labels = []
    for j in range(count):
        q = xa
        while q < xb - 0.02:
            w = dx
            if old:
                w = dx * (1 if j % 3 else 1.43)
                if q == xa and j % 2:
                    w *= 0.62
            elif j % 2 and q == xa:
                w = dx / 2
            if q + w > xb - dx * 0.29:
                w = xb - q
            h = dy
            x = q + w * 0.5
            y = ya + (j + 0.5) * dy
            k = (
                sin(x * 1.691 + y * 0.823)
                + sin(y * 1.814 - 2 * x * 0.637)
                + 0.783 * sin(x * 4.1 + y * 4.3)
                + 0.846 * rng.normal()
            ) * 0.117
            pad = 0.0075 if old else 0.0044
            cs.append((x, y, z + rng.uniform(-0.00028, 0.00028)))
            sz.append((w - pad, h - pad))
            if old:
                tint.append(
                    np.clip(rng.uniform(0.57, 0.9, 3) * 0.31 + 0.65 * rng.uniform(0.42, 1.0), 0.35, 1)
                )
                labels.append("墙腰麻石" if j % 3 else "鹅卵石")
            else:
                tint.append(
                    np.clip(rng.uniform(0.945, 1, 3) * rng.uniform(0.91, 0.99) * (0.94 + 0.21 * k), 0.46, 1)
                )
                labels.append("雨石" if wet and k < 0.06 else "湿石" if wet else "细麻石")
            q += w
    cs, sz, tint, labels = map(np.array, (cs, sz, tint, labels))
    for m in np.unique(labels):
        idx = labels == m
        a = cs[idx]
        u = sz[idx]
        pts = np.array([[-1.0, -1.0, 0], [1.0, -1.0, 0], [1.0, 1.0, 0], [-1.0, 1.0, 0]])
        b = pts[None] * np.column_stack((u * 0.5, u[:, 0] * 0))[:, None, :] + a[:, None, :]
        tex = b[:, :, :2] / (1.29 if m == "鹅卵石" else 2.857)
        s.quads(name, m, b, tex, tint=tint[idx])
        if not light:
            c = b + pts[None] * 0.0016 - [0, 0, 0.0022]
            sides = np.stack((c, np.roll(c, -1, 1), np.roll(b, -1, 1), b), 2)
            s.quads(name, m, sides, sides[..., :2] / 2.857, tint=np.repeat(tint[idx] * 0.81, 4, 0))


def medallion(s, x, y, w, diagonal):
    with local(s, (x, y, 0.024), pi / 4 if diagonal else 0):
        # A stone rosette within a square field, interpreting the paving in frame 225
        r = w * 0.5
        s.box("石刻地花", "青条石", (0, 0, 0), (w, w, 0.019), scale=1.1)
        for a in range(4):
            with local(s, (0, 0, 0.003), a * pi / 2):
                s.box("地花边框", "墙腰麻石", (0, r - 0.033, 0.009), (w, 0.066, 0.017))
                s.box("地花边框", "槽石", (0, r - 0.079, 0.009), (w - 0.137, 0.017, 0.016))
        for radius in (0.188, 0.222, 0.773, 0.814):
            torus(s, "雕花圆线", "墙腰麻石", (0, 0, 0.012), r * radius, 0.01, 48, 5)
        for ring in range(3):
            n = [6, 12, 12][ring]
            base = [0.0, 0.225, 0.46][ring]
            sz = [0.16, 0.219, 0.269][ring]
            for k in range(n):
                az = (k + 0.5 * (ring % 2)) * 2 * pi / n
                u, t = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, pi, 13))
                px = r * (base + sz * 0.5 * (1 - np.cos(t)))
                py = r * u * np.sin(t) ** 0.725 * [0.046, 0.073, 0.124][ring] * (1 - t / 7)
                pz = 0.011 + 0.014 * (1 - u * u) * np.sin(t)
                pts = np.stack((px, py, pz), axis=2) @ rotZ(az).T
                s.surface("地花石瓣", "墙腰麻石", pts, pts[:, :, :2] * 1.33, flip=True)
        for i in range(4):
            with local(s, (0, 0, 0.016), i * pi * 0.5):
                for j in [-1, 1]:
                    t = np.linspace(-0.95, 4.92, 22)
                    q = 0.175 - 0.023 * t
                    p = (np.column_stack((0.671 + np.sin(t) * q, j * (0.667 + np.cos(t) * q), t * 0))) * r
                    pipe(s, "如意卷草", "墙腰麻石", p, np.linspace(0.016, 0.004, len(t)), 5)


def planter(s, x, y, r, h):
    s.lathe(
        "树池圈",
        "细麻石",
        (x, y, 0),
        [
            (0.014, r - 0.014),
            (0.039, r),
            (0.058, r),
            (h - 0.039, r),
            (h - 0.03, r + 0.01),
            (h - 0.019, r + 0.01),
            (h, r),
            (h, r - 0.059),
            (h - 0.031, r - 0.069),
        ],
        80,
        cap=False,
        scale=0.805,
    )
    s.rod("树池土", "泥土", (x, y, 0.021), (x, y, h - 0.027), r - 0.066, sides=64)
    t = np.linspace(-pi, pi, 33)[:-1]
    v = np.stack([x + r * np.cos(t), y + r * np.sin(t), 0 * t], 1)
    rods(s, "树池拼缝", "墙腰麻石", v + [0, 0, 0.025], v + [0, 0, h - 0.033], 0.0025, sides=4)


def drain(s, x, y, az=0, w=0.46, h=0.283):
    with local(s, (x, y, 0.021), az):
        s.box("雨水口", "槽石", (0, 0, 0), (w + 0.047, h + 0.045, 0.005))
        s.box("雨水口", "黑", (0, 0, 0.004), (w, h, 0.006))
        for i in [-1, 0, 1]:
            s.box("格栅", "老铁", (0, i * (h / 2 - 0.01), 0.01), (w, 0.021, 0.012))
        n = round(w / 0.042)
        s.boxes(
            "格栅",
            "老铁",
            [(-w / 2 + 0.008 + i * (w - 0.016) / n, 0, 0.01) for i in range(n + 1)],
            (0.016, h, 0.012),
        )


def cover(s, x, y):
    with local(s, (x, y, 0.022)):
        s.rod("检查井", "老铁", (0, 0, 0), (0, 0, 0.009), 0.321, sides=36)
        for r in [0.091, 0.152, 0.287, 0.311]:
            torus(s, "井盖", "玄铁", (0, 0, 0.012), r, 0.007, 36, 5)
        for k in range(18):
            with local(s, (0, 0, 0), k * pi / 9):
                s.boxes(
                    "井纹",
                    "玄铁",
                    [(0, r, 0.01) for r in (0.188, 0.252)],
                    (0.017, 0.043, 0.009),
                    rot=rotZ(0.43),
                )


def paving(s, light):
    s.set("05 场地/石板与排水")
    shape = Polygon(
        [
            (-19.32, 4.01),
            (-14.98, 4.01),
            (-14.974, 0.28),
            (-14.343, -0.951),
            (-13.13, -2.025),
            (-11.882, -2.518),
            (-4.502, -2.531),
            (-4.502, -7.873),
            (4.496, -7.873),
            (4.496, -2.503),
            (12.173, -2.504),
            (12.173, 1.967),
            (21.25, 1.967),
            (21.25, 22.51),
            (4.361, 22.51),
            (4.361, 25.628),
            (-19.32, 25.628),
        ]
    )
    extrusion(s, "院落地台", "石板间缝", shape, -0.426, 0.014, 2.7)
    extrusion(s, "底座", "青条石", shape.buffer(0.081, join_style="mitre"), -0.522, -0.414, 2.1)
    for j, b in enumerate(
        [
            (-18.825, 11.74, 5.274, 10.644),
            (-18.812, -10.916, 10.644, 16.412),
            (-18.837, 12.043, 16.412, 19.393),
            (11.74, 12.043, 10.644, 16.412),
            (-2.049, 2.055, -1.901, 5.274),
            (11.855, 12.043, 4.482, 10.644),
            (12.043, 15.762, 3.327, 19.392),
            (3.45, 15.98, 19.39, 22.298),
        ]
    ):
        blocks(s, "雨后石板", *b, seed=12 + j, light=light)
    for i, b in enumerate(
        [(-14.447, -2.049, -1.902, 5.274), (2.055, 11.741, -1.902, 5.274), (11.741, 13.493, 2.382, 4.49)]
    ):
        blocks(s, "青石镶拼", *b, 0.509, 0.446, 22 + i, True, True, light)
    for x in [-10.386, -6.415, -2.05, 2.055, 6.941, 10.71]:
        s.box("青石嵌带", "墙腰麻石", (x, 1.737, 0.019), (0.169, 7.027, 0.006), scale=1.131)
    for y in [1.471, 5.241]:
        s.box("青石嵌带", "墙腰麻石", (-1.391, y, 0.0194), (26.121, 0.095, 0.006), scale=1.538)
    blocks(s, "广场石板", -4.426, 4.426, -7.85, -1.91, 0.806, 0.391, 116, False, False, light, 0.024)
    for x, y in [
        (-8.86, 8.421),
        (-4.19, 8.421),
        (1.87, 8.423),
        (6.866, 8.413),
        (-12.659, 8.215),
        (-12.293, 18.42),
        (-2.006, 17.236),
        (6.306, 18.014),
        (10.991, 17.812),
        (14.507, 16.132),
        (14.507, 11.087),
        (14.507, 6.416),
        (-6.299, 0.253),
    ]:
        drain(s, x, y, pi / 2 if x > 12 else 0)
    for x, y in [(13.829, 6.125), (13.289, 14.35), (-13.057, 7.914), (-1.814, 7.089), (3.351, 17.665)]:
        cover(s, x, y)
    s.set("05 场地/中轴地花")
    s.box("卵石底", "鹅卵石", (0, 6.972, 0.019), (2.942, 2.942, 0.011), scale=0.783)
    medallion(s, 0, 6.972, 2.071, True)
    medallion(s, 0, -5.372, 2.962, False)
    s.set("05 场地/树池")
    for x, y, r, h in RINGS:
        planter(s, x, y, r, h)
    for p in beds():
        extrusion(s, "花坛土", "泥土", p, 0.022, 0.051, 1.788)
        border = p.buffer(0.038).difference(p)
        extrusion(s, "花坛边", "墙腰麻石", border, 0.011, 0.047, 1.14)
    # limit paths outside the boundary. The peripheral campus is a context layer.
    s.set("12 周边/校园地面")
    s.box("草地", "青苔", (0, 6, -0.112), (122, 120, 0.154), scale=4.43)
    s.box("校园路", "槽石", (0, -13.628, -0.021), (83.62, 5.803, 0.039), scale=4.012)
    s.box("路缘", "墙腰麻石", (0, -10.685, 0.013), (82.588, 0.231, 0.098))
    for j, b in enumerate(
        [
            (-37.221, -4.412, -10.698, -7.073),
            (4.417, 32.014, -10.698, -7.073),
            (-4.416, 4.417, -10.698, -7.846),
        ]
    ):
        blocks(s, "人行道", *b, 0.816, 0.38, 114, False, False, True, 0.014)
    s.box("树后路面", "墙腰麻石", (-0.53, -17.441, -0.006), (98.237, 2.106, 0.049), scale=2.32)
    for i in [-1, 1]:
        s.box("庭外小径", "墙腰麻石", (23.804 * i, 2, -0.007), (2.981, 30.044, 0.041), scale=2.31)
