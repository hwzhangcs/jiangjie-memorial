"""Little Z-up mesh builder. Coordinates are in metres, +Y is into the gateway.
Materials are authored in display RGB. Data in the GLB is linear Y-up, metres.
"""

from pathlib import Path
import io, struct, json, os, sys, math, re, hashlib, collections
import numpy as np
from math import sin, cos, pi, sqrt
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".work"
TEX = ROOT / "modeling" / "textures"
BASE = ROOT / "museum-assets" / "site" / "models"
SRC = ROOT / "source-models"
OUTPUT = ROOT / "models"


def normalize(v):
    v = np.asarray(v, dtype="f")
    return v / np.maximum(1e-12, np.linalg.norm(v, axis=-1, keepdims=True))


def linear(c):
    if isinstance(c, str):
        c = c.strip("#")
        return [
            round(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92, 6)
            for v in [int(c[i : i + 2], 16) / 255 for i in [0, 2, 4]]
        ]
    return [float(v) for v in c]


def rotZ(a):
    return np.array(((cos(a), -sin(a), 0), (sin(a), cos(a), 0), (0, 0, 1)), dtype="f")


def rotX(a):
    return np.array(((1, 0, 0), (0, cos(a), -sin(a)), (0, sin(a), cos(a))), dtype="f")


def unit(v):
    return np.asarray(v, dtype="f") / max(1.0e-10, np.linalg.norm(v))


def normal_to(v):
    z = unit(v)
    x = unit(np.cross((0, 0, 1) if abs(z[2]) < 0.99 else (0, 1, 0), z))
    y = np.cross(z, x)
    return np.column_stack((x, y, z))


def smooth_normals(v, f):
    a, b, c = v[f].transpose((1, 0, 2))
    n = np.cross(b - a, c - a)
    normals = np.zeros_like(v, dtype="f")
    for i in range(3):
        np.add.at(normals, f[:, i], n)
    return normalize(normals)


def tangents(v, f, n, uv):
    """Orthonormal tangent frame, including mirrored charts and edge cases at caps."""
    i, j, k = f.T
    x = v[j] - v[i]
    y = v[k] - v[i]
    a, b = (uv[j] - uv[i]).T
    c, d = (uv[k] - uv[i]).T
    det = a * d - b * c
    r = np.divide(1, det, out=np.zeros_like(det), where=np.abs(det) > 1.0e-10)
    dr = x * (d * r)[:, None] - y * (b * r)[:, None]
    ds = y * (a * r)[:, None] - x * (c * r)[:, None]
    t = np.zeros_like(v)
    q = np.zeros_like(v)
    for u in (i, j, k):
        np.add.at(t, u, dr)
        np.add.at(q, u, ds)
    t -= n * np.sum(t * n, axis=1)[:, None]
    s = np.linalg.norm(t, axis=1) < 0.0001
    t[s] = np.cross(n[s], np.where(abs(n[s, 2:]) < 0.85, [0, 0, 1], [0, 1, 0]))
    t = normalize(np.cross(np.cross(n, t), n))
    return np.column_stack((t, np.where((np.cross(n, t) * q).sum(1) < 0, -1.0, 1.0)))


def glxyz(p):
    return p[:, (0, 2, 1)] * np.array([1, 1, -1], dtype="f")


def orig(p, normal=False):
    a = np.asarray(p, dtype="f")
    b = a[..., [2, 0, 1]] * np.array([-1, -1, 1], dtype="f")
    if not normal:
        b = (b + np.array([-956.0, 2225.0, 182.0], dtype="f")) * 0.01
    return b


