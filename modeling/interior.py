"""Mounted exhibits use their actual layouts, images and lettering.
The casework, light fixtures and finish adjustments are independent geometry."""

from forms import *
from source import source
from fixtures import tracks
from captions import mount
from fasteners import mount_hardware


def gallery_material(s, i, m, p):
    path = m.get("tex")
    tex = path.stem if path else p.mat
    if p.mat in ("bolizhaozi", "toumingban"):
        return "展柜玻璃"
    if i == 1 and path and (TEX / "martyrs-hall" / path.name).exists():
        return s.mat("英烈铜褐墙·" + tex, "f4e8e1", TEX / "martyrs-hall" / path.name, rough=0.75, emit=0.148)
    if "zi0" in tex or tex in ["zi1", "zi2", "zi3", "zi4", "zi5", "zi6", "zi7"]:
        return s.mat(
            f"展字{i}·{tex}", "fffdf5", path, rough=0.78, emit=0.479, alpha=0.269 if "alpha" in m else None
        )
    if not path:
        return s.mat(f"构件{i}·{tex}", m.get("c", "cccccc"), opacity=m.get("opacity", 1))
    if i == 3 and (TEX / "interior" / path.name).is_file():
        return s.mat(f"铜褐展墙·{tex}", "f6eee5", TEX / "interior" / path.name, rough=0.69, emit=0.189)
    if tex.startswith("tv"):
        return s.mat("影像·" + tex, "ffffff", path, rough=0.2, emit=0.53)
    if i == 1 and "zhonghua" in tex:
        return s.mat("英烈展墙·" + tex, "c2aba6", path, rough=0.74, emit=0.103)
    if tex.startswith("ziti"):
        return "鎏金"
    return s.mat(
        f"展陈{i}·{tex.replace('VRayCompleteMap', '').replace('VRay', '')}",
        "fffdf9",
        path,
        rough=0.74,
        emit=0.217 if i != 4 else 0.103,
        alpha=0.27 if "alpha" in m else None,
    )


def boxfloor(s, x1, y1, x2, y2, h, w=0.795, name="地砖"):
    dx = x2 - x1
    dy = y2 - y1
    nx = round(dx / w)
    ny = round(dy / w)
    sx = dx / nx
    sy = dy / ny
    s.box(name, "墙腰麻石", ((x1 + x2) / 2, (y1 + y2) / 2, h - 0.008), (dx, dy, 0.012), scale=1.016)
    rng = np.random.default_rng(97)
    loc = [(x1 + (i + 0.5) * sx, y1 + (j + 0.5) * sy, h - 0.009) for i in range(nx) for j in range(ny)]
    s.boxes(
        name,
        "米黄地坪",
        loc,
        (sx - 0.0021, sy - 0.0021, 0.018),
        tint=rng.uniform(0.923, 1, (len(loc), 1)),
        scale=1.641,
        offset=rng.random((len(loc), 2)),
    )


def trim(s, p, prefix, height):
    # Read continuous top edges in the source mesh, including angled corners.
    v = p.v[p.f]
    spans = set()
    starts = []
    ends = []
    for k in range(3):
        a = v[:, k, :]
        b = v[:, (k + 1) % 3, :]
        keep = (
            (np.abs(a[:, 2] - b[:, 2]) < 0.014)
            & (np.abs(a[:, 2] - height) < 0.025)
            & (np.linalg.norm(a - b, axis=1) > 0.135)
        )
        for x, y in zip(a[keep], b[keep]):
            e = tuple(sorted([tuple(x.round(3)), tuple(y.round(3))]))
            if e in spans:
                continue
            spans.add(e)
            starts.append(x)
            ends.append(y)
    if not starts:
        return
    for m, w, d, h in [("黄铜", 0.016, 0.019, 0.007), ("展陈灯", 0.017, 0.019, 0.053)]:
        offset = [0, 0, h]
        beams(s, prefix + "·檐线", m, np.array(starts) + offset, np.array(ends) + offset, w, d)


def case_edges(s, p):
    v = p.v[p.f]
    edges = {}
    for j, tri in enumerate(v):
        normal = unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
        for k in range(3):
            a, b = tri[k], tri[(k + 1) % 3]
            if np.linalg.norm(a - b) < 0.156:
                continue
            key = tuple(sorted([tuple(a.round(3)), tuple(b.round(3))]))
            edges.setdefault(key, []).append(normal)
    for (a, b), ns in edges.items():
        if len(ns) >= 2 and abs(np.dot(ns[0], ns[1])) > 0.975:
            continue
        s.rod("玻璃倒角", "玻璃边", a, b, 0.0042, sides=5)


