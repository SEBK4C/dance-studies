"""Check the encoded programs independently against the bar and recording indexes."""

import hashlib
import json
import subprocess
from pathlib import Path

from reading import CUES
from staging import BAR, FPS


def verify(music):
    path = Path("build/walzer-" + ("music" if music else "rehearsal") + ".mp4")
    meta = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_chapters", "-show_streams", "-of", "json", path]
        )
    )
    chapters = meta["chapters"]
    v, a = meta["streams"][:2]
    marks = json.loads(Path("music.json").read_text())
    assert len(chapters) == len(CUES) == 39
    assert (v["codec_name"], v["width"], v["height"], v["r_frame_rate"]) == (
        "h264",
        1920,
        1080,
        f"{FPS}/1",
    )
    assert a["codec_name"] == "aac"
    bar = 0
    for ch, cue in zip(chapters, CUES):
        assert ch["tags"]["title"].startswith(cue["key"].upper() + " ·")
        expected = marks[cue["key"]] if music and bar else bar * BAR
        assert abs(float(ch["start_time"]) - expected) < 0.001, (cue["key"], expected, ch)
        bar += cue["bars"]
    expected = round((marks["end"] + 1 if music else bar * BAR) * FPS)
    assert int(v["nb_frames"]) == expected
    for t in (a["duration"], v["duration"], chapters[-1]["end_time"]):
        assert abs(float(t) - expected / FPS) < 0.025
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            path,
            "-map",
            "0:v",
            "-map",
            "0:a",
            "-f",
            "null",
            "-",
        ],
        check=True,
    )
    with path.open("rb") as f:
        print(hashlib.file_digest(f, "sha256").hexdigest(), path, flush=True)


if __name__ == "__main__":
    verify(True)
    verify(False)
