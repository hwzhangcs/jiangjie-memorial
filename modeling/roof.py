"""Swept double-pitched roofs. The concave courses overlap and the convex caps
and drip edges are separate solids. Curvature is a visual estimate, not survey data."""

from forms import *


def roof(s, length, span, ridge, eave, flare=0.17, gate=False, light=False, seed=9):
    # Local ridge along X. Eave includes the overhang.
    rng = np.random.default_rng(seed)
    half = length / 2
    d = span / 2
    up = ridge - eave

    def edge(x):
        return flare * np.clip((abs(x) - half + 1.36) / 1.36, 0, 1) ** 2.3

    def z(x, t):
        return ridge - up * (t + 0.19 * t * (1 - t)) + edge(x) * (0.7 + 0.3 * t)

    xx = np.linspace(-half, half, int(length * 4) + 1)
    rr = np.arange(-half + 0.15, half - 0.08, 0.269)
    # width matching the roughly 0.18–0.21 m grey tiles seen in the clip
    nx = round(length / (0.197 if gate else 0.191))
    ny = round(math.hypot(d, up) / 0.265)
    w = length / nx
    for sign in [-1, 1]:
        v, t = np.meshgrid(xx, np.linspace(0, 1, 6))
        skin = np.stack((v, d * sign * t, z(v, t) - 0.066), axis=-1)
        s.surface("望板", "黑漆木", skin, np.stack((v, t * d), axis=-1), flip=sign < 0)
        sk = skin.copy()
        sk[..., 2] += 0.058
        s.surface("瓦底", "瓦底", sk, np.stack((v, t * d), axis=-1), flip=sign < 0)
        for side in (0, -1):
            s.quads(
                "山面封檐",
                "黑漆木",
                np.stack((skin[:-1, side], skin[1:, side], sk[1:, side], sk[:-1, side]), 1),
            )
        s.quads("檐口木枋", "黑漆木", np.stack((skin[-1, :-1], skin[-1, 1:], sk[-1, 1:], sk[-1, :-1]), 1))
        for u, v0 in [(0, 0.52), (0.52, 1)]:
            a = np.stack((rr, np.full_like(rr, sign * d * u), z(rr, u) - 0.102), axis=1)
            b = np.stack((rr, np.full_like(rr, sign * d * v0), z(rr, v0) - 0.105), axis=1)
            if gate:
                rods(s, "檐椽", "老杉木", a, b, 0.059, sides=10, cap=True)
            else:
                beams(s, "檐椽", "老杉木", a, b, 0.076, 0.086)
        for u in [0.09, 0.43, 0.71, 0.91] if gate else [0.075, 0.45, 0.851]:
            for a, b in [(-half, -half + 1.36), (-half + 1.36, half - 1.36), (half - 1.36, half)]:
                beam(
                    s,
                    "檩条",
                    "黑漆木",
                    (a, d * sign * u, z(a, u) - 0.21),
                    (b, d * sign * u, z(b, u) - 0.21),
                    0.13,
                    0.165,
                )
        beams(
            s,
            "封檐板",
            "老杉木",
            [[x, d * sign * 0.992, z(x, 0.992) - 0.137] for x in xx[:-1]],
            [[x, d * sign * 0.992, z(x, 0.992) - 0.137] for x in xx[1:]],
            0.068,
            0.165,
        )

        # Lap joints on the wet side of the roof. Use fewer faces in the interactive model.
        def tile_band(xs, height, tag):
            xs = np.array(xs)
            height = np.array(height)
            bx, by = np.meshgrid(np.arange(nx), np.arange(ny))
            bx, by = bx.ravel(), by.ravel()
            bx = bx[:, None, None]
            by = by[:, None, None]
            xc = -half + bx * w + xs[None, None, :] * w
            lanes = [-0.041, 1.025, 1.03] if not light else [-0.04, 1.04]
            ko = [0.003, 0.027, 0.004] if not light else [0.001, 0.026]
            offset = rng.uniform(-0.015, 0.017, by.shape)
            tc = (by + np.array(lanes)[None, :, None] + offset) / ny
            height = z(xc, tc) + np.array(ko)[None, :, None] + height[None, None, :]
            xx0, yy0 = np.broadcast_arrays(xc, sign * tc * d)
            pts = np.stack((xx0, yy0, height), axis=-1)
            # continuous pigment, dust variations between individual tiles
            uv = np.stack((xx0 / 2.64, yy0 / 2.76), axis=-1)
            k = pts.shape[1] * pts.shape[2]
            faces = grid_quads(pts.shape[1], pts.shape[2])[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
            if sign < 0:
                faces = faces[:, ::-1]
            faces = faces[None] + np.arange(len(pts))[:, None, None] * k
            colors = np.clip(rng.normal(0.84, 0.09, (len(pts), 1)), 0.57, 1) * rng.uniform(
                0.91, 1, (len(pts), 3)
            )
            mask = rng.random(len(pts)) < 0.075
            colors[mask] *= [0.95, 0.93, 0.69]
            s.geo(tag, "筒瓦", pts, faces, uv=uv, tint=np.repeat(colors, k, axis=0))

        tile_band(
            [0, 0.23, 0.5, 0.77, 1] if not light else [0, 0.5, 1],
            [0.056, 0.016, 0.0, 0.016, 0.056] if not light else [0.056, 0.0, 0.056],
            "仰瓦",
        )
        tile_band(
            [-0.24, -0.156, 0, 0.156, 0.24] if not light else [-0.24, 0, 0.24],
            [0.041, 0.083, 0.099, 0.083, 0.041] if not light else [0.041, 0.099, 0.041],
            "合瓦",
        )
        # Scalloped tile ends have thickness and a pale grey cut face.
        for offset, span, dz, rise in [(0, 0.245, 0.052, 0.066), (0.5, 0.48, 0.069, -0.047)]:
            u = np.linspace(-1.0, 1.0, 9 if not light else 5)
            c0 = (-half + (np.arange(nx) + offset) * w)[:, None]
            xs = c0 + w * span * u[None]
            ys = sign * (d + 0.008 + 0.013 * (1 - u**2))
            zs = z(xs, 1) + dz + rise * np.sqrt(np.maximum(0.0, 1 - u**2)) - 0.001
            top = np.stack([xs, np.broadcast_to(ys, xs.shape), zs], -1)
            bot = top - [0, 0, 0.022]
            q = np.stack((bot[:, :-1], bot[:, 1:], top[:, 1:], top[:, :-1]), 2)
            s.quads("瓦口", "瓦当", q, uv=q[..., [0, 2]], flip=sign > 0)
        for xsg in [-1, 1]:
            a = np.linspace(0, 1.018, ny + 1)
            x = np.full_like(a, half * xsg)
            xyz = np.stack((x, d * sign * a, z(x, a) + 0.044), axis=1)
            pipe(s, "边瓦", "脊瓦", xyz, 0.085, sides=10)
    # Raised ridge, upturned at its two ends
    xs = np.linspace(-half - 0.045, half + 0.045, max(15, int(round(length * 5))))
    h = z(xs, 0)
    curve = np.stack((xs, np.zeros_like(xs), h + 0.088), -1)
    beams(s, "正脊", "脊瓦", curve[:-1], curve[1:], 0.234, 0.201)
    pipe(s, "筒脊", "脊瓦", curve + [0, 0, 0.104], 0.108, 12)
    if not light:
        l = np.arange(-half, half, 0.085)
        c = np.stack((l, l * 0, z(l, 0) + 0.101), 1)
        s.boxes("叠砌脊砖", "瓦当", c, (0.069, 0.246, 0.189), tint=rng.uniform(0.66, 1, (len(l), 1)))
    for xsg in [-1, 1]:
        x = xsg * half
        for k in range(3):
            a = xsg * (half - 1.02 + 0.19 * k)
            b = xsg * (half + 0.04 + k * 0.064)
            beam(s, "翘脊", "脊瓦", (a, 0, z(a, 0) + 0.20), (b, 0, z(b, 0) + 0.28 + 0.066 * k), 0.191, 0.078)
    if gate:
        for a in (-1, 1):
            s.rod(
                "脊端",
                "瓦当",
                (a * (half - 0.14), 0, z(half - 0.14, 0) + 0.30),
                (a * (half + 0.10), 0, z(half + 0.1, 0) + 0.37),
                0.123,
                0.084,
                sides=14,
            )


def gable(s, x, zbase, h, ridge, half, material="旧青砖", depth=0.205):
    p = [
        (-half, zbase),
        (half, zbase),
        (half, h),
        (0.5 * half, h + (ridge - h) * 0.44),
        (0, ridge),
        (-0.5 * half, h + (ridge - h) * 0.44),
        (-half, h),
    ]
    with local(s, (x, 0, 0), pi / 2):
        facade(s, "山墙尖", material, p, 0, depth, 2.22)
        for a in [-1, 1]:
            y = a * (depth / 2 + 0.022)
            s.box("山墙横枋", "黑漆木", (0, y, h - 0.045), (2 * half + 0.08, 0.085, 0.162), uvrot=True)
            for i in (-1, 1):
                beam(
                    s,
                    "山墙檩",
                    "老杉木",
                    (0, y, ridge - 0.13),
                    (i * (half - 0.01), y, h - 0.095),
                    0.105,
                    0.155,
                )
                beam(
                    s,
                    "斜撑",
                    "老杉木",
                    (i * 0.68 * half, y, h),
                    (i * 0.265 * half, y, h + 0.64 * (ridge - h)),
                    0.082,
                    0.113,
                )
            s.box("瓜柱", "黑漆木", (0, y, (h + ridge) / 2), (0.152, 0.102, ridge - h))
