"""Rehearsal film. The ink in the facsimile is original. Coloured marks are editorial."""

import argparse
import math
import subprocess
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.optimize import linear_sum_assignment

import clearance
import figures
import soundtrack
from edition import BPM, BUILD, CAST, COLORS, FPS, Scene
from uncertainty import MARKS

W, H, S = 1920, 1080, 1392
TILT = math.radians(41)
INK = "#152C32"
CREAM = "#FCF8EE"
MINT = "#8AD9C6"
GOLD = "#FFBE68"
PINK = "#DA174B"


@lru_cache(None)
def font(size, kind="sans"):
    file = {
        "sans": "Sans-Regular",
        "bold": "Sans-Bold",
        "serif": "Serif-Medium",
        "ital": "Serif-Italic",
        "mono": "SansMono-Regular",
    }[kind]
    return ImageFont.truetype("/usr/share/fonts/noto/Noto" + file + ".ttf", size)


def text(d, x, y, s, size=22, fill=INK, kind="sans", anchor="lm"):
    d.text((x, y), s, font=font(size, kind), fill=fill, anchor=anchor)


def para(d, x, y, s, width, size, fill, lines=3):
    while True:
        rows = [""]
        for word in s.split():
            test = (rows[-1] + " " + word).strip()
            if font(size).getlength(test) > width:
                rows.append(word)
            else:
                rows[-1] = test
        if len(rows) <= lines:
            break
        size -= 1
    for i, line in enumerate(rows):
        text(d, x, y + i * (size + 7), line, size, fill)
    return rows


@lru_cache(3)
def sheet(n):
    im = Image.open(f"scans/{n:02}.jpg").convert("RGB")
    if n == 1:
        im = im.transpose(Image.Transpose.ROTATE_90)
    return im.resize((1500, 2000), Image.Resampling.LANCZOS)


def excerpt(role, w, h):
    """Show neighboring symbols without changing sign proportions."""
    a, b, c, d = role["box"]
    k = min((w - 52) / (c - a), (h - 38) / (d - b), 1.52)
    x = max(0, min(1500 - w / k, (a + c - w / k) / 2))
    y = max(0, min(2000 - h / k, (b + d - h / k) / 2))
    clip = sheet(role.get("source_page", role["page"])).transform(
        (w, h), Image.Transform.EXTENT, (x, y, x + w / k, y + h / k), Image.Resampling.BICUBIC
    )
    clip = ImageOps.colorize(
        ImageOps.autocontrast(clip.convert("L"), cutoff=0.4), "#162728", "#FBF6E8"
    )
    rect = (round((a - x) * k), round((b - y) * k), round((c - x) * k), round((d - y) * k))
    mask = Image.new("L", (w, h), 80)
    ImageDraw.Draw(mask).rectangle(rect, 0)
    clip.paste(INK, (0, 0, w, h), mask)
    ImageDraw.Draw(clip).rectangle(rect, outline="#E07519", width=3)
    return clip, rect


def sign(r, size=102):
    """One modern support-direction example. See Fügedi figs 4.1 and 5.2."""
    ink = "#183438"
    img = Image.new("RGB", (180, 300), CREAM)
    shape = r["support"]
    points = {
        "place": [(56, 32), (124, 32), (124, 268), (56, 268)],
        "forward": [(56, 32), (90, 32), (90, 117), (124, 117), (124, 268), (56, 268)],
        "back": [(56, 268), (90, 268), (90, 183), (124, 183), (124, 32), (56, 32)],
        "side": [(53, 32), (131, 150), (53, 268)],
    }
    d = ImageDraw.Draw(img)
    if shape == "hold":
        d.ellipse((34, 94, 146, 206), outline=ink, width=8)
    else:
        p = points[shape]
        if r["level"] == "high":
            mask = Image.new("L", img.size, 0)
            ImageDraw.Draw(mask).polygon(p, fill=255)
            hatch = img.copy()
            for y in range(0, 510, 22):
                ImageDraw.Draw(hatch).line((0, y, 180, y - 180), fill=ink, width=4)
            img.paste(hatch, mask=mask)
        elif r["level"] == "low":
            d.polygon(p, fill=ink)
        else:
            x = 80 if shape == "side" else 90
            d.ellipse((x - 8, 157, x + 8, 173), fill=ink)
        d.line(p + [p[0]], fill=ink, width=6, joint="curve")
    if r["mirror"]:
        img = ImageOps.mirror(img)
    return img.resize((round(size * 0.6), size), Image.Resampling.LANCZOS)


