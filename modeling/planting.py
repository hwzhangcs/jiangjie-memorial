"""Seeded planting. Geometric, arching blades at ground level, tapered stems,
branch tips, and radiating leaf clusters using the public plant textures."""

from paving import *
import shapely
from scipy.interpolate import CubicSpline


def normalize_rows(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.0e-9)


def charts(rng, n):
    cell = rng.integers(0, 2, (n, 1, 2))
    return (cell + np.array([[0.005, 0.005], [0.995, 0.005], [0.995, 0.995], [0.005, 0.995]])) * 0.5


def blades(s, origin, count, rng):
    if not len(origin):
        return
    n = len(origin) * count
    a = np.repeat(rng.uniform(0, pi, len(origin)), count) + np.arange(n) * pi / count
    u = np.column_stack([np.cos(a), np.sin(a), a * 0])
    v = np.column_stack([-np.sin(a), np.cos(a), a * 0])
    x, y = origin[:, :2].T
    patch = 0.5 + 0.24 * np.sin(x * 4 + y * 2) + 0.25 * np.sin(y * 5 - x * 1.7)
    height = np.repeat(0.21 + 0.121 * patch, count)[:, None] * rng.uniform(0.74, 1.18, (n, 1))
    o = np.repeat(origin, count, axis=0) - [0, 0, 0.012]
    base = u * rng.uniform(0.154, 0.214, (n, 1))
    tip = o + height * ([0, 0, 1] + v * rng.uniform(-0.45, 0.45, (n, 1)))
    pts = np.stack([o - base, o + base, tip + base, tip - base], axis=1)
    tint = np.repeat((0.54 + 0.42 * patch)[:, None], count, axis=0) * rng.uniform(0.8, 1.03, (n, 3))
    normals = normalize([0, 0, 1] + 0.22 * v)
    s.quads("沿阶草", "沿阶草丛", pts, charts(rng, n), n=np.repeat(normals, 4, 0), tint=tint)


def undergrowth(s, rng, light):
    s.set("07 植被/沿阶草")
    for p in beds() + [Point(x, y).buffer(r - 0.085) for x, y, r, h in RINGS]:
        a, b, c, d = p.bounds
        gap = 0.189 if light else 0.164
        xs, ys = np.meshgrid(np.arange(a + 0.03, c - 0.014, gap), np.arange(b + 0.018, d - 0.009, gap))
        xx = xs.ravel() + rng.uniform(-0.051, 0.051, xs.size)
        yy = ys.ravel() + rng.uniform(-0.056, 0.056, xs.size)
        ix = shapely.contains_xy(p, xx, yy)
        z = 0.049
        for rx, ry, rr, h in RINGS:
            if abs(p.centroid.x - rx) < 0.02 and abs(p.centroid.y - ry) < 0.02:
                z = h - 0.026
                ix &= (xx - rx) ** 2 + (yy - ry) ** 2 > 0.151
        blades(s, np.stack([xx[ix], yy[ix], np.full(ix.sum(), z)], 1), 2 if light else 3, rng)


def leaf_materials(s):
    s.mat("沿阶草丛", "eee7df", TEX / "mondo-grass.png", rough=0.94, alpha=0.31, emit=0.18)
    for name, c in [("桂叶", "f3eae6"), ("皂荚叶", "d6dfe8")]:
        s.mat(name, c, TEX / "courtyard-foliage.png", rough=0.94, alpha=0.32, emit=0.23)
    s.mat("竹叶", "839a53", rough=0.67, emit=0.139)
    s.mat("淡树皮", "c5c9ba", TEX / "chinese_hackberry_bark_Diffuse.jpg", rough=0.88)


def wisps(s, centers, radii, rng, kind, count=5, close=True):
    if len(centers) == 0:
        return
    centers = np.repeat(np.array(centers), count, axis=0)
    n = len(centers)
    rad = np.repeat(np.asarray(radii).reshape(-1, 1), count, axis=0)
    a = rng.uniform(-pi, pi, n)
    c = np.column_stack([np.cos(a), np.sin(a), a * 0])
    d = np.column_stack([-np.sin(a), np.cos(a), a * 0])
    up = np.array([0.0, 0.0, 1.0])
    rot = rng.uniform(-1.31, 1.13, (n, 1))
    nor = np.cos(rot) * up - np.sin(rot) * d
    span = np.cos(rot) * d + np.sin(rot) * up
    o = centers + rad * rng.uniform(-0.369, 0.369, (n, 3))
    w = rng.uniform(0.49, 0.953, (n, 1)) * rad
    uv = charts(rng, n)
    h = w * rng.uniform(0.75, 1.09, (n, 1))
    v0 = o - c * w
    v1 = o + c * w
    pts = np.stack((v0 - span * h, v1 - span * h, v1 + span * h, v0 + span * h), 1)
    n0 = normalize(nor * 0.34 + up * 0.77 + normalize(o - centers) * 0.38)
    level = np.clip((o[:, 2:] - np.mean(o[:, 2])) / (rad * 3 + 0.1), -0.5, 0.5)
    tint = (0.71 + 0.53 * level) * rng.uniform(0.78, 1.06, (n, 1)) * rng.uniform(0.89, 1, (n, 3))
    s.quads("树冠", kind, pts, np.broadcast_to(uv, (n, 4, 2)), n=np.repeat(n0, 4, axis=0), tint=tint)


