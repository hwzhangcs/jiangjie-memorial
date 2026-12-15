"""Envelope inferred from the four published meshes, joinery from IMG_1135."""

from roof import *
from letters import *


def pillar(s, x, y, lo, hi, r, m="老杉木", name="明柱"):
    b = min(0.27, r * 2.04)
    s.lathe(
        "柱础",
        "细麻石",
        (x, y, lo),
        [
            (0, 1.33 * r),
            (0.12 * b, 1.4 * r),
            (0.22 * b, 1.52 * r),
            (0.42 * b, 1.51 * r),
            (0.69 * b, 1.28 * r),
            (0.73 * b, 1.09 * r),
            (0.84 * b, 1.06 * r),
            (0.92 * b, 1.15 * r),
            (b, 1.13 * r),
        ],
        20,
    )
    s.rod(name, m, (x, y, lo + b), (x, y, hi), r, r * 0.945, 18, scale=1.84)
    for h in (lo + b + 0.043, hi - 0.223):
        s.rod("箍圈", "黑漆木", (x, y, h - 0.016), (x, y, h + 0.016), r * 1.028, sides=16)
    s.box(name, m, (x, y, hi - 0.105), (r * 2.17, r * 2.17, 0.19))


def sash(s, x, y, z, w, h, m="栗色木窗", glass="深窗", light=False):
    # Double waist rails, stepped corners and patterned lights from frames 45 and 121
    frame(s, "棂扇", m, (x, y, z), w, h, 0.072, 0.041, 1.55)
    t, hp = w - 0.076, h - 0.078
    inner = hp - 0.31
    for i in [-1, 1]:
        z0 = z + i * (hp / 2 - 0.078)
        s.box("绦环板", m, (x, y + 0.007, z0), (t, 0.036, 0.152), scale=1.52)
        if not light:
            frame(s, "压条", m, (x, y - 0.022, z0), t - 0.004, 0.15, 0.031, 0.017, 1.66)
    if glass:
        s.box("窗芯", glass, (x, y + 0.018, z), (t, 0.016, inner + 0.012))
    q = inner / 2
    d = min(0.092, t * 0.24)
    cc = []
    sz = []

    def rect(xp, zp, u, v):
        cc.append([x + xp, y - 0.018, z + zp])
        sz.append([u, 0.028, v])

    for g in (-1, 1):
        rect(0, g * (q - 0.08), t, 0.017)
        rect(0, g * 0.061, t, 0.022)
        for sign in (-1, 1):
            rect(sign * (t / 2 - d), g * (q - 0.095), 0.018, 0.191)
            rect(sign * (t / 2 - d * 0.5), g * (q - 0.19), d + 0.018, 0.018)
            rect(sign * (t / 2 - d), g * 0.079, 0.019, 0.159)
            rect(sign * (t / 2 - d * 0.5), g * 0.154, d + 0.018, 0.018)
    s.boxes("步步锦", m, cc, sz, scale=0.62, offset=[[0.2 * x, 0.2 * z]])
    if not light:
        s.boxes(
            "合页",
            "老铁",
            [(x - w / 2 + 0.023, y - 0.039, z + (i * inner * 0.4)) for i in [-1, 1]],
            (0.027, 0.012, 0.054),
        )
        s.box("铜闩", "黄铜", (x + w / 2 - 0.031, y - 0.048, z - 0.06), (0.023, 0.022, 0.073))


def ledge(s, x, y, z, w):
    s.box("窗台条石", "墙腰麻石", (x, y, z), (w, 0.277, 0.104))
    n = max(2, round(w / 0.077))
    tc = w / n
    s.boxes(
        "窗台立砖",
        "砖饰带",
        [(x - w / 2 + tc * (j + 0.5), y - 0.087, z) for j in range(n)],
        (tc - 0.004, 0.119, 0.119),
        tint=np.random.default_rng(int(abs(x) * 330)).uniform(0.62, 1, (n, 1)),
        scale=0.57,
    )


