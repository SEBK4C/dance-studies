"""One-sheet intake and per-dancer source crops for the Titan edition."""

import argparse
import fcntl
import hashlib
import json
import re
import tempfile
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import linear_sum_assignment
from scipy.signal import find_peaks

from edition import CAST, split
from figures import MOTIFS
from reading import CUES

SCANS = Path(__file__).resolve().parent / "scans"
SIZE = (1500, 2000)
ROTATIONS = {
    "none": None,
    "ccw": Image.Transpose.ROTATE_90,
    "cw": Image.Transpose.ROTATE_270,
    "half": Image.Transpose.ROTATE_180,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


def save_once(file, data):
    if file.exists():
        require(file.read_bytes() == data, f"Refusing to overwrite {file}")
    else:
        with file.open("xb") as target:
            target.write(data)
        file.chmod(0o444)


def png(image):
    data = BytesIO()
    image.save(data, format="PNG", compress_level=2)
    return data.getvalue()


def normalize(raw, rotation):
    """Match film.sheet exactly. Always rotate the encoded pixels, ignoring EXIF."""
    with Image.open(BytesIO(raw)) as im:
        require(getattr(im, "n_frames", 1) == 1, "Supply one still image per page")
        ext = {"JPEG": "jpg", "PNG": "png", "TIFF": "tif"}.get(im.format)
        require(ext, "Use a JPEG, PNG or TIFF scan")
        image = im.convert("RGB")
    if ROTATIONS[rotation] is not None:
        image = image.transpose(ROTATIONS[rotation])
    return image.resize(SIZE, Image.Resampling.LANCZOS), ext


def detect(image):
    """Find candidate vertical staffs using only the normalized image."""
    gray = np.asarray(image.convert("L"))
    ink = cv.adaptiveThreshold(gray, 255, cv.ADAPTIVE_THRESH_MEAN_C, cv.THRESH_BINARY_INV, 49, 10)

    def kernel(height, width):
        return np.ones((height, width), np.uint8)

    # A horizontal bar helps distinguish staves from isolated vertical signs.
    bars = cv.morphologyEx(cv.dilate(ink, kernel(4, 1)), cv.MORPH_OPEN, kernel(1, 45))
    # Dashed stems qualify for bridging a gap, never as the only evidence.
    faint = cv.morphologyEx(ink, cv.MORPH_CLOSE, kernel(9, 1))
    faint = cv.morphologyEx(faint, cv.MORPH_OPEN, kernel(40, 1))
    lines = cv.morphologyEx(ink, cv.MORPH_OPEN, kernel(29, 1))
    lines = cv.morphologyEx(lines, cv.MORPH_CLOSE, kernel(25, 2))
    lines[:120] = lines[1850:] = 0
    lines[:, :130] = lines[:, 1370:] = 0
    lines = cv.dilate(lines, kernel(7, 13)).astype(np.float32) / 255
    # Vote for a centre between two rules, preferring intact triplets.
    votes = np.zeros_like(lines)
    for gap in range(22, 40, 2):
        outer = np.minimum(lines[:, 2 * gap :], lines[:, : -2 * gap])
        middle = lines[:, gap:-gap]
        votes[:, gap:-gap] = np.maximum(votes[:, gap:-gap], outer * (0.42 + 0.58 * middle))
    votes = cv.blur(votes, (17, 55))
    centres, _ = find_peaks(votes.sum(axis=0), distance=117, height=23)
    boxes = []
    for x in map(int, centres):
        mask = votes[:, x - 26 : x + 27].max(axis=1) > 0.20
        pairs = np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)
        previous = None
        for top, bottom in pairs.tolist():
            if bottom - top < 58 or not bars[top:bottom, x - 22 : x + 23].any():
                continue
            if previous is not None and (
                top - previous < 110
                or np.mean(faint[previous:top, x - 60 : x + 60].any(axis=1)) > 0.55
            ):
                boxes[-1][3] = bottom
            else:
                boxes.append([x - 70, top, x + 70, bottom])
            previous = bottom
    return boxes


def overlay(image, boxes):
    out = image.copy()
    d = ImageDraw.Draw(out, "RGBA")
    font = ImageFont.load_default(size=24)
    for i, box in enumerate(boxes, 1):
        x, y = box[:2]
        d.rectangle(box, outline="#ad2252", fill=(233, 51, 96, 28), width=3)
        d.rectangle((x, y - 33, x + 65, y), fill="#ad2252")
        d.text((x + 5, y - 31), f"S{i:02}", font=font, fill="white")
    return out


