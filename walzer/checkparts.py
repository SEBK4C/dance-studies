import csv
import json
import subprocess
import zipfile
from collections import Counter
from io import BytesIO
from pathlib import Path

from PIL import Image

from film import sheet
from reading import CAST, CUES
from soundtrack import anchors

folder = Path("build")
pack = zipfile.ZipFile(folder / "Walzer-parts.zip")
assert pack.testzip() is None
stamps = anchors(CUES)
total = 0
crops = {}
for name in CAST:
    tmp = folder / "rehearsal-parts" / f"{name}.pdf"
    assert tmp.read_bytes() == pack.read(tmp.name)
    meta = subprocess.check_output(["pdfinfo", tmp], text=True).splitlines()
    assert any(line.startswith("Pages:") and line.split()[1] == "9" for line in meta)
    text = subprocess.check_output(["pdftotext", "-layout", tmp, "-"], text=True)
    for cue in CUES:
        assert cue["key"].upper() in text
    parts = json.loads(pack.read("data/" + name + ".json"))
    data = list(csv.DictReader(pack.read(name + ".csv").decode().splitlines()))
    assert len(data) == len(parts)
    start = 0
    for row, p in zip(data, parts):
        assert int(row["first bar"]) == p["start"] + 1 == start + 1
        assert row["person"] == name and row["proposed action"] == p["pose"]["action"]
        assert (
            float(row["Bela seconds"]) == stamps[start]
            and float(row["pulse seconds"]) == start * 1.25
        )
        crop = row["source crop"]
        coords = int(row["source sheet"]), tuple(map(int, row["xyxy"].split()))
        assert coords == crops.setdefault(crop, coords)
        start += int(row["length"])
    assert start == 270
    total += len(parts)
for file, (page, box) in sorted(crops.items()):
    with Image.open(BytesIO(pack.read(file))) as im:
        assert im.tobytes() == sheet(page).crop(box).tobytes()
print(len(crops), "source crops verified")
print("40 booklets, 360 pages, 40 CSVs, 40 JSONs,", total, "events")
for tag in ["rehearsal", "music"]:
    intervals = list(csv.DictReader((folder / (tag + "-passes.csv")).open()))
    source = json.loads((folder / (tag + "-audit.json")).read_text())
    assert len(intervals) == source["close_intervals"]
    assert (
        sum(int(x["until_frame"]) - int(x["frame"]) for x in intervals)
        == source["close_arm_pair_frames"]
    )
    print(tag, Counter(row["closest_cue"] for row in intervals).most_common(5))
