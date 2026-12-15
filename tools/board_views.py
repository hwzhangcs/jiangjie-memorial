"""Find a comfortable, unobstructed reading position in the actual 3D model.
All p, normal and eye values are in the common Blender Z-up metre basis.
This process needs neither a browser nor the video footage.
"""

from pathlib import Path
import math, json, sys, struct
import numpy as np
from adjust_cameras import surfaces
from read_panels import label_index, people
from inscriptions import OATHS, PLAQUE_LINES

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/jiangjie-light.glb"
DATA = ROOT / "exhibits"
NAV = ROOT / "calibration"
VIEWS = json.loads((NAV / "shots.json").read_text())
nav = json.loads((NAV / "walk.json").read_text())
walk = np.zeros((nav["h"], nav["w"]), bool)
for y, row in enumerate(nav["rows"].split(";")):
    if row:
        for l, r in np.array(row.split(","), int).reshape(-1, 2):
            walk[y, l:r] = True


def inbounds(p):
    i = np.rint((p[:, 0] - nav["x"]) * nav["r"]).astype(int)
    j = np.rint((nav["y"] - p[:, 1]) * nav["r"]).astype(int)
    ok = (i >= 0) & (i < nav["w"]) & (j >= 0) & (j < nav["h"])
    ok[ok] = walk[j[ok], i[ok]]
    return ok


def exact_planes(items):
    # The published OBJ vertex normals are smoothed over bends in the wall,
    # sometimes by several degrees. Only the four mounted corners define the
    # real reading plane. Recover it after all offsets and fittings are done.
    import re

    with open(MODEL, "rb") as f:
        f.seek(12)
        n = struct.unpack("<I", f.read(4))[0]
        f.read(4)
        d = json.loads(f.read(n))
        f.read(8)
        binary = f.read()
    table = {b["id"]: b for b in items}
    for m in d["meshes"]:
        match = re.fullmatch(r"字版 ([JY]\d\d)", m["name"])
        if not match:
            continue
        r = table.pop(match.group(1))
        prim = next(p for p in m["primitives"] if "TEXCOORD_0" in p["attributes"])
        a = d["accessors"][prim["attributes"]["POSITION"]]
        b = d["bufferViews"][a["bufferView"]]
        assert a["count"] == 4
        v = np.frombuffer(binary, offset=b["byteOffset"], count=12, dtype="<f4").reshape(-1, 3)[
            :, [0, 2, 1]
        ] * [1, -1, 1]
        u, z = v[1] - v[0], v[3] - v[0]
        normal = np.cross(u, z)
        normal /= np.linalg.norm(normal)
        assert np.dot(normal, r["normal"]) > 0.9
        r.update(
            p=v.mean(0).round(6).tolist(),
            normal=normal.round(7).tolist(),
            size=np.linalg.norm([u, z], axis=1).round(6).tolist(),
            axes=np.stack([u, z]).round(7).tolist(),
        )
    assert not table
    return items


