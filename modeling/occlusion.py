"""Short-range diffuse contact shadows for the web mesh, stored as RGB vertex colors.
Room lighting and the long outdoor shadows are handled separately in the viewer.
"""

import numpy as np
from meshlib import normalize
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh


def subdivide(v, f, n, uv, c):
    # Bisect only large surfaces so window trim, floor joints and other tiny
    # details stay compact. Interpolate the original atlas and color attributes.
    for level in range(11):
        pts = v[f]
        e = pts[:, 1:, :] - pts[:, :1, :]
        cut = np.flatnonzero(np.linalg.norm(np.cross(e[:, 0], e[:, 1]), axis=1) > 0.128)
        if not len(cut):
            break
        tri = f[cut]
        p = v[tri]
        longest = np.argmax(np.sum((p - np.roll(p, -1, axis=1)) ** 2, axis=-1), axis=1)
        a, b, d = np.take_along_axis(tri, (longest[:, None] + np.arange(3)[None, :]) % 3, axis=1).T
        ab, ids = np.unique(np.sort(np.stack([a, b], axis=1), axis=1), axis=0, return_inverse=True)
        m = ids.ravel() + len(v)

        def grow(z):
            return None if z is None else np.concatenate([z, z[ab].mean(1)])

        v, n, uv, c = map(grow, (v, n, uv, c))
        f[cut] = np.column_stack([a, m, d])
        f = np.concatenate([f, np.column_stack([m, b, d]).astype(np.int32)])
    return v, f, normalize(n), uv, c


def bake(s, rays=24):
    combined = []
    vsum = 0
    f0 = []
    selected = []
    for k in s.objects:
        group, name, m = k
        if group.startswith("12") or group.startswith("07") and "乔木枝干" not in group:
            continue
        mat = s.mats[m]
        if mat["alpha"] or mat["opacity"] < 1 or mat["emit"] > 0.3:
            continue
        v, f, n, uv, c = s.merge(s.objects[k])
        if not len(f):
            continue
        if not group.startswith(("06", "08", "07")) and mat["emit"] == 0 and not name.startswith("底座"):
            v, f, n, uv, c = subdivide(v, f, n, uv, c)
        s.objects[k] = [(v, f, n, uv, c)]
        combined.append(v)
        f0.append(f + vsum)
        vsum += len(v)
        if mat["emit"] == 0 or m in ["鎏金", "石雕", "展陈铜"]:
            selected.append(k)
    scene = EmbreeScene()
    mesh = TriangleMesh(scene=scene, vertices=np.concatenate(combined), indices=np.concatenate(f0))
    del combined, f0
    table = {}
    allv = []
    alln = []
    start = 0
    for k in selected:
        v, _, n, _, _ = s.objects[k][0]
        table[k] = slice(start, start + len(v))
        start += len(v)
        allv.append(v)
        alln.append(n)
    v = np.concatenate(allv)
    n = np.concatenate(alln)
    a = normalize(np.cross(n, np.where(abs(n[:, 2:]) < 0.84, [0, 0, 1], [1, 0, 0])))
    b = np.cross(n, a)
    p = v + n * 0.0065
    light = np.zeros(len(v), np.float32)
    print("Ambient occlusion", len(p), "samples ×", rays, "rays", flush=True)
    for i in range(rays):
        r = ((i + 0.5) / rays) ** 0.5
        t = i * 2.3999632297
        d = (r * np.cos(t)) * a + (r * np.sin(t)) * b + np.sqrt(1.0 - r * r) * n
        h = scene.run(p, np.ascontiguousarray(d, dtype="f"), query="DISTANCE")
        light += np.minimum(h / 0.39, 1.0) ** 0.53
    light = np.clip(0.338 + 0.715 * light / rays, 0.345, 1.0)
    for k in selected:
        v, f, n, uv, c = s.objects[k][0]
        shade = light[table[k]][:, None]
        if k[0].startswith("08"):
            shade = 0.37 + shade * 0.63
        if c is None:
            c = np.broadcast_to(shade, v.shape)
        else:
            c = shade * c
        s.objects[k] = [(v, f, n, uv, c)]
    print("Mean indirect attenuation", float(1 - light.mean()), flush=True)
