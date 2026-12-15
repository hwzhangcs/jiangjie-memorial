"""Shared parametric solids. +Z up, courtyard entrance in the -Y direction."""

from meshlib import *
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection, box as rectangle, Point, LineString
from shapely import affinity
import mapbox_earcut as ear
from contextlib import contextmanager


@contextmanager
def local(s, c=(0, 0, 0), a=0, group=""):
    pos, rot, name = s.pos, s.R, s.group
    s.pos = pos + rot @ np.array(c, dtype="f")
    s.R = rot @ (rotZ(a) if np.isscalar(a) else np.array(a, dtype="f"))
    if group:
        s.group += "/" + group
    try:
        yield s
    finally:
        s.pos, s.R, s.group = pos, rot, name


def rotY(a):
    return np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]], dtype="f")


def polygons(p):
    if isinstance(p, Polygon):
        yield p
    elif isinstance(p, (MultiPolygon, GeometryCollection)):
        for q in p.geoms:
            yield from polygons(q)


def extrusion(s, name, m, poly, lo, hi, scale=1, tint=None, cap=True, wall=True):
    """Triangulated prism in XY. Supports openings and disconnected pieces."""
    if isinstance(poly, (list, np.ndarray)):
        poly = Polygon(poly)
    if not poly.is_valid:
        poly = poly.buffer(0)
    for g in polygons(poly):
        if g.area < 1.0e-8:
            continue
        rings = [np.array(r.coords[:-1], dtype="f") for r in [g.exterior, *g.interiors]]
        pts = np.concatenate(rings)
        faces = ear.triangulate_float32(pts, np.cumsum(list(map(len, rings))).astype("uint32")).reshape(-1, 3)
        if cap:
            s.geo(name, m, np.column_stack((pts, np.full(len(pts), hi))), faces, [0, 0, 1], pts / scale, tint)
            s.geo(
                name,
                m,
                np.column_stack((pts, np.full(len(pts), lo))),
                faces[:, ::-1],
                [0, 0, -1],
                pts / scale,
                tint,
            )
        if wall:
            for i, ring in enumerate(rings):
                if (i == 0) != (Polygon(ring).exterior.is_ccw):
                    ring = ring[::-1]
                b = np.roll(ring, -1, axis=0)
                st = np.r_[0, np.cumsum(np.linalg.norm(b - ring, axis=1))]
                sides = np.zeros((len(ring), 4, 3))
                sides[:, [0, 3], :2] = ring[:, None, :]
                sides[:, [1, 2], :2] = b[:, None, :]
                sides[:, :, 2] = [lo, lo, hi, hi]
                uv = np.zeros((len(ring), 4, 2))
                uv[:, [0, 3], 0] = st[:-1, None]
                uv[:, [1, 2], 0] = st[1:, None]
                uv[:, :, 1] = [lo, lo, hi, hi]
                s.quads(name, m, sides, uv / scale, tint=tint)


def facade(s, name, m, shape, y, t, scale=1, tint=None):
    with local(s, (0, y, 0), rotX(pi * 0.5)):
        extrusion(s, name, m, shape, -t / 2, t / 2, scale, tint)


def beam(s, name, mat, a, b, w, d=None, scale=1, tint=None):
    a, b = np.array(a), np.array(b)
    s.box(
        name,
        mat,
        (a + b) * 0.5,
        (w, d or w, np.linalg.norm(b - a)),
        rot=normal_to(b - a),
        scale=scale,
        tint=tint,
    )


def beams(s, name, mat, a, b, w, d=None, scale=1, tint=None):
    a, b = np.array(a).reshape(-1, 3), np.array(b).reshape(-1, 3)
    if not len(a):
        return
    dv = b - a
    z = normalize(dv)
    x = normalize(np.cross(np.where(abs(z[:, 2:]) < 0.99, [0, 0, 1], [0, 1, 0]), z))
    y = normalize(np.cross(z, x))
    size = np.broadcast_to([w, d or w, 1.0], a.shape).astype("f").copy()
    size[:, 2] = np.maximum(0.00001, np.linalg.norm(dv, axis=1))
    s.boxes(name, mat, (a + b) / 2, size, rot=np.stack((x, y, z), axis=-1), scale=scale, tint=tint)