@contextmanager
def manifest(root):
    root.mkdir(exist_ok=True, parents=True)
    file = root / "manifest.json"
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(file.read_text()) if file.exists() else {"schema": 1, "pages": {}}
        require(state.get("schema") == 1, "Unknown manifest format")
        before = encode(state)
        yield state["pages"]
        if encode(state) != before:
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                draft = Path(tmp) / "manifest.json"
                draft.write_bytes(encode(state))
                draft.replace(file)


def verify(file, sha):
    raw = file.read_bytes()
    require(digest(raw) == sha, f"Checksum mismatch for {file}")
    return raw


def folder(root, page):
    return root / f"{page:04}"


def entry(root, pages, page):
    require(str(page) in pages, f"Import sheet {page} first")
    item = pages[str(page)]
    directory = folder(root, page)
    verify(directory / item["original"], item["sha256"])
    verify(directory / "upright.png", item["upright_sha256"])
    return directory, item


def add(root, page, source, rotate=None):
    require(page > 0, "Page must be positive")
    rotate = rotate or ("ccw" if page == 1 else "none")
    raw = source.read_bytes()
    sha = digest(raw)
    with manifest(root) as pages:
        if str(page) in pages:
            directory, old = entry(root, pages, page)
            require(
                old["sha256"] == sha and old["rotation"] == rotate,
                f"Sheet {page} exists. Use a separate root for a replacement scan.",
            )
            return directory
        require(
            not any(item["sha256"] == sha for item in pages.values()),
            "This image already belongs to another page",
        )
        image, ext = normalize(raw, rotate)
        upright = png(image)
        boxes = detect(image)
        directory = folder(root, page)
        require(not directory.exists(), f"Unregistered directory {directory} already exists")
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            work = Path(tmp) / "sheet"
            work.mkdir()
            original = "original." + ext
            save_once(work / original, raw)
            save_once(work / "upright.png", upright)
            save_once(work / "overlay.png", png(overlay(image, boxes)))
            save_once(
                work / "suggestions.json", encode({f"S{i:02}": b for i, b in enumerate(boxes, 1)})
            )
            template = {
                "page": page,
                "sha256": sha,
                "rotation": rotate,
                "cues": [
                    {
                        "page": page,
                        "key": f"{page}a",
                        "title": "",
                        "bars": None,
                        "doubt": "",
                        "roles": [
                            {
                                "ids": [],
                                "box": boxes[0] if boxes else [],
                                "action": "",
                                "motif": "",
                                "arms": [],
                                "support": "",
                                "level": "",
                                "mirror": False,
                            }
                        ],
                    }
                ],
            }
            (work / "draft.json").write_bytes(encode(template))
            work.rename(directory)
        pages[str(page)] = dict(
            original=original,
            sha256=sha,
            rotation=rotate,
            upright_sha256=digest(upright),
            candidates=len(boxes),
            review=None,
        )
        return directory


def validate(page, item, document):
    require(
        document["page"] == page
        and document["sha256"] == item["sha256"]
        and document["rotation"] == item["rotation"],
        "Review belongs to another scan",
    )
    cues = document["cues"]
    require(isinstance(cues, list) and cues, "No reviewed cues")
    for cue in cues:
        require(
            set(cue) == {"page", "key", "title", "bars", "doubt", "roles"},
            "Use the six cue fields in draft.json",
        )
        require(
            cue["page"] == page and re.fullmatch(rf"{page}[A-Za-z][A-Za-z0-9_-]*", cue["key"]),
            "Each cue needs this page number followed by a letter",
        )
        require(
            type(cue["bars"]) is int and cue["title"].strip() and cue["doubt"].strip(),
            f"Supply bars, title and uncertainty for {cue['key']}",
        )
        for role in cue["roles"]:
            require(
                set(role)
                == {"ids", "box", "action", "motif", "arms", "support", "level", "mirror"},
                "Use the eight role fields in draft.json",
            )
            require(
                role["action"].strip()
                and role["motif"] in MOTIFS
                and type(role["mirror"]) is bool
                and isinstance(role["ids"], list)
                and role["ids"],
                f"Missing role information for {cue['key']}",
            )
            require(
                len(role["box"]) == 4 and all(type(i) is int for i in role["box"]),
                "Expected integer x0, y0, x1, y1",
            )
            require(
                len(role["arms"]) == 2
                and all(type(i) in (int, float) and 0 <= i <= 180 for i in role["arms"]),
                "Expected anatomical left and right elevations in degrees",
            )
    split(cues)  # includes complete, nonoverlapping coverage of all forty every cue


