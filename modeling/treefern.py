"""Tree fern behind the plum screen, located by the zongshu trunk and
polySurface32 canopy of courtyard 02. One leaf from the museum's posuoshu
sheet is draped along each arched rachis. Both versions use real 3D ribs.
"""

from forms import *
from stories import original_asset


def fern(s, light):
    rng = np.random.default_rng(4815)
    s.set("07 植被/红梅屏后桫椤")
    bark = s.mat("桫椤纤维", "947965", TEX / "chinese_hackberry_bark_Diffuse.jpg", rough=0.94)
    mid = s.mat("桫椤叶轴", "576834", rough=0.85, emit=0.085)
    green = s.mat("桫椤嫩叶", "879849", rough=0.83, emit=0.08)
    leaf = s.mat("桫椤羽叶", "a7c0a0", original_asset("posuoshu.png"), rough=0.91, alpha=0.39, emit=0.185)
    Z = np.array([0.0, 0.0, 1.0])

    # Irregular collar and shallow scar bases on a narrow fibrous stem.
    def axis(t):
        t = np.asarray(t)
        return np.stack(
            [
                5.02 - 0.052 * np.sin(3.44 * t) - 0.008 * t,
                4.28 + 0.067 * t - 0.037 * np.sin(4.91 * t),
                0.011 + 4.247 * t,
            ],
            axis=-1,
        )

    t = np.linspace(0, 1, 26)

    def radius(t):
        return (
            0.135
            + 0.08 * np.exp(-t * 21)
            + 0.059 * np.exp(-((t - 0.979) ** 2) / 0.009)
            + 0.005 * np.sin(35 * t)
        )

    pipe(s, "桫椤树干", bark, axis(t), radius(t), 17 if light else 28, 0.9)
    # Rhomboid truncated petiole bases climb the stem in a phyllotactic spiral.
    h = np.arange(88 if light else 151)
    t = (h + 1) / (len(h) + 1) * 0.98
    a = h * 2.399963 + rng.uniform(-0.07, 0.07, len(h))
    radial = np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], axis=-1)
    side = np.cross(Z, radial)
    p = axis(t) + radius(t)[:, None] * radial
    q = p + 0.036 * radial + 0.012 * Z
    v = np.stack(
        [
            p - 0.115 * Z - 0.008 * radial,
            p + 0.067 * side - 0.018 * radial,
            p + 0.105 * Z + 0.006 * radial,
            p - 0.067 * side - 0.018 * radial,
            q,
        ],
        1,
    )
    ix = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
    f = ix[None] + (5 * h[:, None, None])
    uv = np.tile([[0.04, 0], [0.12, 0.12], [0.04, 0.22], [0, 0.12], [0.04, 0.13]], (len(h), 1))
    s.geo("螺旋叶痕", bark, v, f, uv=uv, tint=np.repeat(rng.uniform(0.63, 1.39, len(h)), 5))
    # Each level differs in maturity. Older fronds splay out and hang lower.
    # UVs leave the separate trunk strip in the right edge of the atlas unused.
    for j in range(26):
        angle = j * 2.399963 + rng.uniform(-0.15, 0.15)
        d = np.array([cos(angle), sin(angle), 0.0])
        b = np.cross(Z, d)
        k = j / 25
        r = rng.uniform(0.955, 1.071) * (3.006 - 2.106 * k**2.88)
        rise = rng.uniform(0.899, 1.078) * (0.711 + 1.200 * k**1.82)
        crown = axis(0.946 + 0.054 * k) + d * (0.083 - 0.055 * k)
        bow = rng.uniform(-0.219, 0.20)
        t = np.linspace(0, 1, 14 if light else 26)
        shape = (r * (0.655 * t + 0.345 * t * t))[:, None] * d + (bow * t * t)[:, None] * b
        shape += (rise * t + (2.12 - 1.455 * k) * t * (1 - t) - 0.73 * (1 - k) ** 1.4 * t**4)[:, None] * Z
        c = crown + shape
        pipe(s, "拱形叶轴", mid, c, 0.002 + 0.023 * (1 - t) ** 1.28, 5 if light else 7, 0.481, cap=False)
        m = 3 if light else 7
        u = np.linspace(-1, 1, m)
        pitch = rng.uniform(-0.197, 0.197)
        # Fold both sides slightly downwards around the central spine.
        out = (0.69 + 0.191 * (1 - k)) * u[None, :, None] * b
        roll = (pitch * np.sin(t * 3) + 0.11 * np.cos(t * 6))[:, None] * u[None, :] - 0.181 * abs(
            u[None, :]
        ) ** 1.7
        loc = c[:, None, :] + out + roll[:, :, None] * Z
        uv = np.stack(np.meshgrid(0.455 + 0.395 * u, 1.0 - t), -1)
        tone = rng.uniform(0.76, 1.049) * (0.841 + 0.28 * k)
        s.surface("弧形羽片", leaf, loc, uv, tint=[tone, tone, tone * 0.953], flip=True)
    for j in range(3):
        a = j * 2.399
        d = np.array([cos(a), sin(a), 0.0])
        o = axis(0.986)
        h = 0.67 + 0.247 * j
        t = np.linspace(0, 1, 9)
        stalk = o + t[:, None] * h * Z + (0.223 * t**1.53)[:, None] * d
        angle = np.linspace(0, pi * 3.45, 26)
        r = 0.151 * np.exp(-angle * 0.194)
        curl = stalk[-1] + (0.151 - r * np.cos(angle))[:, None] * d + (r * np.sin(angle))[:, None] * Z
        path = np.vstack([stalk, curl[1:]])
        pipe(s, "拳卷嫩叶", green, path, np.linspace(0.022, 0.008, len(path)), 6)
