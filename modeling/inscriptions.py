"""Physical, editable signboards, bent column panels and paper cutouts.
Construction uses metric outlines, type contours and separately modelled trim.
This module reads no video or video still. The marked historic signs use the
official online museum atlases for the original handwriting only.
"""

from letters import *
from shapely import make_valid


@lru_cache(None)
def family(name):
    key, index = {
        "hei": ("PingFang.ttc", 7),
        "brush": ("Xingkai.ttc", 0),
        "ink": ("Xingkai.ttc", 2),
        "kai": ("Kaiti.ttc", 3),
        "fine": ("Kaiti.ttc", 0),
        "song": ("Songti.ttc", 1),
    }[name]
    paths = [
        Path(os.getenv("JIANGJIE_" + name.upper() + "_FONT", "/no_local_font")),
        Path("/System/Library/Fonts/Supplemental") / key,
    ]
    if sys.platform == "darwin":
        paths += list(
            Path("/System/Library/AssetsV2").glob("com_apple_MobileAsset_Font*/*.asset/AssetData/" + key)
        )
    path = next((p for p in paths if p.is_file()), None)
    if not path:
        return font()
    f = TTFont(path, fontNumber=int(os.getenv("JIANGJIE_" + name.upper() + "_INDEX", index)), lazy=True)
    return f, f.getBestCmap(), f.getGlyphSet()


@lru_cache(None)
def outline(letter, style="brush", compact=False):
    f, code, g = family(style)
    if ord(letter) not in code:
        return char(letter)
    pen = Outline(g)
    g[code[ord(letter)]].draw(pen)
    u = Polygon()
    for shape in pen.shapes:
        if not shape.is_empty:
            u = u.symmetric_difference(shape)
    if u.is_empty:
        return u
    x, y, a, b = u.bounds
    u = affinity.translate(u, -(x + a) / 2, -(y + b) / 2)
    u = affinity.scale(u, 1 / (a - x), 1 / (b - y), origin=(0, 0))
    return u.simplify(0.0069 if compact else 0.00225, preserve_topology=True).buffer(0)


def glyph(k, x, z, height, width=None, style="brush", compact=False, twist=0):
    if k.isspace():
        return Polygon()
    if k == "—":
        return rectangle(x - 0.022, z - 0.0019, x + 0.022, z + 0.0019)
    if k in "（）":
        width = 0.0098
    if k == "、":
        height = 0.0086
        width = 0.0078
        z -= 0.0091
    u = outline(k, style, compact)
    u = affinity.scale(u, width or height, height, origin=(0, 0))
    if twist:
        u = affinity.rotate(u, twist, origin=(0, 0), use_radians=True)
    return affinity.translate(u, x, z)


def glyphs(chars, c, em, space=1.18, vertical=False, style="brush", compact=False, ratio=1.0):
    x, z = c
    shapes = []
    for i, k in enumerate(chars):
        q = (i - (len(chars) - 1) / 2) * em * space
        shapes.append(
            glyph(k, x + (0 if vertical else q), z - (q if vertical else 0), em, em * ratio, style, compact)
        )
    return unary_union(shapes).buffer(0)


def surface_letters(s, tag, mat, shape, y, depth=0.002, compact=False):
    if not compact:
        facade(s, tag, mat, shape, y, depth)
    else:
        with local(s, (0, y - 0.5 * depth, 0), rotX(pi / 2)):
            for q in polygons(shape):
                if q.area < 1.0e-10:
                    continue
                rings = [np.array(r.coords[:-1], dtype="f") for r in [q.exterior, *q.interiors]]
                p = np.concatenate(rings)
                f = ear.triangulate_float32(p, np.cumsum(list(map(len, rings))).astype("uint32")).reshape(
                    -1, 3
                )
                s.geo(tag, mat, np.c_[p, np.zeros(len(p))], f, [0, 0, 1], p)


