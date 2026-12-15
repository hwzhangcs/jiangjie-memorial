"""East lane joinery. Local origin at the centre of the threshold.
Dimensions follow the proportions of the intact frame. No photograph is read.
"""

from forms import *


def woodwork(s, w, light):
    # 2.47 m including lintel. Width and elevation levels were compared on
    # the nearly front-on bay at 00:31, with the clear opening as a ruler.
    oak = s.mat(
        "琥珀木",
        "b57c47",
        TEX / "elm.jpg",
        normal=TEX / "elm_nor_gl.jpg",
        normal_scale=0.273,
        rough=0.442,
        metal=0.052,
    )
    edge = s.mat("木线亮面", "cd9967", TEX / "elm.jpg", rough=0.345)
    trim = s.mat("门板阴线", "64412a", TEX / "elm.jpg", rough=0.54)
    glass = s.mat("门心清玻", "384348", rough=0.204, metal=0.321)
    steel = s.mat("拉丝锁面", "82786d", rough=0.381, metal=0.626)
    bronze = s.mat("锁把", "c3b399", rough=0.304, metal=0.776)
    W = w - 0.046
    half = 0.377
    with local(s, group="木扇 · 三段榫板"):
        frame(s, "侧门框", "老杉木", (0, 0.006, 1.237), w + 0.099, 2.474, 0.135, 0.06)
        frame(s, "门档条", oak, (0, -0.033, 1.227), W, 2.433, 0.079, 0.069)
        for i in (-1, 1):
            s.box("门边线", edge, (i * (W / 2 - 0.012), -0.076, 1.224), (0.007, 0.011, 2.372), scale=0.541)
        # Three fielded panels, the central one with upright grain. The rails
        # have horizontal grain and a stepped moulding with mitred corners.
        s.box("门下底板", trim, (0, 0.008, 0.521), (0.829, 0.043, 1.001))
        for centre, height in [(0.147, 0.19), (0.494, 0.496), (0.849, 0.203)]:
            panel_w = 0.814
            s.box(
                "绦环榫板",
                oak,
                (0, -0.032, centre),
                (panel_w - 0.049, 0.051, height - 0.049),
                scale=0.681,
                uvrot=height < 0.3,
                offset=[centre * 0.653, 0.2],
            )
            outer = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
            sections = [
                (0.000, -0.049),
                (0.005, -0.069),
                (0.011, -0.076),
                (0.016, -0.078),
                (0.018, -0.075),
                (0.022, -0.075),
                (0.025, -0.065),
                (0.032, -0.059),
                (0.037, -0.055),
            ]
            if light:
                sections = [sections[i] for i in [0, 1, 3, 6, 8]]

            def profile(t):
                inset, depth = t
                return np.c_[
                    outer[:, 0] * (panel_w / 2 - inset),
                    np.full(4, depth),
                    outer[:, 1] * (height / 2 - inset) + centre,
                ]

            for j in range(len(sections) - 1):
                a, b = profile(sections[j]), profile(sections[j + 1])
                corners = np.stack([a, np.roll(a, -1, axis=0), np.roll(b, -1, axis=0), b], 1)
                face = sections[j][0]
                m = edge if 0.005 <= face < 0.016 or 0.018 <= face < 0.021 else trim if face >= 0.032 else oak
                s.quads("嵌板凸线", m, corners, uv=corners[..., [0, 2]] / 0.71)
        for z in [0.243, 0.746, 0.954]:
            s.box("穿枋", oak, (0, -0.033, z), (0.808, 0.061, 0.018), uvrot=True, scale=0.78)
        # Heights of the double waist rails, upper/lower keys and side returns.
        s.box("门玻璃", glass, (0, -0.008, 1.672), (0.823, 0.016, 1.443))
        frame(s, "棂芯边框", oak, (0, -0.043, 1.671), (0.816), 1.434, 0.052, 0.032)
        frame(s, "棂芯起线", edge, (0, -0.071, 1.671), (0.784), 1.408, 0.008, 0.006)

        def rail(x, z, l, h):
            horizontal = l > h
            s.box(
                "步步锦门棂",
                oak,
                (x, -0.053, z),
                (l, 0.036, h),
                scale=0.65,
                uvrot=horizontal,
                offset=[x * 0.79, z * 0.44],
            )
            if not light:
                s.box(
                    "门棂亮线",
                    edge,
                    (x, -0.072, z),
                    (l if horizontal else 0.004, 0.003, 0.004 if horizontal else h),
                    scale=0.563,
                    uvrot=horizontal,
                )

        for z in [1.083, 1.553, 1.679, 2.184]:
            rail(0, z, half * 2 + 0.007, 0.021)
        for x in [-1, 1]:
            for z in [0.963, 1.553, 1.679, 2.339]:
                sign = 1 if z in (0.963, 1.679) else -1
                height = 0.25 if z in (0.963, 2.339) else 0.127
                rail(x * 0.243, z + sign * height / 2, 0.021, height)
                rail(x * (0.243 + half) / 2, z + sign * height, half - 0.243 + 0.016, 0.021)
            for z in [0.064, 2.416]:
                if not light:
                    s.rod("榫眼", trim, (x * 0.376, -0.069, z), (x * 0.376, -0.074, z), 0.006, sides=8)
    with local(s, (-0.419, -0.088, 0.978), group="执手与锁件"):
        s.box("锁口", trim, (0, 0.011, 0), (0.066, 0.018, 0.251))
        s.box("方锁面", steel, (0, 0, 0), (0.058, 0.018, 0.241))
        s.rod("锁芯", bronze, (0, -0.01, -0.046), (0, -0.023, -0.046), 0.014, sides=14)
        s.box("匙孔", "玄铁", (0, -0.024, -0.047), (0.003, 0.003, 0.014))
        for z in [-0.107, 0.103]:
            s.rod("埋头钉", "银灰", (0, -0.009, z), (0, -0.014, z), 0.0037, sides=8)
        s.rod("执手底座", bronze, (0, 0, 0.035), (0, -0.026, 0.035), 0.021, sides=16)
        pipe(
            s,
            "弯执手",
            bronze,
            [
                (0, -0.022, 0.035),
                (0, -0.047, 0.035),
                (0.014, -0.066, 0.035),
                (0.034, -0.071, 0.035),
                (0.107, -0.068, 0.038),
                (0.131, -0.065, 0.039),
            ],
            [0.013, 0.016, 0.014, 0.013, 0.011, 0.009],
            9,
        )
        for z in [0.253, 1.079, 2.204]:
            s.rod("门铰", steel, (0.897, 0.006, z - 0.978), (0.897, 0.006, z - 0.886), 0.009, sides=10)