def door(s, x, y, z, w, h, opened=True, m="桐油木", vent=False, light=False):
    # Local front is -Y. The two side hinges turn into the room.
    for t in (-1, 1):
        # Both leaves adjacent to mounted text open onto the threshold,
        # keeping the glass clear of the reading surfaces on the inside.
        rear = opened and s.group.startswith("02 ") and s.pos[1] > 15 and t == -1
        to_out = rear or (opened and t == 1 and z > 0.402 and s.pos[1] < 12)
        limit = 88 if rear else 92
        a = (-t if not to_out else t) * (math.radians(limit) if opened else 0)
        with local(s, (x + t * w / 2, y, z), a):
            xx = -t * w / 4
            u = w * 0.5 - 0.012
            if opened:
                s.box("门扇", m, (xx, 0, h * 0.157), (u, 0.044, h * 0.314), scale=1.66)
                sash(s, xx, 0, h * 0.644, u - 0.084, h * 0.662, m, None, light)
                s.box("门扇", m, (xx, 0, h * 0.975), (u, 0.054, h * 0.05), scale=1.66)
            else:
                s.box("门扇", m, (xx, 0, h / 2), (u, 0.044, h), scale=1.66)
            for k in [1, -1] if opened else [-1]:
                frame(s, "门心框", m, (xx, k * 0.039, h / 2), u, h, 0.045, 0.064, 1.21)
                for f, g in [(0.165, 0.265)] if opened else [(0.145, 0.225), (0.441, 0.36), (0.79, 0.325)]:
                    frame(s, "门心板", m, (xx, k * 0.041, h * f), u - 0.12, g * h, 0.045, 0.035, 1.25)
                s.box("门踢板", "黄铜", (xx, k * 0.067, 0.054), (u, 0.009, 0.095))
                s.rod(
                    "门把手",
                    "黄铜",
                    (xx - t * 0.164, k * 0.1, 0.924),
                    (xx - t * 0.164, k * 0.1, 1.116),
                    0.014,
                    sides=9,
                )
                s.boxes(
                    "把手座",
                    "黄铜",
                    [(xx - t * 0.164, k * 0.075, zz) for zz in [0.939, 1.10]],
                    (0.031, 0.072, 0.024),
                )
            if vent:
                sash(s, xx, -0.084, h * 0.634, u - 0.071, h * 0.589, m, "青窗", light)
        s.box(
            "门框",
            "老杉木",
            (x + t * (w / 2 + 0.04), y + 0.016, z + h * 0.5),
            (0.083, 0.213, h + 0.012),
            scale=1.67,
        )
    s.box("门楣", "老杉木", (x, y, z + h + 0.067), (w + 0.237, 0.225, 0.134), uvrot=True)
    s.box("门槛", "老杉木", (x, y, z + 0.018), (w + 0.018, 0.215, 0.036), uvrot=True)


def stairs(s, x, w, z=0.392, n=3, run=0.232):
    for j in range(n):
        h = (j + 1) * z / n - 0.012
        y = -(n - j - 0.5) * run - 0.089
        s.box("踏步", "墙腰麻石", (x, y, h * 0.5 - 0.02), (w, run - 0.004, h + 0.034), scale=1.81)
        s.box("踏面", "细麻石", (x, y - 0.006, h + 0.014), (w + 0.02, run - 0.001, 0.032), scale=1.32)
        s.box("踏步防滑带", "漆红", (x, y - (run * 0.5 - 0.026), h + 0.0315), (w + 0.001, 0.022, 0.003))