def rods(s, name, mat, a, b, r, r2=None, sides=8, scale=1, tint=None, cap=False):
    a = np.asarray(a, dtype="f").reshape(-1, 3)
    b = np.asarray(b, dtype="f").reshape(-1, 3)
    if not len(a):
        return
    dv = b - a
    ln = np.maximum(1.0e-8, np.linalg.norm(dv, axis=1))
    r1 = np.broadcast_to(r, (len(a),))
    r2 = r1 if r2 is None else np.broadcast_to(r2, (len(a),))
    z = normalize(dv)
    x = normalize(np.cross(np.where(abs(z[:, 2:]) < 0.99, [0, 0, 1], [0, 1, 0]), z))
    y = np.cross(z, x)
    k = sides + 1
    angles = np.linspace(0, 2 * pi, k)
    u = x[:, None] * np.cos(angles)[None, :, None] + y[:, None] * np.sin(angles)[None, :, None]
    v = np.concatenate((a[:, None] + u * r1[:, None, None], b[:, None] + u * r2[:, None, None]), axis=1)
    n = np.tile(normalize(u + z[:, None] * ((r1 - r2) / ln)[:, None, None]), (1, 2, 1))
    uv = np.zeros((len(a), 2 * k, 2))
    uv[:, :, 0] = r1[:, None] * np.tile(angles, 2)[None] / scale
    uv[:, k:, 1] = ln[:, None] / scale
    f = grid_quads(2, k)[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    if cap:
        g = np.array([[0, i, i + 1] for i in range(1, sides - 1)])
        f = np.concatenate((f, g[:, ::-1], g + k))
    f = (f[None] + np.arange(len(a))[:, None, None] * 2 * k).reshape(-1, 3)
    if np.ndim(tint) == 2:
        tint = np.repeat(tint, 2 * k, axis=0)
    s.geo(name, mat, v, f, n, uv, tint)


def pipe(s, name, mat, points, radius, sides=10, scale=1, tint=None, cap=True):
    v = np.asarray(points)
    r = np.broadcast_to(radius, (len(v),))
    z = normalize(np.gradient(v, axis=0))
    x = [normal_to(z[0])[:, 0]]
    for k in z[1:]:
        x.append(unit(x[-1] - np.dot(k, x[-1]) * k))
    x = np.array(x)
    y = np.cross(z, x)
    arc = np.linspace(0, pi * 2, sides + 1)
    n = x[:, None, :] * np.cos(arc)[None, :, None] + y[:, None, :] * np.sin(arc)[None, :, None]
    w = v[:, None] + n * r[:, None, None]
    uv = (
        np.stack(
            np.meshgrid(arc * r.mean(), np.r_[0, np.cumsum(np.linalg.norm(np.diff(v, axis=0), axis=1))]),
            axis=-1,
        )
        / scale
    )
    f = grid_quads(len(v), sides + 1)[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    if cap:
        g = np.array([[0, k, k + 1] for k in range(1, sides - 1)])
        f = np.concatenate((f, g[:, ::-1], g + (sides + 1) * (len(v) - 1)))
    s.geo(name, mat, w, f, n, uv, tint)


def ball(s, name, mat, c, rad, rot=None, steps=16, rings=8, tint=None):
    u, v = np.meshgrid(np.linspace(0, pi * 2, steps + 1), np.linspace(-pi / 2, pi / 2, rings + 1))
    n = np.stack((np.cos(u) * np.cos(v), np.sin(u) * np.cos(v), np.sin(v)), axis=2)
    vtx = n * np.asarray(rad)
    n = normalize(n / np.asarray(rad))
    if rot is not None:
        vtx = vtx @ rot.T
        n = n @ rot.T
    f = grid_quads(rings + 1, steps + 1)[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    s.geo(name, mat, vtx + c, f, n, np.stack((u / (2 * pi), v / pi + 0.5), axis=-1), tint)


def frustum(s, name, m, c, w0, d0, w1, d1, h):
    a, b, c0, d = w0 / 2, d0 / 2, w1 / 2, d1 / 2
    vs = np.array(
        [[a, b, 0], [-a, b, 0], [-a, -b, 0], [a, -b, 0], [c0, d, h], [-c0, d, h], [-c0, -d, h], [c0, -d, h]]
    )
    s.quads(
        name,
        m,
        (vs + c)[[[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]],
    )


def frame(s, tag, mat, c, w, h, d, rail, scale=1):
    x, y, z = c
    s.boxes(tag, mat, [(x + (w - rail) * i / 2, y, z) for i in [-1, 1]], (rail, d, h), scale=scale)
    s.boxes(
        tag,
        mat,
        [(x, y, z + (h - rail) * i / 2) for i in [-1, 1]],
        (w - 2 * rail, d, rail),
        scale=scale,
        uvrot=True,
    )


def signboard(s, name, m, c, w, h, uv=None, flip=False):
    x, y, z = c
    s.quad(
        name,
        m,
        (x - w / 2, y, z - h / 2),
        (x + w / 2, y, z - h / 2),
        (x + w / 2, y, z + h / 2),
        (x - w / 2, y, z + h / 2),
        uv=uv,
        flip=flip,
    )


def torus(s, name, mat, c, r, d, steps=32, sides=7, rot=None):
    v, u = np.meshgrid(np.linspace(0, 2 * pi, sides + 1), np.linspace(0, 2 * pi, steps + 1), indexing="ij")
    a = np.stack((np.cos(u), np.sin(u), np.zeros_like(u)), axis=2)
    n = a * np.cos(v)[..., None]
    n[..., 2] = np.sin(v)
    p = a * r + n * d
    if rot is not None:
        p = p @ rot.T
        n = n @ rot.T
    f = grid_quads(sides + 1, steps + 1)[:, [0, 1, 2, 0, 2, 3]]
    s.geo(name, mat, p + c, f, n, np.stack((u * r, v * d), axis=-1))


def grid_bars(s, tag, mat, c, w, h, spacing=0.112, bar=0.021, angle=1):
    x, y, z = c
    a = []
    b = []
    for d in (-1, 1):
        for p in np.arange(-(w + h / angle) * 0.5 + spacing, (w + h / angle) * 0.5 - 0.01, spacing):
            i, j = max(-w * 0.5, p - h / angle * 0.5), min(w * 0.5, p + h / angle * 0.5)
            if j - i < 0.02:
                continue
            a.append([x + i, y + d * 0.003, z + d * (i - p) * angle])
            b.append([x + j, y + d * 0.003, z + d * (j - p) * angle])
    beams(s, tag, mat, a, b, bar * 1.48, bar)
