"""The eight cast aluminium courtyard panels, identified in the two original
texture sheets. Coordinates below are in the upright original panel faces.
The inset gets a new dimensional heading and optically separated microprint.
Summaries in the reader are explicitly distinguished from those printed words.
"""

from meshlib import *
from functools import lru_cache
import cv2
from scipy.ndimage import gaussian_filter
from inscriptions import glyphs, surface_letters
from forms import local, facade
from source import source

DATA = ROOT / "exhibits" / "courtyard-panels"
PLATE = TEX / "relief-inscriptions"
STORY = [
    (
        "女声社会员选举获胜",
        (0, 0, 769, 324),
        (17, 124, 131, 320),
        "J72",
        "女声社自办伙食团，帮助同学节约开支。陈光明担心管理伙食会影响功课，江竹筠鼓励她承担这份工作。此后，陈光明被推选为学生自治会理事长。",
    ),
    (
        "援昆大会",
        (0, 325, 769, 655),
        (639, 1, 767, 205),
        "J98",
        "1945年12月6日，川大师生召开大会，声援昆明“一二·一”惨案中的受难者。江竹筠和同学们参加集会。李相符等人上台发言，抗议破坏集会的行为。",
    ),
    (
        "李实育事件",
        (0, 655, 769, 986),
        (648, 66, 767, 205),
        "J97",
        "李实育在援昆大会上发言，后来被捕受审。江竹筠组织进步同学前去旁听。李实育当庭反驳指控，同学们鼓掌支持他。",
    ),
    (
        "三教授事件",
        (768, 0, 1024, 764),
        (663, 78, 764, 233),
        "J99",
        "1946年3月，校园墙报上的文字引发公愤。江竹筠鼓励同学们声援李相符、彭迪先、陶大镛三位教授。",
    ),
    (
        "文学笔会周年活动",
        (0, 0, 769, 298),
        (22, 183, 155, 273),
        "J73",
        "1945年11月，文学笔会成立一周年。江竹筠与同学们一起郊游，在活动中讨论文艺问题，朗诵田间、艾青等人的诗作。",
    ),
    (
        "民协骨干会",
        (0, 625, 769, 958),
        (637, 132, 746, 319),
        "J74",
        "中国民主青年协会简称“民协”。江竹筠参加了川大“民协”的活动。她关注进步团体的发展，并就同学们怎样兼顾学习和社会活动提出建议。",
    ),
    (
        "市中事件",
        (0, 298, 769, 624),
        (575, 189, 766, 310),
        "J67",
        "1944年10月31日，成都发生“市中事件”。江竹筠动员同学声援遭到殴打、抓捕的市立中学学生，并安排调查，把情况告诉大家。",
    ),
    (
        "女声社读书会",
        (769, 0, 1024, 765),
        (657, 16, 757, 174),
        "J72",
        "妇女之声读书会简称“女声社”，在川大女生院组织同学读书、办墙报。江竹筠曾任副社长。浮雕表现了读书会上同学们面对干扰的场面。",
    ),
]
NAMES = ["qianghua03VRayCompleteMap.jpg", "qianghua1VRayCompleteMap.jpg"]
# Captions sometimes run into a bevel or a dark fold of the casting. The
# body windows are independent of the archival crop so no line is lost.
WINDOWS = [
    (17, 186, 5, 5),
    (34, 198, 6, 5),
    (25, 134, 5, 1),
    (28, 139, 6, 3),
    (21, 82, 6, 6),
    (23, 178, 5, 6),
    (24, 120, 3, 3),
    (29, 142, 6, 6),
]


def original_asset(name):
    return next((SRC / "OBJ").glob("02_*/maps/" + name))


def story_group(i):
    return f"铸铝浮雕 {i + 1:02} · " + STORY[i][0]


def lit(s):
    return np.clip(s, 0, 255).astype("uint8")


def settings(i):
    title, crop, box, cross, body = STORY[i]
    a, b, c, d = crop
    W, H = (d - b, c - a) if i in (3, 7) else (c - a, d - b)
    x, y, x1, y1 = box
    # Account for the published label's small cast border.
    u = (x + x1) / 2 / W
    v = 1 - (y + y1) / 2 / H
    start, stop, *_ = WINDOWS[i]
    return u, v, (x1 - x + 1.3) / W, (y1 - y + 1.4) / H, start / (y1 - y), (stop - start) / (y1 - y)


