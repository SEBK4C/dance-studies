"""Steady rehearsal clock and a proposed alignment with the XXB 7767 transfer."""

import hashlib
import json
import wave
from pathlib import Path

import numpy as np

from staging import BAR, BPM, FPS

TRANSFER = "https://archive.org/download/78_faust-waltz_dajos-bela-orchestra_gbia3013596b/FAUST%20WALTZ%20-%20DAJOS%20BELA%20ORCHESTRA.mp3"
SHA = "9575d8902772e99d5c5e874515c94b4d9227b88da8738668f7f1d8151275c040"


def anchors(cues):
    m = json.loads(Path("music.json").read_text())
    points = [m[c["key"] + (f"+{b}" if b else "")] for c in cues for b in range(c["bars"])] + [
        m["end"]
    ]
    if min(np.diff(points)) <= 0:
        raise ValueError("Music landmarks must increase")
    return np.array(points)


def frames(scene, music):
    if not music:
        return np.arange(len(scene.clock))
    sec = anchors(scene.cues)
    t = np.arange(round((sec[-1] + 1) * FPS)) / FPS
    # Match the record without pitch shifts or edits to the middle of the recording.
    return np.minimum(
        len(scene.clock) - 1,
        np.rint(np.interp(t, sec, np.arange(len(sec))) * BAR * FPS).astype(int),
    )


def pulse(path, bars):
    rate = 48000
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "NONE"))
        for i in range(bars * 3):
            n = round((i + 1) * rate * 60 / BPM) - round(i * rate * 60 / BPM)
            t = np.arange(n) / rate
            strong = i % 3 == 0
            f = 524 if strong else 784
            sound = np.sin(2 * np.pi * f * t) * np.exp(-45 * t) + 0.46 * np.sin(
                2 * np.pi * f * 1.77 * t
            ) * np.exp(-88 * t)
            if strong:
                sound += 0.55 * np.sin(2 * np.pi * 131 * t) * np.exp(-18 * t)
            sound *= np.minimum(1, t / 0.0015) * (6400 if strong else 3500)
            wav.writeframes(sound.astype("<i2").tobytes())


def package(scene, video, out, music):
    import subprocess

    times = anchors(scene.cues)
    path = Path("build/faust.mp3" if music else "build/pulse.wav")
    if music:
        if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
            raise ValueError("Wrong transfer")
    else:
        pulse(path, len(times) - 1)
    duration = len(frames(scene, music)) / FPS
    beginnings = times[:-1] if music else np.arange(len(times) - 1) * BAR
    chapters = [
        ";FFMETADATA1",
        "title=Walzer · "
        + ("Dajos Béla · XXB 7767 · proposed sync" if music else f"Rehearsal · {BPM} bpm"),
    ]
    # scene.starts is already retimed in the recording edition.
    # Always index landmarks with score bars, never with output frame IDs.
    bar = 0
    for j, c in enumerate(scene.cues):
        a = beginnings[bar] if j else 0
        bar += c["bars"]
        b = beginnings[bar] if j < len(scene.cues) - 1 else duration
        chapters += [
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={round(a * 1000)}",
            f"END={round(b * 1000)}",
            f"title={c['key'].upper()} · {c['title']}",
        ]
    meta = Path(str(video) + ".ffmeta")
    meta.write_text("\n".join(chapters) + "\n")
    af = f"afade=t=in:st=0:d=1.6,afade=t=out:st={duration - 1.6}:d=1.6" if music else "anull"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            video,
            "-i",
            path,
            "-i",
            meta,
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-map_metadata",
            "2",
            "-map_chapters",
            "2",
            "-c:v",
            "copy",
            "-af",
            af,
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            str(duration),
            "-movflags",
            "+faststart",
            out,
        ],
        check=True,
    )


def sync(scene):
    """Sample the continuous choreography at the record's variable rate.

    Re-evaluate the rig at each output time, preserving the same planted feet
    and using the same normalized step amplitude as the rehearsal version.
    """
    import copy

    import figures

    rehearsal = copy.copy(scene)
    from scipy.interpolate import CubicSpline

    m = anchors(scene.cues)
    t = np.arange(len(frames(scene, True))) / FPS
    clock = np.minimum(scene.clock[-1], np.interp(t, m, np.arange(len(m))))
    old = scene.clock
    index = np.minimum(len(old) - 1, np.floor(clock * BAR * FPS + 1e-8).astype(int))
    scene.starts = np.searchsorted(clock, np.rint(scene.starts / (BAR * FPS)))
    scene.starts[-1] = len(clock)
    for attr in ["xy", "v", "yaw", "adjust"]:
        setattr(scene, attr, CubicSpline(old, getattr(scene, attr))(clock))
    scene.index = np.searchsorted(scene.starts[1:], np.arange(len(clock)), side="right")
    scene.motifs = scene.motifs[index]
    scene.mirrors = scene.mirrors[index]
    scene.clock = clock
    scene.contacts = figures.contacts(rehearsal, scene)


def fetch():
    """Fetch only on request, preserving the untrimmed archival time base."""
    import subprocess

    dest = Path("build/faust.mp3")
    if dest.exists():
        raise FileExistsError(dest)
    data = subprocess.check_output(["curl", "-fsSL", "--max-time", "180", "--retry", "2", TRANSFER])
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Transfer differs from the aligned source")
    dest.write_bytes(data)