def finish(s):
    for m, c, r, met, e in [
        ("明漆木", "bc7647", 0.53, 0.0, 0.012),
        ("楹联木", "a86639", 0.46, 0.0, 0.018),
        ("刻槽", "32211c", 0.86, 0.0, 0.028),
        ("金箔", "f5cb74", 0.387, 0.43, 0.19),
        ("漆墨", "241a1c", 0.76, 0.0, 0.035),
        ("朱砂线", "ba4738", 0.66, 0.0, 0.028),
        ("铜面", "d9a478", 0.47, 0.314, 0.024),
        ("铜饰", "eaba88", 0.36, 0.48, 0.036),
        ("落款红", "b4362a", 0.59, 0, 0.035),
        ("门匾底", "75342b", 0.47, 0, 0.025),
    ]:
        wood = m in ("明漆木", "楹联木", "门匾底")
        s.mat(m, c, TEX / "elm.jpg" if wood else None, rough=r, metal=met, emit=e)


def plaque(s, name, mat, w, h, t, curve=0.006):
    # Front is y=0. The rear surface is recessed by the stock thickness.
    u = rectangle(-w / 2 + curve, -h / 2 + curve, w / 2 - curve, h / 2 - curve).buffer(curve, quad_segs=5)
    facade(s, name, mat, u, t * 0.5 + 0.001, t - 0.002, scale=1.33)
    facade(s, name, mat, u.buffer(-0.0019), 0.0009, 0.0022, scale=1.33)
    return u


def mount(s, x, z, y=0.0012, r=0.0042, m="黄铜"):
    s.rod("铜钉", m, (x, y, z), (x, y - 0.0037, z), r, sides=10)
    s.box("钉槽", "刻槽", (x, y - 0.00391, z), (r * 1.39, 0.00058, r * 0.242))


def side_signs(s, compact=False):
    finish(s)
    with local(s, (-1.61, -0.196, 1.239), group="道艺研发中心 · 竖匾"):
        w, h = 0.326, 1.769
        u = plaque(s, "榆木匾身", "明漆木", w, h, 0.073, 0.0031)
        # Hollowed front veneer with a dark bottom to each recess.
        body = unary_union(
            [
                glyph(
                    k,
                    [-0.023, -0.018, -0.016, -0.01, -0.012, -0.019][i],
                    0.687 - 0.271 * i,
                    [0.214, 0.203, 0.188, 0.219, 0.206, 0.167][i],
                    [0.167, 0.142, 0.161, 0.167, 0.13, 0.146][i],
                    "brush",
                    compact,
                    twist=[0.045, -0.02, 0.016, -0.038, 0.019, -0.04][i],
                )
                for i, k in enumerate("道藝研發中心")
            ]
        )
        side = glyphs("四川大學中華文化研究院", (0.109, 0.589), 0.034, 1.27, True, "fine", compact, 0.936)
        ink = body.union(side)
        skin = u.buffer(-0.003)
        facade(s, "镂刻面板", "明漆木", skin.difference(ink), -0.0023, 0.0042, scale=1.33)
        surface_letters(s, "道藝研發中心 · 阴刻", "漆墨", body, -0.00132, 0.00175, compact)
        surface_letters(s, "研究院题款", "刻槽", side, -0.00211, 0.0017, compact)
        for a in [-1, 1]:
            for b in [-1, 1]:
                mount(s, 0.137 * a, 0.861 * b, -0.0046, 0.0036)
    with local(s, (1.767, -0.18, 1.476), group="成都培育基地 · 横牌"):
        w, h = 0.626, 0.449
        p = plaque(s, "横牌木板", "楹联木", w, h, 0.063, 0.007)
        frameEdge = p.buffer(-0.013).difference(p.buffer(-0.0148))
        facade(s, "刻边", "刻槽", frameEdge, -0.0006, 0.001)
        chars = "中華優秀傳統文化傳承人培育工程"
        inscription = []
        for i, k in enumerate(chars):
            a = ((len(chars) - 1) / 2 - i) * 0.083
            x = -0.435 * sin(a)
            z = 0.435 * cos(a) - 0.401
            inscription.append(glyph(k, x, z, 0.032, 0.0298, "kai", compact, a))
        surface_letters(s, "弧排题名", "漆墨", unary_union(inscription), -0.0011, 0.00173, compact)
        surface_letters(
            s,
            "成都培育基地",
            "漆墨",
            glyphs("成都培育基地", (0, -0.12), 0.035, 1.402, False, "kai", compact),
            -0.0012,
            0.00173,
            compact,
        )
        for i in [-1, 1]:
            s.box("牌心界线", "金箔", (i * 0.092, -0.001, 0.132), (0.118, 0.0017, 0.0021))
            for j in [-1, 1]:
                mount(s, 0.291 * i, 0.202 * j, -0.001, 0.0047)
        for k in range(5):
            a = k * 2 * pi / 5 + pi * 0.5
            ball(
                s,
                "梅花纹",
                "金箔",
                (0.0171 * cos(a), -0.002, 0.132 + 0.0171 * sin(a)),
                (0.0118, 0.0028, 0.0118),
                steps=9,
                rings=6,
            )
        ball(s, "花心", "金箔", (0, -0.003, 0.132), (0.008, 0.003, 0.008), steps=9, rings=5)