def spots(s):
    for zone, start, end, lights in tracks():
        s.set("08 屋面/展陈轨道照明/" + zone)
        if zone == "英烈展厅":
            start[2] += 0.458
            end[2] += 0.458
            for a in [start, end]:
                s.rod("悬杆", "玄铁", a, a + [0, 0, 0.755], 0.011, sides=7)
        beam(s, "轨道", "老铁", start, end, 0.019, 0.016)
        for p, q in lights:
            p = p.copy()
            if zone == "英烈展厅":
                p[2] += 0.458
            a = p - [0, 0, 0.093]
            b = unit(q - a)
            s.rod("射灯托架", "银灰", p, a, 0.012, sides=8)
            s.rod("轨道射灯", "矿棉板", a - b * 0.054, a + b * 0.073, 0.043, sides=14)
            s.rod("灯罩", "老铁", a + b * 0.073, a + b * 0.083, 0.044, sides=14)
            s.rod("透镜", "暖灯", a + b * 0.082, a + b * 0.086, 0.033, sides=12)


def case_support(s, p):
    faces = p.v[p.f]
    tops = [Polygon(v[:, :2]) for v in faces if np.ptp(v[:, 2]) < 0.007 and v[:, 2].mean() > 1.04]
    from shapely.ops import unary_union

    shape = unary_union(tops).buffer(0.003).buffer(-0.003)
    extrusion(s, "中柜暗藏托架", "粉墙", shape.buffer(-0.085, join_style="mitre"), 0.431, 0.949)
    extrusion(s, "中柜踢脚", "黄铜", shape.buffer(-0.061, join_style="mitre"), 0.421, 0.489)
    extrusion(s, "中柜光带", "展陈灯", shape.buffer(-0.023, join_style="mitre"), 0.903, 0.925)
    extrusion(s, "中柜托沿", "铜褐", shape.buffer(-0.011, join_style="mitre"), 0.924, 0.949)


def paper_cases(s, tex):
    # Two separate horizontal glass cases visible in clip 05. UV crops are
    # from the original zhongtaizi atlas, keeping the original writing intact.
    mat = s.mat("展柜 · 档案页", "fffcf2", tex, rough=0.86, emit=0.227)
    s.mat("展柜玻璃片", "e2efef", rough=0.18, metal=0.12, opacity=0.09, double=False)
    s.mat("绒衬", "9e3127", rough=0.95)
    for a, b, u0, u1, v0, v1, crops in [
        (
            (-4.60924, 12.76711),
            (-3.76184, 13.41593),
            0.0086,
            0.9598,
            0.2468,
            0.4818,
            [
                (5, 226, 74, 285),
                (80, 225, 194, 298),
                (201, 218, 250, 298),
                (257, 219, 315, 297),
                (317, 219, 396, 300),
            ],
        ),
        (
            (-3.45237, 14.13243),
            (-3.94385, 14.96501),
            0.0011,
            0.8693,
            0.0017,
            0.2321,
            [(3, 328, 89, 394), (92, 325, 169, 414), (174, 332, 251, 414), (255, 325, 360, 404)],
        ),
    ]:
        d = np.subtract(b, a)
        w = np.linalg.norm(d)
        with local(s, (*a, 1.061), math.atan2(d[1], d[0])):
            s.box("平展绒衬", "绒衬", (w / 2, 0.126, 0.001), (w, 0.253, 0.002))
            s.box("平展玻璃", "展柜玻璃片", (w / 2, 0.125, 0.276), (w, 0.261, 0.006))
            s.box("平展玻璃", "展柜玻璃片", (w / 2, -0.001, 0.137), (w, 0.005, 0.274))
            for x in (0, w):
                s.box("平展侧玻璃", "展柜玻璃片", (x, 0.127, 0.137), (0.005, 0.25, 0.274))
                s.box("切边", "玻璃边", (x, 0.125, 0.276), (0.004, 0.26, 0.006))
                s.box("切边", "玻璃边", (x, 0, 0.139), (0.004, 0.006, 0.274))
            s.box("切边", "玻璃边", (w / 2, -0.005, 0.276), (w, 0.004, 0.006))
            s.box("柜底压条", "黄铜", (w / 2, -0.004, 0.006), (w, 0.009, 0.012))
            s.box("柜内灯槽", "铜褐", (w / 2, 0.233, 0.268), (w, 0.04, 0.017))
            s.box("柜内灯条", "展陈灯", (w / 2, 0.23, 0.256), (w * 0.96, 0.032, 0.007))
            s.box("照明灯罩", "纸灯", (w / 2, 0.184, 0.265), (w * 0.964, 0.092, 0.006))
            s.box("夹层背板", "象牙", (w / 2, 0.244, 0.128), (w * 0.983, 0.01, 0.251))
            for j, (u, v, r, t) in enumerate(crops):
                u, r = u / 420, r / 420
                v, t = 1 - v / 420, 1 - t / 420
                x0, x1 = (u - u0) / (u1 - u0) * w, (r - u0) / (u1 - u0) * w
                y0, y1 = (t - v0) / (v1 - v0) * 0.253, (v - v0) / (v1 - v0) * 0.253
                # The document occupies only the rear two-thirds of its bay;
                # reserve clear felt in front for a separate caption slip.
                xm = (x0 + x1) * 0.5
                hw = (x1 - x0) * 0.438
                hh = (y1 - y0) * 0.391
                x0, x1 = xm - hw, xm + hw
                ym = 0.146 + 0.011 * math.sin(j * 1.87)
                hh = min(hh, 0.225 - ym, 0.091)
                y0, y1 = ym - hh, ym + hh
                z = 0.006 + 0.0034 * (j % 3)
                s.box("纸叠", "纸白", (xm, (y0 + y1) / 2, 0.002 + z * 0.5), (x1 - x0, y1 - y0, z))
                ax, bx = np.meshgrid(np.linspace(0, 1, 17), np.linspace(0, 1, 8))
                lift = 0.0018 * np.sin(2 * pi * ax + 0.63 * j) ** 2 + 0.0007 * np.cos(5 * bx)
                if j == 1:
                    lift += 0.004 * np.sin(2 * pi * ax) ** 2
                surface = np.stack((x0 + (x1 - x0) * ax, y0 + (y1 - y0) * bx, z + 0.003 + lift), -1)
                s.surface("档案原页", mat, surface, np.stack((u + (r - u) * ax, t + (v - t) * bx), -1))
                if y0 > 0.024:
                    s.box("小签衬片", "铜褐", (xm, 0.028, 0.0031), (0.116, 0.034, 0.002))
                    s.box("小签", "象牙", (xm, 0.028, 0.0048), (0.112, 0.031, 0.0014))


