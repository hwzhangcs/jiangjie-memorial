"""Restore the Wavefront scenes and maps as relative, portable OBJ + MTL sets."""

import base64, gzip, re, os, shutil
from collections import Counter
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
src = root / "museum-assets/site/models"
names = ["", "01_martyrs-hall", "02_courtyard", "03_jiangjie-hall", "04_dormitory"]


def decoded(f):
    try:
        return f.read_text("utf-8-sig")
    except UnicodeError:
        return f.read_text("gb18030")


def parse(i):
    raw = gzip.decompress(base64.b64decode((src / f"scene_m{i}").read_bytes()))
    try:
        obj = raw.decode("utf8")
    except UnicodeError:
        obj = raw.decode("gb18030")
    mtl = decoded(src / f"mt{i}").replace("\\", "/")
    return obj, mtl


def meshstats(i, obj):
    groups = {}
    v = []
    f = 0
    for line in obj.splitlines():
        if line.startswith("v "):
            v.append([float(z) for z in line.split()[1:4]])
        if line.startswith("g "):
            g = line[2:].strip()
            groups[g] = {"f": 0, "vs": set(), "m": set()}
        if line.startswith("usemtl "):
            groups[g]["m"].add(line.split(" ", 1)[-1].strip())
        if line.startswith("f "):
            f += 1
            groups[g]["f"] += 1
            for a in line.split()[1:]:
                groups[g]["vs"].add(int(a.split("/")[0]) - 1)
    vs = np.array(v)
    print("GROUPS", i, len(groups), "V", len(vs), "F", f, vs.min(axis=0), vs.max(axis=0))
    for n, m in groups.items():
        if not m["vs"]:
            continue
        xyz = vs[list(m["vs"])]
        print(
            f"{n:<36} {m['f']:>6} ",
            " ".join("%5.0f:%5.0f" % t for t in zip(xyz.min(0), xyz.max(0))),
            ",".join(sorted(m["m"]))[:68],
        )


def unpack(i, link=True):
    obj, mtl = parse(i)
    name = names[i]
    folder = root / "source-models/OBJ" / name
    folder.mkdir(exist_ok=True, parents=True)
    obj = re.sub(r"(?m)^mtllib .+", "scene.mtl", obj.replace("\r", ""))
    (folder / "scene.obj").write_text(obj)

    def map_name(m):
        p = m.group(2).strip()
        srcpath = src / p
        assert re.fullmatch(r"m[1-4]/maps/[^/]+", p) and srcpath.resolve().is_relative_to(src)
        dst = folder / "maps" / srcpath.name
        if srcpath.is_file() and link:
            dst.parent.mkdir(exist_ok=True)
            if not dst.exists() or dst.read_bytes() != srcpath.read_bytes():
                shutil.copy2(srcpath, dst)
        return m.group(1) + "maps/" + srcpath.name

    normalized = re.sub(r"(?m)^([ \t]*map_\w+[ \t]+)([^\n]+)", map_name, mtl.replace("\r", ""))
    (folder / "scene.mtl").write_text(normalized)
    return obj


if __name__ == "__main__":
    import sys

    for i in (2, 3, 1, 4):
        meshstats(i, unpack(i, link="--geom" not in sys.argv))