def bend_from(s, src, R):
    # Map the relief to a cylinder, keeping the face normals and sidewalls.
    for (gp, name, m), parts in src.objects.items():
        v, f, n, uv, c = src.merge(parts)
        theta = v[:, 0] / R
        u = np.sin(theta)
        q = np.cos(theta)
        rho = R - v[:, 1]
        p = np.c_[rho * u, -rho * q, v[:, 2]]
        nn = np.c_[n[:, 0] * q - n[:, 1] * u, n[:, 0] * u + n[:, 1] * q, n[:, 2]]
        s.geo(name, m, p, f, nn, uv, c)


def column(s, at, phrase, compact):
    finish(s)
    with local(s, at, group="抱柱联 · " + phrase):
        R = 0.148
        # Carved cylindrical panel with top, bottom, end grain and retaining bands.
        a = np.linspace(-0.87, 0.87, 23 if compact else 47)

        def strip(r, z):
            return np.c_[r * np.sin(a), -r * np.cos(a), a * 0 + z]

        q = np.stack(
            [
                strip(r, z)
                for r, z in [
                    (0.11, -0.921),
                    (0.145, -0.921),
                    (0.148, -0.917),
                    (0.148, 0.917),
                    (0.145, 0.921),
                    (0.11, 0.921),
                    (0.11, -0.921),
                ]
            ]
        )
        uv = np.stack(np.meshgrid(0.7 * a, [0, 0.014, 0.017, 0.955, 0.958, 0.977, 0]), -1)
        s.surface("弧面楹联木胎", "楹联木", q, uv, flip=False)
        for sign in [-1, 1]:
            a0 = sign * 0.87
            x, z = R * sin(a0), -R * cos(a0)
            beam(s, "木胎侧边", "楹联木", (x, z, -0.914), (x, z, 0.914), 0.008, 0.009)
            s.rod("匾箍", "铜褐", (0, 0, sign * 0.874 - 0.014), (0, 0, sign * 0.874 + 0.014), 0.109, sides=24)
            pipe(s, "楹联压线", "黄铜", strip(0.1483, sign * 0.9), 0.0019, sides=5)
            with local(s, (0, 0, 0), a0):
                s.box("楹联封口", "楹联木", (0, -0.129, 0), (0.004, 0.038, 1.834))
        stage = Scene()
        stage.mats = s.mats
        for i, letter in enumerate(phrase):
            shape = glyph(
                letter,
                0,
                0.761 - 0.2535 * i,
                0.154,
                0.128,
                "ink",
                compact,
                [-0.018, 0.024, -0.01, 0, 0.021, 0.012, -0.03][i],
            )
            surface_letters(stage, "金字 · " + phrase, "金箔", shape, -0.0036, 0.0043, compact)
        bend_from(s, stage, R)


PLAQUE_LINES = [
    "　　原国立四川大学女生院旧址，始建",
    "于20世纪40年代，原有建筑面积1920",
    "㎡，为典型的川西风格三合院群落。红",
    "岩烈士江竹筠（江姐）、马秀英、李慧",
    "明在川大读书期间，曾在此居住。解放",
    "后，曾改作四川大学校长办公室，著名",
    "学者和教育家谢文炳、周太玄、彭迪",
    "先、温建平等曾在此办公。",
]