def archive():
    # The files in the reader are lossless upright extractions. They never
    # contain video, edited type or a copy of the online site's executable code.
    from reading_table import PAPERS

    PLATE.mkdir(exist_ok=True, parents=True)
    DATA.mkdir(exist_ok=True, parents=True)
    atlas = [np.array(Image.open(original_asset(name)).convert("L"), dtype="f") for name in NAMES]
    for i, (title, crop, box, cross, body) in enumerate(STORY):
        image = Image.open(original_asset(NAMES[i // 4])).convert("RGB").crop(crop)
        if i in (3, 7):
            image = image.transpose(Image.Transpose.ROTATE_270)
        image.crop(box).save(DATA / f"F{i + 1:02}.png")
        image.save(DATA / f"F{i + 1:02}-full.png")
        # Work separately on each original face. Casts 04 and 08 are
        # packed sideways, with dissimilar lighting to the other six.
        a, b, c, d = crop
        mask = atlas[i // 4][b:d, a:c]
        relief = mask - gaussian_filter(mask, 16)
        mean = np.median(mask)
        spread = max(np.std(relief), 9.0)
        mask[:] = np.clip(184 + 0.32 * (mask - mean) + relief * (23.0 / spread), 70, 242)
        x, y, x1, y1 = box
        a0, a1, left, right = WINDOWS[i]
        roi = np.array(image.convert("L"), dtype="f")[y + a0 : y + a1, x + left : x1 - right]
        # A locally estimated background separates the archival strokes from
        # uneven cast-metal highlights, without replacing difficult characters.
        env = cv2.dilate(roi, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        bg = gaussian_filter(env, 2.1)
        ink = np.maximum(bg - roi - 3.0, 0)
        contrast = np.maximum(gaussian_filter(cv2.dilate(ink, np.ones((7, 7), "f")), 7), 18)
        a = np.clip((ink / contrast - 0.146) * 1.19, 0, 1)
        a = cv2.resize(a, (roi.shape[1] * 5, roi.shape[0] * 5), interpolation=cv2.INTER_CUBIC)
        a = np.clip(0.5 + (a - 0.504) * 1.34, 0, 1) ** 0.95
        data = (1 - a[:, :, None]) * np.array([223, 219, 211]) + a[:, :, None] * np.array([45, 45, 43])
        Image.fromarray(lit(data)).save(PLATE / f"inscription-{i + 1:02}.png", compress_level=7)
    for i, a in enumerate(atlas, 1):
        Image.fromarray(lit(a)).convert("RGB").save(PLATE / f"aluminium-panel-{i}.jpg", quality=98, subsampling=0)
    src = original_asset("Object016VRayCompleteMap.jpg")
    im = Image.open(src).convert("RGB")
    for i, (_, _, box, _) in enumerate(PAPERS, 1):
        im.crop(box).save(DATA / f"R{i:02}.png")
    # Book UVs, overhanging corners and page edges are retained. Move the
    # dark and white points independently on the four printed sheets.
    new = np.array(im, dtype="f")
    for i, (_, _, (x, y, x1, y1), _) in enumerate(PAPERS, 1):
        v = new[y:y1, x:x1]
        lum = np.mean(v, axis=2)
        bg = gaussian_filter(cv2.dilate(lum, np.ones((13, 13), "f")), 8)
        ink = np.maximum(bg - lum, 0.0)
        high = max(25, np.percentile(ink, 98.6))
        adjusted = np.maximum(18, 200 - 177 * np.clip(ink / high, 0, 1.1))
        rgb = adjusted[:, :, None] * np.array([1.03, 0.993, 0.945])
        new[y:y1, x:x1] = rgb * 0.83 + v * 0.17
    Image.fromarray(lit(new)).save(PLATE / "reading-group-newspapers.png", compress_level=7)


@lru_cache(None)
def assets():
    if not (PLATE / "reading-group-newspapers.png").exists():
        archive()
    return PLATE


def inset(s, i, w, h, light):
    # Coordinates on a plane whose front is -Y. Relief height under this
    # area is lowered separately, so that two versions never show through.
    u, v, sw, sh, block, lines = settings(i)
    x = (u - 0.5) * w
    z = (v - 0.5) * h
    a = w * sw
    b = h * sh
    mat = s.mat("铸铝题签", "dedbd4", rough=0.622, metal=0.331, emit=0.098)
    dark = s.mat("浮雕墨字", "272723", rough=0.66, metal=0.131, emit=0.024)
    ink = s.mat(
        f"浮雕原字 {i + 1:02}",
        "ffffff",
        assets() / f"inscription-{i + 1:02}.png",
        rough=0.667,
        metal=0.165,
        emit=0.117,
    )
    title = STORY[i][0]
    with local(s, (x, 0, z), group="铝板题记 " + str(i + 1).zfill(2)):
        s.box("题记边框", "侧铝", (0, -0.012, 0), (a + 0.005, 0.026, b + 0.005))
        s.box("铭牌基体", mat, (0, -0.019, 0), (a, 0.02, b))
        ht = block * b
        em = min(0.052, ht * 0.526, (a - 0.027) / (len(title) * 1.125))
        g = glyphs(title, (0, b / 2 - ht * 0.519), em, 1.125, False, "hei", light, 1.004)
        surface_letters(s, "题名 · " + title, dark, g, -0.0306, 0.00187, light)
        py = 0.5 * b - ht - 0.5 * b * lines
        dx = a * 0.474
        dz = b * lines * 0.497
        s.quads(
            "原版题记",
            ink,
            [
                [-dx, -0.02928, py - dz],
                [dx, -0.02928, py - dz],
                [dx, -0.02928, py + dz],
                [-dx, -0.02928, py + dz],
            ],
        )


def relief_size(i):
    # The university's catalogue gives the nominal size of the complete
    # cast panels. Preserve measured positions from the courtyard OBJ.
    return 2.50, 1.20


if __name__ == "__main__":
    archive()


# Sculpting controls in a common 400-unit-wide local drawing. The first pair
# locates the head and the second pair follows the long axis of the body.
# Height is interpretive. Profiles are finally modulated by relief detail.
STUDIES = [
    [
        (92, 69, 91, 153, 11),
        (227, 19, 229, 150, 10),
        (301, 55, 301, 142, 8),
        (319, 99, 306, 161, 10),
        (340, 65, 328, 122, 8),
        (355, 84, 349, 160, 10),
        (375, 87, 381, 161, 10),
        (273, 116, 258, 161, 11),
        (386, 45, 387, 86, 7),
    ],
    [
        (18, 66, 18, 135, 10),
        (108, 18, 98, 152, 12),
        (182, 72, 169, 140, 10),
        (205, 20, 193, 92, 9),
        (220, 74, 212, 143, 10),
        (239, 11, 248, 83, 8),
        (254, 50, 257, 156, 10),
        (266, 15, 266, 65, 9),
        (293, 31, 294, 166, 9),
        (310, 85, 312, 163, 10),
        (279, 97, 284, 162, 11),
    ],
    [
        (37, 55, 36, 150, 10),
        (125, 52, 130, 92, 10),
        (240, 44, 236, 140, 10),
        (301, 48, 290, 158, 10),
        (284, 25, 290, 94, 9),
        (313, 30, 322, 88, 9),
        (327, 43, 327, 106, 8),
        (326, 16, 333, 59, 8),
        (299, 80, 299, 164, 11),
    ],
    [
        (23, 57, 26, 128, 7),
        (63, 50, 62, 129, 7),
        (87, 72, 87, 130, 7),
        (112, 82, 109, 130, 7),
        (166, 26, 166, 110, 7),
        (195, 23, 193, 111, 7),
        (222, 20, 215, 113, 8),
        (295, 64, 300, 128, 8),
        (317, 60, 324, 131, 8),
        (338, 45, 333, 87, 7),
        (308, 91, 319, 131, 8),
    ],
    [
        (98, 52, 107, 139, 9),
        (139, 26, 152, 92, 9),
        (164, 52, 158, 144, 8),
        (181, 28, 194, 85, 9),
        (208, 15, 216, 82, 9),
        (231, 20, 235, 88, 8),
        (250, 10, 255, 75, 8),
        (277, 31, 274, 109, 9),
        (304, 40, 317, 130, 9),
        (207, 70, 207, 151, 10),
        (245, 90, 251, 148, 11),
    ],
    [
        (54, 48, 51, 122, 9),
        (173, 32, 170, 124, 9),
        (29, 89, 32, 155, 11),
        (70, 94, 64, 164, 9),
        (100, 83, 120, 163, 10),
        (132, 66, 139, 117, 9),
        (193, 65, 196, 154, 9),
        (219, 87, 220, 163, 11),
        (170, 99, 177, 161, 10),
    ],
    [
        (24, 70, 24, 142, 8),
        (43, 43, 47, 114, 8),
        (136, 47, 121, 153, 9),
        (178, 58, 202, 90, 9),
        (181, 22, 200, 76, 9),
        (206, 33, 220, 85, 10),
        (253, 25, 255, 91, 9),
        (219, 91, 236, 149, 10),
        (176, 119, 185, 161, 9),
        (133, 113, 144, 157, 10),
        (250, 129, 264, 159, 11),
        (296, 72, 300, 104, 8),
        (339, 9, 355, 87, 9),
        (364, 26, 364, 84, 8),
    ],
    [
        (13, 54, 14, 123, 7),
        (49, 51, 50, 130, 7),
        (72, 57, 72, 132, 7),
        (99, 53, 99, 125, 7),
        (117, 63, 116, 130, 7),
        (131, 43, 135, 102, 7),
        (151, 41, 158, 86, 7),
        (170, 44, 179, 109, 8),
        (236, 16, 236, 87, 7),
        (263, 11, 259, 83, 7),
        (287, 20, 288, 86, 8),
    ],
]


def profile(i, u, v, grey):
    x = u * 400
    crop = STORY[i][1]
    fact = 400 * (
        (crop[2] - crop[0]) / (crop[3] - crop[1])
        if i in [3, 7]
        else (crop[3] - crop[1]) / (crop[2] - crop[0])
    )
    y = (1 - v) * fact
    field = np.zeros_like(grey)
    for a, b, c, d, r in STUDIES[i]:
        xx = x - a
        yy = y - b
        t = np.clip((xx * (c - a) + yy * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0.155, 0.948)
        radial = np.hypot(xx - (c - a) * t, yy - (d - b) * t)
        contour = np.sqrt(np.clip(1 - (radial / (r * (1.45 + 0.29 * np.sin(t * pi)))) ** 2, 0, 1))
        skull = np.sqrt(np.clip(1 - (xx / r) ** 2 - (yy / (r * 1.24)) ** 2, 0, 1))
        shape = 0.035 * contour + 0.015 * np.exp(-((radial / (r * 0.951)) ** 2))
        field = np.maximum(field, np.maximum(shape, 0.061 * skull))
    density = grey.shape[1] / 220
    wall = gaussian_filter(grey, 4.5 * density)
    detail = grey - gaussian_filter(grey, 1.15 * density)
    surface = gaussian_filter(np.abs(detail), 2.2 * density)
    d = (
        0.004
        + gaussian_filter(field, max(0.58, density))
        + 0.037 * (grey - wall)
        + 0.049 * detail
        + 0.128 * surface
    )
    u0, v0, du, dv, _, _ = settings(i)
    label = np.maximum((np.abs(u - u0) - du * 0.5) * 2.5, (np.abs(v - v0) - dv * 0.5) * 1.2)
    border = np.clip(np.minimum(0.5 - np.abs(u - 0.5), (0.5 - np.abs(v - 0.5)) * 0.48) * 68, 0, 1)
    return np.clip(d, 0.001, 0.081) * border * np.clip(0.028 + label * 33, 0, 1)


def anchor(i, c, n):
    # Centre on the original bays. The top of a plate stays below the row
    # of picture lights, and a joint remains on both sides of each screen.
    v = c + n * 0.113
    v[2] = 1.363 if i < 4 else 1.347
    if i == 5:
        v += np.array([0.017, 0.009, 0.0])
    return v