def front_hall(s, light=False):
    x1, x2 = -10.905, 11.82
    y1, y2 = 10.593, 16.43
    xc = (x1 + x2) * 0.5
    yc = (y1 + y2) * 0.5
    z = 0.409
    s.set("02 江姐纪念展厅外墙/台基")
    s.box("主台基", "墙腰麻石", (xc, yc, 0.19), (x2 - x1 + 0.24, y2 - y1 + 0.21, 0.396), scale=1.43)
    s.box("压顶", "细麻石", (xc, yc, 0.387), (x2 - x1 + 0.28, y2 - y1 + 0.264, 0.043), scale=1.55)
    s.set("02 江姐纪念展厅外墙/砌体")
    for sign in [-1, 1]:
        with local(s, (0, y1 if sign < 0 else y2, 0), 0 if sign < 0 else pi):
            a, b = (x1, x2) if sign < 0 else (-x2, -x1)
            entries = [(-9.67, 1.265, True), (10.66, 1.19, False)] if sign < 0 else [(9.67, 1.265, True)]
            centers = [-7.678, -5.045, -3.109, 4.103, 6.038, 8.67]
            if sign > 0:
                centers = [-x for x in centers + [-0.468, 1.46, 10.60]]
            openings = rectangle(a, z, b, 4.05)
            for x, w, _ in entries:
                openings = open_knot(openings, x, w, 0.27, 2.822)
            for x in centers:
                openings = open_knot(openings, x, 1.168, 1.258, 2.762)
            facade(s, "青砖墙", "旧青砖", openings, 0.086, 0.168, 2.227)
            s.box(
                "长枋",
                "黑漆木",
                ((a + b) * 0.5, 0.047, 3.897),
                (b - a + 0.236, 0.225, 0.214),
                uvrot=True,
                scale=1.78,
            )
            for x in centers:
                m = "栗色木窗" if sign < 0 else "褪色窗棂"
                frame(s, "抱框", "黑漆木", (x, 0.069, 2.01), 1.178, 1.526, 0.195, 0.044, 1.7)
                for i in [-1, 1]:
                    sash(
                        s, x + i * 0.273, 0.051, 2.017, 0.545, 1.419, m, "深窗" if sign < 0 else "青窗", light
                    )
                ledge(s, x, 0.04, 1.235, 1.289)
                s.box("过梁", "砖饰带", (x, 0.052, 2.812), (1.342, 0.208, 0.089))
            for x, w, o in entries:
                stairs(s, x, w + 0.13, z - 0.021)
                door(s, x, 0.062, z, w, 2.391, o, "桐油木", False, light)
            for x in (
                [a + 0.156, -8.54, -4.113, -2.29, 2.43, 7.32, b - 0.18]
                if sign < 0
                else [a + 0.2, -7.36, -2.83, 1.7, 6.4, b - 0.24]
            ):
                s.box("檐下木托", "黑漆木", (x, -0.091, 3.859), (0.112, 0.467, 0.175))
                beam(s, "檐下木托", "黑漆木", (x, -0.037, 3.511), (x, -0.349, 3.81), 0.092)
            for x in [a + 0.22, -8.655, 2.625, b - 0.28] if sign < 0 else [a + 0.22, 1.77, b - 0.25]:
                s.rod("落水管", "玄铁", (x, -0.062, 0.413), (x, -0.062, 3.955), 0.051, sides=14)
                for h in [0.78, 2.787, 3.6]:
                    s.rod("落水管箍", "老铁", (x, -0.062, h), (x, -0.062, h + 0.031), 0.063, sides=14)
    for x, ang in [(x1, -pi / 2), (x2, pi / 2)]:
        with local(s, (x, yc, 0), ang):
            shape = rectangle(-2.92, z, 2.92, 4.078)
            centers = [1.803] if x == x1 else [-1.72, 0.12, 1.87]
            for q in centers:
                shape = open_knot(shape, q, 0.701, 1.23, 2.81)
            facade(s, "青砖山墙", "旧青砖", shape, 0.053, 0.11, 2.227)
            for q in centers:
                sash(s, q, 0.031, 2.02, 0.7, 1.58, "暗门窗", "深窗", light)
                ledge(s, q, 0.004, 1.215, 0.801)
    s.box("内山墙", "灰浆", (3.161, yc, 2.18), (0.183, 5.564, 3.618))
    s.box("未开放区遮光", "暗门窗", (7.377, yc, 2.291), (8.025, 4.882, 3.771))
    s.set("02 江姐纪念展厅外墙/门楣")
    from inscriptions import door_label

    door_label(s, "江姐纪念展厅", (-10.393, 10.497, 2.276), 0.132, 0.414, light)
    s.set("08 屋面/前厅屋架", (xc, yc, 0))
    for x in [x1 - xc + 0.075, x2 - xc - 0.075]:
        gable(s, x, 4.054, 4.138, 5.751, 2.915, depth=0.178)
    roof(s, x2 - x1 + 1.27, 6.914, 5.797, 3.943, 0.132, False, light, 81)
    for x in np.linspace(x1 + 0.26, x2 - 0.22, 7):
        truss(s, x - xc, 2.84, 3.88, 5.56)