def drawn_text(s, mask, tag, mat, c, w, h, depth, compact=False, low=0.7):
    # Museum atlases only. Contours retain the original hand-lettered spacing.
    mask = np.uint8(mask) * 255
    x, y, z = c
    contours, hi = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hi is None:
        return

    def ring(k):
        a = cv2.approxPolyDP(contours[k], 0.395 if not compact else 0.616, True).reshape(-1, 2)
        return [
            (x + ((px + 0.5) / mask.shape[1] - 0.5) * w, z + (0.5 - (pz + 0.5) / mask.shape[0]) * h)
            for px, pz in a
        ]

    for k, cc in enumerate(contours):
        if hi[0, k, 3] != -1 or cv2.contourArea(cc) < low:
            continue
        boundary = ring(k)
        if len(boundary) < 3:
            continue
        holes = [ring(t) for t in np.where(hi[0, :, 3] == k)[0] if cv2.contourArea(contours[t]) > low]
        g = Polygon(boundary, [h for h in holes if len(h) > 2]).buffer(0)
        if not g.is_empty:
            surface_letters(s, tag, mat, g, y, depth, compact)


def title_seal(s):
    finish(s)
    # Old title signature from qianmenVRay, retained as an outline alone.
    im = np.asarray(Image.open(TEX / "museum-title.jpg").convert("RGB"), dtype=float)
    red = (im[:, :, 0] - im[:, :, 1] > 78) & (im[:, :, 0] > 149)
    red[:, :425] = False
    drawn_text(s, red, "原匾题款", "落款红", (0, -0.0508, 0), 2.138, 0.709, 0.0031, False, 0.52)


def entrance_tablets(s, mat, compact):
    finish(s)
    tex = Image.open(mat["tex"]).convert("RGB")
    with local(s, (-2.926, -1.512, 1.556), 0.494, group="革命英烈事迹陈列馆铭牌"):
        plaque(s, "棕漆铭牌", "门匾底", 1.018, 0.605, 0.042)
        im = np.asarray(tex.crop((1, 260, 381, 510)), dtype=float)
        mask = (im[:, :, 1] > 77) & (im[:, :, 0] > 89) & (im[:, :, 0] - im[:, :, 2] > 13)
        drawn_text(s, mask, "陈列馆原题名", "金箔", (0, -0.0035, 0), 1.013, 0.599, 0.0052, False, 1.8)
    with local(s, (2.944, -1.523, 1.566), -0.494, group="原国立四川大学女生院旧址牌"):
        w = 0.918
        h = 0.642
        face = plaque(s, "铸铜底", "铜面", w, h, 0.049, 0.011)
        outline = face.buffer(-0.067, join_style="mitre")
        facade(
            s,
            "铜牌内框",
            "刻槽",
            outline.difference(outline.buffer(-0.0023, join_style="mitre")),
            -0.001,
            0.0012,
        )
        for i, text in enumerate(PLAQUE_LINES):
            # A thin raised face is sufficient in the web version.
            units = [
                0.55 if k.isdigit() else 0.59 if k in "，。、" else 0.64 if k in "（）" else 1 for k in text
            ]
            pitch = 0.740 / max(16.0, sum(units))
            x = -0.373
            for j, (k, u) in enumerate(zip(text, units)):
                x += u * pitch
                if k.isspace():
                    continue
                shape = glyph(
                    k,
                    x - u * pitch * 0.5,
                    0.209 - i * 0.0592,
                    0.0356 if k not in "。，" else 0.0087,
                    min(0.0345, u * pitch * 0.885) if k not in "。，" else 0.0075,
                    "song" if k == "㎡" else "kai",
                    compact,
                )
                if k in "。，":
                    shape = affinity.translate(shape, 0, -0.012)
                surface_letters(s, "旧址牌正文", "刻槽", shape, -0.00148, 0.00186, compact)
        # Raised scalloped ornaments mirror the corner position of the original.
        for i in [-1, 1]:
            for j in [-1, 1]:
                for k in range(3):
                    u, v = [(0.027, 0.027), (0.067, 0.02), (0.02, 0.067)][k]
                    x = i * (w / 2 - u)
                    z = j * (h / 2 - v)
                    torus(s, "回纹角花", "铜饰", (x, -0.005, z), 0.0157, 0.0041, 18, 6, rotX(pi / 2))
                    ball(s, "花钉", "铜饰", (x, -0.007, z), (0.007, 0.007, 0.007), steps=9, rings=6)
        for j in [-1, 1]:
            for k in [-3, -2, -1, 0, 1, 2, 3]:
                r = 0.0167 - 0.0028 * abs(k)
                torus(
                    s,
                    "铜花边",
                    "铜饰",
                    (k * 0.031, -0.005, j * (h * 0.5 - r * 1.7)),
                    r,
                    0.0034,
                    18,
                    6,
                    rotX(pi / 2),
                )
            for a in [-1, 1]:
                t = np.linspace(0, pi, 24)
                pipe(
                    s,
                    "铜牌侧饰",
                    "铜饰",
                    np.c_[a * (w / 2 - 0.012 - 0.037 * np.sin(t)), t * 0 - 0.004, 0.106 * np.cos(t)],
                    0.004,
                    7,
                )


