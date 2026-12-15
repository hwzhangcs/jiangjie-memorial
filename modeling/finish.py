"""Seamless grain and dressed brick for intact joinery, without chipped edges or stains.
No image assets are read. A small periodic material generator in model coordinates.
"""

from meshlib import *
from scipy.ndimage import map_coordinates


def finishes():
    rng = np.random.default_rng(13623)
    N = 1024
    z, x = np.indices((N, N), dtype="f") / N

    def clouds(nx, ny=None):
        ny = ny or nx
        g = rng.normal(size=(ny, nx)).astype("f")
        return map_coordinates(g, [z * ny, x * nx], order=3, mode="grid-wrap")

    def save(name, y, normal=False):
        y = np.clip(y, 0, 255).astype("uint8")
        Image.fromarray(y).save(TEX / (name + ".jpg"), quality=96, subsampling=0)

    def normal(name, h, s=1):
        d = (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * s * 0.5
        b = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s * 0.5
        n = normalize(np.stack((d, b, np.ones_like(b)), 2))
        save(name + "_nor_gl", n * 127.5 + 127.5)

    n = clouds(5, 6) * 0.56 + clouds(13, 12) * 0.31 + clouds(34, 30) * 0.13
    t = x * 147 + clouds(7, 3) * 0.839 + clouds(17, 5) * 0.135 + n * 0.096
    rings = np.sin(t * pi * 2) + 0.435 * np.sin(2 * pi * t * 2) + 0.219 * np.sin(2 * pi * t * 3)
    grain = clouds(418, 14) * 0.72 + clouds(182, 7) * 0.53 + clouds(71, 3) * 0.32
    fine = rng.normal(0, 1, (N, N))
    wood = 7.2 * grain + 6.2 * rings + 9.2 * clouds(32, 3) + 4.1 * clouds(13, 4) + fine * 2.42
    save("elm", 219 + wood)
    save("fresh-lacquer", 201 + wood * 0.517)
    normal("elm", wood, 0.0091)
    # Course dimensions are chosen to match the two-metre texture repeat.
    lines = 30
    cols = 9
    v = z * lines - 0.00029 * clouds(43)
    j = np.floor(v).astype(int)
    u = x * cols + (j % 2) * 0.5 + 0.00041 * clouds(38)
    i = np.floor(u).astype(int)
    group = rng.normal(0, 1, (lines, cols))[j % lines, i % cols]
    margin = np.minimum((0.5 - np.abs(u % 1 - 0.5)) / cols, (0.5 - np.abs(v % 1 - 0.5)) / lines)
    depth = np.clip((margin - 0.000713) * 590, 0, 1)
    edge = np.sin(depth * 1.571)
    arr = 161 + group * 11.8 + 6.41 * n + 4.4 * clouds(153) + fine * 4.79
    mortar = 189 + 5.434 * clouds(118) + fine * 4.31
    save("grey-brick", arr * edge + mortar * (1 - edge) + 6 * np.gradient(edge, axis=0))
    normal("grey-brick", edge * 1.842 + fine * 0.042 + n * 0.306 + 0.1 * clouds(135))
    save("stone-paving", 188 + 6.38 * n + 4.29 * clouds(41) + 2.9 * clouds(186) + fine * 4.59)


if __name__ == "__main__":
    TEX.mkdir(exist_ok=True)
    finishes()
