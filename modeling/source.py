"""Convert the supplied museum's four Wavefront scenes, preserving its material layers."""

from meshlib import *

sys.path.insert(0, str(ROOT / "tools"))
from unpack import names
from dataclasses import dataclass


@dataclass
class Piece:
    name: str
    mat: str
    v: np.ndarray
    f: np.ndarray
    n: np.ndarray
    uv: np.ndarray

    @property
    def bounds(self):
        return np.round(np.stack((self.v.min(0), self.v.max(0))).T, 3)

    def emit(self, s, m, name=None, shift=(0, 0, 0), sel=None, override=None):
        v = self.v if override is None else override
        f = self.f if sel is None else self.f[sel]
        if not len(f):
            return
        idx, f = np.unique(f.ravel(), return_inverse=True)
        s.geo(name or self.name, m, v[idx] + np.array(shift), f, self.n[idx], self.uv[idx])


def source(i):
    path = SRC / "OBJ" / names[i]
    store = {}
    for l in (path / "scene.mtl").read_text().splitlines():
        a = l.strip().split(None, 1)
        if len(a) != 2:
            continue
        k, t = a
        if k == "newmtl":
            mat = store[t] = {}
        elif k == "map_Kd":
            im = path / t
            assert im.is_file()
            mat["tex"] = im
        elif k == "Kd":
            mat["c"] = [float(x) for x in t.split()]
        elif k == "map_d":
            mat["alpha"] = t
        elif k == "d":
            mat["opacity"] = float(t)
    vv = []
    nn = []
    tt = []
    faces = collections.defaultdict(list)
    counts = collections.Counter()
    for line in (path / "scene.obj").read_text().splitlines():
        if line.startswith("v "):
            vv.append(line.split()[1:4])
        elif line.startswith("vt "):
            tt.append(line.split()[1:3])
        elif line.startswith("vn "):
            nn.append(line.split()[1:4])
        elif line.startswith("g "):
            g = line.split()[1]
            counts[g] += 1
            if counts[g] > 1:
                g = g + "_" + str(counts[g])
        elif line.startswith("usemtl "):
            matn = line.split()[1]
        elif line.startswith("f "):
            a = line.split()[1:]
            for j in range(1, len(a) - 1):
                faces[g, matn].extend([a[0], a[j], a[j + 1]])
    vv = orig(np.array(vv, dtype="f"))
    nn = orig(np.array(nn, dtype="f"), True)
    tt = np.array(tt, dtype="f")
    pieces = []
    for (g, mtl), fa in faces.items():
        table = {}
        f = np.fromiter((table.setdefault(z, len(table)) for z in fa), dtype=np.int32, count=len(fa)).reshape(
            -1, 3
        )
        vi, ti, ni = (np.array([z.split("/") for z in table], dtype=np.int32) - 1).T
        assert min(vi.min(), ti.min(), ni.min()) >= 0
        pieces.append(Piece(g, mtl, vv[vi], f, nn[ni], tt[ti]))
    return pieces, store


def mat_from(s, i, m, p, lit=False, boost=0):
    tex = m.get("tex")
    t = tex.stem if tex else p.mat
    opacity = m.get("opacity", 1)
    alpha = None
    if "alpha" in m:
        alpha = 0.40 if i == 2 else "BLEND" if "bolizhaozi" in t or "toumingban" in t else 0.32
    if "bolizhaozi" in t and lit:
        opacity = 0.21
    if p.mat == "toumingban" and not tex:
        opacity = 0.12
    if tex:
        c = "ffffff"
        if lit and "bolizhaozi" not in t:
            c = "fffdf9"
    else:
        c = m.get("c", [0.5, 0.5, 0.5])
    # Baked maps are already lit. The study receives mild diffuse shading in addition.
    emission = boost if lit and tex and alpha != "BLEND" else 0
    return s.mat(
        f"馆藏{i}·{p.mat}",
        c,
        tex,
        alpha=alpha,
        opacity=opacity,
        unlit=not lit,
        emit=emission,
        rough=0.85 if alpha != "BLEND" else 0.2,
    )


def original(i):
    pcs, mats = source(i)
    s = Scene(names[i][3:])
    s.set(names[i])
    for p in pcs:
        p.emit(s, mat_from(s, i, mats[p.mat], p))
    s.save(SRC / "GLB" / (names[i] + ".glb"))
    print("Bounds", i, len(pcs), sum(len(p.f) for p in pcs), "materials", len(mats))
    return pcs


if __name__ == "__main__":
    for i in [1, 2, 3, 4]:
        pcs = original(i)
        with (WORK / f"parts{i}.txt").open("w") as out:
            for p in pcs:
                print(p.name, p.mat, len(p.f), p.bounds.tolist(), file=out)
