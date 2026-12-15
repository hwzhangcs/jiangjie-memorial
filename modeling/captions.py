"""Re-mount the actual exhibition labels. All inputs are museum artwork.
The online OBJ's disconnected faces preserve the position, but not necessarily
the legible margins. Panel artwork and verified UV corrections are independent
of the old geometry, allowing one caption to be revised at a time.
"""

from meshlib import *
from functools import lru_cache

DATA = ROOT / "exhibits"
OUT = TEX / "panel-atlases"
MARGIN = 6
EDGE = 2048


def data():
    return [a for a in json.loads((DATA / "panels.json").read_text()) if a["id"] != "J90"]


def artwork(rec):
    new = DATA / "typeset-panels" / (rec["id"] + ".png")
    return new if new.exists() else DATA / "original-panels" / (rec["id"] + ".png")


def pack():
    OUT.mkdir(exist_ok=True, parents=True)
    sheets = []
    result = {}
    # First fit, longest line height first. No scaling, no resampling. Borders
    # are replicated for the anisotropic sampler at high view angles.
    records = data()

    def dim(a):
        with Image.open(artwork(a)) as im:
            return im.size

    for rec in sorted(records, key=lambda a: dim(a)[::-1], reverse=True):
        code = rec["id"]
        im = Image.open(artwork(rec)).convert("RGBA")
        w, h = im.size
        tile = Image.new("RGB", im.size, "#78402e" if rec["zone"] == 3 else "#754333")
        tile.paste(im.convert("RGB"), mask=im.getchannel("A"))
        g = MARGIN
        ww = w + 2 * g
        hh = h + 2 * g
        assert ww <= EDGE and hh <= EDGE
        # Choose the best matching shelf, then open a new one.
        slots = [
            (d - hh, EDGE - x - ww, i, j)
            for i, (_, rows) in enumerate(sheets)
            for j, (x, y, d) in enumerate(rows)
            if x + ww <= EDGE and d >= hh
        ]
        if slots:
            _, _, i, j = min(slots)
        else:
            free = [
                (EDGE - rows[-1][1] - rows[-1][2] - hh, i)
                for i, (_, rows) in enumerate(sheets)
                if rows[-1][1] + rows[-1][2] + hh <= EDGE
            ]
            if free:
                _, i = min(free)
                rows = sheets[i][1]
                j = len(rows)
                rows.append([0, rows[-1][1] + rows[-1][2], hh])
            else:
                i = len(sheets)
                j = 0
                sheets.append((Image.new("RGB", (EDGE, EDGE), "#78402e"), [[0, 0, hh]]))
        sheet, rows = sheets[i]
        x, y, d = rows[j]
        rows[j][0] += ww
        sheet.paste(Image.fromarray(np.pad(np.asarray(tile), ((g, g), (g, g), (0, 0)), mode="edge")), (x, y))
        result[code] = dict(sheet=i, box=[x + g, y + g, x + g + w, y + g + h], pixels=[w, h])
    for i, (sheet, rows) in enumerate(sheets):
        height = rows[-1][1] + rows[-1][2]
        width = max(row[0] for row in rows)
        filename = f"atlas-{i + 1:02d}.png"
        page = sheet.crop((0, 0, width, height))
        page.save(OUT / filename, compress_level=7)
        for code, r in result.items():
            if r["sheet"] != i:
                continue
            r.update(file=filename, shape=[width, height])
    assert len(result) == 157 and "J90" not in result
    (OUT / "layout.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print("Native panel atlases", len(sheets), "panels", len(result))
    return result


@lru_cache(None)
def find():
    dest = OUT / "layout.json"
    records = data()
    index = {} if not dest.exists() else json.loads(dest.read_text())
    if (
        not index
        or any(not (OUT / r["file"]).exists() for r in index.values())
        or any(
            artwork(a).stat().st_mtime > dest.stat().st_mtime
            or list(Image.open(artwork(a)).size) != index[a["id"]]["pixels"]
            for a in records
        )
    ):
        index = pack()
    codes = collections.defaultdict(list)
    for r in records:
        codes[(r["zone"], r["part"])].append((r, index[r["id"]]))
    return codes


def mount(s, p, zone):
    s.set(("11 江姐纪念展厅" if zone == 3 else "13 川大英烈事迹展厅") + "/独立字版")
    boards = find().get((zone, p.name), [])
    if not boards:
        assert zone == 3 and p.name == "polySurface3250"
        return
    assert 2 * len(boards) == len(p.f)
    s.mat("展牌封边", "804431", rough=0.63, emit=0.12)
    for rec, page in boards:
        tag = rec["id"]
        m = s.mat(
            "展陈原字 · " + page["file"][-6:-4],
            "fffdf9",
            OUT / page["file"],
            rough=0.73,
            emit=0.377 if zone == 3 else 0.42,
        )
        ids = np.unique(p.f.reshape(-1, 2, 3)[rec["pair"]])
        v = p.v[ids]
        n = normalize(p.n[ids].mean(0))
        right = normalize(np.cross([0, 0, 1], n))
        loc = v - v.mean(0)
        assert np.linalg.norm(v.mean(0) - rec["p"]) < 0.0001
        # Bottom left -> bottom right -> top right -> top left.
        v = v[np.argsort(((loc @ np.cross(n, right)) < 0) * 2 + ((loc @ right) > 0))][[2, 3, 1, 0]]
        assert np.dot(np.cross(v[1] - v[0], v[3] - v[0]), n) > 0
        u0, t0, u1, t1 = np.asarray(page["box"]) / np.tile(page["shape"], 2)
        uv = [[u0, 1 - t1], [u1, 1 - t1], [u1, 1 - t0], [u0, 1 - t0]]
        face = v + 0.0031 * n
        back = v - 0.0019 * n
        name = "字版 " + tag
        s.quads(name, m, face, uv=uv)
        s.quads(name, "展牌封边", back, flip=True)
        s.quads(
            name,
            "展牌封边",
            np.stack([back, np.roll(back, -1, axis=0), np.roll(face, -1, axis=0), face], axis=1),
        )


if __name__ == "__main__":
    pack()