def open_knot(rect, x, w, lo, hi):
    return rect.difference(rectangle(x - w / 2, lo, x + w / 2, hi))


def truss(s, x, hf, base, top):
    s.box("梁架", "黑漆木", (x, 0, base), (0.181, hf * 2 + 0.1, 0.226), scale=1.52)
    s.box("瓜柱", "老杉木", (x, 0, (base + top) / 2), (0.166, 0.181, top - base))
    for k in [-1, 1]:
        beam(s, "大梁", "老杉木", (x, k * hf, base + 0.114), (x, 0, top), 0.177, 0.20, 1.91)
        beam(s, "撑木", "黑漆木", (x, k * hf * 0.684, base), (x, 0, top - 0.352), 0.129, 0.144)


def rear_bay(s, lo, hi, dx=None, opened=True, light=False, side=False):
    # Continuous timber front with three-light panels, high diagonal lattice and frieze
    a, b = lo + 0.078, hi - 0.078
    yc = 0.011
    width = b - a
    floor = 0.389 if not side else 0.136
    sill = 1.259 if not side else 1.014
    high = 2.827 if not side else 2.59
    base = high + 0.077
    w = 1.236 if not side else 0.992
    if dx is not None:
        if side and not opened:
            # The side lane has single wooden door leaves behind screen doors.
            with local(s, (dx, 0.017, floor)):
                from side_door import woodwork

                woodwork(s, w, light)
        else:
            door(
                s, dx, 0.023, floor, w, high - floor, opened, "老杉木" if not side else "桐油木", side, light
            )
        if not side:
            stairs(s, dx, w + 0.132, floor - 0.015)
        panels = [(a, dx - w / 2 - 0.057), (dx + w / 2 + 0.057, b)]
    else:
        panels = [(a, b)]
    for pa, pb in panels:
        if pb - pa < 0.01:
            continue
        center = (pa + pb) * 0.5
        u = pb - pa
        s.box(
            "槛墙",
            "旧青砖",
            (center, 0.084, (floor + sill) / 2),
            (u, 0.191, sill - floor),
            scale=2.21,
            offset=[pa * 0.451, floor * 0.451],
        )
        if u < 0.26:
            s.box("窄拼板", "老杉木", (center, 0.045, (sill + high) / 2), (u, 0.146, high - sill))
            continue
        ledge(s, center, 0.025, sill - 0.006, u)
        n = max(1, round(u / 0.527))
        for j in range(n):
            tint = "栗色木窗" if side or j % 4 == 2 else "褪色窗棂"
            sash(
                s,
                pa + u * (j + 0.5) / n,
                0.013,
                (sill + high + 0.07) / 2,
                u / n - 0.004,
                high - sill - 0.066,
                tint,
                ["青窗", "深窗", "茶窗"][(j + int(abs(pa))) % 3],
                light,
            )
    mid = (lo + hi) * 0.5
    s.box("额枋", "老杉木", (mid, 0.012, high + 0.068), (width + 0.114, 0.204, 0.153), uvrot=True, scale=2)
    wh = high + 0.153
    top = 3.512 if not side else 3.158
    if not side:
        s.box("气窗暗底", "深窗", (mid, 0.105, (top + wh) * 0.5), (width + 0.041, 0.048, top - wh))
        grid_bars(
            s, "斜方格气窗", "暗门窗", (mid, 0.026, (top + wh) * 0.5), width + 0.051, top - wh, 0.168, 0.025
        )
    else:
        s.box("气窗上壁", "粉墙", (mid, 0.06, (top + wh) * 0.5), (width + 0.115, 0.137, top - wh))
    s.box("檐下横枋", "黑漆木", (mid, 0.015, top + 0.081), (width + 0.098, 0.235, 0.162), uvrot=True)
    limit = 4.066 if not side else 3.511
    if limit - top > 0.23:
        s.box(
            "上槛墙",
            "粉墙",
            (mid, 0.054, (limit + top + 0.148) / 2),
            (width + 0.132, 0.132, limit - top - 0.148),
        )
        for x in [mid, mid - width / 3, mid + width / 3]:
            s.box(
                "短柱", "黑漆木", (x, -0.033, (limit + top + 0.168) / 2), (0.078, 0.115, limit - top - 0.081)
            )
    for x in [lo, hi]:
        s.box("梁头", "黑漆木", (x, -0.094, limit - 0.197), (0.161, 0.493, 0.181))


