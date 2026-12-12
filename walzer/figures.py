"""Orthographic ensemble renderer. All world coordinates are in metres.

The native renderer adapts the lofted meshes and software rasterizer in the
earlier Codex floorwork study. C++17 and NumPy suffice, including on ARM.
"""

import ctypes as ct
import hashlib
import math
import os
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

LEVELS = {"low": -1, "middle": 0, "high": 1}
MOTIFS = ("travel", "rise", "sway", "turn", "reach", "low", "hold", "pulse")
JOINTS = ("pelvis", "waist", "chest", "neck", "head") + tuple(
    f"{side}_{joint}"
    for side in ("left", "right")
    for joint in ("hip", "knee", "ankle", "ball", "shoulder", "elbow", "wrist", "hand")
)


@lru_cache(maxsize=1)
def _load():
    """Build on first use. Multiple render workers can race safely."""
    src = Path(__file__).with_suffix(".cpp")
    build = src.parent / "build"
    build.mkdir(exist_ok=True)
    tag = hashlib.sha256(src.read_bytes() + os.uname().machine.encode()).hexdigest()[:16]
    target = build / f"figures-{tag}.so"
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=build) as tmp:
            lib = Path(tmp) / "figures.so"
            subprocess.run(
                [
                    os.environ.get("CXX", "c++"),
                    "-std=c++17",
                    "-O3",
                    "-ffast-math",
                    "-fPIC",
                    "-shared",
                    src,
                    "-o",
                    lib,
                ],
                check=True,
            )
            lib.replace(target)
    native = ct.CDLL(str(target))
    native.titan_draw.argtypes = [
        ct.c_void_p,
        ct.c_int,
        ct.c_int,
        ct.c_void_p,
        ct.c_int,
        ct.c_float,
        ct.c_float,
        ct.c_float,
        ct.c_float,
    ]
    native.titan_draw.restype = None
    native.titan_joints.argtypes = [ct.c_void_p, ct.c_void_p]
    native.titan_joints.restype = None
    return native


def _pack(people):
    rows = []
    for p in people:
        a, b = p["arms"]
        last_a, last_b = p.get("prev_arms", (a, b))
        r, g, blue = p["color"]
        speed, yaw = p["speed"], p["yaw"]
        motif = MOTIFS.index(p["motif"])
        previous = MOTIFS.index(p.get("prev_motif", p["motif"]))
        mirror = bool(p["mirror"])
        level = p.get("level", "low" if p["motif"] == "low" else "middle")
        feet = p.get("_feet", (0.0,) * 7)
        if len(feet) != 7:
            raise ValueError("Invalid contact targets")
        rows.append(
            (
                p["x"],
                p["z"],
                yaw,
                p["beat"],
                speed,
                r,
                g,
                blue,
                motif,
                a,
                b,
                mirror,
                p["phase"],
                p.get("vx", speed * math.sin(yaw)),
                p.get("vz", speed * math.cos(yaw)),
                p.get("bpm", 144),
                previous,
                last_a,
                last_b,
                bool(p.get("prev_mirror", mirror)),
                p.get("cue_beats", 3),
                LEVELS[level],
                LEVELS[p.get("prev_level", level)],
                "_feet" in p,
                *feet,
            )
        )
    data = np.asarray(rows, dtype=np.float32, order="C")
    if not np.isfinite(data).all():
        raise ValueError("Non-finite pose parameter")
    return data


def draw(rgb, people, scale, cx, cy, tilt):
    """Draw into a contiguous writable uint8 H × W × 3 RGB floor image.

    x points right, y up, z downstage. yaw 0 faces downstage, pi/2 right.
    tilt is elevation in radians. A point projects to (cx + scale*x,
    cy + scale*(sin(tilt)*z - cos(tilt)*y)). Arm angles are measured in
    degrees from down, in [anatomical left, anatomical right] order.
    Callers apply arm mirroring once before draw. 'mirror' switches the
    leading foot and side of the torso sway. Optional vx/vz and bpm allow
    approximate planted-foot motion in the direction of travel. Supply
    prev_motif, prev_arms, prev_mirror, prev_level, and cue_beats for smooth
    transitions. level is low, middle, or high. For curved travel use contacts().
    """
    if (
        rgb.ndim != 3
        or rgb.shape[2] != 3
        or rgb.dtype != np.uint8
        or not rgb.flags.c_contiguous
        or not rgb.flags.writeable
    ):
        raise ValueError("Expected a writable contiguous uint8 RGB image")
    if scale <= 0 or not all(math.isfinite(x) for x in (scale, cx, cy, tilt)):
        raise ValueError("Invalid camera")
    poses = _pack(people)
    if len(poses):
        _load().titan_draw(
            rgb.ctypes.data,
            rgb.shape[1],
            rgb.shape[0],
            poses.ctypes.data,
            len(poses),
            scale,
            cx,
            cy,
            tilt,
        )


def joints(person):
    """Return world-space joint coordinates as a dict of NumPy vectors."""
    data = _pack([person])
    out = np.empty((len(JOINTS), 3), dtype=np.float32)
    _load().titan_joints(data.ctypes.data, out.ctypes.data)
    return dict(zip(JOINTS, out))


def _smooth(x):
    u = np.clip(x, 0.0, 1.0)
    return u * u * (3 - 2 * u)