def projection(s, p):
    # Projection panels use stills from the playable video tracks. The pierced
    # edges of the two archways remain the original mesh.
    im = TEX / "interior" / "history-diffuse.jpg"
    stage = TEX / "interior" / "stage-diffuse.jpg"
    m = s.mat("投影 · 校史影像", "fefcf7", im, rough=0.7, emit=0.31)
    q = s.mat("投影 · 舞台剧照", "f8f5e9", stage, rough=0.69, emit=0.541)
    v = p.v[p.f]
    screen = v[:, :, 0].mean(1) > -0.75
    for sel, mm in [(screen, q), (~screen, m)]:
        idx, f = np.unique(p.f[sel].ravel(), return_inverse=True)
        v0 = p.v[idx].copy()
        if mm == q:
            u = (v0[:, 1] - 12.773) / 1.51
            v0[:, 0] += 0.005
            v1 = (v0[:, 2] - 1.463) / 0.973
        else:
            u = (16.189 - v0[:, 1]) / 5.327
            v0[:, 0] -= 0.002
            v1 = (v0[:, 2] - 0.77) / 2.246
        tex = np.clip(np.column_stack((u, v1)), 0.003, 0.997)
        s.geo("档案影像" if mm == m else "舞台影像", mm, v0, f, p.n[idx], tex)
    # A shallow stone apron and subtle joint lines, consistent with the arched passage.
    with local(s, (-0.986, 13.53, 0.416), -pi / 2):
        s.box("校门石阶", "灰浆", (0, -0.049, 0.095), (2.041, 0.259, 0.183))
        s.box("校门石阶", "象牙", (0, 0.019, 0.264), (2.016, 0.112, 0.179))
        for i in (-1, 1):
            s.box("壁柱", "灰浆", (i * 1.027, -0.018, 1.068), (0.127, 0.101, 2.163))
            s.box("柱脚", "墙腰麻石", (i * 1.027, -0.042, 0.177), (0.183, 0.201, 0.331))
            s.box("柱头", "灰浆", (i * 1.027, -0.052, 1.784), (0.192, 0.162, 0.123))
        for sign in [1, -1]:
            # The arched openings lie on either side of the central display.
            x0 = sign * 1.853
            for k in range(17):
                a = k * pi / 17 + 0.004
                b = (k + 1) * pi / 17 - 0.004
                pts = [
                    (x0 + r * cos(t), 1.761 + r * sin(t))
                    for r, t in [(0.697, a), (0.784, a), (0.784, b), (0.697, b)]
                ]
                facade(s, "弧形拱券", "灰浆", pts, 0.003, 0.087, scale=0.55, tint=0.935 if k % 3 else 0.828)
    # Real projector body, lens and overhead attachment
    for x, y, d in [(-3.009, 13.547, 1), (2.751, 13.548, -1)]:
        s.box("投影机", "矿棉板", (x, y, 2.986), (0.234, 0.256, 0.115))
        s.box("吊杆", "银灰", (x, y, 3.134), (0.031, 0.039, 0.182))
        s.rod(
            "投影镜头",
            "玄铁",
            (x + 0.104 * d, y + 0.058, 2.984),
            (x + 0.151 * d, y + 0.058, 2.984),
            0.042,
            sides=12,
        )
        s.rod(
            "镜头玻璃",
            "纸灯",
            (x + 0.147 * d, y + 0.058, 2.984),
            (x + 0.157 * d, y + 0.058, 2.984),
            0.031,
            sides=12,
        )


