"""Courtyard boundary, circular doorway, the return walls and the main gate."""

from halls import *
from source import mat_from


def line_frame(s, a, b):
    d = np.subtract(b, a)
    h = math.atan2(d[1], d[0])
    return local(s, (*a, 0), h)


def tile_edge(s, x1, x2, h, w=0.26, side=1, light=False):
    if x2 - x1 < 0.11:
        return
    u = (x2 + x1) / 2
    length = x2 - x1
    s.box("墙帽挑檐", "砖饰带", (u, 0, h + 0.029), (length, w + 0.075, 0.061), scale=1.57)
    s.box("墙帽平砖", "砖饰带", (u, 0, h + 0.122), (length, w + 0.111, 0.085), scale=1.41)
    s.box("墙帽压顶", "瓦当", (u, 0, h + 0.189), (length, w + 0.158, 0.058), scale=1.24)
    count = max(2, round(length / 0.165))
    step = length / count
    col = np.arange(count) * step + x1 + step / 2
    tint = np.random.default_rng(77 + count).uniform(0.64, 1, (count, 1))
    s.boxes(
        "墙帽菱角砖",
        "瓦当",
        np.stack((col, col * 0, h + 0.081 + col * 0), axis=1),
        (0.132, w + 0.04, 0.076),
        rot=rotZ(0.322),
        tint=tint,
    )
    if not light:
        s.boxes(
            "滴水线",
            "砖饰带",
            np.stack((col, col * 0, h + 0.222 + col * 0), axis=1),
            (step - 0.004, w + 0.153, 0.026),
            tint=tint,
        )


def wall(s, a, b, h=2.094, width=0.204, openings=(), light=False):
    L = float(np.linalg.norm(np.subtract(b, a)))
    with line_frame(s, a, b):
        s.box("墙脚", "黛砖", (L / 2, 0, 0.175), (L + 0.007, width + 0.027, 0.442), scale=2.193)
        s.box("束腰石", "墙腰麻石", (L / 2, 0, 0.418), (L + 0.009, width + 0.048, 0.075))
        runs = [(0, 0), *openings, (L, 0)]
        for (i, x), (j, y) in zip(runs, runs[1:]):
            u = i + x / 2
            v = j - y / 2
            if v > u:
                s.box(
                    "围墙",
                    "旧青砖",
                    ((u + v) / 2, 0, (h + 0.454) / 2),
                    (v - u + 0.004, width, h - 0.454),
                    scale=2.225,
                    offset=[u / 2.225, 0.204],
                )
            if y > 0:
                s.box("花格垫砖", "旧青砖", (j, 0, 0.527), (y, width, 0.146), scale=2.23)
                grating(s, j, 0.60, h, y, width, light)
        tile_edge(s, 0, L, h, width, light=light)


def grating(s, x, z1, z2, w, depth, light=False):
    # Perforated rounded quatrefoil screen with a clear opening to planting outside
    h = z2 - z1
    nx = max(2, round(w / 0.156))
    ny = round(h / (w / nx))
    w1 = w / nx
    h1 = h / ny
    cx, cy = np.meshgrid(x - w / 2 + np.arange(nx) * w1 + w1 / 2, z1 + np.arange(ny) * h1 + h1 / 2)
    cs = np.column_stack((cx.ravel(), cy.ravel()))
    k = 10 if light else 16
    theta = np.linspace(0, 2 * pi, k + 1)
    for face in [1] if light else [-1, 1]:
        r = 0.51 + 0.046 * np.cos(4 * theta)
        loops = (
            np.array([r - 0.115, r, r, r - 0.115, r - 0.115])[:, None, :]
            * np.array([np.cos(theta), np.sin(theta)])[None, :, :]
        )
        a = loops[:, 0] * w1
        b = loops[:, 1] * h1
        ys = face * (depth * 0.47 - np.array([0.0, 0.0, depth * 0.42, depth * 0.42, 0.0])[:, None])
        temp = np.stack((a, np.broadcast_to(ys, a.shape), b), -1)
        u = temp[None] + np.column_stack((cs[:, 0], cs[:, 0] * 0, cs[:, 1]))[:, None, None, :]
        faceids = grid_quads(5, k + 1)[:, [0, 1, 2, 0, 2, 3]]
        if face < 0:
            faceids = faceids[:, ::-1]
        faceids = faceids[None] + np.arange(len(cs))[:, None, None] * 5 * (k + 1)
        s.geo("透花砖", "砖饰带", u, faceids, uv=u[..., [0, 2]])
    if not light:
        grid_bars(s, "花格衬骨", "黛砖", (x, 0, (z1 + z2) / 2), w, h, spacing=w1 * 2, bar=0.012)