def leaves(s, cs, rs, rng, tag="青叶", count=13, bamboo=False):
    if len(cs) == 0:
        return
    c = np.repeat(cs, count, axis=0)
    r = np.repeat(np.asarray(rs).reshape(-1, 1), count, axis=0)
    n = len(c)
    a = rng.uniform(-pi, pi, n)
    x = np.stack([np.cos(a), np.sin(a), a * 0], axis=1)
    y = np.stack([-np.sin(a), np.cos(a), a * 0], axis=1)
    z = np.array([0.0, 0.0, 1.0])
    tilt = rng.uniform(-0.684, 0.611, (n, 1))
    if bamboo:
        tilt -= 0.512
    long = rng.uniform(0.082, 0.267, (n, 1)) if bamboo else rng.uniform(0.066, 0.145, (n, 1))
    width = long * (0.092 if bamboo else 0.242)
    base = c + r * rng.uniform(-0.672, 0.672, (n, 3))
    center = base + 0.471 * long * (x + tilt * z)
    twist = rng.uniform(-0.73, 0.73, (n, 1))
    down = long * (0.235 if bamboo else 0.073)
    v = np.stack(
        [
            base,
            center - (y + twist * z) * width,
            base + long * (x + tilt * z) - down * z,
            center + (y + twist * z) * width,
        ],
        axis=1,
    )
    tint = rng.uniform(0.368, 0.996, (n, 1)) * rng.uniform(0.751, 1, (n, 3))
    s.quads("竹叶" if bamboo else "树梢新叶", tag, v, tint=tint)


