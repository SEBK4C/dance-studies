"""Numerical checks of the pose stream actually used for rendering.

Run after building routes.so. The measurements refer to rig joint centres.
They do not assess historical accuracy, mesh intersection or physical forces.
"""

import json
from types import SimpleNamespace

import numpy as np

import figures
from edition import BUILD


def synthetic():
    """Challenge the contact plan on curved and sideways paths."""
    beats = np.arange(360) * 0.1
    phase = 2.15 * (beats / 2.4) / 3.0
    paths = np.stack([3 * np.exp(1j * phase)] * 2, axis=1)
    headings = np.stack([-phase, np.pi / 2 - phase], axis=1)
    scene = SimpleNamespace(
        clock=beats / 3,
        xy=paths,
        yaw=headings,
        mirrors=np.broadcast_to(((beats > 12) & (beats < 24))[:, None], paths.shape),
        motifs=np.full(paths.shape, "travel"),
    )
    contact = figures.contacts(scene)
    person = dict(
        arms=[15, 137], mirror=False, speed=2.15, color=[155, 55, 22], motif="travel", phase=0.52
    )
    for j in range(2):
        previous = None
        anchor = None
        for i, t in enumerate(beats):
            z = paths[i, j]
            p = dict(person, x=z.real, z=z.imag, yaw=headings[i, j], beat=t, **contact(i, j))
            joints = figures.joints(p)
            stance = int(p["_feet"][0])
            ball = joints[("left_ball", "right_ball")[stance % 2]]
            if anchor is not None and stance == previous:
                assert np.linalg.norm(ball - anchor) < 0.00001
            else:
                anchor = ball
                previous = stance
            assert joints["pelvis"][1] > 0.60

    # Exercise the colour and depth buffer at two views and clear it between
    # renders. An off-screen person must have no observable effect.
    p = dict(person, x=0.0, z=0.0, yaw=0.0, beat=1.0)
    floor = np.full((300, 360, 3), 225, dtype=np.uint8)

    def draw(people, tilt):
        frame = floor.copy()
        figures.draw(frame, people, 110, 180, 260, tilt)
        return frame

    first = draw([p], 0.32)
    assert np.count_nonzero(first != floor) > 4000
    assert np.any(first != draw([p], 0.91))
    assert np.array_equal(first, draw([p, dict(p, x=100.0)], 0.32))


def norm(v):
    return np.linalg.norm(v, axis=-1)


def audit(scene):
    """Stream chunks with one frame of overlap for velocity checks."""
    if scene.contacts is None:
        scene.contacts = figures.contacts(scene)
    frames, cast = scene.xy.shape
    worst = {}

    def record(label, values, minimum=False):
        result = float(np.min(values) if minimum else np.max(values))
        op = min if minimum else max
        worst[label] = op(worst.get(label, result), result)

    for begin in range(0, frames, 128):
        first, end = max(0, begin - 1), min(frames, begin + 128)
        points = np.empty((end - first, cast, len(figures.JOINTS), 3), np.float32)
        stances = np.empty((end - first, cast), int)
        for row, frame in enumerate(range(first, end)):
            people = scene.people(frame)
            assert len(people) == cast
            for j, p in enumerate(people):
                points[row, j] = list(figures.joints(p).values())
                stances[row, j] = int(p["_feet"][0])
        assert np.isfinite(points).all()
        joints = dict(zip(figures.JOINTS, points.transpose(2, 0, 1, 3)))
        held = scene.motifs[first:end] == "hold"
        record("lowest_pelvis_m", joints["pelvis"][..., 1], True)
        for joint in ["ankle", "knee", "ball"]:
            delta = joints["left_" + joint] - joints["right_" + joint]
            record(f"min_own_{joint}_spacing_m", norm(delta), True)
        floor_y = np.minimum(joints["left_ball"][..., 1], joints["right_ball"][..., 1])
        record("max_forefoot_height_error_m", np.abs(floor_y - 0.028))
        for i, side in enumerate(("left_", "right_")):
            for a, b, length in [
                ("hip", "knee", 0.439),
                ("knee", "ankle", 0.433),
                ("shoulder", "elbow", 0.301),
                ("elbow", "wrist", 0.266),
                ("wrist", "hand", 0.157),
            ]:
                error = np.abs(norm(joints[side + a] - joints[side + b]) - length)
                record("max_segment_error_m", error)
            moved = norm(np.diff(joints[side + "ball"], axis=0))
            support = (stances[1:] == stances[:-1]) & (stances[1:] % 2 == i)
            record("max_support_drift_per_frame_m", np.where(support, moved, 0))
            record("max_hold_drift_per_frame_m", np.where(held[1:] & held[:-1], moved, 0))
            record("max_forefoot_speed_m_s", moved * scene.fps)
            record("max_hand_speed_m_s", norm(np.diff(joints[side + "hand"], axis=0)) * scene.fps)

    assert worst["max_segment_error_m"] < 1.0e-5
    assert worst["max_forefoot_height_error_m"] < 1.0e-5
    assert worst["max_support_drift_per_frame_m"] < 1.0e-5
    assert worst["max_hold_drift_per_frame_m"] < 1.0e-5
    assert worst["lowest_pelvis_m"] > 0.5
    assert worst["min_own_knee_spacing_m"] > 0.098  # two 49 mm knee radii
    return dict(frames=frames, people=cast, poses=frames * cast, **worst)


if __name__ == "__main__":
    synthetic()
    from film import make_scene

    result = audit(make_scene())
    report = json.dumps(result, indent=2)
    print(report)
    (BUILD / "rigcheck.json").write_text(report + "\n")
