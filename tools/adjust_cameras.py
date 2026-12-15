"""Review camera positions using screen-space anchor correspondences.
The measured points on the right are projected from the earlier model to the
left-hand video frame. Units: pixels in each half of a two-panel comparison.
Use only the static architecture, scene exhibits and fixed type as landmarks.
"""

from pathlib import Path
import json, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modeling"))
from meshlib import *
from scipy.optimize import least_squares
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh
import cv2


def surfaces(file):
    with open(file, "rb") as f:
        f.seek(12)
        n = struct.unpack("<I", f.read(4))[0]
        f.read(4)
        d = json.loads(f.read(n))
        f.read(8)
        data = f.read()

    def array(i):
        a = d["accessors"][i]
        b = d["bufferViews"][a["bufferView"]]
        return np.frombuffer(
            data,
            offset=b["byteOffset"],
            dtype={5126: "f", 5123: "<u2", 5125: "<u4"}[a["componentType"]],
            count=b["byteLength"] // (2 if a["componentType"] == 5123 else 4),
        )

    verts = []
    faces = []
    start = 0
    for m in d["meshes"]:
        for p in m["primitives"]:
            mat = d["materials"][p["material"]]
            if mat.get("alphaMode", "OPAQUE") != "OPAQUE":
                continue
            v = array(p["attributes"]["POSITION"]).reshape(-1, 3)[:, [0, 2, 1]]
            v[:, 1] *= -1
            f = array(p["indices"]).reshape(-1, 3)
            verts.append(v)
            faces.append(start + f)
            start += len(v)
    scene = EmbreeScene()
    mesh = TriangleMesh(scene=scene, vertices=np.concatenate(verts), indices=np.concatenate(faces))
    return scene, mesh


def basis(yaw, tilt):
    a = np.radians(yaw)
    b = np.radians(tilt)
    return np.array(
        [
            [cos(a), -sin(a), 0],
            [sin(a) * sin(b), cos(a) * sin(b), -cos(b)],
            [sin(a) * cos(b), cos(a) * cos(b), sin(b)],
        ]
    )


def solve(source, pairs, w=680, h=402, initial=None, weight=0.77):
    xy = np.asarray(pairs)[:, :2]
    target = np.asarray(pairs)[:, 2:4]
    aim = np.array(source["p"] + [source["yaw"] + source["view"]])
    R = basis(aim[3], source["pitch"])
    c = np.array([w / 2 - 0.5, h / 2 - 0.5])
    focal = (w / 2) / np.tan(np.radians(49))
    rays = normalize(np.c_[xy - c, np.zeros(len(xy)) + focal] @ R)
    o = np.tile(aim[:3], (len(rays), 1)).astype("f")
    t = scene.run(o, rays, query="DISTANCE")
    verts = o + t[:, None] * rays

    def xy(p):
        u = (verts - p[:3]) @ basis(p[3], source["pitch"]).T
        return c + focal * u[:, :2] / u[:, 2:]

    def r(p):
        return np.r_[(xy(p) - target).ravel(), (p - aim) * np.array([33, 33, 42, 1.4]) * weight]

    fit = least_squares(r, aim if initial is None else initial, loss="soft_l1", f_scale=w * 0.021).x

    def err(p):
        return round(float(np.median(np.linalg.norm(xy(p) - target, axis=1))), 2)

    print(source["n"], len(rays), "err", err(aim), "->", err(fit), fit.round(4), "depth", t.round(1))
    return dict(
        world=verts.round(5).tolist(),
        pixel=target.tolist(),
        original=aim.tolist(),
        proposal=fit.round(5).tolist(),
        width=w,
        height=h,
        medianOld=err(aim),
        medianNew=err(fit),
    )


