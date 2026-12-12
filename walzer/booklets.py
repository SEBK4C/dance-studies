"""One rehearsal booklet and event table per performer, derived from the same forty tracks."""

import csv
import json
from functools import lru_cache
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from edition import BAR, BUILD, CAST, CUES, FPS, PALETTE
from film import INK, sheet, sign
from soundtrack import anchors

for key, face in [
    ("text", "Sans-Regular"),
    ("bold", "Sans-Bold"),
    ("title", "Serif-Medium"),
    ("num", "SansMono-Regular"),
]:
    pdfmetrics.registerFont(TTFont(key, "/usr/share/fonts/noto/Noto" + face + ".ttf"))


@lru_cache(None)
def glyph(direction, level, mirror):
    return ImageReader(sign(dict(support=direction, level=level, mirror=mirror), 96))


def moment(seconds):
    m, s = divmod(round(seconds * 10), 600)
    return f"{m}:{s / 10:04.1f}"


def booklet(folder, person, blocks, track, stamps):
    path = folder / f"{person}.pdf"
    doc = Canvas(str(path), pagesize=A4, invariant=1)
    doc.setTitle(f"Walzer · {person} · Nine-sheet rehearsal part")
    doc.setAuthor("Titan Walzer · Rehearsal edition")
    color = PALETTE[CAST.index(person) // 5]
    gray = "#475E62"

    def label(x, y, txt, size=9, font="text", ink=INK, limit=None):
        if limit:
            size = min(size, limit / pdfmetrics.stringWidth(txt, font, 1))
            assert size >= 6, (size, txt)
        doc.setFillColor(HexColor(ink))
        doc.setFont(font, size)
        doc.drawString(x, y, txt)

    for page in range(1, 10):
        group = [b for b in blocks if b["pose"]["page"] == page]
        start = group[0]["start"]
        end = group[-1]["start"] + group[-1]["length"]
        cues = [c for c in CUES if c["page"] == page]
        doc.bookmarkPage(str(page))
        doc.addOutlineEntry(f"Sheet {page}   /   {cues[0]['title']}", str(page))
        doc.setFillColor(HexColor(color))
        doc.rect(30, 779, 6, 36, stroke=0, fill=1)
        label(47, 786, person, 30, "bold")
        label(114, 788, "Walzer", 25, "title")
        label(256, 793, f"SHEET  0{page}   /   09    ·    BARS  {start + 1}–{end}", 10, "bold")
        label(30, 751, "Floor at the end of this sheet", 11, "bold")
        label(
            30,
            734,
            f"The line traces {person} from the open circle to the filled point. Grey dots mark the others.",
            9,
            "text",
            gray,
        )
        label(
            30,
            714,
            "Each row gives a proposed action and one sample sign. M indicates a mirrored reading.",
            9,
            "text",
            gray,
        )
        label(
            30,
            700,
            "The source number can refer back to an earlier sheet when the dance repeats.",
            9,
            "text",
            gray,
        )
        # Top of the plan corresponds to the top of the photograph.
        a, b = [round(x * BAR * FPS) for x in (start, end)]
        target = CAST.index(person)

        def xy(z):
            return 511 + 5 * z.real, 756 - 5 * z.imag

        doc.setFillColor(HexColor("#F4F2E9"))
        doc.rect(456, 701, 110, 110, fill=1, stroke=0)
        doc.setFillColor(HexColor("#748484"))
        for point in track[b - 1]:
            doc.circle(*xy(point), 1.6, fill=1, stroke=0)
        doc.setStrokeColor(HexColor(color))
        doc.setLineWidth(1.3)
        path = doc.beginPath()
        path.moveTo(*xy(track[a, target]))
        for z in track[a:b:3, target]:
            path.lineTo(*xy(z))
        doc.drawPath(path)
        doc.setFillColor(HexColor("#FFFFFF"))
        doc.circle(*xy(track[a, target]), 3.2, fill=1, stroke=1)
        doc.setFillColor(HexColor(color))
        doc.circle(*xy(track[b - 1, target]), 2.8, fill=1, stroke=0)
        for x, t in [
            (30, "BARS"),
            (80, "PULSE"),
            (125, "BÉLA"),
            (168, "SRC"),
            (195, "SUPPORT"),
            (282, "MOVEMENT  /  UNCERTAINTIES IN AMBER"),
        ]:
            label(x, 675, t, 8, "bold", gray)
        y = 665
        step = min(60, (607 - len(cues) * 24) / len(group))
        for cue in cues:
            doc.setFillColor(HexColor("#F6F1E5"))
            doc.rect(28, y - 21, 540, 20, fill=1, stroke=0)
            label(32, y - 15, cue["key"].upper() + "   " + cue["title"], 9, "bold", INK, 133)
            label(171, y - 15, "?  " + cue["doubt"], 8.5, "text", "#8B4700", 390)
            y -= 24
            for block in (it for it in group if it["pose"]["key"] == cue["key"]):
                r = block["pose"]
                k = block["start"]
                length = block["length"]
                text = str(k + 1) + (f"–{k + length}" if length > 1 else "")
                line = y - step / 2 - 3
                for x, value in [
                    (30, text),
                    (80, moment(k * BAR)),
                    (125, moment(stamps[k])),
                    (168, str(r["source_page"]) + (" M" if r["mirror"] else "")),
                ]:
                    label(x, line, value, 8, "num")
                h = min(32, step - 1)
                doc.drawImage(
                    glyph(r["support"], r["level"], r["mirror"]), 195, line + 3 - h / 2, h * 0.6, h
                )
                label(219, line + 5, r["support"].capitalize(), 8, "bold")
                label(219, line - 5, r["level"], 8, "text", gray)
                size = 9.4
                while True:
                    lines = simpleSplit(r["action"], "text", size, 282)
                    if len(lines) * (size + 1.5) <= step - 1:
                        break
                    size -= 0.25
                    assert size > 7
                for i, t in enumerate(lines):
                    label(282, line + ((len(lines) - 1) / 2 - i) * (size + 1.5), t, size)
                y -= step
                doc.setStrokeColor(HexColor("#DCE4E1"))
                doc.setLineWidth(0.3)
                doc.line(30, y, 565, y)
        assert y >= 56
        label(
            30,
            35,
            "Knust after Laban   /   Vogel     ·     Editorial timing in minutes and seconds     ·     144 bpm or Béla, XXB 7767",
            8.4,
            "text",
            gray,
        )
        label(527, 35, person + "   /   " + str(page), 8.5, "bold")
        doc.showPage()
    doc.save()


def main():
    folder = BUILD / "rehearsal-parts"
    folder.mkdir(exist_ok=True)
    stamps = anchors(CUES)
    track = np.load(BUILD / "company.npz")["xy"]
    with ZipFile(BUILD / "Walzer-parts.zip", "w", compression=ZIP_DEFLATED) as z:
        regions = set()
        for person in CAST:
            blocks = json.loads((BUILD / "parts" / f"{person}.json").read_text())
            booklet(folder, person, blocks, track, stamps)
            with (folder / f"{person}.csv").open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(
                    [
                        "person",
                        "cue",
                        "first bar",
                        "length",
                        "Bela seconds",
                        "pulse seconds",
                        "source sheet",
                        "xyxy",
                        "support",
                        "level",
                        "mirrored",
                        "proposed action",
                        "uncertainty",
                        "source crop",
                    ]
                )
                for block in blocks:
                    b = block["start"]
                    r = block["pose"]
                    crop = "crops/%02d/" % r["source_page"] + "-".join(map(str, r["box"])) + ".png"
                    regions.add((crop, r["source_page"], tuple(r["box"])))
                    writer.writerow(
                        [
                            person,
                            r["key"],
                            b + 1,
                            block["length"],
                            stamps[b],
                            b * BAR,
                            r["source_page"],
                            " ".join(map(str, r["box"])),
                            r["support"],
                            r["level"],
                            str(r["mirror"]).lower(),
                            r["action"],
                            r["doubt"],
                            crop,
                        ]
                    )
            for fmt in ["csv", "pdf"]:
                name = f"{person}.{fmt}"
                z.write(folder / name, name)
            z.write(BUILD / "parts" / f"{person}.json", f"data/{person}.json")
        # Share identical excerpts, keeping the pixels of the rotated scans.
        for crop, page, box in sorted(regions):
            buf = BytesIO()
            sheet(page).crop(box).save(buf, "PNG", compress_level=2)
            z.writestr(crop, buf.getvalue())
        for n in range(1, 10):
            z.write(f"scans/{n:02}.jpg", f"review/scans/{n:02}.jpg")
        for tag in ("music", "rehearsal"):
            z.write(BUILD / f"{tag}-passes.csv", f"review/{tag}-passes.csv")
        for note in ["reading.md", "sources.md", "music.json", "reading.py", "staging.py"]:
            z.write(note, "review/" + note)


if __name__ == "__main__":
    main()