def rear_hall(s, light=False):
    x1 = -18.871
    x2 = 3.51
    y1 = 19.37
    y2 = 25.082
    xc = (x1 + x2) / 2
    yc = (y1 + y2) / 2
    s.set("03 后排展馆/台基")
    s.box("后排基础", "墙腰麻石", (xc, yc, 0.178), (x2 - x1 + 0.40, y2 - y1 + 0.32, 0.389), scale=1.52)
    s.box("石阶压顶", "细麻石", (xc, yc, 0.354), (x2 - x1 + 0.39, y2 - y1 + 0.36, 0.055), scale=1.72)
    s.set("03 后排展馆/木构", (0, y1, 0))
    div = np.linspace(x1, x2, 7)
    for x in div:
        pillar(s, x, 0, 0.38, 4.044, 0.103, "浅杉")
    for j, (a, b) in enumerate(zip(div, div[1:])):
        rear_bay(s, a, b, {0: -16.036, 2: -9.582, 5: 2.58}.get(j), j != 5, light)
    from inscriptions import door_label, hall_column

    door_label(s, "江姐寝室", (-16.731, -0.128, 2.3035), 0.132, 0.359, light)
    door_label(s, "川大英烈厅", (-10.274, -0.128, 2.275), 0.124, 0.416, light)
    hall_column(s, (div[2], -0.145, 1.822), light)
    s.set("03 后排展馆/砌体")
    s.box("后墙", "旧青砖", (xc, y2 + 0.081, 2.233), (x2 - x1, 0.099, 3.726), scale=2.224)
    for x in [x1 + 0.013, x2 - 0.02, -15.183, -3.892]:
        s.box("后排山墙", "旧青砖", (x, yc, 2.227), (0.111, y2 - y1, 3.728), scale=2.21)
    for x in [-3.838, -15.216]:
        s.box("内山面", "粉墙", (x, yc, 2.23), (0.037, y2 - y1 - 0.16, 3.72), scale=2.38)
    s.box("未开放区遮光", "黑漆木", (-0.15, yc, 2.193), (7.216, 4.752, 3.698))
    s.set("08 屋面/后厅屋架", (xc, yc, 0))
    for x in [x1 - xc + 0.031, x2 - xc - 0.031]:
        gable(s, x, 4.065, 4.134, 5.748, 2.83)
    for x in div:
        truss(s, x - xc, 2.781, 3.887, 5.601)
    roof(s, (x2 - x1) + 1.261, 6.79, 5.802, 3.997, 0.189, False, light, 43)