def floor():
    # Warm ash boards, diffuse light, small registration crosses.
    rng = np.random.default_rng(42)
    y, x = np.mgrid[:H, :S].astype("float32")
    grain = rng.normal(0, 1.3, (H, S)).astype("float32")
    grain += 2.1 * gaussian_filter1d(grain, 6, axis=1)
    val = grain + 6 - 12 * ((x / S - 0.5) ** 2 + (y / H - 0.5) ** 2) * 2
    for line in range(0, H, 38):
        val[line : line + 38] += rng.uniform(-1.5, 1.5)
        val[line] -= 9
        val[line + 1] += 3
        val[line : line + 38, rng.integers(10, 380) :: 410] -= 8
    return Image.fromarray(np.clip(val[:, :, None] + [239, 229, 209], 0, 255).astype("uint8"))


def focus_order(scene, follow):
    if follow:
        return np.full(len(scene.cues), CAST.index(follow), dtype=int)
    # Choose one interesting role each cue, spreading spotlights among the cast.
    cost = []
    for k, cue in enumerate(scene.cues):
        row = []
        for j, r in enumerate(scene.roles[k]):
            role = next(m for m in cue["roles"] if CAST[j] in m["ids"])
            penalty = 14 * (r["motif"] == "hold") + 0.18 * len(role["ids"])
            if cue["key"] == "1a" and j == 0:
                penalty -= 100
            if cue["key"] == "9d" and j == 3:
                penalty -= 100
            row.append(penalty + ((j * 7 - k * 9) % 40) / 10)
        cost.append(row)
    result = np.argmin(cost, axis=1)
    idx, j = linear_sum_assignment(cost)
    result[idx] = j
    return result


def camera(scene):
    xy = scene.xy
    # Look ahead at travel before enlarging a compact passage.
    a, b = xy.real, xy.imag * math.sin(TILT)

    def envelope(x):
        return gaussian_filter1d(maximum_filter1d(x.max(axis=1), 3 * FPS + 1), 0.68 * FPS)

    x0, x1, y0, y1 = -envelope(-a), envelope(a), -envelope(-b), envelope(b)
    size = np.minimum.reduce(
        [(S - 80) / (x1 - x0 + 2.2), 841 / (y1 - y0 + 2.56), np.full(len(x0), 95)]
    )
    return np.column_stack((size, S / 2 - size * (x0 + x1) / 2, 527 - size * (y0 + y1 - 1.42) / 2))


