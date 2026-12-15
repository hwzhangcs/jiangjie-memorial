"""Conserve the original mounting pattern, with a clearance for every stroke.
Work on connected studs, not individual triangles. Dimensions in metres.
"""

from meshlib import *
from captions import data, artwork
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.ndimage import distance_transform_edt
from functools import lru_cache


def planes(src, zone):
    table = {p.name: p for p in src}
    for rec in data():
        if rec["zone"] != zone:
            continue
        p = table[rec["part"]]
        a = p.v[np.unique(p.f.reshape(-1, 2, 3)[rec["pair"]])].astype(float)
        N = normalize(rec["normal"])
        x = normalize(np.cross([0, 0, 1], N))
        y = np.cross(N, x)
        center = a.mean(0)
        l = a - center
        v = a[np.argsort(((l @ y) < 0) * 2 + ((l @ x) > 0))][[2, 3, 1, 0]]
        u, z = v[1] - v[0], v[3] - v[0]
        n = normalize(np.cross(u, z))
        axes = np.stack([u, z, n])
        assert np.dot(N, n) > 0.9
        yield rec, center + 0.0031 * N, axes


def parts(p):
    # The OBJ uses multiple coincident vertices along the seams.
    v, idx = np.unique(np.round(p.v, 5), axis=0, return_inverse=True)
    idx = idx.ravel()
    a = idx[p.f].ravel()
    b = idx[np.roll(p.f, 1, axis=1)].ravel()
    n, ids = connected_components(
        csr_matrix((np.ones(len(a)), (a, b)), shape=(len(v), len(v))), directed=False
    )
    return ids[idx[p.f[:, 0]]], [v[ids == j] for j in range(n)]


def place(img, axes, original):
    w, h = np.linalg.norm(axes[:2], axis=1)
    # Shrink the footprint on short single-line labels. Try to preserve the
    # original left/right symmetry even when the print has very tight margins.
    alpha = np.asarray(Image.open(img).convert("RGBA"))[:, :, 3]
    clearance = distance_transform_edt(alpha < 25, sampling=(h / alpha.shape[0], w / alpha.shape[1]))
    radius = min(0.00625, h * 0.071, w * 0.026)
    records = []
    for col, row, depth in original:
        side = np.sign(col)
        vertical = np.sign(row) if abs(row) > 0.13 else 0.0
        aim = np.array(
            [
                side * min(0.5 * w - 0.009, max(0.5 * w - 0.022, abs(col) * w)),
                vertical * min(0.5 * h - 0.009, max(0.5 * h - 0.023, abs(row) * h)),
            ]
        )
        for r in [radius, 0.0042, 0.0031, 0.0024]:
            m = r + 0.0021
            x = (
                np.array([w * 0.5 - 0.013, w * 0.5 - 0.010, w * 0.5 - 0.019, w * 0.5 - m, w * 0.5 - 0.027])
                * side
            )
            ys = np.unique(
                [aim[1], -h * 0.5 + m, h * 0.5 - m, 0, -h * 0.5 + 0.012, h * 0.5 - 0.012]
                + list(np.linspace(-h * 0.5 + m, h * 0.5 - m, 31))
            )
            q = np.stack(np.meshgrid(x, ys), axis=-1).reshape(-1, 2)
            if vertical:
                q = q[q[:, 1] * vertical > 0]
            u, v = (q / np.array([w, -h]) + 0.5).T
            xi, yi = np.floor(u * alpha.shape[1]).astype(int), np.floor(v * alpha.shape[0]).astype(int)
            allowed = (
                (clearance[yi, xi] > r + 0.0036)
                & (np.abs(q[:, 0]) < w * 0.5 - r - 0.001)
                & (np.abs(q[:, 1]) < h * 0.5 - r - 0.001)
            )
            # Opposite corner pairs may sit very close in small exhibits.
            for other, rad in records:
                allowed &= np.linalg.norm(q - other * [w, h], axis=1) > r + rad + 0.005
            if allowed.any():
                cand = q[allowed]
                xy = cand[np.argmin(np.linalg.norm((cand - aim) * [1.2, 1.0], axis=1))]
                records.append((xy / [w, h], r))
                break
        else:
            # A panel with no unprinted margins uses a concealed fastener.
            records.append((aim / [w, h], 0))
    return records


def mount_hardware(s, src, p, zone, light):
    face_id, points = parts(p)
    center = np.array([v.mean(0) for v in points])
    keep = np.ones(len(points), bool)
    backup = s.group
    s.set(("11 江姐纪念展厅" if zone == 3 else "13 川大英烈事迹展厅") + "/独立字版")
    s.mat("展牌垫柱", "5a4032", rough=0.42, metal=0.55)
    s.mat("固定钉", "d0b079", rough=0.353, metal=0.81, emit=0.043)
    for rec, p0, axes in planes(src, zone):
        n = axes[2]
        local = (center - p0) @ np.linalg.inv(axes)
        w, h = np.linalg.norm(axes[:2], axis=1)
        match = np.flatnonzero(keep & (np.abs(local) < [0.5 + 0.007 / w, 0.5 + 0.007 / h, 0.083]).all(1))
        if not len(match):
            continue
        name = "字版 " + rec["id"]
        keep[match] = False
        positions = place(artwork(rec), axes, local[match])
        for i, (uv, radius) in zip(match, positions):
            base = p0 + uv @ axes[:2]
            depth = np.clip(-np.min((points[i] - p0) @ n), 0.012, 0.072)
            r = radius or 0.0042
            # Hidden post enters the backing, capped stud projects only 2 mm.
            s.rod(name, "展牌垫柱", base - depth * n, base - 0.00435 * n, r * 0.72, sides=7 if light else 10)
            if not radius:
                continue
            s.lathe(
                name,
                "固定钉",
                base,
                [(-0.00029, r * 0.93), (0.00162, r), (0.00212, r * 0.792)],
                sides=9 if light else 18,
                rot=normal_to(n),
            )
            if not light:
                basis = np.column_stack([unit(axes[0]), np.cross(n, unit(axes[0])), n]) @ rotZ(
                    (i * 1.453) % pi
                )
                s.boxes(name, "展牌垫柱", [base + n * 0.00217], (1.20 * r, 0.176 * r, 0.00015), rot=basis)
    s.set(backup)
    # The remaining pieces support photographs or glass outside the lettered
    # panels. Keep those original meshes in place.
    if keep.any():
        p.emit(s, "黄铜", "金属广告钉", sel=keep[face_id])