def moon_gate(s, light=False):
    # Origin on the wall line, local right runs toward the back building
    s.set("04 院墙/月洞门", (11.744, 6.91, 0), pi * 0.5)
    r = 1.241
    z = 1.273
    l = 2.358
    base = 0.49
    d = math.sqrt(r * r - (base - z) ** 2)
    outer = Point(0, z).buffer(r + 0.202, quad_segs=24)
    profile = (
        rectangle(-l, -0.031, l, 2.081)
        .union(outer)
        .difference(rectangle(-d, -0.2, d, z).union(Point(0, z).buffer(r, quad_segs=24)))
    )
    facade(s, "月洞砌体", "旧青砖", profile, 0, 0.243, 2.223)
    am = math.asin((base - z) / r)
    ang = np.linspace(am, pi - am, 51)
    for i, (a, b) in enumerate(zip(ang, ang[1:])):
        pts = [
            (t * cos(u), z + t * sin(u))
            for t, u in [(r - 0.013, a), (r + 0.184, a), (r + 0.184, b - 0.002), (r - 0.013, b - 0.002)]
        ]
        facade(
            s,
            "券砖",
            "砖饰带" if i % 4 else "墙腰麻石",
            pts,
            0,
            0.345,
            1.213,
            tint=0.76 if i % 4 != 1 else 0.95,
        )
    ang = np.linspace(0.347, pi - 0.347, 49)
    line = np.stack(((r + 0.232) * np.cos(ang), ang * 0, z + (r + 0.232) * np.sin(ang)), 1)
    beams(s, "弧形墙帽", "瓦当", line[:-1], line[1:], 0.384, 0.113)
    for i in [-1, 1]:
        s.box("月洞门脚", "旧青砖", (i * (d + 0.106), 0, 0.253), (0.226, 0.361, 0.547), scale=2.24)
        s.box("门脚线", "墙腰麻石", (i * (d + 0.116), 0, 0.503), (0.246, 0.398, 0.06))
        u, v = sorted([i * 1.10, i * l])
        tile_edge(s, u, v, 2.078, 0.241, light=light)
    from inscriptions import side_signs

    side_signs(s, light)


def boundary(s, light=False):
    s.set("04 院墙/西侧故事墙")
    wall(
        s,
        (-18.82, 4.522),
        (-18.82, 19.37),
        openings=[(y - 4.522, 0.57) for y in [6.631, 9.345, 12.081, 14.823, 17.613]],
        light=light,
    )
    wall(s, (-18.82, 4.522), (-14.481, 4.522), light=light)
    wall(s, (-14.481, 0.48), (-14.481, 4.522), openings=[(0.541, 0.488), (3.547, 0.454)], light=light)
    s.set("04 院墙/入口转角")
    curve = [(-14.481, 0.48), (-14.111, -0.486), (-13.592, -1.041), (-12.809, -1.429), (-12.139, -1.572)]
    for k, l0 in zip(curve, curve[1:]):
        wall(s, k, l0, light=light)
    wall(s, curve[-1], (-7.939, -1.881), openings=[(0.4, 0.528), (3.539, 0.544)], light=light)
    wall(s, (-7.939, -1.881), (-4.08, -1.881), openings=[(2.422, 0.634)], light=light)
    wall(s, (4.06, -1.881), (11.744, -1.881), openings=[(1.965, 0.588), (5.457, 0.573)], light=light)
    s.set("04 院墙/东墙")
    wall(s, (11.744, -1.881), (11.744, 4.552), openings=[(4.041, 0.595), (5.725, 0.554)], light=light)
    wall(s, (11.744, 9.268), (11.744, 10.623), light=light)
    # Low garden return wall next to the unmodelled service court
    wall(s, (11.744, 3.351), (13.473, 3.351), light=light)
    wall(s, (13.473, 3.351), (13.473, 2.302), light=light)
    wall(s, (13.473, 2.302), (16.05, 2.302), openings=[(0.708, 0.73)], light=light)
    moon_gate(s, light)