def tree(s, rng, x, y, h, r, crown, num, light, back=False, white=False):
    trunk_layer = "12 周边/行道树" if back else "07 植被/乔木枝干"
    top_layer = "12 周边/林冠" if back else "07 植被/树冠"
    s.set(trunk_layer)
    ratio = 0.471 if r > 0.32 else 0.386
    if back:
        ratio = rng.uniform(0.344, 0.506)
    origin = np.array((x, y, -0.061 if back else 0.003), dtype="f")
    mat = "木皮"
    centers = []
    radii = []
    st = []
    en = []
    r1 = []
    r2 = []
    for j in range(num):
        a = j * 2.4 + rng.uniform(-0.241, 0.221)
        c = np.array((cos(a), sin(a), 0))
        root = origin + c * r * 0.896 * (num > 1)
        drift = rng.uniform(-0.048, 0.048, 3) * h
        drift[2] = 0
        drift += c * 0.19 * crown * (num > 1)
        reach = np.array((0, 0, h * ratio))
        offset = np.array([-drift[1], drift[0], 0])
        pts = np.stack(
            [
                root,
                root + reach * 0.051 + drift * 0.043,
                root + reach * 0.287 + drift * 0.237 + offset * 0.065,
                root + reach * 0.614 + drift * 0.587 - offset * 0.044,
                root + reach * 0.868 + drift * 0.87,
                root + reach + drift,
            ]
        )
        if r > 0.3:
            # In the courtyard the old trunk leans visibly above its round stone seat.
            pts[:, :2] += np.array([0.927, 0.287]) * np.linspace(0, 1, len(pts))[:, None] ** 2
        rad = r * np.array([1.42, 1.192, 1.04, 0.883, 0.843, 0.737])
        # Smooth the trunk while retaining the branch attachment points.
        t = np.array([0, 0.051, 0.287, 0.614, 0.868, 1])
        knots = t if back else np.sort(np.r_[t, 0.16, 0.41, 0.51, 0.74, 0.93])
        pipe(
            s,
            "树干",
            mat,
            CubicSpline(t, pts, bc_type="natural")(knots),
            np.interp(knots, t, rad),
            9 if light or back else 12,
            1.44,
        )
        if white:
            xx = pts[:3].copy()
            if xx[-1, 2] < 0.9:
                xx = np.vstack((xx, pts[3]))
            pipe(s, "树干白段", "白树干", xx, rad[: len(xx)] + 0.005, 10, 1.1)
        if not back:
            for degree in np.linspace(0, 2 * pi, 7, endpoint=False):
                dr = np.array([cos(degree), sin(degree), 0])
                pipe(
                    s,
                    "根颈",
                    mat,
                    [
                        root + dr * r * 0.54 + [0, 0, r * 1.88],
                        root + dr * r * 0.947 + [0, 0, r * 0.34],
                        root + dr * r * 2.036 - [0, 0, 0.044],
                    ],
                    r * np.array([0.41, 0.458, 0.092]),
                    7,
                    1.43,
                )
        branches = (6 if num == 1 else 3) if not back else (4 if not light else 3)
        for k in range(branches):
            theta = a + 0.07 + 2 * pi * k / branches + rng.uniform(-0.292, 0.292)
            dr = np.array([cos(theta), sin(theta), 0])
            p0 = pts[-1] if k % 3 != 1 else pts[-2]
            u = dr * crown * (0.51 if k else 0.223) * rng.uniform(0.83, 1.11) + np.array(
                [0, 0, h * (0.228 if k else 0.363)]
            )
            p1 = p0 + u * 0.451 + rng.uniform(-0.089, 0.089, 3) * crown
            p2 = p0 + u
            r0 = r * (0.401 if k else 0.521)
            if not back:
                pipe(s, "主枝", mat, [p0, p1, p2], [r0, r0 * 0.752, r0 * 0.456], 8, 1.28)
            else:
                st.append(p0)
                en.append(p2)
                r1.append(r0)
                r2.append(0.03)
            for j2 in range(4 if not back else 3):
                a2 = theta + (j2 % 2 - 0.5) * 2 * rng.uniform(0.488, 1.596)
                dr2 = np.array([cos(a2), sin(a2), 0])
                start = p1 if j2 > 1 else p2
                p3 = start + crown * (dr2 * 0.287 + dr * 0.238) + [0, 0, h * rng.uniform(0.019, 0.202)]
                st.append(start)
                en.append(p3)
                r1.append(r0 * 0.462)
                r2.append(r0 * 0.162)
                if back:
                    centers.append(p3)
                    radii.append(crown * rng.uniform(0.334, 0.532))
                    if not light:
                        centers.append((start + p3) * 0.5)
                        radii.append(0.379 * crown)
                else:
                    for k2 in range(3):
                        a3 = a2 + k2 * 2.399
                        dr3 = np.array([cos(a3), sin(a3), 0])
                        p4 = (
                            p3
                            + dr3 * crown * rng.uniform(0.157, 0.346)
                            + [0, 0, h * rng.uniform(-0.048, 0.119)]
                        )

                        st.append(p3)
                        en.append(p4)
                        r1.append(max(0.012, r0 * 0.23))
                        r2.append(0.0045)

                        centers.append(p4)
                        radii.append(crown * rng.uniform(0.146, 0.33))
                    centers.append((start + p3) * 0.5)
                    radii.append(crown * rng.uniform(0.166, 0.233))
    rods(s, "支梢", mat, st, en, r1, r2, sides=5, scale=0.763)
    s.set(top_layer)
    if back:
        wisps(s, centers, radii, rng, "皂荚叶" if rng.random() > 0.42 else "桂叶", count=3 if light else 4)
    else:
        centers = np.asarray(centers)
        radii = np.array(radii) * 1.03
        centers[:, 2] = np.maximum(
            centers[:, 2], (2.829 if r < 0.3 else 4.42) + rng.uniform(-0.28, 0.47, len(centers))
        )
        wisps(s, centers, radii, rng, "桂叶" if r < 0.24 else "皂荚叶", count=3 if light else 3)
        if r > 0.21:
            wisps(s, centers, np.array(radii) * 0.633, rng, "桂叶", count=2)
        leaves(s, np.array(centers), radii, rng, count=3 if light else 5)


