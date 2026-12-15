"""Rasterize standing-height obstacles from the web GLB. Grid coordinates are local;
the model is Z-up in this script, as in Blender and views.py. RLE rows for file://."""

from meshlib import *
import cv2
from paving import beds, RINGS
from views import getviews

G = 30
X = -20
Y = 26
W, H = 42 * G, 37 * G


def pixels(xy):
    p = np.asarray(xy).copy().astype("f")
    p[..., 0] = (p[..., 0] - X) * G
    p[..., 1] = (Y - p[..., 1]) * G
    return np.rint(p).astype(np.int32)


def polygons_from_glb(file):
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

    def visit(i, path=""):
        nd = d["nodes"][i]
        tag = path + "/" + nd["name"] if path else nd["name"]
        for c in nd.get("children", []):
            yield from visit(c, tag)
        if "mesh" not in nd:
            return
        if tag.startswith(("12", "05", "08")) or tag.startswith("07") and "树干" not in tag:
            return
        for p in d["meshes"][nd["mesh"]]["primitives"]:
            v = array(p["attributes"]["POSITION"]).reshape(-1, 3)[:, [0, 2, 1]]
            v[:, 1] *= -1
            f = array(p["indices"]).reshape(-1, 3)
            z = v[f, 2]
            bottom = 0.487 if "/读书会/" in tag else 0.548
            sel = (z.max(1) > bottom) & (z.min(1) < 2.228)
            if not np.any(sel):
                continue
            a = v[f[sel]]
            # Crosses filled at two waist/chest-level sections. A broad bottom
            # such as a plinth can obstruct motion without obstructing sight.
            yield tag, a

    for i in d["scenes"][0]["nodes"]:
        yield from visit(i)


def coverage(arr, tri):
    p = pixels(tri[:, :, :2])
    diameter = np.ptp(p, axis=1).min(1)
    cv2.polylines(arr, list(p), True, 255, 1)
    for u in p[diameter >= 3]:
        cv2.fillConvexPoly(arr, u, 255)


def rle(arr):
    rows = []
    for row in arr:
        changes = np.flatnonzero(np.diff(np.r_[0, row > 0, 0]))
        rows.append(",".join(map(str, changes)))
    return ";".join(rows)


def contours(im):
    paths = cv2.findContours(im, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]
    result = []
    for path in paths:
        if abs(cv2.contourArea(path)) < 5:
            continue
        p = cv2.approxPolyDP(path, 1.6, True)[:, 0, :]
        result.append("M" + " ".join("%d,%d" % (x, y) for x, y in p) + "Z")
    return "".join(result)


def main():
    wall = np.zeros((H, W), np.uint8)
    objects = wall.copy()
    ground = wall.copy()
    planters = wall.copy()
    eye = wall.copy()
    envelope = [
        (-4.212, -9.942),
        (4.19, -9.942),
        (4.19, -2.12),
        (11.77, -2.12),
        (11.77, 3.282),
        (15.651, 3.282),
        (15.651, 21.426),
        (12.568, 21.426),
        (12.56, 19.594),
        (3.53, 19.594),
        (3.53, 25.13),
        (-18.92, 25.13),
        (-18.92, 4.424),
        (-14.511, 4.425),
        (-14.511, 0.054),
        (-13.587, -1.481),
        (-11.78, -1.935),
        (-4.212, -1.911),
    ]
    cv2.fillPoly(ground, [pixels(envelope)], 255)
    for poly in beds():
        cv2.fillPoly(planters, [pixels(poly.exterior.coords)], 255)
    for x, y, r, h in RINGS:
        cv2.circle(planters, tuple(pixels([x, y])), int(G * r), 255, -1)
    for name, a in polygons_from_glb(OUTPUT / "jiangjie-light.glb"):
        architectural = name.startswith(("01", "02", "03", "04", "09")) or "粉墙" in name
        coverage(wall if architectural else objects, a)
        if name.startswith("13") or name.startswith("03"):
            select = (a[:, :, 2].min(1) < 2.0) & (a[:, :, 2].max(1) > 1.82)
            if np.any(select):
                coverage(eye, a[select])
    # Closed storage bays, the space behind the photo wall, low benches
    for rect in [
        (3.198, 10.619, 11.8, 16.428),
        (-3.965, 19.456, 3.467, 25.055),
        (-11.847, 11.855, -10.953, 16.251),
        (-0.589, 9.193, 0.618, 10.49),
    ]:
        x0, y0, x1, y1 = rect
        cv2.rectangle(objects, tuple(pixels([x0, y0])), tuple(pixels([x1, y1])), 255, -1)

    def dilate(im, n):
        return cv2.dilate(im, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1)))

    raw = ground & ~(dilate(wall | objects, 4) | dilate(planters, 1))
    count, labels = cv2.connectedComponents(raw, connectivity=4)
    walk = labels == labels[tuple(pixels([0, 5])[::-1])]
    dist = cv2.distanceTransform((~walk).astype(np.uint8), cv2.DIST_L2, 5)
    print("Walkable area", round(walk.sum() / G**2, 2), "sqm ; residual islands", count - 2)
    # Walkable grid, drawing outline and a thinner grid just for label occlusion
    data = dict(
        w=W,
        h=H,
        x=X,
        y=Y,
        r=G,
        rows=rle(walk),
        eye=rle(eye),
        wall=contours(wall),
        objects=contours(objects),
        garden=contours(planters),
        base=contours(ground),
    )
    path = ROOT / "calibration" / "walk.json"
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    visual = np.full((H, W, 3), 237, np.uint8)
    visual[ground > 0] = [200, 210, 220]
    visual[walk] = [248, 250, 253]
    visual[planters > 0] = [116, 151, 148]
    visual[wall > 0] = [52, 55, 59]
    visual[objects > 0] = [103, 115, 138]
    color = (68, 84, 163)
    for v in items:
        pos = v.get("eye", v.get("p"))
        num = v.get("id", v.get("n"))
        if pos[2] > 10:
            continue
        x, y = pixels(pos[:2])
        off = dist[y, x] / G
        if off > 0:
            print("Camera", num, v["title"], "offset", round(off, 2))
        cv2.circle(visual, (x, y), 10, color, -1, cv2.LINE_AA)
        cv2.putText(
            visual,
            str(num),
            (x - (8 if num > 9 else 4), y + 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.413,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
    (ROOT / "validation").mkdir(exist_ok=True)
    cv2.imwrite(str(ROOT / "validation/walk-connectivity.png"), visual)


if __name__ == "__main__":
    main()