def statue_plaque(s, compact):
    finish(s)
    with local(s, (0.019, 9.197, 0.242), rotX(-math.atan(0.239 / 0.436)), group="斜面碑铭"):
        # Exact face extends from (9.081, .025) to (9.320, .461).
        surface_letters(
            s,
            "碑额 · 江竹筠烈士",
            "金箔",
            glyphs("江竹筠烈士", (0, 0.063), 0.127, 1.456, False, "brush", compact, 0.96),
            -0.006,
            0.0049,
            False,
        )
        surface_letters(
            s,
            "生卒纪年",
            "金箔",
            glyphs("（1920—1949）", (0, -0.142), 0.045, 1.003, False, "kai", compact, 0.718),
            -0.006,
            0.004,
            compact,
        )
        # A narrow keyline defines the edge, without adding a guessed signature.
        for d in [-1, 1]:
            s.box("碑面边饰", "黄铜", (0, -0.006, d * 0.213), (0.908, 0.002, 0.002))


def door_label(s, name, at, w, h, compact):
    # Original source geometry in paipai has a short engraved strip at
    # shoulder/head height with a screw above and below the last character.
    finish(s)
    with local(s, at, group="木门牌 · " + name):
        shape = plaque(s, "榆木门牌", "明漆木", w, h, 0.028, 0.003)
        step = (h - 0.056) / len(name)
        text = glyphs(name, (0, 0), 0.824 * step, 1 / 0.824, True, "kai", compact, 1.01)
        face = shape.buffer(-0.0018)
        facade(s, "镂空木面", "明漆木", face.difference(text), -0.0016, 0.003, scale=0.59)
        surface_letters(s, "刻字 · " + name, "刻槽", text, -0.00144, 0.00162, compact)
        for sign in (-1, 1):
            mount(s, 0.001, sign * (h / 2 - 0.016), -0.0032, 0.0068, "银灰")
        s.box("牌底垫木", "栗色木窗", (0, 0.044, 0), (w * 0.41, 0.036, h - 0.026), scale=0.63)


def hall_column(s, at, compact):
    # The left pier is visible below the trees in the movie. The unobserved
    # upper part of the vertical title is reconstructed from the entrance.
    finish(s)
    name = "四川大学革命英烈事迹陈列馆"
    s.mat("紫檀漆", "462634", TEX / "fresh-lacquer.jpg", rough=0.332, emit=0.071)
    with local(s, at, group="英烈馆柱牌 · 据正门题名补全"):
        w, h = 0.238, 2.034
        shape = plaque(s, "紫檀柱匾", "紫檀漆", w, h, 0.041, 0.009)
        d = (h - 0.146) / len(name)
        for i, char in enumerate(name):
            shape = glyph(
                char,
                0,
                ((len(name) - 1) / 2 - i) * d,
                0.799 * d,
                0.82 * d,
                "brush",
                compact,
                twist=0.014 * sin(i * 0.83),
            )
            surface_letters(s, "柱牌金字 · " + name, "金箔", shape, -0.002, 0.003, compact)
        for k in [-1, 1]:
            mount(s, 0, k * (h * 0.5 - 0.035), -0.001, 0.005, "铜褐")
            s.box("匾后垫木", "老杉木", (0, 0.055, 0.743 * k), (0.093, 0.037, 0.129))