def evaluate():
    old = json.loads((WORK / "initialpositions.json").read_text())
    results = {}
    # Main gallery, corridor, screen inside arch and case edges
    results[3] = solve(
        old[2],
        [
            [66, 14, 77, 21],
            [203, 72, 195, 91],
            [206, 140, 199, 128],
            [58, 108, 75, 112],
            [94, 269, 80, 244],
            [172, 219, 175, 200],
            [210, 280, 213, 234],
            [162, 289, 173, 246],
            [289, 107, 336, 72],
            [295, 231, 343, 220],
            [292, 321, 339, 318],
            [393, 89, 517, 41],
            [394, 246, 516, 230],
            [393, 349, 514, 356],
            [409, 167, 532, 144],
            [411, 211, 532, 195],
            [282, 116, 328, 95],
            [55, 197, 42, 212],
            [11, 215, 2, 212],
        ],
        weight=0.68,
    )
    results[4] = solve(
        old[3],
        [
            [284, 148, 199, 123],
            [442, 147, 450, 122],
            [445, 252, 453, 320],
            [284, 252, 199, 320],
            [273, 331, 153, 340],
            [454, 330, 500, 340],
            [357, 95, 320, 87],
        ],
        weight=0.66,
    )
    results[5] = solve(
        old[4],
        [
            [163, 271, 191, 216],
            [345, 260, 380, 226],
            [351, 88, 390, 90],
            [274, 85, 289, 69],
            [350, 105, 376, 94],
            [263, 86, 271, 79],
            [208, 80, 202, 70],
            [159, 104, 173, 89],
            [144, 291, 185, 240],
            [337, 285, 381, 249],
            [165, 356, 192, 320],
            [354, 336, 350, 329],
            [162, 386, 180, 336],
            [356, 361, 352, 356],
            [142, 274, 171, 211],
        ],
        weight=0.88,
    )
    results[1] = solve(
        old[0],
        [
            [122, 155, 119, 145],
            [153, 172, 156, 168],
            [311, 155, 308, 152],
            [339, 168, 339, 169],
            [213, 109, 211, 113],
            [255, 117, 251, 126],
            [232, 61, 229, 73],
            [155, 77, 154, 86],
            [308, 76, 309, 86],
            [184, 198, 165, 207],
            [280, 198, 284, 208],
            [102, 239, 94, 228],
            [354, 236, 371, 231],
        ],
        470,
        278,
        weight=0.48,
    )
    results[6] = solve(
        old[5],
        [
            [104, 74, 97, 74],
            [165, 127, 163, 131],
            [182, 70, 181, 71],
            [300, 119, 298, 124],
            [192, 135, 185, 141],
            [135, 167, 139, 163],
            [217, 219, 227, 212],
            [314, 159, 315, 153],
            [311, 207, 310, 198],
            [393, 236, 367, 239],
            [409, 132, 388, 112],
            [396, 180, 384, 161],
            [78, 225, 84, 236],
        ],
        470,
        278,
    )
    results[8] = solve(
        old[7],
        [
            [74, 66, 77, 55],
            [301, 71, 308, 77],
            [74, 206, 79, 205],
            [303, 210, 304, 197],
            [130, 127, 132, 128],
            [220, 169, 229, 160],
            [204, 196, 213, 193],
            [326, 126, 330, 111],
            [333, 165, 337, 148],
            [377, 207, 389, 190],
            [302, 230, 309, 211],
            [66, 230, 82, 226],
        ],
        470,
        278,
        weight=0.39,
    )
    results[9] = solve(
        old[8],
        [
            [48, 124, 41, 105],
            [297, 126, 313, 115],
            [48, 211, 40, 204],
            [295, 207, 311, 197],
            [174, 208, 189, 208],
            [209, 156, 225, 147],
            [276, 153, 296, 143],
            [92, 193, 83, 178],
        ],
        470,
        278,
        weight=0.41,
    )
    return results


if __name__ == "__main__":
    scene, mesh = surfaces(OUTPUT / "jiangjie-light.glb")
    (WORK / "visestimate.json").write_text(json.dumps(evaluate(), ensure_ascii=False, indent=2))