class Scene:
    def __init__(self, title="江姐纪念馆"):
        self.title = title
        self.objects = {}
        self.mats = {}
        self.group = "院落"
        self.pos = np.zeros(3, dtype="f")
        self.R = np.eye(3, dtype="f")

    def mat(
        self,
        name,
        c="ffffff",
        tex=None,
        rough=0.81,
        metal=0,
        opacity=1.0,
        alpha=None,
        emit=0,
        normal=None,
        normal_scale=0.5,
        unlit=False,
        double=True,
        arm=None,
    ):
        if name not in self.mats:
            self.mats[name] = dict(
                name=name,
                c=linear(c),
                tex=tex,
                rough=rough,
                metal=metal,
                opacity=opacity,
                alpha=alpha,
                emit=emit,
                normal=normal,
                normal_scale=normal_scale,
                unlit=unlit,
                double=double,
                arm=arm,
            )
        return name

    def set(self, group, pos=(0, 0, 0), a=0):
        self.group = group
        self.pos = np.array(pos, dtype="f")
        self.R = rotZ(a) if np.isscalar(a) else np.array(a, dtype="f")

    def reset(self):
        self.pos = np.zeros(3, dtype="f")
        self.R = np.eye(3, dtype="f")

    def geo(self, name, mat, v, f, n=None, uv=None, tint=None):
        if mat not in self.mats:
            raise KeyError(mat)
        v = np.asarray(v, dtype="f").reshape(-1, 3)
        f = np.asarray(f, dtype=np.int32).reshape(-1, 3)
        if not v.size or not f.size:
            return
        if n is None:
            n = smooth_normals(v, f)
        v = v @ self.R.T + self.pos
        n = np.broadcast_to(np.asarray(n, dtype="f").reshape(-1, 3), v.shape) @ self.R.T
        uv = None if uv is None else np.asarray(uv, dtype="f").reshape(-1, 2)
        if uv is not None and len(uv) != len(v):
            raise ValueError((name, len(v), len(uv)))
        if tint is not None:
            t = np.asarray(tint, dtype="f")
            if t.ndim == 1 and len(t) == len(v) and len(v) != 3:
                t = t[:, None]
            tint = np.broadcast_to(t, v.shape)
        self.objects.setdefault((self.group, name, mat), []).append((v, f, n, uv, tint))

    def quads(self, name, mat, v, uv=None, n=None, tint=None, flip=False):
        vs = np.asarray(v, dtype="f").reshape(-1, 4, 3)
        if n is None:
            n = normalize(np.cross(vs[:, 1] - vs[:, 0], vs[:, 3] - vs[:, 0]))
            n = np.repeat(n, 4, axis=0)
        if uv is None:
            uv = np.tile([[0, 0], [1, 0], [1, 1], [0, 1]], (len(vs), 1))
        if np.ndim(tint) == 2 and len(tint) == len(vs):
            tint = np.repeat(tint, 4, axis=0)
        f = (np.array([[0, 1, 2, 0, 2, 3]]) + 4 * np.arange(len(vs))[:, None]).reshape(-1, 3)
        if flip:
            n = -np.asarray(n)
            f = f[:, ::-1]
        self.geo(name, mat, vs, f, n, uv, tint)

    def quad(self, name, mat, a, b, c, d, **kw):
        self.quads(name, mat, [a, b, c, d], **kw)

    def boxes(self, name, mat, centers, sizes, rot=None, tint=None, scale=1, offset=None, uvrot=False):
        centers = np.asarray(centers, dtype="f").reshape(-1, 3)
        if not centers.size:
            return
        sizes = np.broadcast_to(np.asarray(sizes, dtype="f"), centers.shape)
        if (sizes <= 0).any():
            raise ValueError((name, sizes.min(axis=0)))
        vs = BOX[None, :, :, :] * sizes[:, None, None, :]
        if rot is not None:
            r = np.asarray(rot, dtype="f")
            vs = np.einsum("...ij,...abj->...abi", r, vs, optimize=True)
        xy = np.broadcast_to(
            np.array([[[0, 0], [1, 0], [1, 1], [0, 1]]], dtype="f"), (len(vs), 6, 4, 2)
        ).copy()
        face = sizes[:, [[0, 2], [1, 2], [0, 2], [1, 2], [0, 1], [0, 1]]]
        xy *= face[:, :, None, :] / scale
        if uvrot:
            xy = xy[..., ::-1]
        if offset is not None:
            xy += np.asarray(offset, dtype="f").reshape(-1, 1, 1, 2)
        if tint is not None:
            if np.ndim(tint) > 1 or (np.ndim(tint) == 1 and len(tint) == len(vs) and len(vs) != 3):
                tint = np.repeat(np.asarray(tint).reshape(len(vs), -1), 6, axis=0)
        self.quads(name, mat, vs + centers[:, None, None, :], uv=xy, tint=tint)

    def box(self, name, mat, c, size, **kw):
        self.boxes(name, mat, c, size, **kw)

    def rod(self, name, mat, a, b, r1, r2=None, sides=12, **kw):
        a = np.array(a)
        b = np.array(b)
        self.lathe(
            name,
            mat,
            a,
            [(0, r1), (np.linalg.norm(b - a), r1 if r2 is None else r2)],
            sides,
            rot=normal_to(b - a),
            **kw,
        )

    def lathe(self, name, mat, center, profile, sides=24, rot=None, tint=None, cap=True, scale=1.0):
        pts = np.array(profile, dtype="f")
        ang = np.linspace(0, pi * 2, sides + 1)
        z, rad = pts.T
        st = np.stack([np.cos(ang), np.sin(ang), np.zeros_like(ang)], axis=1).astype("f")
        v = rad[:, None, None] * st[None, :, :]
        v[..., 2] = z[:, None]
        dz, dr = np.gradient(z), np.gradient(rad)
        n = dz[:, None, None] * st[None, :, :]
        n[..., 2] = -dr[:, None]
        n = normalize(n)
        if rot is not None:
            v = v @ rot.T
            n = n @ rot.T
        uv = np.stack(np.meshgrid(ang * rad.max(), z), -1) / scale
        q = grid_quads(len(profile), sides + 1)
        f = q[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
        self.geo(name, mat, v + center, f, n, uv, tint)
        if cap:
            for j, sg in [(0, -1), (-1, 1)]:
                if rad[j] < 1.0e-6:
                    continue
                loc = np.array([0, 0, sg])
                if rot is not None:
                    loc = rot @ loc
                fs = np.array([[0, k, k + 1] for k in range(1, sides - 1)])[:, ::sg]
                self.geo(
                    name, mat, v[j, :sides] + center, fs, loc, (st[:sides, :2] * rad[j] / scale + 0.5), tint
                )

    def surface(self, name, mat, v, uv=None, tint=None, flip=False, smooth=True):
        v = np.asarray(v, dtype="f")
        h, w, _ = v.shape
        if uv is None:
            uv = np.stack(np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)), axis=-1)
        q = grid_quads(h, w)
        if flip:
            q = q[:, ::-1]
        if smooth:
            self.geo(name, mat, v, q[:, [0, 1, 2, 0, 2, 3]], uv=uv, tint=tint)
        else:
            self.quads(name, mat, v.reshape(-1, 3)[q], np.asarray(uv).reshape(-1, 2)[q], tint=tint)

    def merge(self, parts):
        verts, faces, norms, uvs, colors = zip(*parts)
        v = np.concatenate(verts)
        n = normalize(np.concatenate(norms))
        missing = np.linalg.norm(n, axis=1) < 0.5
        if np.any(missing):
            n[missing] = [0, 0, 1]
        uv = (
            None
            if all(a is None for a in uvs)
            else np.concatenate(
                [np.zeros((len(b), 2), dtype="f") if a is None else a for a, b in zip(uvs, verts)]
            )
        )
        co = (
            None
            if all(a is None for a in colors)
            else np.concatenate([np.ones_like(b) if a is None else a for a, b in zip(colors, verts)])
        )
        starts = np.cumsum([0] + [len(a) for a in verts[:-1]])
        f = np.concatenate([t + int(k) for t, k in zip(faces, starts)])
        assert int(f.min()) >= 0 and int(f.max()) < len(v)
        vv = v[f]
        good = np.sum(np.cross(vv[:, 1] - vv[:, 0], vv[:, 2] - vv[:, 0]) ** 2, axis=1) > 1.0e-23
        f = f[good]
        return v, f, n, uv, co

    def save(self, file, compact=False):
        export = GLB(self, compact)
        return export.save(Path(file))


