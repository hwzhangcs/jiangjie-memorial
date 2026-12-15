"""Signage, including the original title strokes traced from the museum's gate atlas."""

from forms import *
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from functools import lru_cache
from shapely.ops import unary_union
import cv2


class Outline(BasePen):
    def __init__(self, src):
        super().__init__(src)
        self.shapes = []

    def _moveTo(self, p):
        self.line = [p]

    def _lineTo(self, p):
        self.line.append(p)

    def _qCurveToOne(self, p1, p2):
        p0 = np.array(self.line[-1])
        for u in (0.33, 0.67, 1):
            self.line.append(p0 * (1 - u) ** 2 + 2 * u * (1 - u) * np.array(p1) + u**2 * np.array(p2))

    def _curveToOne(self, p1, p2, p3):
        p0 = np.array(self.line[-1])
        for u in (0.25, 0.5, 0.75, 1.0):
            self.line.append(
                p0 * (1 - u) ** 3
                + 3 * u * (1 - u) ** 2 * np.array(p1)
                + 3 * u**2 * (1 - u) * np.array(p2)
                + u**3 * np.array(p3)
            )

    def _closePath(self):
        if len(self.line) >= 3:
            self.shapes.append(Polygon(self.line).buffer(0))

    def _endPath(self):
        self._closePath()


@lru_cache(None)
def font():
    path = os.getenv("JIANGJIE_FONT", "/System/Library/Fonts/Supplemental/Songti.ttc")
    f = TTFont(path, fontNumber=int(os.getenv("JIANGJIE_FONT_INDEX", "1")), lazy=True)
    return f, f.getBestCmap(), f.getGlyphSet()


@lru_cache(None)
def char(c):
    f, glyphs, gs = font()
    code = glyphs[ord(c)]
    pen = Outline(gs)
    gs[code].draw(pen)
    shape = Polygon()
    for p in sorted(pen.shapes, key=lambda q: -q.area):
        shape = shape.symmetric_difference(p)
    a, b, d, e = shape.bounds
    scale = f["head"].unitsPerEm
    shape = affinity.translate(shape, -(a + d) / 2, -(b + e) / 2)
    return affinity.scale(shape, 1 / scale, 1 / scale, origin=(0, 0)).simplify(0.003)


def text3d(s, name, m, txt, c, size, pitch=1.1, vertical=False, depth=0.002):
    x, y, z = c
    for i, k in enumerate(txt):
        if k == " ":
            continue
        q = (i - (len(txt) - 1) / 2) * size * pitch
        shape = affinity.scale(char(k), size, size, origin=(0, 0))
        shape = affinity.translate(shape, x + (0 if vertical else q), z - (q if vertical else 0))
        facade(s, name, m, shape, y, depth)


def traced_title(s, y, z, width, height):
    # Original calligraphy, no substitution of printed characters.
    im = np.asarray(Image.open(TEX / "museum-title.jpg").convert("RGB"), dtype=np.float32)
    mask = np.uint8((im[:, :, 1] > 162) & (im[:, :, 0] > 185)) * 255
    mask[:, 411:] = 0
    cnt, h = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)

    def points(poly):
        pts = cv2.approxPolyDP(poly, 0.43, True).reshape(-1, 2)
        return [
            (width * ((i + 0.5) / im.shape[1] - 0.5), z + height * (0.5 - (j + 0.5) / im.shape[0]))
            for i, j in pts
        ]

    for i, t in enumerate(cnt):
        if h[0, i, 3] != -1 or cv2.contourArea(t) < 2:
            continue
        inners = [points(cnt[j]) for j in np.where(h[0, :, 3] == i)[0] if cv2.contourArea(cnt[j]) > 1.5]
        pts = points(t)
        if len(pts) < 3:
            continue
        poly = Polygon(pts, [a for a in inners if len(a) > 2]).buffer(0.00065, quad_segs=1)
        facade(s, "原匾描金", "鎏金", poly, y, 0.009)
