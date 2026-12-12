"""Measure near contacts among dancers. The tests sample limbs, not a mesh proof."""

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

import figures


def joints(scene):
    points = np.empty((*scene.xy.shape, len(figures.JOINTS), 3), np.float32)
    for i in range(len(scene.clock)):
        for j, p in enumerate(scene.people(i)):
            points[i, j] = list(figures.joints(p).values())
    return points


def close_pairs(scene, r):
    a, b = np.triu_indices(40, 1)
    for start in range(0, len(scene.clock), 120):
        z = scene.xy[start : start + 120]
        f, i = np.nonzero(abs(z[:, a] - z[:, b]) < r)
        yield f + start, a[i], b[i]


def measure(scene, pts, events=None):
    idx = figures.JOINTS.index
    arms = pts[
        :, :, [idx(s + "_" + p) for s in ("left", "right") for p in ("elbow", "wrist", "hand")]
    ]
    arms = arms.reshape(*pts.shape[:2], 2, 3, 3)
    # Distinct centres along forearms and hands, longest gap 89 mm.
    w = np.array(
        [[1, 0, 0], [0.67, 0.33, 0], [0.33, 0.67, 0], [0, 1, 0], [0, 0.5, 0.5], [0, 0, 1]],
        np.float32,
    )
    samples = w @ arms
    collisions = np.zeros((len(scene.clock), 40, 2), np.float32)
    count = 0
    worst = 10
    for f, a, b in close_pairs(scene, 2.4):
        for i in [0, 1]:
            for j in [0, 1]:
                eligible = np.sum((arms[f, a, i, 1] - arms[f, b, j, 1]) ** 2, axis=-1) < 0.7**2
                if not eligible.any():
                    continue
                t, x, y = f[eligible], a[eligible], b[eligible]
                v = samples[t, x, i, :, None, :] - samples[t, y, j, None, :, :]
                dd = np.sum(v * v, axis=-1)
                m = dd.min(axis=(1, 2))
                worst = min(worst, float(np.sqrt(m.min())))
                count += int(np.sum(m < 0.06**2))
                if events is not None:
                    for e in np.flatnonzero(m < 0.06**2):
                        pair = (int(x[e]), i, int(y[e]), j)
                        events.setdefault(pair, []).append((int(t[e]), float(np.sqrt(m[e]))))
                amt = np.where(m < 0.145**2, 1.0, 0.0)
                # Use fixed precedence per pair so wrists pass one another
                # consistently. Smooth the avoidance before a contact.
                np.maximum.at(collisions, (t, x, i), amt * (1 + ((x + y) % 2)))
                np.maximum.at(collisions, (t, y, j), amt * (2 - ((x + y) % 2)))
    print(
        "Arm pairs under 6 cm, summed over frames:", count, "minimum", round(worst, 4), flush=True
    )
    return collisions, count


def correction(scene):
    pts = joints(scene)
    collisions, count = measure(scene, pts)
    lift = np.where(collisions == 2, -1.0, collisions)
    mask = maximum_filter1d(abs(lift), size=11, axis=0)
    direction = np.sign(gaussian_filter1d(lift, 4, axis=0))
    return gaussian_filter1d(direction * mask, 4, axis=0) * 13


if __name__ == "__main__":
    from edition import Scene

    scene = Scene()
    scene.contacts = figures.contacts(scene)
    scene.adjust = correction(scene)
    pts = joints(scene)
    measure(scene, pts)
    np.save("build/joints.npy", pts)


def review_passes(scene, events, path):
    """Report contiguous intervals by arm pair. The end frame is exclusive."""
    import csv

    from staging import CAST, FPS

    rows = []
    for (a, i, b, j), samples in events.items():
        sides = ("left", "right")
        runs = []
        for frame, distance in sorted(samples):
            if not runs or frame != runs[-1][-1][0] + 1:
                runs.append([])
            runs[-1].append((frame, distance))
        for run in runs:
            f = min(run, key=lambda item: item[1])[0]
            rows.append(
                [
                    run[0][0],
                    run[-1][0] + 1,
                    round(run[0][0] / FPS, 3),
                    round((run[-1][0] + 1) / FPS, 3),
                    scene.cues[scene.index[f]]["key"],
                    int(scene.clock[f]) + 1,
                    CAST[a],
                    sides[i],
                    CAST[b],
                    sides[j],
                    round(1000 * min(d for _, d in run), 2),
                ]
            )
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "frame",
                "until_frame",
                "seconds",
                "until_seconds",
                "closest_cue",
                "closest_bar",
                "person",
                "arm",
                "other",
                "other_arm",
                "min_sample_mm",
            ]
        )
        writer.writerows(sorted(rows))
    return len(rows)