def bamboo(s, rng, x, y, h, count, spread, light):
    s.set("07 植被/竹林")
    cs = []
    rs = []
    a = []
    b = []
    for j in range(count):
        az = j * 2.4
        d = np.array([cos(az), sin(az), 0.0])
        z = np.array([0, 0, 1.0])
        root = np.array([x, y, 0.009]) + rng.uniform(0.026, 0.486) * spread * d
        v = np.linspace(0, 1, 8)
        ht = h * rng.uniform(0.67, 1.172)
        pts = root + ht * v[:, None] * z + (v * v)[:, None] * d * rng.uniform(0.223, 0.831) * spread
        w = np.linspace(0.019, 0.009, 8)
        pipe(s, "竹竿", "树竹", pts, w, 6, 1.1)
        if not light:
            rods(s, "竹节", "青叶", pts[1:-1], pts[1:-1] + z * 0.028, w[1:-1] + 0.003, sides=6)
        for k in range(3, len(pts)):
            p = pts[k]
            az2 = az + (k % 2 - 0.5) * 1.84
            d2 = np.array([cos(az2), sin(az2), 0])
            p1 = p + d2 * rng.uniform(0.355, 0.763) + z * rng.uniform(0.14, 0.414)
            a.append(p)
            b.append(p1)
            cs.extend([(p + p1) * 0.5, p1])
            rs.extend([0.293, 0.422])
    rods(s, "竹枝", "树竹", a, b, 0.007, 0.003, sides=5)
    leaves(s, np.array(cs), rs, rng, "竹叶", 6 if light else 10, True)
    wisps(s, cs, np.array(rs) * 1.011, rng, "桂叶", 1 if light else 2)


def gardens(s, light):
    leaf_materials(s)
    undergrowth(s, np.random.default_rng(713), light)
    for j, t in enumerate(
        [
            (-14.364, 17.22, 10.727, 0.407, 4.536, 1),
            (-4.383, 2.175, 5.631, 0.082, 1.983, 3),
            (-7.686, 2.09, 4.716, 0.078, 1.681, 3),
            (-12.271, 0.781, 7.725, 0.167, 2.37, 1),
            (10.856, -0.732, 8.17, 0.207, 2.65, 1),
            (-11.87, 9.65, 5.714, 0.078, 1.544, 3),
            (-7.672, 9.346, 4.338, 0.061, 1.133, 2),
            (-4.243, 9.262, 5.841, 0.081, 1.784, 3),
            (3.071, 9.549, 5.831, 0.086, 1.811, 3),
            (8.674, 9.427, 5.643, 0.079, 2.169, 3),
        ]
    ):
        tree(s, np.random.default_rng(j * 99 + 125), *t, light)
    from treefern import fern

    fern(s, light)
    for j, t in enumerate(
        [
            (14.886, 19.708, 3.987, 16, 0.819),
            (14.746, 2.977, 4.603, 15, 0.921),
            (12.328, 18.617, 2.949, 5, 0.697),
        ],
        start=1,
    ):
        bamboo(s, np.random.default_rng(j * 619 + 64), *t, light)


def prune(s):
    """Keep twigs and leaf cards clear of rooms and eaves in both mesh versions."""
    for key in list(s.objects):
        gp, name, mat = key
        if not gp.startswith(("07 ", "12 ")) or "沿阶草" in gp or "校园地面" in gp:
            continue
        v, f, n, uv, co = s.merge(s.objects[key])
        tri = v[f]
        lo = tri.min(1)
        hi = tri.max(1)
        blocked = np.zeros(len(f), bool)
        # Pitched roof clearances, split into bands to leave trees above the ridges.
        for x0, x1, y0, y1, limit in [
            (-11.06, 11.96, 10.41, 16.59, 5.06),
            (-11.26, 12.11, 11.55, 15.46, 5.886),
            (-19.063, 3.689, 19.211, 25.263, 5.06),
            (-19.326, 3.856, 20.252, 24.156, 5.909),
            (15.3, 20.729, 3.221, 20.221, 4.998),
            (-2.313, 2.313, -1.505, 1.522, 5.111),
        ]:
            blocked |= (
                (lo[:, 0] < x1) & (hi[:, 0] > x0) & (lo[:, 1] < y1) & (hi[:, 1] > y0) & (lo[:, 2] < limit)
            )
        if name == "树冠" and len(f) % 2 == 0:
            blocked = np.repeat(blocked.reshape(-1, 2).any(1), 2)
        if not blocked.any():
            continue
        ids, faces = np.unique(f[~blocked], return_inverse=True)
        if not len(ids):
            del s.objects[key]
            continue
        s.objects[key] = [
            (
                v[ids],
                faces.reshape(-1, 3).astype("i"),
                n[ids],
                None if uv is None else uv[ids],
                None if co is None else co[ids],
            )
        ]
