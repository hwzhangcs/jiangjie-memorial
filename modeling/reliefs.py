"""Preserve exhibit silhouettes. Small carved surfaces are interpretive reliefs:
original atlas UVs -> local stone surface -> capped shallow height variation."""

from forms import *
from source import mat_from
from letters import text3d
import cv2
import stories
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt


def lightbox(s, x, y, z, aim):
    s.box("灯座", "老铁", (x, y, z), (0.122, 0.119, 0.028))
    s.rod("灯脚", "玄铁", (x, y, z), (x, y, z + 0.082), 0.018, sides=8)
    v = unit(aim)
    a = np.array((x, y, z + 0.089))
    s.rod("投光灯", "老铁", a - v * 0.023, a + v * 0.11, 0.047, 0.069, 12)
    s.rod("防护玻璃", "纸灯", a + v * 0.11, a + v * 0.115, 0.061, sides=12)


def cast_panels(s, p, m, light):
    # Extract and orient the four faces from each atlas independently.
    image = stories.assets() / ("aluminium-panel-1.jpg" if p.name == "qianghua03" else "aluminium-panel-2.jpg")
    mat = s.mat("铸铝·" + p.name, "fcfaf5", image, rough=0.597, metal=0.406, emit=0.077)
    s.mat("侧铝", "a29e94", rough=0.67, metal=0.535)
    grey = np.array(Image.open(m["tex"]).convert("L"), dtype="f") / 255
    geom = p.v[p.f]
    e0, e1 = geom[:, 1] - geom[:, 0], geom[:, 2] - geom[:, 0]
    area = np.linalg.norm(np.cross(e0, e1), axis=1)
    pairs = np.where(area > 0.79)[0]
    assert len(pairs) == 8
    panels = []
    used = set()
    for i in pairs:
        if i in used:
            continue
        j = next(
            int(k)
            for k in pairs
            if k != i
            and np.allclose(geom[i].min(0), geom[k].min(0), atol=0.018)
            and np.allclose(geom[i].max(0), geom[k].max(0), atol=0.018)
        )
        used.update([i, j])
        ids = np.unique(p.f[[i, j]].reshape(-1))
        coords = p.v[ids]
        uv0 = p.uv[ids]
        ztop = coords[:, 2].max()
        n = unit(p.n[p.f[i][0]])
        x = unit(np.cross([0, 0, 1], n))
        z = unit(np.cross(n, x))
        center = (coords.min(0) + coords.max(0)) / 2
        X = (coords - center) @ x
        Y = (coords - center) @ z
        # Project to an outward-facing XY basis for interpolation
        w, h = np.ptp(X), np.ptp(Y)
        order = np.argsort((Y > 0) * 2 + (X > 0))
        uv0 = uv0[order]
        ix = len(panels) + (0 if p.name == "qianghua03" else 4)
        center = stories.anchor(ix, center, n)
        w, h = stories.relief_size(ix)
        panels.append((ix, center, x, n, w, h, uv0))
    for ix, c, x, n, w, h, uv0 in panels:
        tag = stories.story_group(ix)
        with local(s, c, np.stack((x, -n, [0, 0, 1]), axis=1), group=tag):
            s.box("铸铝基板", "侧铝", (0, 0.029, 0), (w, 0.058, h))
            for j in (-1, 1):
                for k in (-1, 1):
                    s.box("浮雕挂件", "老铁", (j * 0.813, 0.097, k * 0.406), (0.096, 0.139, 0.114))
                    s.rod(
                        "铸铝销钉",
                        "银灰",
                        (j * 1.251, 0.029, k * 0.478),
                        (j * 1.246, 0.029, k * 0.478),
                        0.0068,
                        sides=9,
                    )
            size = 94 if light else 272
            u, t = np.meshgrid(np.linspace(0, 1, size), np.linspace(0, 1, round(h / w * size)))
            u = u[..., None]
            t = t[..., None]
            u1, t1 = 0.002 + 0.996 * u, 0.005 + 0.99 * t
            uv = ((1 - u1) * uv0[0] + u1 * uv0[1]) * (1 - t1) + ((1 - u1) * uv0[2] + u1 * uv0[3]) * t1
            l = map_coordinates(
                grey,
                [(1 - uv[..., 1]) * (grey.shape[0] - 1), uv[..., 0] * (grey.shape[1] - 1)],
                order=1,
                mode="nearest",
            )
            dz = stories.profile(ix, u[..., 0], t[..., 0], l)
            v = np.stack(((u[..., 0] - 0.5) * w, -0.0008 - dz, (t[..., 0] - 0.5) * h), axis=2)
            s.surface("浮雕画面", mat, v, uv)
            stories.inset(s, ix, w, h, light)
            for i in [-1, 1]:
                x1 = i * w * 0.335
                lightbox(s, x1, -0.101, 2.102 - c[2], (0, 0.12, -1))


