"""Separate the museum's atlas lettering by UV island and orient it to the wall.
Lossless native pixel crops whenever the island is axis aligned. No video input.
"""

from pathlib import Path
import sys, json, math

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modeling"))
from source import *
from PIL import ImageOps
import cv2

cv2.setNumThreads(3)
data = ROOT / "exhibits"
output = data / "original-panels"
output.mkdir(exist_ok=True, parents=True)
tmp = WORK / "glyphs"
tmp.mkdir(exist_ok=True, parents=True)


def sort_corners(p, tri):
    idx = np.unique(tri.ravel())
    assert len(idx) == 4
    v = p.v[idx]
    n = unit(p.n[idx].mean(0))
    u = unit(np.cross([0, 0, 1], n))
    up = unit(np.cross(n, u))
    center = v.mean(0)
    x = (v - center) @ u
    z = (v - center) @ up
    order = np.argsort((z < 0) * 2 + (x > 0))
    assert len(set(((z < 0) * 2 + (x > 0)).tolist())) == 4
    ids = idx[order]
    t = p.uv[ids].copy().astype(float)
    t[:, 0] -= np.floor(t[:, 0].mean())
    t[:, 1] -= np.floor(t[:, 1].mean())
    return center, n, np.array([np.ptp(x), np.ptp(z)]), t


def recover(im, uv):
    w, h = im.size
    coords = uv * np.array([w, -h]) + [0, h]
    xdir = coords[1] - coords[0]
    ydir = coords[2] - coords[0]
    rot = abs(xdir[1]) > abs(xdir[0])
    tl = coords.min(0).round().astype(int).clip([0, 0], [w - 1, h - 1])
    br = coords.max(0).round().astype(int).clip([1, 1], [w, h])
    ww, hh = np.maximum([4, 4], np.rint([np.linalg.norm(xdir), np.linalg.norm(ydir)]).astype(int))
    r = im.crop((*tl, *br))
    if rot:
        r = r.transpose(Image.Transpose.TRANSPOSE)
    if xdir[int(rot)] < 0:
        r = ImageOps.mirror(r)
    if ydir[1 - int(rot)] < 0:
        r = ImageOps.flip(r)
    if max(abs(xdir[1 - int(rot)]), abs(ydir[int(rot)])) < 4:
        return r
    rt = cv2.getPerspectiveTransform(np.float32(coords), np.float32([[0, 0], [ww, 0], [0, hh], [ww, hh]]))
    return Image.fromarray(
        cv2.warpPerspective(np.asarray(im), rt, (ww, hh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
    )


def build():
    panels = []
    for i, key in [(3, "J"), (1, "Y")]:
        pcs, mats = source(i)
        for p in pcs:
            tex = mats[p.mat].get("tex")
            if not tex or not tex.stem.startswith(("hongzi", "zi0")):
                continue
            im = Image.open(tex).convert("RGBA")
            for k, tri in enumerate(p.f.reshape(-1, 2, 3)):
                center, n, sz, uv = sort_corners(p, tri)
                digit = sum(b["zone"] == i for b in panels) + 1
                code = key + f"{digit:02d}"
                old = uv.copy()
                # In hongzi01 the first row of labels drifts down relative to
                # its UVs. Use the actual ink boundaries in the archived PNG.
                if code == "J01":
                    uv[[0, 2], 1] = 1 - 685 / 1024
                    uv[[1, 3], 1] = 1 - 22 / 1024
                elif code in ["J03", "J04", "J05", "J08"]:
                    top, bottom = {
                        "J03": (886, 961),
                        "J04": (974, 1024),
                        "J05": (784, 875),
                        "J08": (692, 757),
                    }[code]
                    uv[:2, 1] = 1 - top / 1024
                    uv[2:, 1] = 1 - bottom / 1024
                crop = recover(im, uv)
                if code == "J04":
                    crop = ImageOps.expand(crop, (0, 0, 0, 24))
                # Store native samples with their own alpha, no JPEG quantisation.
                native = crop.convert("RGBA")
                native.save(output / (code + ".png"), compress_level=8)
                alpha = np.asarray(native.getchannel("A"))
                # Temporary black on white rendition for the offline text reader
                gray = 255 - alpha
                cv2.imwrite(
                    str(tmp / (code + ".png")),
                    cv2.copyMakeBorder(
                        cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC),
                        40,
                        40,
                        40,
                        40,
                        cv2.BORDER_CONSTANT,
                        value=255,
                    ),
                )
                rec = dict(
                    id=code,
                    zone=i,
                    source=tex.name,
                    part=p.name,
                    uv=uv.round(6).tolist(),
                    pair=k,
                    state="原馆越界拼片，仅存档"
                    if code == "J90"
                    else "修正裁切"
                    if not np.array_equal(uv, old)
                    else "原始范围",
                    sourceUV=p.uv[sort_index(p, tri)].astype(float).round(6).tolist(),
                    p=np.asarray(center).astype(float).round(5).tolist(),
                    normal=n.astype(float).round(5).tolist(),
                    size=sz.astype(float).round(5).tolist(),
                    pixels=native.size,
                    fill=round(float((alpha > 51).mean()), 4),
                    original=str(tex.relative_to(ROOT)),
                )
                panels.append(rec)
    (data / "panels.json").write_text(json.dumps(panels, ensure_ascii=False, indent=1))
    print(
        len(panels),
        "boards",
        len(set(a["source"] for a in panels)),
        "atlases",
        sum(a["zone"] == 3 for a in panels),
        "main",
    )
    print(
        "Alpha extremes",
        sorted([(a["fill"], a["id"]) for a in panels])[:5],
        max((a["fill"], a["id"]) for a in panels),
    )


def sort_index(p, tri):
    ids = np.unique(tri)
    v = p.v[ids]
    n = unit(p.n[ids].mean(0))
    right = unit(np.cross([0, 0, 1], n))
    local = v - v.mean(0)
    return ids[np.argsort(((local @ np.cross(n, right)) < 0) * 2 + ((local @ right) > 0))]


if __name__ == "__main__":
    build()
