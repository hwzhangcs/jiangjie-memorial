"""Seeded cutout materials. Each atlas has four independent silhouettes."""

from meshlib import TEX, Image, np, pi, cos, sin
from PIL import ImageDraw
import random


def atlas(name, grass=False):
    size = 512
    im = Image.new("RGBA", (size * 2, size * 2), (73, 100, 54, 0))
    d = ImageDraw.Draw(im)
    R = random.Random(408 if grass else 733)
    u = R.uniform
    for cell in range(4):

        def xy(p):
            return ((cell % 2 + p[0]) * size, (cell // 2 + 1 - p[1]) * size)

        def rgb(base, k):
            return tuple(int(min(255, x * k)) for x in base)

        if grass:
            for i in range(86):
                x = u(0.34, 0.66)
                lean = u(-0.31, 0.31)
                length = u(0.65, 0.94) * (1 - 0.58 * abs(lean))
                bend = u(0.28, 0.62) * abs(lean) * 1.8
                w = u(0.009, 0.021)
                base = R.choice(
                    [(100, 135, 69), (115, 142, 65), (82, 122, 68), (89, 126, 58), (141, 150, 74)]
                )
                k = u(0.78, 1.08)
                for j in range(13):
                    t = j / 12
                    p = (x + lean * t**1.45, 0.01 + length * (1.48 * t - 0.5 * t * t) - bend * t**3)
                    a, b = [(max(0.015, min(0.985, p[0] + s * w * (1 - t**1.8))), p[1]) for s in (-1, 1)]
                    if j:
                        d.polygon(list(map(xy, [a, b, B, A])), rgb(base, k * (0.41 + 0.62 * t)))
                    A, B = a, b
        else:
            for i in range(15):
                angle = i * 2.4 + u(-0.3, 0.3)
                v = np.array([cos(angle), sin(angle)])
                h = np.array([-v[1], v[0]])
                center = np.array([0.5, 0.49]) + v * u(0.025, 0.12)
                reach = u(0.21, 0.35)
                end = center + v * reach
                d.line([xy(center), xy(end)], (73, 69, 39), 2)
                for j in range(14):
                    t = (j + 1) / 15
                    start = center + v * reach * t
                    side = (-1) ** j
                    tip = start + (v * u(0.04, 0.105) + side * h * u(0.045, 0.137)) * (1 - 0.33 * t)
                    if np.max(abs(tip - 0.5)) > 0.465:
                        continue
                    axis = tip - start
                    perp = np.array([-axis[1], axis[0]]) * u(0.17, 0.29)
                    mid = start + axis * 0.49
                    c = R.choice([(79, 113, 57), (95, 127, 65), (68, 102, 60), (115, 140, 65)])
                    k = (0.68 + 0.35 * t) * u(0.88, 1.12)
                    for sign in [-1, 1]:
                        edge = perp * sign
                        d.polygon(
                            list(
                                map(
                                    xy,
                                    [
                                        start,
                                        mid - axis * 0.24 + edge * 0.76,
                                        mid + edge,
                                        mid + axis * 0.25 + edge * 0.71,
                                        tip,
                                    ],
                                )
                            ),
                            rgb(c, k * (1 + sign * 0.069)),
                        )
    im.save(TEX / name)


if __name__ == "__main__":
    TEX.mkdir(exist_ok=True)
    atlas("mondo-grass.png", True)
    atlas("courtyard-foliage.png")