def outside():
    # Group names here are also used by the Three.js raycaster.
    data = [
        ("馆名", 27, "门楼题匾", "江姐纪念馆", "依原馆图稿提取五字轮廓和红色题款。"),
        (
            "革命英烈事迹陈列馆铭牌",
            25,
            "左侧照壁 · 陈列馆铭牌",
            "四川大学革命英烈事迹陈列馆",
            "沿用原馆铭牌字形。",
        ),
        (
            "原国立四川大学女生院旧址牌",
            26,
            "右侧照壁 · 女生院旧址",
            "".join(PLAQUE_LINES).strip(),
            "按原牌照录“李慧明”。英烈名录与四川大学校史资料采用“李惠明”，可按两种写法检索。",
        ),
        ("斜面碑铭", 28, "立像碑铭", "江竹筠烈士\n（1920—1949）", "题名、纪年与边饰按斜面安装。"),
        ("木门牌 · 江姐纪念展厅", 34, "展厅门牌", "江姐纪念展厅", "按原馆门框比例和木牌字样重刻。"),
        ("木门牌 · 江姐寝室", 35, "寝室门牌", "江姐寝室", "导览图沿用原馆房间名“女生寝室”。"),
        ("木门牌 · 川大英烈厅", 36, "英烈厅门牌", "川大英烈厅", "导览图沿用原馆房间名“川大英烈事迹展厅”。"),
        (
            "英烈馆柱牌 · 据正门题名补全",
            36,
            "英烈馆深色柱牌",
            "四川大学革命英烈事迹陈列馆",
            "推定复原。外景中可辨牌底“列馆”二字，上方受树木遮挡，按正门铭牌补全。",
        ),
        (
            "入团誓词",
            32,
            "红梅屏 · 入团誓词",
            "入团誓词\n" + "".join(OATHS["rutuan"][1]).strip(),
            "依据线上馆原牌文字及图案重制。",
        ),
        (
            "入党誓词",
            33,
            "红梅屏 · 入党誓词",
            "入党誓词\n" + "".join(OATHS["rudang"][1]).strip(),
            "依据线上馆原牌文字及图案重制。",
        ),
        (
            "道艺研发中心 · 竖匾",
            30,
            "月洞门 · 竖匾",
            "道藝研發中心\n四川大學中華文化研究院",
            "按外景可见主字与小款重排。小款采用规范字形。",
        ),
        (
            "成都培育基地 · 横牌",
            30,
            "月洞门 · 横牌",
            "中華優秀傳統文化傳承人培育工程\n成都培育基地",
            "弧排题名参考四川大学揭牌报道校读。上方小图案用梅花纹补绘。",
        ),
        (
            "抱柱联 · 朗抱與蘭言齊暢",
            29,
            "侧巷木廊 · 上联",
            "朗抱與蘭言齊暢",
            "合看相邻外景画面校读，金字沿柱面弯曲。下联为“虛懷及竹趣同清”。",
        ),
        (
            "抱柱联 · 虛懷及竹趣同清",
            29,
            "侧巷木廊 · 下联",
            "虛懷及竹趣同清",
            "合看相邻外景画面校读，金字沿柱面弯曲。上联为“朗抱與蘭言齊暢”。",
        ),
    ]
    src = people()
    with open(MODEL, "rb") as f:
        f.seek(12)
        n = struct.unpack("<I", f.read(4))[0]
        f.read(4)
        d = json.loads(f.read(n))
        f.read(8)
        binary = f.read()

    def geom(nd):
        for j in nd.get("children", []):
            yield from geom(d["nodes"][j])
        if "mesh" in nd:
            for p in d["meshes"][nd["mesh"]]["primitives"]:
                a = d["accessors"][p["attributes"]["POSITION"]]
                b = d["bufferViews"][a["bufferView"]]
                v = np.frombuffer(binary, offset=b["byteOffset"], count=3 * a["count"], dtype="<f4").reshape(
                    -1, 3
                )
                yield v[:, [0, 2, 1]] * [1, -1, 1]

    for i, (group, shot, title, body, note) in enumerate(data):
        idx = "K%02d" % (i + 1)
        candidates = [k for k in d["nodes"] if k["name"] == group and "children" in k]
        assert len(candidates) == 1, group
        v = np.vstack(list(geom(candidates[0])))
        # Project each sign on its oriented local basis. The two narrow
        # round column boards use the frontmost tangent of the cylinder.
        eye = np.array(VIEWS[shot - 1]["eye"])
        n = np.linalg.eigh(np.cov(v.T))[1][:, 0]
        if abs(n[2]) < 0.07:
            n[2] = 0
        if i in (4, 5, 6, 7):
            n = np.array([0.0, -1, 0])
        if i in (10, 11):
            n = np.array([1.0, 0, 0])
        if i >= 12:
            n = np.array([-1.0, 0, 0])
        if np.dot(eye - v.mean(0), n) < 0:
            n = -n
        n = n / np.linalg.norm(n)
        u = np.cross([0, 0, 1], n)
        u /= np.linalg.norm(u)
        axes = np.array([u, np.cross(n, u), n])
        pts = v @ axes.T
        center = (pts.min(0) + pts.max(0)) * 0.5
        center[2] = pts[:, 2].max() - 0.001
        p = center @ axes
        size = np.ptp(pts, axis=0)[:2]
        ids = [v for k, v in src.items() if k in body.replace("李慧明", "李惠明")]
        yield dict(
            id=idx,
            zone=0,
            title=title,
            body=body,
            note=note,
            p=p.round(5).tolist(),
            normal=n.round(6).tolist(),
            size=size.round(5).tolist(),
            shot=shot,
            group=group,
            profiles=ids,
            source="原馆图稿" if i < 7 or i in (8, 9) else "外景参照",
            state="实体重建",
        )


