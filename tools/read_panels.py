"""Build the offline reading index, and set the smallest labels from live type.
Each entry is reviewed against the original panel, not taken from unverified OCR.
No video frames. Printed letters and vector originals stay separate in the archive.
"""

from pathlib import Path
import json, os, sys, collections
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "exhibits"
PRINT = DATA / "typeset-panels"
PRINT.mkdir(exist_ok=True)


def people():
    d = ROOT / "museum-assets/site/martyrDetail"
    src = sorted([p for p in d.iterdir() if p.name.isdigit()], key=lambda p: int(p.name))
    # Paths preserve the 67-name wall order, including a missing file 36.
    # The 66 records have their own compact identifiers in the JSON payload.
    records = [json.loads(p.read_text())["data"] for p in src]
    names = {v["name"]: int(v["id"]) for v in records}
    assert len(names) == 66 and set(names.values()) == set(range(1, 67))
    return names


def register(names):
    seq = list(names)
    assert seq[34] == "顾民元" and seq[35] == "马秀英"
    seq.insert(35, "江竹筠")
    rows = [seq[k : k + 6] for k in range(0, len(seq), 6)]
    assert len(rows) == 12 and seq[-1] == "詹振声"
    return rows


def label_index(complete=True):
    names = people()
    rows = register(names)
    trans = {}
    for line in (DATA / "transcriptions.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        code, title, *more = line.split("|")
        assert code not in trans and len(more) <= 2
        body = more[0].replace("\\n", "\n").strip() if more else title
        note = more[1] if len(more) > 1 else ""
        if body == "@名单":
            body = "（不完全统计）\n" + "\n".join("　".join(r) for r in rows)
            note = "依原墙面排列，共 67 人。原馆另附 66 份人物资料，江竹筠生平见江姐纪念展厅。"
        trans[code] = (title, body or title, note)
    result = []
    for a in json.loads((DATA / "panels.json").read_text()):
        k = a["id"]
        if k == "J90":
            continue
        if not complete and k not in trans:
            continue
        title, body, note = trans.pop(k)
        linked = [v for key, v in names.items() if key in body.replace("李慧明", "李惠明")]
        path = PRINT / (k + ".png")
        result.append(
            dict(
                id=k,
                zone=a["zone"],
                title=title,
                body=body,
                note=note,
                p=a["p"],
                normal=a["normal"],
                size=a["size"],
                pixels=a["pixels"],
                original="exhibits/original-panels/" + k + ".png",
                source=a["source"],
                state=a["state"],
                profiles=linked,
                typeset=path.exists(),
            )
        )
    if complete:
        assert len(result) == 157 and not trans
    print(
        "Panel count",
        len(result),
        "characters",
        sum(len(r["body"]) for r in result),
        "typeset",
        sum(r["typeset"] for r in result),
    )
    return result


def print_names():
    # 6 columns plus the final name. Layout from zi05, rendered at over three
    # times the source pixel dimensions. Never distribute a copy of a font.
    fonts = [Path(os.getenv("JIANGJIE_HEI_FONT", "/nonexistent"))]
    if sys.platform == "darwin":
        fonts.extend(
            Path("/System/Library/AssetsV2").glob(
                "com_apple_MobileAsset_Font*/*.asset/AssetData/PingFang.ttc"
            )
        )
    path = next((p for p in fonts if p.is_file()), None)
    if not path:
        raise ValueError("Set JIANGJIE_HEI_FONT to an available CJK sans-serif font")
    weight = int(os.getenv("JIANGJIE_HEI_INDEX", 7))
    cmap = TTFont(path, fontNumber=weight, lazy=True).getBestCmap()

    def face(sz):
        return ImageFont.truetype(str(path), sz, index=weight)

    def label(draw, at, text, size, ink="#fff4e2"):
        assert all(ord(k) in cmap for k in text)
        draw.text(at, text, font=face(size), fill=ink, anchor="mm")

    rows = register(people())
    art = Image.new("RGBA", (1520, 1520), (255, 255, 255, 0))
    d = ImageDraw.Draw(art)
    label(d, (760, 92), "川大英烈名录", 97, "#ffd575")
    label(d, (760, 221), "（不完全统计）", 55)
    for r, row in enumerate(rows):
        for c, name in enumerate(row):
            if len(name) == 2:
                name = "　".join(name)
            label(d, (141 + 246 * c, 392 + r * 95), name, 56)
    art.save(PRINT / "Y37.png", compress_level=8)
    # Three captions under three photographs. Native type is only 8–10 px tall.
    # Keep the spacing of the 3 columns; each line fits under its own picture.
    small = Image.new("RGBA", (1956, 156), (255, 255, 255, 0))
    d = ImageDraw.Draw(small)
    for x, entries in [
        (
            71,
            [
                "1947年初，全市大学生举行抗议美军暴行",
                "的示威游行。",
                "图为部分学生队伍准备从华西大学广场出发",
            ],
        ),
        (866, ["1949年冬，护校迎解放斗争中，", "女同学参加守校"]),
        (1563, ["四九学生请愿代表"]),
    ]:
        for j, st in enumerate(entries):
            d.text(
                (x, 78 + 42 * (j - (len(entries) - 1) / 2)), st, font=face(30), fill="#fff5e7", anchor="lm"
            )
    small.save(PRINT / "Y12.png", compress_level=8)


if __name__ == "__main__":
    if "--print" in sys.argv:
        print_names()
    entries = label_index("--partial" not in sys.argv)
    if "--partial" not in sys.argv:
        (DATA / "reading-index.json").write_text(json.dumps(entries, ensure_ascii=False, indent=1))