def memorial_room(s, light=False):
    pcs, mats = source(3)
    s.set("11 江姐纪念展厅/地坪")
    boxfloor(s, -10.824, 10.727, 3.127, 16.319, 0.419)
    for p in pcs:
        t = p.name.replace("changguan_polySurface", "q")
        mt = mats[p.mat]
        tex = mt.get("tex")
        if tex and tex.stem.startswith("hongzi"):
            mount(s, p, 3)
            continue
        if t in [
            "q3501",
            "q3219",
            "men",
            "q3505",
            "q3554",
            "q3573",
            "dimian",
            "Object001",
            "dibanban",
            "zhuziliang",
        ]:
            continue
        if t in ["1010", "zhongdengdai"]:
            s.set("08 屋面/江姐展厅吊顶")
            if t == "1010":
                from shapely.ops import unary_union

                shape = unary_union(
                    [Polygon(vv[:, :2]).buffer(0.009) for vv in p.v[p.f] if np.ptp(vv[:, 2]) < 0.021]
                ).buffer(-0.009)
                extrusion(s, "分层吊顶", "矿棉板", shape.difference(VOID).simplify(0.007), 3.243, 3.341, 1.46)
            else:
                p.emit(s, "展陈灯", "发光灯槽")
            continue
        if t in ["touying", "gongliang", "q3711", "polySurface3810"]:
            s.set("11 江姐纪念展厅/校门拱廊与双面投影")
            if t == "touying":
                projection(s, p)
            elif t == "gongliang":
                p.emit(s, "灰浆", "校门与拱廊")
            elif t == "polySurface3810":
                p.emit(s, gallery_material(s, 3, mt, p), "拱廊展柜")
            else:
                p.emit(s, gallery_material(s, 3, mt, p), "校门原匾")
            continue
        if t == "zhongtaizi" or t == "polySurface3802":
            s.set("11 江姐纪念展厅/中央玻璃展柜")
            if t == "zhongtaizi":
                p.emit(s, gallery_material(s, 3, mt, p), "原馆档案展柜")
                case_support(s, p)
            else:
                paper_cases(s, mats["zhongtaizi"]["tex"])
            continue
        if t == "q3738":
            s.set("11 江姐纪念展厅/墙裙与展墙")
            p.emit(s, "灰浆", "米白护墙")
            continue
        if t == "polySurface3794":
            s.set("11 江姐纪念展厅/图文展板")
            mount_hardware(s, pcs, p, 3, light)
            continue
        if t == "Text002":
            s.set("11 江姐纪念展厅/图文展板")
            p.emit(s, "鎏金", "章标题立体字")
            continue
        if p.mat in ("toumingban", "bolizhaozi"):
            s.set("11 江姐纪念展厅/图文展板")
            p.emit(s, "展柜玻璃", "展板有机玻璃")
            continue
        if tex and (TEX / "interior" / tex.name).exists():
            s.set("11 江姐纪念展厅/墙裙与展墙")
            p.emit(s, gallery_material(s, 3, mt, p), "编年展墙 · " + t)
            trim(s, p, "主厅", 2.937)
        else:
            s.set("11 江姐纪念展厅/图文展板")
            p.emit(s, gallery_material(s, 3, mt, p), "图片 · " + t)
    s.set("08 屋面/江姐展厅吊顶")
    extrusion(
        s,
        "厅前吊顶",
        "矿棉板",
        rectangle(-10.847, 10.703, -1.888, 16.382).difference(VOID),
        3.409,
        3.50,
        1.459,
    )
    extrusion(s, "回风口翻边", "灰浆", VOID.buffer(0.09).difference(VOID), 3.253, 3.496)
    cassette(s, -6.131, 12.067, 3.243, 0.727)
    cassette(s, -6.642, 14.875, 3.236, 0.673)
    s.box("厅后吊顶", "矿棉板", (2.104, 13.51, 3.462), (2.203, 5.681, 0.108))
    for x in [-1.888, 1.067]:
        s.box("顶棚翻边", "灰浆", (x, 13.524, 3.53), (0.077, 5.669, 0.359))
        s.box("铝条", "黑漆木", (x, 13.534, 3.693), (0.112, 5.67, 0.062))
    # Truss visible above the gap on the archival gate axis.
    x = -0.883
    s.box("外露穿枋", "老杉木", (x, 13.537, 4.24), (0.19, 5.557, 0.172))
    for j in [-1, 1]:
        beam(s, "木斜撑", "黑漆木", (x, 13.537 + 2.62 * j, 4.211), (x, 13.537, 5.39), 0.14, 0.168)
        beam(s, "木斜撑", "老杉木", (x, 13.537 + 1.385 * j, 4.206), (x, 13.537, 5.197), 0.092, 0.118)
    s.box("瓜柱", "黑漆木", (x, 13.537, 4.766), (0.18, 0.177, 1.212))