def figure(s, p, light):
    from statue import carved

    carved(s, p, light)
    s.box("红石底座", "红麻石", (0.022, 9.81, 0.038), (0.997, 1.056, 0.067), scale=0.86)
    s.box("底座侧边", "铜褐", (0.022, 9.832, 0.012), (1.026, 1.021, 0.029))
    for a in (-1, 1):
        lightbox(s, 0.948 * a, 9.711, 0.064, (-a, -0.082, 1.53))


def laundry(s, light):
    # Key features traced on the atlas at width 688. Heights progress from the
    # wall to the drapery, figures, then forward to the wash bowl.
    m = s.mat("旧照山墙", tex=TEX / "gable-scene.jpg", rough=0.88, emit=0.156)
    masks = [
        (0.147, [(19, 387), (42, 379), (58, 385), (81, 388), (105, 394), (104, 422), (55, 438), (29, 427)]),
        (
            0.166,
            [
                (93, 391),
                (128, 386),
                (136, 409),
                (136, 456),
                (130, 464),
                (127, 512),
                (109, 527),
                (88, 535),
                (90, 465),
                (73, 464),
                (77, 438),
                (52, 437),
                (55, 403),
            ],
        ),
        (
            0.264,
            [
                (154, 365),
                (165, 351),
                (181, 352),
                (189, 362),
                (184, 381),
                (174, 389),
                (185, 402),
                (183, 417),
                (175, 439),
                (184, 463),
                (199, 529),
                (188, 536),
                (192, 573),
                (161, 581),
                (168, 566),
                (159, 537),
                (142, 534),
                (138, 492),
                (145, 448),
                (139, 422),
                (121, 399),
                (116, 387),
                (130, 388),
                (142, 397),
                (157, 392),
                (162, 384),
                (153, 381),
            ],
        ),
        (
            0.198,
            [
                (352, 464),
                (368, 460),
                (373, 442),
                (381, 437),
                (401, 441),
                (403, 463),
                (417, 476),
                (420, 509),
                (416, 539),
                (361, 543),
                (344, 520),
                (349, 502),
            ],
        ),
        (
            0.313,
            [
                (393, 469),
                (395, 447),
                (404, 441),
                (421, 448),
                (427, 453),
                (448, 453),
                (467, 462),
                (490, 484),
                (495, 509),
                (486, 533),
                (509, 554),
                (501, 572),
                (489, 556),
                (458, 549),
                (447, 545),
                (453, 577),
                (423, 579),
                (430, 567),
                (422, 545),
                (426, 531),
                (435, 514),
                (416, 519),
                (387, 543),
                (381, 538),
                (400, 509),
                (411, 498),
                (418, 472),
            ],
        ),
        (
            0.352,
            [
                (341, 537),
                (362, 530),
                (375, 502),
                (391, 484),
                (404, 489),
                (402, 514),
                (389, 526),
                (422, 535),
                (433, 545),
                (424, 573),
                (403, 581),
                (357, 581),
                (338, 574),
                (335, 549),
            ],
        ),
    ]
    h = np.zeros((688, 688), dtype="f")
    rng = np.random.default_rng(9)
    for level, poly in masks:
        u = np.zeros_like(h, dtype="uint8")
        cv2.fillPoly(u, [np.int32(poly)], 1)
        d = distance_transform_edt(u)
        v = np.minimum(1, d / 23) ** 0.61
        h = np.maximum(h, np.where(d > 0.2, level * (0.45 + 0.55 * v), 0))
    h = gaussian_filter(h, 2.05)
    lum = np.asarray(Image.open(TEX / "gable-scene.jpg").convert("L").resize((688, 688)), dtype="f") / 255.0
    h += np.minimum(1, h * 26) * (0.048 * (lum - gaussian_filter(lum, 4.2)))
    # Common sampling avoids cracks. The flat top and lower edge use fewer rows.
    u, v = np.meshgrid(
        np.linspace(0.0, 1.0, 152 if light else 403),
        np.unique(np.r_[np.linspace(0.116, 0.906, 24), np.linspace(0.137, 0.514, 58 if light else 164)]),
    )
    d = map_coordinates(h, [(1 - v) * 687, u * 687], order=1)
    w = 4.211
    z = (v - 0.116) / (0.906 - 0.116) * 3.738 + 0.34
    # Preserve local coordinates from the source UV anchors
    z = np.interp(v, [0.116, 0.231, 0.562, 0.617, 0.906], [0.34, 0.86, 2.38, 2.65, 4.08])
    x = np.interp(u, [0, 0.655, 1], [0.0, 2.68, 4.211])
    with local(s, (-10.937, 16.18, 0), -pi / 2):
        geom = np.stack((x, -0.013 - d, z), -1)
        s.surface("二维半情景雕塑", m, geom, np.stack((u, v), -1))
        s.box("场景台基", "墙腰麻石", (2.107, -0.32, 0.137), (4.33, 0.833, 0.29))
        s.box("石刻展台", "细麻石", (2.107, -0.358, 0.312), (4.341, 0.868, 0.066), scale=1.49)
        for i in [-1, 1]:
            s.box("照片压条", "黛砖", (2.108 + 2.111 * i, -0.015, 2.21), (0.022, 0.059, 3.727))
        pipe(
            s, "晾衣竿", "石雕", [(0.04, -0.041, 2.096), (0.762, -0.174, 1.85), (1.228, -0.074, 1.653)], 0.015
        )
        # Bring the small wash basin and three stools into the path
        for i, (a, b) in enumerate([(0.36, -1.09), (2.063, -0.933), (3.825, -1.128)]):
            cyl = "石雕阴刻"
            if i == 2:
                s.box("小凳面", cyl, (a, b, 0.356), (0.298, 0.271, 0.047))
            else:
                s.lathe("小凳面", cyl, (a, b, 0.338), [(0, 0.131), (0.02, 0.136), (0.034, 0.123)], 24)
            for j in range(4):
                az = j * pi / 2 + 0.7854
                r = 0.137 if i == 2 else 0.118
                s.rod(
                    "小凳脚",
                    cyl,
                    (a + r * cos(az), b + r * sin(az), 0.019),
                    (a + 0.077 * cos(az), b + 0.077 * sin(az), 0.338),
                    0.016,
                    0.021,
                    8,
                )
        s.lathe(
            "洗衣盆",
            "石雕阴刻",
            (1.912, -1.308, 0.024),
            [
                (0, 0.209),
                (0.012, 0.237),
                (0.134, 0.289),
                (0.164, 0.303),
                (0.18, 0.296),
                (0.18, 0.28),
                (0.024, 0.217),
            ],
            36,
            cap=False,
        )
        s.rod("洗衣盆底", "石雕", (1.912, -1.308, 0.047), (1.912, -1.308, 0.069), 0.226, sides=36)
        torus(s, "盆口", "石雕", (1.912, -1.308, 0.202), 0.292, 0.009, 36)
        for j in range(10):
            ball(
                s,
                "衣料褶皱",
                "石雕",
                (1.912 + 0.12 * cos(j * 2.1), -1.308 + 0.093 * sin(j * 2.1), rng.uniform(0.084, 0.143)),
                (0.122, 0.07, 0.082),
                rotZ(j * 1.42),
                10,
                6,
            )
        for x in [0.186, 4.076]:
            lightbox(s, x, -0.682, 0.348, (0, 0.46, 1.4))


