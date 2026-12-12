"""Compile one self-contained inspection desk, with no external runtime."""

import argparse
import base64
import gzip
import hashlib
import io
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from edition import BUILD, CAST, CUES, PALETTE
from film import sheet, sign
from soundtrack import SHA, anchors
from uncertainty import MARKS


def b64(data):
    return base64.b64encode(data).decode()


def image(im, quality=72):
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=quality, method=5)
    return "data:image/webp;base64," + b64(buf.getvalue())


def write_viewer(compact=False, audio=False):
    data = np.load(BUILD / "company.npz")
    joints = np.load(BUILD / "joints.npy", mmap_mode="r")
    # Binary motion bundle. Root coords + 15 joint projections in the
    # ensemble camera, quantized in local space. Interpolate between samples.
    step = 10 if compact else 3
    xy = data["xy"][::step]
    yaw = data["yaw"][::step]
    roots = np.stack([xy.real, xy.imag], axis=-1)
    root_data = np.round(roots * 100).astype("<i2").tobytes()
    names = [0, 3, 4, 5, 6, 7, 9, 10, 12, 13, 14, 15, 17, 18, 20]
    pose = joints[::step][:, :, names].copy()
    pose[:, :, :, 0] -= xy.real[:, :, None]
    pose[:, :, :, 2] -= xy.imag[:, :, None]
    # Slightly elevated oblique projection preserves lateral and depth motion.
    view = np.stack(
        [
            pose[..., 0] * 0.91 - pose[..., 2] * 0.415,
            pose[..., 1] * 0.969 - (pose[..., 2] * 0.91 + pose[..., 0] * 0.415) * 0.246 - 1,
        ],
        axis=-1,
    )
    projected = np.round(view * 90)
    assert np.abs(projected).max() < 128
    skeleton = projected.astype("i1").tobytes()
    yaw_data = np.round(np.mod(yaw, 2 * np.pi) * 255 / (2 * np.pi)).astype("u1").tobytes()
    binary = b64(gzip.compress(root_data + yaw_data + skeleton, compresslevel=5, mtime=0))

    def facsimile(p):
        width = 620 if compact else 1350
        scan = ImageOps.autocontrast(sheet(p).convert("L"), cutoff=0.45)
        return image(
            scan.resize((width, round(width * 4 / 3)), Image.Resampling.LANCZOS),
            60 if compact else 78,
        )

    symbols = {}
    gestures = []
    for person in CAST:
        blocks = json.loads((BUILD / "parts" / f"{person}.json").read_text())
        track = []
        for block in blocks:
            r = block["pose"]
            sym = r["support"] + r["level"] + str(int(r["mirror"]))
            if sym not in symbols:
                symbols[sym] = image(sign(r, 130), 90)
            track.append(
                [
                    block["start"],
                    block["length"],
                    sym,
                    r["source_page"],
                    r["box"],
                    r["action"],
                    r["support"],
                    r["level"],
                    r["mirror"],
                ]
            )
        gestures.append(track)
    index = []
    b = 0
    for cue in CUES:
        index.append([b, cue["page"], cue["key"], cue["title"], cue["doubt"], MARKS[cue["key"]]])
        b += cue["bars"]
    config = dict(
        cast=CAST,
        colors=PALETTE,
        stamps=anchors(CUES).tolist(),
        ticks=30 // step,
        index=index,
        symbols=symbols,
        parts=gestures,
        scans=[facsimile(i) for i in range(1, 10)],
    )
    if audio:
        source = BUILD / "faust.mp3"
        if hashlib.sha256(source.read_bytes()).hexdigest() != SHA:
            raise ValueError("Wrong transfer")
        config["audio"] = "data:audio/mpeg;base64," + b64(
            subprocess.check_output(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-i",
                    source,
                    "-vn",
                    "-map_metadata",
                    "-1",
                    "-t",
                    "216.71",
                    "-af",
                    "afade=t=out:st=215.11:d=1.6",
                    "-ac",
                    "1",
                    "-ar",
                    "24000",
                    "-b:a",
                    "80k",
                    "-f",
                    "mp3",
                    "-",
                ]
            )
        )
    html = (
        Path("desk.html.in")
        .read_text()
        .replace(
            "/*DATA*/",
            json.dumps(config, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        )
        .replace("/*POSES*/", binary)
    )
    dest = BUILD / (
        "desk-chat.html" if compact else ("Walzer-Bela.html" if audio else "Walzer.html")
    )
    dest.write_text(html)
    print(dest, dest.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", action="store_true", help="Embed a private copy of the transfer")
    if parser.parse_args().audio:
        write_viewer(audio=True)
    else:
        write_viewer()
        write_viewer(True)