BOX = (
    np.array(
        [
            [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1]],
            [[1, -1, -1], [1, 1, -1], [1, 1, 1], [1, -1, 1]],
            [[1, 1, -1], [-1, 1, -1], [-1, 1, 1], [1, 1, 1]],
            [[-1, 1, -1], [-1, -1, -1], [-1, -1, 1], [-1, 1, 1]],
            [[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]],
            [[-1, 1, -1], [1, 1, -1], [1, -1, -1], [-1, -1, -1]],
        ],
        dtype="f",
    )
    * 0.5
)


def grid_quads(h, w):
    ids = (np.arange(h - 1)[:, None] * w + np.arange(w - 1)[None, :]).reshape(-1, 1)
    return ids + np.array([0, 1, w + 1, w])


class GLB:
    def __init__(self, scene, compact):
        self.scene = scene
        self.compact = compact
        self.bin = bytearray()
        self.images = {}
        self.materials = {}
        self.nodes = {}
        self.objects = {}
        self.d = dict(
            asset=dict(
                version="2.0",
                generator="Jiangjie • local architectural study",
                copyright="Source exhibits & original geometry: Sichuan University virtual memorial. See accompanying provenance.",
            ),
            scene=0,
            scenes=[dict(name=scene.title, nodes=[])],
            nodes=[],
            meshes=[],
            materials=[],
            buffers=[],
            bufferViews=[],
            accessors=[],
            textures=[],
            images=[],
        )
        self.vsum = 0
        self.fsum = 0

    def view(self, raw, kind=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        item = dict(buffer=0, byteOffset=len(self.bin), byteLength=len(raw))
        if kind is not None:
            item["target"] = kind
        idx = len(self.d["bufferViews"])
        self.d["bufferViews"].append(item)
        self.bin.extend(raw)
        return idx

    def acc(self, data, what, xyz=False, idx=False, color=False):
        if idx:
            data = data.ravel().astype("<u2" if data.max() < 65536 else "<u4")
            fmt = 5123 if data.itemsize == 2 else 5125
        elif color:
            fmt = 5121
            data = np.uint8(np.clip(data * 255 + 0.5, 0, 255))
        else:
            data = data.astype("<f4")
            if not np.isfinite(data).all():
                raise ValueError("Non-finite coordinates")
            fmt = 5126
        offset = self.view(data.tobytes(), 34963 if idx else 34962)
        a = dict(bufferView=offset, componentType=fmt, type=what, count=len(data))
        if xyz:
            a.update(min=data.min(0).tolist(), max=data.max(0).tolist())
        if color:
            a["normalized"] = True
        i = len(self.d["accessors"])
        self.d["accessors"].append(a)
        return i

    def image(self, path):
        p = Path(path)
        key = p.resolve()
        if key not in self.images:
            raw = p.read_bytes()
            if (
                self.compact
                and p.parent.name not in ("panel-atlases", "relief-inscriptions")
                and p.suffix.lower() in (".jpg", ".png", ".jpeg")
            ):
                with Image.open(p) as im:
                    istext = any(
                        s in p.name
                        for s in (
                            "hongzi",
                            "zi0",
                            "Text",
                            "字",
                            "zhongtaizi",
                            "ziti",
                            "qianghua",
                            "石刻",
                            "polySurface3",
                            "yinglie",
                            "立像",
                            "山墙",
                            "gable-scene",
                            "relief-",
                            "east-wall-relief",
                            "hongqiang",
                        )
                    ) or p.parent.name in ["martyrs-hall", "interior", "lettering"]
                    edge = 1536 if istext else 1024
                    if self.compact == "web" and not istext:
                        edge = 768
                    if im.width > edge or im.height > edge:
                        im.thumbnail((edge, edge), Image.Resampling.LANCZOS)
                    buf = io.BytesIO()
                    if "A" in im.getbands():
                        if im.getextrema()[-1] == (255, 255):
                            im = im.convert("RGB")
                        elif "zi" in p.name and "zhuzi" not in p.name:
                            im = im.convert("RGBA")
                    if "A" in im.getbands():
                        im.save(buf, format="PNG", compress_level=5)
                    else:
                        im.convert("RGB").save(
                            buf, format="JPEG", quality=92 if istext else 89, optimize=True
                        )
                    if len(buf.getvalue()) < len(raw):
                        raw = buf.getvalue()
            mime = "image/png" if raw[:4] == b"\x89PNG" else "image/jpeg" if raw[:2] == b"\xff\xd8" else None
            if not mime:
                raise ValueError(("Bad image type", path))
            if mime == "image/png":
                # Omit ancillary authoring chunks in glTF. Preserve original image samples.
                chunks = [raw[:8]]
                i = 8
                while i < len(raw) - 8:
                    j = i + 12 + int.from_bytes(raw[i : i + 4], "big")
                    if raw[i + 4 : i + 8] in (b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS"):
                        chunks.append(raw[i:j])
                    i = j
                raw = b"".join(chunks)
            n = len(self.images)
            view = self.view(raw)
            self.d["images"].append(dict(name=p.stem, mimeType=mime, bufferView=view))
            self.d["textures"].append(dict(source=n))
            self.images[key] = n
        return dict(index=self.images[key])

    def material(self, key):
        if key in self.materials:
            return self.materials[key]
        m = self.scene.mats[key]
        pbr = dict(
            baseColorFactor=m["c"] + [float(m["opacity"])],
            metallicFactor=m["metal"],
            roughnessFactor=m["rough"],
        )
        mat = dict(name=key, pbrMetallicRoughness=pbr, doubleSided=m["double"])
        if m["tex"]:
            pbr["baseColorTexture"] = self.image(m["tex"])
        if m["normal"] and self.compact != "web":
            mat["normalTexture"] = {**self.image(m["normal"]), "scale": m["normal_scale"]}
        if m["arm"]:
            pbr["metallicRoughnessTexture"] = self.image(m["arm"])
        if m["alpha"] == "BLEND" or m["opacity"] < 1:
            mat["alphaMode"] = "BLEND"
        elif isinstance(m["alpha"], (float, int)):
            mat.update(alphaMode="MASK", alphaCutoff=m["alpha"])
        if m["emit"]:
            mat["emissiveFactor"] = [min(1, x * m["emit"]) for x in m["c"]]
            if m["tex"]:
                mat["emissiveTexture"] = self.image(m["tex"])
            if m["emit"] > 1:
                mat["emissiveFactor"] = m["c"]
                mat["extensions"] = {"KHR_materials_emissive_strength": dict(emissiveStrength=m["emit"])}
        if m["unlit"]:
            mat["extensions"] = {"KHR_materials_unlit": {}}
        for k in mat.get("extensions", {}):
            if k not in self.d.setdefault("extensionsUsed", []):
                self.d["extensionsUsed"].append(k)
        idx = len(self.materials)
        self.materials[key] = idx
        self.d["materials"].append(mat)
        return idx

    def node(self, path):
        if path in self.nodes:
            return self.nodes[path]
        parent = None if "/" not in path else self.node(path.rsplit("/", 1)[0])
        node = dict(name=path.rsplit("/", 1)[-1])
        idx = len(self.d["nodes"])
        self.d["nodes"].append(node)
        self.nodes[path] = idx
        if parent is None:
            self.d["scenes"][0]["nodes"].append(idx)
        else:
            self.d["nodes"][parent].setdefault("children", []).append(idx)
        return idx

    def save(self, file):
        for (section, name, matname), parts in self.scene.objects.items():
            v, f, n, uv, co = self.scene.merge(parts)
            if len(f) == 0:
                continue
            attr = dict(POSITION=self.acc(glxyz(v), "VEC3", xyz=True), NORMAL=self.acc(glxyz(n), "VEC3"))
            if uv is not None and any(self.scene.mats[matname][k] for k in ("tex", "normal", "arm")):
                uv = uv.copy()
                uv[:, 1] = 1 - uv[:, 1]
                attr["TEXCOORD_0"] = self.acc(uv, "VEC2")
                if self.scene.mats[matname]["normal"] and self.compact != "web":
                    attr["TANGENT"] = self.acc(tangents(glxyz(v), f, glxyz(n), uv), "VEC4")
            if co is not None:
                attr["COLOR_0"] = self.acc(np.column_stack((co, np.ones(len(co)))), "VEC4", color=True)
            prim = dict(
                attributes=attr, indices=self.acc(f, "SCALAR", idx=True), material=self.material(matname)
            )
            path = section + "/" + name
            if path not in self.objects:
                self.objects[path] = len(self.d["meshes"])
                self.d["meshes"].append(dict(name=name, primitives=[]))
                self.d["nodes"][self.node(path)]["mesh"] = self.objects[path]
            self.d["meshes"][self.objects[path]]["primitives"].append(prim)
            self.fsum += len(f)
            self.vsum += len(v)
        for k in ("textures", "images"):
            if not self.d[k]:
                del self.d[k]
        self.d["buffers"] = [dict(byteLength=len(self.bin))]
        while len(self.bin) % 4:
            self.bin.append(0)
        js = json.dumps(self.d, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf8")
        js += b" " * (-len(js) % 4)
        file.parent.mkdir(exist_ok=True, parents=True)
        with file.open("wb") as fp:
            fp.write(struct.pack("<4s4I", b"glTF", 2, 28 + len(js) + len(self.bin), len(js), 0x4E4F534A))
            fp.write(js)
            fp.write(struct.pack("<II", len(self.bin), 0x004E4942))
            fp.write(self.bin)
        print(
            file.name,
            len(self.objects),
            "objects",
            self.fsum,
            "triangles",
            len(self.images),
            "textures",
            round(file.stat().st_size / 1e6, 1),
            "MB",
            flush=True,
        )
        return self.d