def exhibits(s, pcs, mats, light=False):
    for p in pcs:
        tag = p.name
        if tag == "Object025":
            s.set("06 院中展陈/红梅镂空屏")
            p.emit(s, "漆红", "红梅剪纸")
            s.box("上缘", "窗花红", (8.41, 5.592, 2.044), (6.411, 0.073, 0.055))
            s.box("下缘", "窗花红", (8.41, 5.592, 0.251), (6.411, 0.073, 0.055))
            for x in [5.337, 11.565]:
                s.rod("立柱", "玄铁", (x, 5.59, 0.019), (x, 5.59, 2.079), 0.034, sides=10)
                s.box("柱脚", "玄铁", (x, 5.59, 0.028), (0.171, 0.183, 0.036))
        elif tag == "gezi":
            s.set("06 院中展陈/红梅镂空屏")
            p.emit(s, "象牙", "白鸽")
        elif tag in ["rutuan", "rudang"]:
            s.set("06 院中展陈/红梅镂空屏")
            from inscriptions import oaths

            oaths(s, p, mats[p.mat]["tex"], light)
        elif tag in ["qianghua03", "qianghua1"]:
            s.set("06 院中展陈/浮雕故事墙")
            cast_panels(s, p, mats[p.mat], light)
        elif tag == "diaosutai":
            s.set("06 院中展陈/雕像")
            from inscriptions import statue_plaque

            statue_plaque(s, light)
            with local(s, (0.019, 0, 0), pi * 0.5):
                facade(
                    s,
                    "雕像题名台座",
                    "红麻石",
                    [(9.081, 0.025), (10.306, 0.025), (10.306, 0.461), (9.32, 0.461)],
                    0,
                    0.986,
                    1.02,
                )
            s.box("底座顶面", "红麻石", (0.018, 9.816, 0.46), (0.988, 0.987, 0.009), scale=0.96)
        elif tag == "Object018":
            s.set("06 院中展陈/雕像")
            figure(s, p, light)
        elif tag == "diaosuqiang":
            s.set("06 院中展陈/雕像")
            m = s.mat("腐刻铝板 · 校史影像", tex=TEX / "history-screen.jpg", rough=0.689, metal=0.265, emit=0.133)
            p.emit(s, m, "校史影壁", (0, -0.044, 0))
            for x in [-2.212, 2.323]:
                s.box("压边", "黛砖", (x, 10.543, 2.248), (0.024, 0.055, 3.636))
        elif tag == "ff_changguan_polySurface3843":
            s.set("06 院中展陈/女生院生活场景")
            laundry(s, light)