def _track(clock, path, yaw, mirrors, motifs, sample=None):
    """Plan a track of alternating floor contacts using the full path.

    A planted forefoot is fixed from the start to the end of its support
    beat. At a reversal of the lead foot we add one editorial pickup over
    two beats rather than dragging the planted foot backwards in time.
    """
    t = np.array(clock, dtype=float) * 3
    beat = t + float(mirrors[0])
    for change in np.flatnonzero(mirrors[1:] != mirrors[:-1]) + 1:
        beat += _smooth((t - t[change]) / 2)
    yaw = np.unwrap(yaw)
    # If two consecutive long sideways steps would require a split, use
    # two quick closing steps in the same time. The next lead stays intact.
    if len(t) > 1:
        sideways = np.abs((np.gradient(path, t) * np.exp(1j * yaw)).real)
        for start in 2 * np.unique(np.floor(t[sideways > 0.49] / 2)):
            beat += np.clip(t - start, 0.0, 2.0)
    # Centre each stance in time, retaining virtual neighbours at the ends
    # to define the swing curve even in the first and last frame.
    n = np.arange(int(np.floor(beat[0])) - 2, int(np.ceil(beat[-1])) + 3)
    target = np.interp(n + 0.5, beat, path)
    facing = np.interp(n + 0.5, beat, yaw)
    L = np.exp(-1j * facing)
    s = np.where(n % 2, -1.0, 1.0)
    idx = np.searchsorted(beat, n + 0.5).clip(0, len(beat) - 1)
    low = motifs == "low"
    hold = motifs == "hold"
    # Preserve the last level while suspended.
    active = np.maximum.accumulate(np.where(hold, 0, np.arange(len(t))))
    bent = low[active[idx]]
    # Open a little further for sideways travel. Bring the trailing foot
    # alongside rather than crossing both slippers at the exchange.
    lateral = np.abs((np.gradient(target) * L.conjugate()).real)
    width = np.clip(0.5 * lateral + 0.069, 0.093, 0.248)
    width = np.maximum(width, np.where(bent, 0.196, 0.0))
    # A two-foot suspension can include a little root sway from the path
    # solver. Lock both supports through the entire sustained interval,
    # including the footprints on either side that bookend the swing.
    fixed = np.zeros(len(n), bool)
    changes = np.diff(np.r_[False, hold, False].astype(int))
    for begin, end in zip(np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)):
        hold_path = path[begin:end]
        centre = np.mean(hold_path)
        if np.max(np.abs(hold_path - centre)) > 0.39:
            continue
        first = beat[begin]
        last = beat[end] if end < len(beat) else np.ceil(beat[-1])
        on_floor = (first - 1.00001 <= n) & (n <= last + 0.00001)
        fixed |= on_floor
        target[on_floor] = centre
        facing[on_floor] = np.median(yaw[begin:end])
        bent[on_floor] = low[active[begin]]
        width[on_floor] = 0.196 if low[active[begin]] else 0.093
    L = np.exp(-1j * facing)
    toe = facing + s * (0.135 + 0.37 * bent)
    ankle = target + L * width * s
    # For adjacent footprints close in both axes separate along the local
    # side direction. Relax both footprints once, then reuse the pair for
    # the complete stance and swing to preserve the floorspace contacts.
    axis = np.exp(-0.5j * (facing[1:] + facing[:-1]))
    foot = 1j * np.exp(-1j * toe)
    for _ in range(6):
        for a, b in ((-0.04, 0.086), (0.165, 0.111), (0.0, 0.13)):
            d = np.diff(ankle + a * foot) * s[1:] * axis.conjugate()
            wide = np.clip(b - d.real, 0.0, 0.21)
            allowance = _smooth((0.31 - np.abs(d.imag)) / 0.12)
            delta = wide * allowance * 0.48 * s[1:] * axis
            ankle[1:] += delta * ~fixed[1:]
            ankle[:-1] -= delta * ~fixed[:-1]
    balls = ankle + 0.128 * foot
    # For the recording, evaluate the same planned steps on another clock.
    # This preserves exact contact boundaries through tempo changes, and
    # avoids deriving velocities from the stationary lead-in and tail.
    if sample is not None:
        clock_out, path, yaw = sample
        beat = np.interp(clock_out, clock, beat)
    result = np.empty((len(beat), 7), np.float32)
    result[:, 0] = beat
    frame = np.exp(1j * yaw)
    for k in range(2):
        i = 2 * np.floor((beat - k) / 2).astype(int) + k - n[0]
        u = _smooth(beat - n[i] - 1.0)
        point = balls[i] + (balls[i + 2] - balls[i]) * u
        angle = toe[i] + np.angle(np.exp(1j * (toe[i + 2] - toe[i]))) * u
        local = (point - path) * frame
        result[:, 1 + 3 * k] = local.real
        result[:, 2 + 3 * k] = local.imag
        result[:, 3 + 3 * k] = angle - yaw
    return result


def contacts(scene, sample=None):
    """Return pose_params(frame, dancer) for keyword expansion into people.

    The scene supplies clock in bars, complex (x + iz) coordinates in xy,
    yaw in radians, mirrors and motifs, each array indexed [frame, dancer].
    The plan estimates steps within the score reading. It does not derive
    stance durations from individual symbols.
    """
    columns = []
    for j, column in enumerate(zip(scene.xy.T, scene.yaw.T, scene.mirrors.T, scene.motifs.T)):
        dst = None if sample is None else (sample.clock, sample.xy[:, j], sample.yaw[:, j])
        columns.append(_track(scene.clock, *column, sample=dst))
    feet = np.stack(columns, axis=1)
    if not np.isfinite(feet).all():
        raise ValueError("Invalid contact path")

    def pose_params(frame, dancer):
        return {"_feet": feet[frame, dancer]}

    return pose_params