def martyr_room(s, light=False):
    pcs, mats = source(1)
    s.set("13 川大英烈事迹展厅/地坪")
    boxfloor(s, -15.133, 19.466, -3.971, 25.047, 0.399)
    for p in pcs:
        t = p.name.replace("changguan_polySurface", "q")
        mt = mats[p.mat]
        path = mt.get("tex")
        if path and path.stem.startswith("zi0"):
            mount(s, p, 1)
            continue
        if t in [
            "polySurface2959",
            "beimianqiang",
            "polySurface2938",
            "diban",
            "zhuzi",
            "q2948",
            "q2955",
            "polySurface2966",
            "aa_polySurface6",
            "polySurface3219",
            "aa_pCube173",
            "men",
            "mengao001",
            "danmen",
            "zhuzi001",
            "Object011",
        ]:
            continue
        if t in ["11111111111111", "Object002"]:
            # The complete spherical view shows exposed roof boards over this gallery.
            continue
        if t in ["zhongjianliqiang", "baiqiang"]:
            s.set("13 川大英烈事迹展厅/墙裙")
            p.emit(s, "灰浆", "浅色墙裙")
            continue
        if t == "Object005":
            s.set("13 川大英烈事迹展厅/展柜")
            mount_hardware(s, pcs, p, 1, light)
            continue
        if t == "Object001":
            s.set("13 川大英烈事迹展厅/展柜")
            p.emit(s, "铜褐", "文件托板")
            strip_lights(s, p)
            continue
        if t in ["bolizhaozi", "toumingban"]:
            s.set("13 川大英烈事迹展厅/展柜")
            p.emit(s, "展柜玻璃", "原展柜玻璃")
            if t == "bolizhaozi":
                case_edges(s, p)
            continue
        title = "影像屏" if path and (path.stem.startswith("tv") or path.stem == "dianshi") else "展墙与史料"
        s.set("13 川大英烈事迹展厅/" + title)
        p.emit(s, gallery_material(s, 1, mt, p), title + " · " + t[:29])
        if t.startswith("hongqiang") or t in ("Object004", "q3401", "q3404"):
            trim(s, p, "英烈厅", 2.935)
    timber_hall(s)


def cup(s, x, y, z):
    s.lathe(
        "搪瓷杯",
        "象牙",
        (x, y, z),
        [(0, 0.037), (0.006, 0.041), (0.091, 0.042), (0.096, 0.043), (0.096, 0.039), (0.011, 0.038)],
        22,
        cap=False,
    )
    s.rod("杯底", "象牙", (x, y, z + 0.003), (x, y, z + 0.009), 0.039, sides=16)
    torus(s, "搪瓷杯口", "窑蓝", (x, y, z + 0.096), 0.042, 0.002, 21)
    t = np.linspace(-1.721, 1.72, 16)
    pipe(
        s,
        "杯柄",
        "象牙",
        np.stack([x + 0.041 + 0.022 * np.cos(t), t * 0 + y, z + 0.051 + 0.031 * np.sin(t)], 1),
        0.0048,
        7,
    )


def bed(s, c, w, az, light):
    with local(s, c, az):
        for z in [0.698, 1.497]:
            s.box("被褥", "麻布", (0, 0, z), (w - 0.134, 0.804, 0.079))
            # folded quilt at the head of the bed, with uneven edging
            for j in range(3):
                s.box(
                    "叠被",
                    "麻布",
                    (w * 0.27 - 0.002 * j, 0.042, z + 0.064 + j * 0.034),
                    (0.461, 0.608, 0.036),
                )
                s.rod(
                    "叠被转折",
                    "棉布",
                    (w * 0.27 - 0.225 * (-1) ** j, -0.251, z + 0.064 + j * 0.034),
                    (w * 0.27 - 0.225 * (-1) ** j, 0.341, z + 0.064 + j * 0.034),
                    0.02,
                    sides=10,
                )
            ball(s, "布枕", "棉布", (-w * 0.32, 0.051, z + 0.070), (0.171, 0.306, 0.063), steps=24, rings=14)
        # Real fabric surface above the mosquito net in the published mesh
        n = 21 if light else 39
        for sign in [-1, 1]:
            u, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, 16))
            x = sign * (w * 0.418 - u * (w * 0.434) * (1.0 - 0.884 * t**0.48))
            z = 1.442 - t * (0.671 - 0.124 * u**1.74) - 0.007 * np.sin(u * 13)
            y = -0.499 - 0.012 * np.cos(u * 16.11 + 3.291 * t) - 0.013 * np.sin(u * 26 + t * 8) + 0.008 * t
            v = np.stack([x, y, z], axis=-1)
            s.surface("纱帐褶边", "纱帐", v, np.stack((u, t), axis=-1), flip=sign < 0)
            s.rod(
                "扎带",
                "棉布",
                (sign * w * 0.352, -0.524, 0.892),
                (sign * w * 0.464, -0.521, 0.892),
                0.014,
                sides=9,
            )
        # Pillows, bed ropes and spindles
        for y in [-0.374, 0.384]:
            for j in np.linspace(-w * 0.39, w * 0.39, 7):
                s.rod("床栏", "老杉木", (j, y, 1.543), (j, y, 1.735), 0.009, sides=8)
            s.box("床栏", "黑漆木", (0, y, 1.743), (w - 0.096, 0.026, 0.023), uvrot=True)
        for k in (-1, 1):
            with local(s, (0.165 + k * 0.059, -0.558, 0.413), rotZ(0.102 * k)):
                ball(s, "布鞋", "暗门窗", (0, 0, 0.007), (0.043, 0.118, 0.015), steps=16)
                ball(s, "鞋面", "窑蓝", (0, 0.046, 0.028), (0.042, 0.068, 0.027), steps=16)
                ball(s, "鞋垫", "浅杉", (0, -0.038, 0.02), (0.036, 0.059, 0.008), steps=16)