def review(root, page, source=None):
    with manifest(root) as pages:
        directory, item = entry(root, pages, page)
        if source is None:
            canonical = SCANS / f"{page:02}.jpg"
            require(
                canonical.is_file()
                and item["sha256"] == digest(canonical.read_bytes())
                and item["rotation"] == ("ccw" if page == 1 else "none"),
                "No matching edition. Fill draft.json and pass --file instead.",
            )
            document = {
                "page": page,
                "sha256": item["sha256"],
                "rotation": item["rotation"],
                "cues": [c for c in CUES if c["page"] == page],
            }
        else:
            document = json.loads(source.read_text())
        validate(page, item, document)
        raw = encode(document)
        key = digest(raw)
        output = directory / f"review-{key}.json"
        save_once(output, raw)
        item["review"] = key
        return output


def reviewed(root, pages, page):
    """Read one consistent set of approved revisions under the manifest lock."""
    numbers = [page] if page is not None else sorted(map(int, pages))
    require(numbers, "No sheets imported")
    cues, hashes = [], {}
    for n in numbers:
        directory, item = entry(root, pages, n)
        key = item["review"]
        require(key, f"Review sheet {n} before export")
        document = json.loads(verify(directory / f"review-{key}.json", key))
        validate(n, item, document)
        hashes[n] = key
        cues.extend(document["cues"])
    return cues, hashes


def company(root, page=None):
    """Export all parts in one pass. Each distinct rectangle is copied only once."""
    with manifest(root) as pages:
        cues, hashes = reviewed(root, pages, page)
        parts = split(cues)
        out = root / "company" / digest(encode([hashes, parts]))[:16]
        out.mkdir(parents=True, exist_ok=True)
        for n in hashes:
            crops = out / f"sheet-{n:02}"
            crops.mkdir(exist_ok=True)
            with Image.open(folder(root, n) / "upright.png") as image:
                written = set()
                for part in parts.values():
                    for row in part:
                        if row["page"] != n:
                            continue
                        box = tuple(row["box"])
                        file = crops / ("-".join(map(str, box)) + ".png")
                        if box not in written:
                            save_once(file, png(image.crop(box)))
                            written.add(box)
                        row["crop"] = str(file.relative_to(out))
        for name, part in parts.items():
            save_once(out / f"{name}.json", encode(dict(dancer=name, reviews=hashes, part=part)))
        save_once(
            out / "index.json", encode(dict(reviews=hashes, parts={p: f"{p}.json" for p in parts}))
        )
        return out / "index.json"


def export(root, dancer, page=None):
    require(dancer in CAST, "Dancer must be A1 through H5")
    with manifest(root) as pages:
        cues, hashes = reviewed(root, pages, page)
        part = split(cues)[dancer]
        out = root / "parts" / dancer / digest(encode([hashes, part]))[:16]
        out.mkdir(parents=True, exist_ok=True)
        for n in hashes:
            with Image.open(folder(root, n) / "upright.png") as image:
                for cue in part:
                    if cue["page"] == n:
                        cue["crop"] = cue["key"] + ".png"
                        save_once(out / cue["crop"], png(image.crop(cue["box"])))
        save_once(out / "index.json", encode(dict(dancer=dancer, reviews=hashes, part=part)))
        return out / "index.json"


def coverage(page, candidates):
    """Match at most one rectangle per proposed staff within each cue."""
    boxes, hits, used = set(), set(), set()
    for cue in CUES:
        if cue["page"] != page:
            continue
        regions = sorted({tuple(r["box"]) for r in cue["roles"]})
        score = np.zeros((len(regions), len(candidates)))
        for i, (l, t, r, b) in enumerate(regions):
            for j, (x0, y0, x1, y1) in enumerate(candidates):
                overlap = (min(b, y1) - max(t, y0)) / (b - t)
                if l <= (x0 + x1) / 2 <= r and overlap >= 0.6:
                    score[i, j] = 100 + overlap - abs(l + r - x0 - x1) / (2 * (r - l))
        boxes.update(regions)
        for i, j in zip(*linear_sum_assignment(score, maximize=True)):
            if score[i, j] > 0:
                hits.add(regions[i])
                used.add(j)
    return {
        "found": len(hits),
        "reference": len(boxes),
        "suggested": len(candidates),
        "unmatched_suggestions": len(candidates) - len(used),
        "missed": sorted(boxes - hits),
    }


