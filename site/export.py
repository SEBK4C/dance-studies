"""Run from walzer/. Export the exact assignments consumed by the two films."""

import sys, json, subprocess, zipfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path.cwd()))
from edition import CAST, CUES, PALETTE, split
from film import focus_order, sign
from soundtrack import anchors
from uncertainty import MARKS
from reading import variations
from staging import DOUBLE

folder = Path("../site/media")
out = Path("../site/dist")
out.mkdir(exist_ok=True)
parts = split(CUES)
focus = focus_order(
    SimpleNamespace(
        cues=CUES, roles=[[parts[n][i] for n in CAST] for i in range(len(CUES))]
    ),
    None,
)
spare = next(n for j, n in enumerate(CAST) if j not in focus)
stamps = anchors(CUES).tolist()
regions = set()
gestures = set()
blocks = 0
cues = []
z = zipfile.ZipFile(folder / "Walzer-parts.zip")
tracks = {n: json.loads(z.read("data/" + n + ".json")) for n in CAST}
for i, c in enumerate(CUES):
    k = c["key"]
    start = parts["A1"][i]["start_bar"]
    x, y, a = MARKS[k]
    check = [x - a // 2, y - a // 2, x - a // 2 + a, y - a // 2 + a]
    rows = {}
    for n in CAST:
        base = parts[n][i]
        regions.add((c["page"], *base["box"]))
        previous = None
        for b in range(c["bars"]):
            pose = {**base, "source_page": c["page"], **(variations(k, n, b) or {})}
            block = next(
                t
                for t in tracks[n]
                if t["start"] <= start + b < t["start"] + t["length"]
            )
            assert block["pose"] == pose, (k, n, b)
            if block["start"] == previous:
                continue
            previous = block["start"]
            blocks += 1
            r = {
                field: pose[field]
                for field in (
                    "source_page",
                    "box",
                    "action",
                    "arms",
                    "support",
                    "level",
                    "mirror",
                    "motif",
                )
            }
            gestures.add((r["source_page"], *r["box"]))
            sym = r["support"] + r["level"] + str(int(r["mirror"])) + ".png"
            if not (out / sym).exists():
                sign(r, 160).save(out / sym)
            row = dict(**r, sign=sym, start=previous, length=block["length"])
            rows.setdefault(json.dumps(row), dict(**row, ids=[]))["ids"].append(n)
    cues.append(
        dict(
            **c,
            start=start,
            focus=CAST[focus[i]],
            check=check,
            blocks=sorted(rows.values(), key=lambda x: x["start"]),
        )
    )
assert (len(regions), len(gestures), blocks) == (86, 120, 4692)
for page, *box in gestures:
    name = "crops/%02d/" % page + "-".join(map(str, box)) + ".png"
    (out / name).parent.mkdir(exist_ok=True, parents=True)
    (out / name).write_bytes(z.read(name))
for path, clock in [
    ("titan-walzer-bela-7767", stamps),
    ("titan-walzer-rehearsal", [i * 1.25 for i in range(271)]),
]:
    chapters = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_chapters",
                "-of",
                "json",
                folder / (path + ".mp4"),
            ]
        )
    )["chapters"]
    assert len(chapters) == len(cues) == 39
    for ch, c in zip(chapters, cues):
        assert ch["tags"]["title"].split()[0].lower() == c["key"]
        assert (
            abs(float(ch["start_time"]) - (clock[c["start"]] if c["start"] else 0))
            < 0.001
        )
for page in range(1, 10):
    src = Path("scans/%02d.jpg" % page)
    dest = out / f"sheet{page}.jpg"
    if page == 1:
        subprocess.run(
            ["magick", src, "-rotate", "-90", "-strip", "-quality", "97", dest],
            check=True,
        )
    else:
        dest.write_bytes(src.read_bytes())
p = [(round(z.real, 4), round(z.imag, 4)) for z in DOUBLE[::-1]]
(out / "edition.json").write_text(
    json.dumps(
        dict(cues=cues, stamps=stamps, cast=CAST, colors=PALETTE, spare=spare, coil=p),
        ensure_ascii=False,
        separators=(",", ":"),
    )
)
print(
    f"Validated {blocks} parts, {len(gestures)} gesture crops, {len(regions)} staff regions and both sets of 39 chapters."
)