def gowns(s, p, mat):
    import trimesh as tr

    choose = np.all(abs(p.v[p.f, 0] + 18.60) < 0.006, axis=1) & (p.v[p.f, 2].min(1) > 0.721)
    p.emit(s, mat, "木衣架", shift=(0, 0, 0.016), sel=~choose)
    if not np.any(choose):
        return
    ids, f = np.unique(p.f[choose].ravel(), return_inverse=True)
    f = f.reshape(-1, 3)
    v = p.v[ids]
    uv = p.uv[ids]
    for k in range(2):
        v, f, other = tr.remesh.subdivide(v, f, vertex_attributes={"uv": uv})
        uv = other["uv"]
    x, y, z = v.T
    # A corrugated cloth surface in front of the original planar rack
    offset = 0.014 * np.sin(60 * y + z * 2.1) + 0.009 * np.cos(83 * y - z * 1.31) + 0.032 * (z < 1.57)
    x = x + 0.048 + offset + 0.021 * np.exp(-(((z - 1.71) / 0.246) ** 2))
    out = np.stack([x, y, z + 0.016], axis=1)
    s.geo("悬衣", mat, out, f, uv=uv)
    for j in (20.702, 20.99):
        s.rod("挂钩", "黄铜", (-18.582, j, 1.921), (-18.582, j, 2.017), 0.006, sides=7)
        torus(s, "挂钩", "黄铜", (-18.613, j, 2.027), 0.034, 0.0045, 16, 5, rotX(pi / 2))