def check():
    """End-to-end check in a fresh temporary intake, never the active archive."""
    rows = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for n in sorted({cue["page"] for cue in CUES}):
            source = SCANS / f"{n:02}.jpg"
            directory = add(root, n, source)
            require(add(root, n, source) == directory, "Duplicate intake failed")
            with Image.open(source) as raw:
                expected = raw.convert("RGB")
            if n == 1:
                expected = expected.transpose(Image.Transpose.ROTATE_90)
            with Image.open(directory / "upright.png") as image:
                require(
                    image.size == SIZE and image.tobytes() == expected.tobytes(),
                    f"Pixel mismatch on page {n}",
                )
            boxes = list(json.loads((directory / "suggestions.json").read_text()).values())
            rows[n] = coverage(n, boxes)
            review(root, n)
        require(rows[2]["suggested"] == 5, "Sheet 2 should contain five staves")
        require(
            sum(r["found"] for r in rows.values())
            >= 0.97 * sum(r["reference"] for r in rows.values()),
            f"Staff recall regressed. Details {rows}",
        )
        index = export(root, "E2")
        personal = json.loads(index.read_text())["part"]
        expected = split(CUES)["E2"]
        require(len(personal) == len(expected), "Wrong part length")
        for actual, ref in zip(personal, expected):
            with (
                Image.open(index.parent / actual.pop("crop")) as crop,
                Image.open(folder(root, ref["page"]) / "upright.png") as sheet,
            ):
                require(
                    actual == ref and crop.tobytes() == sheet.crop(ref["box"]).tobytes(),
                    f"Wrong E2 source crop in {ref['key']}",
                )
        index = company(root)
        require(len(json.loads(index.read_text())["parts"]) == 40, "Company incomplete")
        reference = split(CUES)
        crops = {}
        for person in CAST:
            data = json.loads((index.parent / f"{person}.json").read_text())
            require(data["dancer"] == person, "Company part identity changed")
            part = data["part"]
            for row in part:
                crop = index.parent / row.pop("crop")
                crops[crop] = row["page"], row["box"]
            require(part == reference[person], f"Company assignment mismatch for {person}")
        for page in rows:
            with Image.open(folder(root, page) / "upright.png") as original:
                for path, (n, box) in crops.items():
                    if n == page:
                        with Image.open(path) as piece:
                            require(
                                piece.tobytes() == original.crop(box).tobytes(),
                                f"Mismatch at {path}",
                            )
        print(len(crops), "unique crops across", len(CUES) * len(CAST), "company assignments")
        # A different image can never inherit a reviewed reading by page number.
        n = len(rows) + 1
        src = root / "new.png"
        Image.new("RGB", SIZE, "white").save(src)
        directory = add(root, n, src)
        for operation in (
            lambda: review(root, n),
            lambda: review(root, n, directory / "draft.json"),
            lambda: export(root, "E2"),
            lambda: company(root),
        ):
            try:
                operation()
            except ValueError:
                continue
            raise AssertionError("An unreviewed sheet escaped validation")
        draft = json.loads((directory / "draft.json").read_text())
        cue = draft["cues"][0]
        cue.update(title="Control", bars=1, doubt="Unscored test sheet")
        cue["roles"][0].update(
            ids=CAST,
            box=[1, 1, 40, 100],
            motif="hold",
            action="Pause",
            arms=[0, 0],
            support="hold",
            level="middle",
        )
        source = directory / "draft.json"
        source.write_bytes(encode(draft))
        approved = review(root, n, source)
        require(
            len(json.loads(export(root, "A5", n).read_text())["part"]) == 1,
            "Manual approval did not produce an individual part",
        )
        cue["roles"][0]["ids"] = CAST[:-1]
        source.write_bytes(encode(draft))
        try:
            review(root, n, source)
        except ValueError:
            require(approved.is_file(), "Rejected changes must preserve the previous review")
        else:
            raise AssertionError("Review allowed a missing dancer")
    print(json.dumps(rows, indent=2))
    print(
        sum(r["found"] for r in rows.values()),
        "distinct source regions matched,",
        len(personal),
        "E2 crops verified",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("build/intake"))
    commands = parser.add_subparsers(dest="command", required=True)
    intake = commands.add_parser("add", help="Register one photograph without assigning roles")
    intake.add_argument("source", type=Path)
    intake.add_argument("--page", type=int, required=True)
    intake.add_argument("--rotate", choices=ROTATIONS)
    edit = commands.add_parser("review", help="Register an existing or newly reviewed reading")
    edit.add_argument("page", type=int)
    mode = edit.add_mutually_exclusive_group(required=True)
    mode.add_argument("--edition", action="store_true")
    mode.add_argument("--file", type=Path)
    part = commands.add_parser("export", help="Write an individual part with source crops")
    part.add_argument("dancer")
    part.add_argument("--page", type=int)
    batch = commands.add_parser("company", help="Export all forty parts with shared crops")
    batch.add_argument("--page", type=int)
    commands.add_parser("check", help="Test the nine reference sheets in temporary storage")
    args = parser.parse_args()
    try:
        if args.command == "add":
            print(add(args.root, args.page, args.source, args.rotate))
        elif args.command == "review":
            print(review(args.root, args.page, args.file))
        elif args.command == "company":
            print(company(args.root, args.page))
        elif args.command == "export":
            print(export(args.root, args.dancer, args.page))
        else:
            check()
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