def solutions(scene, board):
    p = np.asarray(board["p"], float)
    n = np.asarray(board["normal"], float)
    n /= np.linalg.norm(n)
    w, h = board["size"]
    tangent = np.cross([0, 0, 1], n)
    tangent /= np.linalg.norm(tangent)
    up = np.cross(n, tangent)
    flat = np.cross(tangent, [0, 0, 1])
    outer = board["zone"] == 0
    axes = np.asarray(board.get("axes", [tangent * w, up * h]))
    pts = (
        p
        + np.array([[0, 0], [1, 1], [-1, 1], [1, -1], [-1, -1], [1, 0], [-1, 0], [0, 1], [0, -1]])
        @ axes
        * 0.477
    )
    target = max(w, h * 1.7)
    optimum = np.clip(target * 1.32, 0.84, 4.2)
    # At a normal head height, steep viewing angles make a caption unusually
    # difficult to read. Prefer a small change in height over a grazing angle.
    eye_height = 1.995 if not outer else VIEWS[board["shot"] - 1]["eye"][2]
    z = np.unique(
        np.round(
            [
                eye_height,
                np.clip(p[2], eye_height - 0.17, eye_height + 0.18),
                np.clip(p[2], eye_height - 0.29, eye_height + 0.29),
            ],
            3,
        )
    )
    r = np.arange(0.44, max(optimum * 1.6, 3.5), 0.067)
    d, a, b = np.meshgrid(
        r, np.radians([0, 3, -3, 6, -6, 10, -10, 15, -15, 20, -20, 26, -26, 34, -34, 43, -43]), z
    )
    q = p + flat * d.reshape(-1, 1) + tangent * (np.tan(a) * d).reshape(-1, 1)
    q[:, 2] = b.ravel()
    if outer:
        q = np.vstack([q, VIEWS[board["shot"] - 1]["eye"]])
    q = q[inbounds(q)]
    assert len(q) > 0, board
    v = p - q
    dist = np.linalg.norm(v, axis=1)
    v /= dist[:, None]
    dot = -v @ n
    score = (1 - dot) * 4.2 + abs(eye_height - q[:, 2]) * 0.49 + abs(np.log(dist / optimum)) * 0.66
    # Approximate the rectangle of all four corners for a landscape camera.
    rt = np.cross(v, [0, 0, 1])
    rt /= np.linalg.norm(rt, axis=1)[:, None]
    screen = np.stack([rt, np.cross(rt, v), v], axis=2)
    projections = (pts - q[:, None, :]) @ screen
    values = np.max(abs(projections[:, :, :2]) / np.maximum(0.02, projections[:, :, 2:]), axis=1) / 0.954
    h_fov = np.degrees(2 * np.arctan(np.max(values * [1.41, 2.65], axis=1)))
    score += np.maximum(0, h_fov - 77) * 0.043
    start = np.repeat(q, 9, axis=0).astype("f")
    end = np.tile(pts, (len(q), 1)).astype("f")
    length = np.linalg.norm(end - start, axis=1)
    t = scene.run(start, (end - start) / length[:, None], query="DISTANCE")
    gap = (length - t).reshape(-1, 9)
    visible = gap < (0.065 if outer else 0.011)
    score += 100 * (~visible[:, 0]) + 40 * (~visible).mean(1)
    j = np.argmin(score)
    board["eye"] = q[j].round(5).tolist()
    board["fov"] = round(float(np.clip(h_fov[j], 39, 105)), 1)
    return dict(
        id=board["id"],
        clear=int(visible[j].sum()),
        center=bool(visible[j, 0]),
        outside=bool(h_fov[j] > 105),
        maxBlockM=round(float(max(0, np.max(gap[j]))), 4),
        angle=round(float(np.degrees(np.arccos(np.clip(dot[j], -1, 1)))), 1),
        distance=round(float(dist[j]), 3),
        fov=board["fov"],
        eye=board["eye"],
    )


if __name__ == "__main__":
    items = exact_planes(label_index()) + list(outside())
    scene, mesh = surfaces(MODEL)
    results = []
    for r in items:
        review = solutions(scene, r)
        results.append(review)
        if r["zone"] == 0:
            print(r["id"], r["title"], r["p"], r["normal"], r["size"], review["eye"])
        if review["clear"] != 9 or review["outside"] or review["angle"] > 40:
            print("review", review)
    print(
        "centers",
        sum(a["center"] for a in results),
        "complete",
        sum(a["clear"] == 9 for a in results),
        "total",
        len(results),
    )
    (ROOT / "validation/panel-positions.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
    (DATA / "reading-index.json").write_text(json.dumps(items, ensure_ascii=False, indent=1))