@lru_cache(None)
def label(j, focused):
    bg = GOLD if focused else CREAM
    im = Image.new("RGBA", (38, 23))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 37, 22), 8, bg, outline=INK if focused else COLORS[j // 5], width=2)
    text(d, 19, 10, CAST[j], 14, INK, "bold", "mm")
    return im


def header():
    im = Image.new("RGB", (S, 80), CREAM)
    d = ImageDraw.Draw(im)
    text(d, 37, 36, "Walzer", 42, INK, "serif")
    text(d, 222, 39, "after Der Titan", 23, INK, "ital")
    text(d, 449, 40, "ALBRECHT KNUST   /   HERBERT VOGEL", 17, INK, "bold")
    for j, color in enumerate(COLORS):
        x = S - 485 + 57 * j
        d.ellipse((x, 33, x + 15, 48), fill=color)
        text(d, x + 21, 39, chr(65 + j), 19, INK, "bold")
    d.line((0, 79, S, 79), "#BAAE99")
    return im


def panel(role):
    im = Image.new("RGB", (W - S, H), INK)
    d = ImageDraw.Draw(im)
    text(d, 34, 41, "SHEET   %02d   /   09" % role["page"], 20, MINT, "bold")
    text(d, 494, 41, "CUE   " + role["key"].upper(), 19, MINT, "mono", "rm")
    text(
        d,
        32,
        97,
        role["title"],
        min(36, int(456 / font(36, "serif").getlength(role["title"]) * 36)),
        CREAM,
        "serif",
    )
    clip, rect = excerpt(role, 460, 310)
    im.paste(clip, (34, 145))
    source = role.get("source_page", role["page"])
    credit = "Vogel" if source == role["page"] else f"Reprise from sheet {source}"
    text(d, 34, 482, credit + "    /    estimated position", 18, CREAM, "sans")
    d.line((34, 514, 494, 514), "#496066")
    d.rectangle((34, 538, 251, 757), CREAM)
    text(d, 273, 553, "MODERN READING", 18, MINT, "bold")
    im.paste(sign(role, 105), (271, 590))
    text(d, 348, 614, role["support"].capitalize(), 23, CREAM, "bold")
    text(d, 348, 649, role["level"].capitalize(), 22, CREAM)
    text(d, 273, 727, "Sample sign", 18, MINT)
    para(d, 34, 793, role["action"], 460, 23, CREAM)
    d.line((34, 895, 494, 895), "#496066")
    text(d, 34, 930, "?    UNCERTAIN", 19, GOLD, "bold")
    para(d, 34, 968, role["doubt"], 310, 21, CREAM)
    x, y, a = MARKS[role["key"]]
    spot = sheet(role["page"]).crop((x - a // 2, y - a // 2, x - a // 2 + a, y - a // 2 + a))
    spot = ImageOps.colorize(ImageOps.autocontrast(spot.convert("L")), INK, CREAM)
    d.rectangle((363, 914, 496, 1047), outline=GOLD, width=2)
    im.paste(spot.resize((124, 124), Image.Resampling.LANCZOS), (368, 919))
    return im, rect


class Film:
    def __init__(self, scene, follow=None, music=False):
        self.music = music
        self.sequence = np.arange(len(scene.clock))
        self.scene = scene
        self.cam = camera(scene)
        self.focus = focus_order(scene, follow)
        self.spare = (
            next((x for x in range(len(CAST)) if x not in self.focus), None) if not follow else None
        )
        self.base = floor()
        self.shift = (
            badge_offsets(scene, self.cam, self.focus) if not music else np.zeros(scene.xy.shape)
        )
        self.head = header()
        self.panel = None
        self.which = -1
        self.dots = np.array(
            [
                scene.starts[next(i for i, c in enumerate(scene.cues) if c["page"] == p)]
                for p in range(1, 10)
            ]
            + [scene.starts[-1]]
        )

    def frame(self, i):
        scene = self.scene
        k = scene.index[i]
        j = self.focus[k]
        if k == 0 and self.spare is not None and scene.phase(i) >= 0.6:
            j = self.spare
        who = CAST[j]
        block = scene.bar_roles[int(scene.clock[i])][j]
        role = block["pose"]
        if (block["start"], j) != self.which:
            self.panel, self.rect = panel(role)
            self.which = (block["start"], j)
        im = self.base.copy()
        d = ImageDraw.Draw(im, "RGBA")
        scale, cx, cy = self.cam[i]

        def xz(z):
            return cx + scale * z.real, cy + scale * math.sin(TILT) * z.imag

        for a in range(-9, 10, 3):
            for b in range(-9, 10, 3):
                x, y = xz(complex(a, b))
                d.line((x - 4, y, x + 4, y), fill=(43, 42, 30, 65), width=1)
                d.line((x, y - 3, x, y + 3), fill=(43, 42, 30, 65), width=1)
        for n in range(40):
            trail = scene.xy[max(i - 35, 0) : i + 1 : 2, n]
            if len(trail) > 1:
                d.line(
                    [xz(z) for z in trail],
                    fill=(*COLORS[n // 5], 90 if n == j else 50),
                    width=4 if n == j else 2,
                )
        x, y = xz(scene.xy[i, j])
        w = scale * 0.5
        d.ellipse(
            (x - w, y - 0.66 * w, x + w, y + 0.66 * w),
            fill=(255, 170, 37, 100),
            outline="#BD6204",
            width=3,
        )
        people = scene.people(i)
        rgb = np.array(im)
        figures.draw(rgb, people, scale, cx, cy, TILT)
        out = Image.new("RGB", (W, H), INK)
        out.paste(Image.fromarray(rgb), (0, 0))
        out.paste(self.head, (0, 0))
        for n in ([] if self.music else [x for x in range(40) if x != j]) + [j]:
            x, y = xz(scene.xy[i, n])
            badge = label(n, n == j)
            dx = round(self.shift[i, n])
            if abs(dx) > 20:
                ImageDraw.Draw(out).line((x, y + 4, x + dx, y + 16), fill=COLORS[n // 5], width=2)
            out.paste(badge, (round(x) + dx - 19, round(y) + 6), badge)
        out.paste(self.panel, (S, 0))
        mini = np.full((220, 218, 3), [252, 248, 238], np.uint8)
        figures.draw(mini, [dict(people[j], x=0, z=0)], 92, 109, 197, 0.20)
        out.paste(Image.fromarray(mini), (S + 34, 538))
        d = ImageDraw.Draw(out, "RGBA")
        d.rounded_rectangle((S + 41, 545, S + 89, 576), 6, INK)
        text(d, S + 65, 560, who, 19, CREAM, "bold", "mm")
        a, b, c, e = self.rect
        cursor = round(145 + e - (e - b) * (scene.clock[i] - block["start"]) / block["length"])
        x0, x1 = S + 34 + a, S + 34 + c
        d.rectangle((x0, cursor - 6, x1, cursor + 6), fill=(218, 23, 75, 45))
        d.line((x0, cursor, x1, cursor), PINK, width=3)
        d.polygon([(x0 - 10, cursor - 7), (x0 + 2, cursor), (x0 - 10, cursor + 7)], PINK)
        d.polygon([(x1 + 10, cursor - 7), (x1 - 2, cursor), (x1 + 10, cursor + 7)], PINK)
        d.rectangle((0, 977, S - 1, H), CREAM)
        for num, (start, end) in enumerate(zip(self.dots, self.dots[1:])):
            u = lambda f: 36 + round((S - 72) * f / len(scene.clock))
            left, right = u(start), u(end) - 5
            d.rectangle((left, 995, right, 1001), "#D8D6C9")
            if i >= start:
                d.rectangle((left, 995, min(right, u(i)), 1001), "#006E65")
        text(
            d,
            36,
            1038,
            "BAR  %03d   /   %03d" % (1 + int(scene.clock[i]), len(scene.bar_roles)),
            22,
            INK,
            "mono",
        )
        for n in range(3):
            x = 302 + 34 * n
            d.ellipse(
                (x - 9, 1029, x + 9, 1047),
                fill=INK if int(scene.clock[i] * 3) % 3 == n else "#C7C8BA",
            )
        text(
            d,
            436,
            1037,
            (
                "Béla   /   XXB 7767   ·   Estimated sync"
                if self.music
                else f"3/4    ·    {BPM} BPM    ·    Estimated"
            ),
            21,
            INK,
            "sans",
        )
        text(d, S - 40, 1038, "40 dancers    /    Rehearsal reconstruction", 21, INK, "sans", "rm")
        return out


def badge_offsets(scene, cam, focus):
    # Three candidate locations under each foot. Avoid nearby heads and
    # bodies. Smooth in both directions in time so a label never snaps.
    best = []
    for start in range(0, len(cam), 128):
        xy = scene.xy[start : start + 128]
        s = cam[start : start + 128, 0, None, None]
        d = xy[:, None, :] - xy[:, :, None]
        dx = d.real * s
        below = d.imag * s * math.sin(TILT) - 17
        hit = (below > -3) & (below < 1.38 * s)
        w = np.where(below > 0.89 * s, 4.0, 1.0) * hit
        costs = []
        spot = focus[scene.index[start : start + 128]]
        w[np.arange(len(spot)), :, spot] *= 20
        for u in [0, -41, 41, -62, 62]:
            dist = abs(dx - u)
            score = (w * np.maximum(0, (38 - dist) / 38)).sum(axis=2)
            costs.append(score + abs(u) * 0.004 + 0.25 * (abs(u) > 50))
        best.append(np.stack(costs, axis=-1))
    costs = gaussian_filter1d(np.concatenate(best), 6, axis=0)
    return gaussian_filter1d(
        np.array([0.0, -41.0, 41.0, -62.0, 62.0])[costs.argmin(axis=2)], 4, axis=0
    )


def make_scene():
    s = Scene()
    s.contacts = figures.contacts(s)
    s.adjust = clearance.correction(s)
    return s


def render(film, path, first, last):
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-vcodec",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-threads",
        "4",
        "-pix_fmt",
        "yuv420p",
        "-g",
        str(FPS * 2),
        "-movflags",
        "+faststart",
        path,
    ]
    start = time.monotonic()
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for i in range(first, last):
            frame = film.frame(film.sequence[i])
            if film.music and i < 4 * FPS:
                d = ImageDraw.Draw(frame)
                text(d, S / 2, 881, "Gounod   /   Faust-Walzer", 34, INK, "serif", "mm")
                text(
                    d,
                    S / 2,
                    933,
                    "Dajos Béla Orchestra     ·     Parlophone A 4010     ·     XXB 7767",
                    21,
                    INK,
                    "sans",
                    "mm",
                )
            proc.stdin.write(frame.tobytes())
            if (i - first) % 240 == 0:
                print(i, last, round(time.monotonic() - start, 1), flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--follow", choices=CAST)
    parser.add_argument("--music", action="store_true")
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--cue")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    scene = make_scene()
    scene.export()
    if args.music:
        soundtrack.sync(scene)
    film = Film(scene, args.follow, args.music)
    if args.proof:
        for k, r in enumerate(scene.cues):
            i = (scene.starts[k] + scene.starts[k + 1]) // 2
            film.frame(i).save(BUILD / (r["key"] + ".jpg"), quality=93)
    else:
        start, end = 0, len(film.sequence)
        tag = "music" if args.music else "rehearsal"
        video = Path(f"build/{tag}-picture.mp4")
        if args.cue:
            k = next(i for i, c in enumerate(scene.cues) if c["key"] == args.cue)
            start, end = scene.starts[k : k + 2]
            render(film, args.out or f"build/test-{tag}.mp4", start, end)
        else:
            render(film, video, start, end)
            soundtrack.package(scene, video, args.out or f"build/walzer-{tag}.mp4", args.music)