def dorm(s, light=False):
    pcs, mats = source(4)
    s.set("14 女生寝室/粉墙与木架")
    x1 = -18.798
    x2 = -15.248
    y1 = 19.459
    y2 = 25.015
    xc = (x1 + x2) / 2
    yc = (y1 + y2) / 2
    s.mat("纱帐", "f3ead6", TEX / "plaster.jpg", rough=0.98, opacity=0.764)
    s.mat("寝室地面", "beb5a0", TEX / "paving.jpg", rough=0.518)
    s.box("素地", "寝室地面", (xc, yc, 0.389), (x2 - x1 + 0.043, y2 - y1 + 0.078, 0.019), scale=2.11)
    for x in [x1, x2]:
        s.box("白灰墙", "粉墙", (x, yc, 2.244), (0.037, y2 - y1, 3.708), scale=2.241)
    s.box("白灰墙", "粉墙", (xc, 25.006, 2.22), (x2 - x1, 0.069, 3.714), scale=2.11)
    for x, sign in [(x1, 1), (x2, -1)]:
        for z in [2.866, 3.733]:
            s.box("嵌枋", "老杉木", (x + 0.024 * sign, yc, z), (0.061, y2 - y1, 0.109), scale=1.721)
        for y in [19.563, 20.784, 22.108, 23.462, 24.919]:
            h = 2.691 if y not in (19.563, 24.919) else 0.389
            s.box(
                "墙中木柱",
                "老杉木",
                (x + 0.038 * sign, y, (h + 4.001) / 2),
                (0.082, 0.135, 4.001 - h),
                scale=1.911,
            )
        s.box("踢脚", "黑漆木", (x + sign * 0.023, yc, 0.474), (0.041, y2 - y1, 0.147))
    for z in [2.873, 3.673]:
        s.box("墙枋", "老杉木", (xc, 24.949, z), (3.539, 0.068, 0.126), uvrot=True)
    for x in [x1 + 0.075, xc, x2 - 0.087]:
        s.box("墙柱", "老杉木", (x, 24.949, 2.211), (0.137, 0.113, 3.633))
    s.set("08 屋面/寝室天花")
    s.box("顶棚", "矿棉板", (xc, yc, 4.042), (3.631, 5.711, 0.11))
    for y in np.arange(y1 + 0.19, y2, 0.852):
        s.box("挑梁", "黑漆木", (xc, y, 3.807), (3.617, 0.123, 0.178), uvrot=True)
    for i, y in enumerate([20.866, 23.246]):
        x = xc + 0.229
        s.rod("灯线", "老铁", (x, y, 3.964), (x, y, 3.286), 0.007, sides=7)
        s.lathe(
            "搪瓷灯罩",
            "窑蓝",
            (x, y, 3.267),
            [
                (-0.143, 0.212),
                (-0.123, 0.221),
                (-0.103, 0.159),
                (-0.063, 0.092),
                (-0.039, 0.055),
                (0.058, 0.043),
            ],
            22,
            cap=False,
        )
        ball(s, "灯泡", "展陈灯", (x, y, 3.132), (0.064, 0.064, 0.087), steps=16)
    labels = {
        "3278": "行李与小凳",
        "3279": "盆架",
        "3289": "衣架",
        "3333": "墙上图像与日用品",
        "3405": "衣橱、床架",
        "3348": "椅子",
        "3414": "书桌",
        "3409": "书本文具",
        "3350": "木椅",
        "3349": "木椅",
        "3296": "西侧床帐",
        "3407": "北侧床架",
        "3303": "北侧床帐",
    }
    for p in pcs:
        t = p.name.replace("polySurface", "")
        if t not in labels:
            continue
        m = gallery_material(s, 4, mats[p.mat], p)
        s.set("14 女生寝室/原馆家具")
        if t == "3289":
            gowns(s, p, m)
        elif t == "3333":
            v = p.v.copy()
            v[:, 0] = np.clip(v[:, 0], -18.767, -15.292)
            p.emit(s, m, labels[t], (0, 0, 0.021), override=v, sel=p.v[p.f, 2].mean(1) > 0.45)
        else:
            dx = -0.062 if t in ("3348", "3414", "3409", "3350", "3349") else 0
            p.emit(s, m, labels[t], (dx, 0, 0.021))
    s.set("14 女生寝室/服饰与陈设")
    bed(s, (-18.295, 23.205, 0.014), 1.84, pi * 0.5, light)
    bed(s, (-16.769, 24.581, 0.014), 2.143, 0, light)
    cup(s, -15.398, 21.624, 1.147)
    s.rod("笔筒", "窑蓝", (-15.354, 22.22, 1.149), (-15.354, 22.22, 1.251), 0.041, sides=16)
    for i in range(5):
        d = i * 2.305
        s.rod(
            "笔",
            "浅杉",
            (-15.354, 22.22, 1.237),
            (-15.354 + 0.059 * cos(d), 22.22 + 0.041 * sin(d), 1.361 + sin(d) * 0.041),
            0.005,
            sides=6,
        )
    for i in range(3):
        s.box("笔记本纸芯", "纸白", (-15.551, 21.674, 1.167 + i * 0.018), (0.169, 0.131, 0.016))
        s.box(
            "蝴蝶装书衣",
            "窑蓝" if i % 2 else "老杉木",
            (-15.551, 21.674, 1.175 + i * 0.018),
            (0.174, 0.134, 0.003),
        )
    with local(s, (-18.298, 20.552, 0), pi / 2):
        s.rod("搪瓷盆圈", "象牙", (0.023, 0.208, 1.428), (0.023, 0.208, 1.433), 0.006, sides=8)
    for i in [-1, 1]:
        s.rod(
            "橱门铜柄",
            "黄铜",
            (-18.231, 21.788 + i * 0.037, 1.326),
            (-18.195, 21.788 + i * 0.037, 1.326),
            0.013,
            sides=9,
        )
    for y in [19.804, 20.423, 21.955, 23.357]:
        s.box("墙脚线", "老杉木", (-18.775, y, 0.468), (0.033, 0.311, 0.145))
    # Actual diagonal lattice on the room side of the timber window
    for q in [-18.476, -17.933, -17.41, -16.926]:
        frame(s, "室内窗栅", "浅杉", (q, 19.505, 2.086), 0.511, 1.453, 0.057, 0.038)
    s.box("门窗过梁", "老杉木", (-17.094, 19.469, 2.892), (3.559, 0.101, 0.113), uvrot=True)
    grid_bars(s, "内气窗", "暗门窗", (-17.094, 19.489, 3.221), 3.523, 0.535, 0.164, 0.021)


def interiors(s, light=False):
    memorial_room(s, light)
    martyr_room(s, light)
    dorm(s, light)
    spots(s)


# The first overhead opening is partly chamfered, with an inset air cassette.
VOID = Polygon(
    [
        (-7.831, 11.251),
        (-5.73, 11.251),
        (-5.637, 11.373),
        (-5.637, 12.445),
        (-5.834, 12.631),
        (-7.706, 12.631),
        (-7.928, 12.485),
        (-7.928, 11.355),
    ]
)


