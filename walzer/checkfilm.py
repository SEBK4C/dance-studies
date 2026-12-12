"""Full rehearsal and performance checks. Numbers refer to the displayed model."""

import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import pdist

import clearance
import film
import rigcheck
import soundtrack


def check(s, music):
    tag = "music" if music else "rehearsal"
    f = film.Film(s, music=music)
    data = rigcheck.audit(s)
    pts = clearance.joints(s)
    events = {}
    _, data["close_arm_pair_frames"] = clearance.measure(s, pts, events)
    data["close_intervals"] = clearance.review_passes(
        s, events, Path("build/" + tag + "-passes.csv")
    )
    if not music:
        np.save("build/joints.npy", pts)
    data["closest_root_m"] = round(
        min(pdist(np.column_stack([z.real, z.imag])).min() for z in s.xy), 4
    )
    data["fastest_root_m_s"] = round(float(abs(np.diff(s.xy, axis=0)).max() * film.FPS), 4)
    screen = f.cam
    c = np.cos(film.TILT)
    h = np.sin(film.TILT)
    xs = pts[:, :, :, 0] * screen[:, 0, None, None] + screen[:, 1, None, None]
    ys = (h * pts[:, :, :, 2] - c * pts[:, :, :, 1]) * screen[:, 0, None, None] + screen[
        :, 2, None, None
    ]
    data["closest_edge_px"] = round(
        float(min(xs.min(), film.S - xs.max(), ys.min() - 80, 977 - ys.max())), 2
    )
    assert data["closest_edge_px"] > 8, data
    assert len(set(f.focus) | {f.spare}) == 40
    print(tag, data, flush=True)
    Path("build/" + tag + "-audit.json").write_text(json.dumps(data, indent=2) + "\n")
    for k in ["1a", "2c", "3c", "4a", "5c", "6b", "7d", "8c", "9d"]:
        i = next(i for i, cue in enumerate(s.cues) if cue["key"] == k)
        f.frame((s.starts[i] + s.starts[i + 1]) // 2).save(
            "build/" + tag + "-" + k + ".jpg", quality=95
        )


if __name__ == "__main__":
    rigcheck.synthetic()
    s = film.make_scene()
    s.export()
    check(s, False)
    soundtrack.sync(s)
    check(s, True)