def gate(s, pcs, mats, light=False):
    s.set("01 门楼/门屋")
    for j in [-1, 1]:
        for k in [-1, 1]:
            pillar(s, 1.863 * j, k * 0.748, 0.171, 4.031, 0.165, "黑漆木")
            s.box("柱头垫木", "老杉木", (1.863 * j, k * 0.748, 3.771), (0.471, 0.703, 0.185), scale=1.53)
            s.box("柱头垫木", "老杉木", (1.863 * j, k * 0.748, 3.957), (0.584, 0.868, 0.198))
            beam(
                s,
                "雀替",
                "黑漆木",
                (1.881 * j, 0.769 * k, 3.199),
                (1.881 * j, 1.468 * k, 3.874),
                0.149,
                0.159,
            )
            s.lathe(
                "垂柱",
                "老杉木",
                (1.861 * j, k * 1.463, 3.25),
                [
                    (0, 0.032),
                    (0.102, 0.103),
                    (0.148, 0.126),
                    (0.189, 0.107),
                    (0.225, 0.148),
                    (0.257, 0.103),
                    (0.37, 0.132),
                    (0.749, 0.132),
                ],
                14,
            )
            s.box("斗拱", "黑漆木", (2.026 * j, k * 0.763, 3.511), (0.286, 0.41, 0.269))
        s.box("穿梁", "黑漆木", (1.867 * j, 0, 4.032), (0.321, 3.491, 0.243), scale=1.83)
        s.box("侧板", "黑漆木", (1.855 * j, 0, 1.857), (0.142, 1.524, 3.203))
        s.box("立楣", "老杉木", (1.69 * j, -0.772, 1.784), (0.113, 0.212, 2.832), scale=1.87)
        for y, ang in [(-0.744, 0), (-0.684, j * 0.922)]:
            with local(s, (1.642 * j, y, 0.364), ang):
                x = -j * 0.401
                s.box("门心", "桐油木", (x, 0, 1.305), (0.816, 0.071, 2.61), scale=1.887, tint=0.85)
                for k in [-1, 1]:
                    frame(s, "槅扇", "老杉木", (x, k * 0.044, 1.305), 0.818, 2.61, 0.064, 0.074, 1.198)
                    s.box("横抹头", "老杉木", (x, k * 0.047, 1.393), (0.739, 0.062, 0.082), uvrot=True)
                    for u, v in [(1.981, 1.095), (0.737, 1.185)]:
                        frame(s, "心板", "老杉木", (x, k * 0.038, u), 0.676, v, 0.042, 0.023)
                    s.box("踢脚铜板", "黄铜", (x, k * 0.075, 0.062), (0.815, 0.025, 0.111))
    s.box("门槛", "老杉木", (0, -0.76, 0.263), (3.571, 0.24, 0.209), uvrot=True)
    s.box("门楣", "黑漆木", (0, -0.711, 3.109), (3.817, 0.316, 0.303), uvrot=True)
    for y in (-0.75, 0.75):
        s.box("大额枋", "黑漆木", (0, y, 3.59), (4.164, 0.271, 0.7), uvrot=True, scale=1.561)
    s.box("天花", "老杉木", (0, 0, 3.665), (3.736, 1.58, 0.105))
    for x in np.linspace(-1.76, 1.76, 9):
        s.box("天花木枋", "黑漆木", (x, 0, 3.596), (0.098, 1.493, 0.135))
    s.set("01 门楼/馆名")
    for j in [-1, 1]:
        s.box("悬臂", "老杉木", (j * 0.841, -1.027, 3.073), (0.122, 0.503, 0.137))
        s.box("悬臂", "老杉木", (j * 0.822, -0.993, 3.521), (0.089, 0.393, 0.34))
    with local(s, (0, -1.204, 3.401), rotX(0.287)):
        s.box("匾板", "朱漆", (0, 0, 0), (2.164, 0.095, 0.739), uvrot=True)
        frame(s, "匾边", "老杉木", (0, -0.061, 0), 2.188, 0.751, 0.061, 0.025, 2)
        from inscriptions import title_seal

        title_seal(s)
        s.box("髹漆匾面", "门匾底", (0, -0.048, 0), (2.138, 0.002, 0.709), uvrot=True)
        traced_title(s, -0.053, 0, 2.138, 0.709)
    s.set("01 门楼/八字照壁")
    for k in [-1, 1]:
        a, b = (k * 1.872, -0.735), (k * 4.037, -1.901)
        with line_frame(s, a, b):
            length = math.dist(a, b)
            s.box("照壁", "旧青砖", (length / 2, 0, 1.276), (length + 0.016, 0.278, 2.666), scale=2.224)
            s.box("墙脚", "黛砖", (length / 2, 0, 0.267), (length + 0.021, 0.312, 0.595), scale=2.221)
            s.box("束腰", "墙腰麻石", (length / 2, 0, 0.566), (length, 0.339, 0.042))
            tile_edge(s, 0, length, 2.552, 0.312, light=light)
            for d in (1, -1):
                x = np.linspace(-0.03, length + 0.041, 20)
                z = 2.847 + 0.157 * (0.83 - x / length) ** 2 + 0.119 * (x / length) ** 5
                v = np.stack(
                    [np.stack([x, x * 0 + d * u, z + (1 - u / 0.427) * 0.342], axis=-1) for u in (0, 0.423)]
                )
                s.surface("照壁瓦", "脊瓦", v)
                beams(s, "照壁封檐", "砖饰带", v[1, :-1], v[1, 1:], 0.076, 0.102)
                xu = np.linspace(0.012, length, 16)
                z = 2.86 + 0.157 * (0.83 - xu / length) ** 2 + 0.119 * (xu / length) ** 5
                p = np.stack([xu, xu * 0, z + 0.342], axis=1)
                rods(s, "照壁琉璃瓦", "瓦当", p, p + [0, d * 0.452, -0.346], 0.074, sides=10, cap=True)
                pipe(s, "照壁压脊", "脊瓦", p + [0, 0, 0.061], 0.106)
        s.box("壁墩", "旧青砖", (4.04 * k, -2.136, 1.429), (0.351, 1.027, 2.903), scale=2.22)
        s.box("壁墩台座", "黛砖", (4.04 * k, -2.128, 0.237), (0.397, 1.083, 0.541), scale=2.22)
        s.box("壁墩帽", "砖饰带", (4.04 * k, -2.169, 2.822), (0.455, 1.173, 0.237))
        pipe(
            s,
            "鳌头",
            "脊瓦",
            [(4.04 * k, -1.671, 3.062), (4.04 * k, -2.412, 3.13), (4.04 * k, -2.789, 3.338)],
            0.176,
        )
        s.box("脊托", "砖饰带", (k * 4.04, -2.21, 3.026), (0.417, 1.174, 0.202))
    for p in pcs:
        if p.name == "paipae":
            from inscriptions import entrance_tablets

            entrance_tablets(s, mats[p.mat], light)
        if p.name == "dinggao":
            p.emit(s, "瓦当", "宝顶", shift=(0, 0, 0.04), sel=p.v[p.f, 2].mean(1) > 5)
    s.box("门外台阶", "墙腰麻石", (0, -0.659, 0.032), (7.931, 3.942, 0.221), scale=1.468)
    for k in range(-5, 5):
        s.box(
            "门阶铺地",
            "细麻石",
            ((k + 0.5) * 0.791, -0.652, 0.157),
            (0.787, 3.921, 0.041),
            scale=1.46,
            offset=[k * 0.67, 0.027 * k],
        )
    s.box("院内下阶", "细麻石", (0, 1.39, 0.053), (3.913, 0.264, 0.134))
    s.set("08 屋面/山门屋架")
    for a in [-1, 1]:
        gable(s, a * 1.848, 3.711, 4.076, 5.062, 1.627, "黑漆木", 0.19)
        s.box("瓜柱", "老杉木", (1.852 * a, 0, 4.419), (0.227, 0.228, 0.789))
    roof(s, 5.622, 4.061, 5.041, 3.989, 0.224, True, light, 11)