OATHS = {
    "rudang": (
        "入党誓词",
        [
            "　　我志愿加入中国共产党，拥",
            "护党的纲领，遵守党的章程，履",
            "行党员义务，执行党的决定，严",
            "守党的纪律，保守党的秘密，对",
            "党忠诚，积极工作，为共产主义",
            "奋斗终身，随时准备为党和人民",
            "牺牲一切，永不叛党。",
        ],
    ),
    "rutuan": (
        "入团誓词",
        [
            "　　我志愿加入中国共产主义青",
            "年团，坚决拥护中国共产党的领",
            "导，遵守团的章程，执行团的决",
            "议，履行团员义务，严守团的纪",
            "律，勤奋学习，积极工作，吃苦",
            "在前，享受在后，为共产主义事",
            "业而奋斗。",
        ],
    ),
}


def oaths(s, p, tex, compact):
    # Use the actual screw-aligned front plane. Rebuild stock, gilt emblem and
    # each line in the published spacing without baking any picture of the sign.
    finish(s)
    title, lines = OATHS[p.name]
    front = p.v[8:12]
    origin = front.mean(0)
    direction = front[1] - front[0]
    angle = math.atan2(direction[1], direction[0])
    w = np.linalg.norm(direction)
    h = np.ptp(front[:, 2])
    s.mat("誓牌红釉", "ac1b19", rough=0.453, metal=0.122, emit=0.112)
    s.mat("誓牌漆字", "fef9e4", rough=0.507, emit=0.281)
    s.mat("誓牌图案", "f6d354", rough=0.447, metal=0.212, emit=0.242)
    with local(s, origin, angle, group=title):
        plaque(s, "丝印牌体", "誓牌红釉", w, h, 0.062, 0.005)
        for k in (-1, 1):
            s.box("背面安装件", "漆红", (0.494 * k, 0.08, 0), (0.034, 0.043, 0.574))
            for i in [-1, 1]:
                s.rod(
                    "背面安装件",
                    "铜褐",
                    (0.494 * k, 0.092, 0.247 * i),
                    (0.494 * k, 0.117, 0.247 * i),
                    0.009,
                    sides=9,
                )
        # The two authentic symbols are digitised only from the top left of
        # their own published texture. Resolve anti-aliased outlines as solids.
        im = np.asarray(Image.open(tex).convert("RGB"), float)
        roi = im[: int(im.shape[0] * 0.321), : int(im.shape[1] * 0.365)]
        ink = (roi[:, :, 1] > 101) & (roi[:, :, 1] - roi[:, :, 2] > 58)
        yy, xx = np.nonzero(ink)
        r = ink[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1]
        if p.name == "rutuan":
            star = Polygon(
                [(-sin(k * pi / 5) * d, cos(k * pi / 5) * d) for k, d in enumerate([0.106, 0.0406] * 5)]
            )
            logo = (
                Point(0, 0)
                .buffer(0.133, quad_segs=28)
                .difference(Point(0, 0).buffer(0.108, quad_segs=28))
                .union(star)
            )
            logo = affinity.translate(logo, -0.347, 0.189)
            surface_letters(s, "原牌图案", "誓牌图案", logo, -0.002, 0.0031, compact)
        else:
            drawn_text(
                s, r, "原牌图案", "誓牌图案", (-0.346, -0.00197, 0.19), 0.287, 0.268, 0.003, compact, 5
            )
        surface_letters(
            s,
            "誓词题名",
            "誓牌漆字",
            glyphs(title, (0.204, 0.121), 0.0528, 1.234, False, "hei", compact, 1.034),
            -0.00146,
            0.0021,
            compact,
        )
        for j, line in enumerate(lines):
            z = 0.0155 - 0.0521 * j
            for k, ch in enumerate(line):
                if ch.isspace():
                    continue
                x = -0.086 + 0.0435 * k
                shape = (
                    glyph(ch, x - 0.009, z - 0.012, 0.011, 0.007, "hei", compact)
                    if ch in "，。"
                    else glyph(ch, x, z, 0.0345, 0.0351, "hei", compact)
                )
                surface_letters(s, "誓词正文", "誓牌漆字", shape, -0.00108, 0.00174, compact)