def cassette(s, x, y, z, w):
    with local(s, (x, y, z)):
        s.box("吊装机体", "矿棉板", (0, 0, 0.097), (w * 0.933, w * 0.929, 0.244))
        s.box("检修面板", "象牙", (0, 0, -0.041), (w, w, 0.047))
        s.box("进气口", "老铁", (0, 0, -0.067), (w * 0.624, w * 0.645, 0.021))
        for i in [-1, 1]:
            s.box("出风槽", "玄铁", (0, w * 0.409 * i, -0.067), (w * 0.722, w * 0.065, 0.009))
            s.box("出风槽", "玄铁", (w * 0.409 * i, 0, -0.067), (w * 0.073, w * 0.694, 0.011))
            s.box("百叶", "细麻石", (0, w * 0.416 * i, -0.073), (w * 0.665, w * 0.043, 0.008))
            s.box("百叶", "细麻石", (w * 0.419 * i, 0, -0.071), (w * 0.048, w * 0.671, 0.008))
            for j in [-1, 1]:
                s.rod(
                    "吊装螺杆",
                    "老铁",
                    (w * i * 0.378, w * j * 0.378, 0.014),
                    (w * i * 0.378, w * j * 0.378, 1.056),
                    0.009,
                    sides=6,
                )
        s.boxes(
            "格栅网",
            "矿棉板",
            [(0, i, -0.078) for i in np.linspace(-w * 0.323, w * 0.323, 23)],
            (w * 0.636, 0.009, 0.009),
        )
        s.boxes(
            "格栅网",
            "矿棉板",
            [(i, 0, -0.079) for i in np.linspace(-w * 0.301, w * 0.301, 5)],
            (0.011, w * 0.651, 0.011),
        )


def timber_hall(s):
    from halls import pillar

    s.set("13 川大英烈事迹展厅/穿斗木构")
    s.box("后排粉壁", "粉墙", (-9.621, 25.081, 1.926), (11.016, 0.033, 3.167))
    pillar(s, -11.318, 20.499, 0.40, 3.962, 0.121, "老杉木")
    pillar(s, -11.318, 24.339, 0.40, 3.962, 0.117, "老杉木")
    for x in (-15.017, -3.999):
        s.box("内粉壁", "粉墙", (x, 22.232, 3.68), (0.051, 5.453, 0.906))
        for u in [20.417, 22.236, 24.154]:
            s.box("墙内柱", "黑漆木", (x, u, 3.721), (0.139, 0.109, 1.047))
    for y in [19.556, 24.904]:
        s.box("粉壁", "灰浆", (-9.56, y, 3.67), (11.169, 0.07, 0.872))
        for x in [-13.242, -11.318, -9.544, -7.718, -5.847]:
            s.box("墙柱", "老杉木", (x, y, 3.675), (0.136, 0.132, 0.964))
    s.set("08 屋面/英烈展厅屋架")
    for i in [-1, 1]:
        for y, h in [(2.596, 4.028), (1.781, 4.476), (0.902, 4.945)]:
            s.box(
                "檩木", "黑漆木", (-9.53, 22.214 + i * y, h), (11.274, 0.149, 0.162), uvrot=True, scale=1.518
            )
        for x in [-13.286, -11.327, -9.541, -7.712, -5.868]:
            beam(s, "椽子", "老杉木", (x, 22.216 + 2.801 * i, 4.029), (x, 22.214, 5.498), 0.111, 0.132)
        s.box(
            "披水梁",
            "黑漆木",
            (-9.561, 22.214 + i * 2.626, 3.597),
            (11.021, 0.134, 0.147),
            uvrot=True,
            scale=1.38,
        )
    for x in [-11.318, -7.739]:
        s.box("露明梁", "黑漆木", (x, 22.214, 3.814), (0.206, 5.478, 0.204), scale=1.44)
        for i in [-1, 1]:
            beam(s, "木撑", "老杉木", (x, 22.214 + i * 1.793, 3.829), (x, 22.214, 5.28), 0.1, 0.127)
    cassette(s, -9.281, 22.301, 3.551, 0.844)
    cassette(s, -13.463, 22.883, 3.578, 0.738)
    # The dividers stop below the exposed roof.
    top = [
        (-13.416, 21.544),
        (-12.164, 21.544),
        (-11.213, 22.077),
        (-6.392, 22.182),
        (-6.392, 23.17),
        (-9.466, 23.17),
        (-10.205, 22.91),
        (-11.599, 22.901),
        (-12.043, 23.249),
        (-12.576, 23.249),
        (-13.416, 22.41),
    ]
    extrusion(s, "展墙顶封板", "矿棉板", top, 3.245, 3.306)


def strip_lights(s, p):
    from shapely.ops import unary_union

    q = [Polygon(t[:, :2]) for t in p.v[p.f] if np.ptp(t[:, 2]) < 0.021 and t[:, 2].mean() > 1.39]
    for shape in polygons(unary_union(q).buffer(0.004)):
        if shape.area < 0.058:
            continue
        outer = shape.buffer(-0.014, join_style="mitre")
        border = outer.difference(outer.buffer(-0.013, join_style="mitre"))
        extrusion(s, "档案柜灯槽", "展陈灯", border, 1.461, 1.469)
        extrusion(s, "档案柜底灯", "纸灯", border, 1.302, 1.314)
