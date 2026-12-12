"""One continuous floor in metres. Complex coordinates: real right, imag down on the plan.
Every position is indexed by the same dancer for the duration. Never reassign by proximity.
"""

from math import cos, pi, sin

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

CAST = [f"{g}{n}" for g in "ABCDEFGH" for n in range(1, 6)]
PAIR = ["AD", "EH", "GF", "CB"]  # sheet 5, starting at bottom and moving counterclockwise
BPM = 144
FPS = 24
SUB = 4  # solver samples per bar
BAR = 180 / BPM


def cis(a):
    return np.exp(1j * a)


def smooth(t):
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def spiral(count):
    # Constant spacing along a coiled file. Radius grows by 1.65 m per revolution.
    a = np.linspace(0, 20, 4096)
    points = (0.52 + 0.265 * a) * cis(a)
    return np.interp(np.arange(count) * 1.23, np.r_[0, np.cumsum(abs(np.diff(points)))], points)


# The two file ends almost meet along the lower edge of the opening plan.
# Orient the coils to that edge and lengthen the last two gaps into tangents.
DOUBLE = spiral(20) * cis(pi + 0.45)
DOUBLE[-2:] = [-2.00 + 3.46j, -3.39 + 3.46j]
COIL_Y = 4.8
CORNER = spiral(10)
# Digit placement in the page 7 diagram, in units of one place. Bottom sector.
WEDGE = [
    -0.5 + 4.4j,
    0.5 + 4.4j,
    -1 + 5.4j,
    5.4j,
    1 + 5.4j,
    3.4j,
    -1.5 + 6.4j,
    -0.5 + 6.4j,
    0.5 + 6.4j,
    1.5 + 6.4j,
]
# Index within each of the three trios in the page 8 annotation. X4 has its own role.
TRIOS = [(0, 0), (0, 1), (1, 2), None, (2, 2), (0, 2), (1, 0), (1, 1), (2, 0), (2, 1)]


def geometry(person, key, t):
    g = person[0]
    n = int(person[1]) - 1
    i = ord(g) - 65
    half = 1 if i >= 4 else -1
    odd = 1 if n % 2 == 0 else -1
    q = next(j for j, p in enumerate(PAIR) if g in p)
    side = PAIR[q].index(g)
    d = n + side * 5
    basis = (-1j) ** q
    # Twin spirals, reflected about the room center line. Head/tail order editorial.
    offset = DOUBLE[19 - (i % 4 * 5 + n)]

    def coil(angle):
        a = offset * cis(angle)
        return half * (4.15 + a.real) + 1j * (COIL_Y + a.imag)

    def files(opening):
        return half * (
            4.25 + 0.29 * (n - 2) + 0.75 * odd + opening * (1.9 - 0.83 * (i % 4))
        ) + 1j * ((i % 4 - 1.5) * 3.78 + (n - 2) * 0.69)

    if key == "1a":
        return coil(0)
    if key in ("1b", "1c"):
        # The tails leave along the middle. Both files curve out to the sides
        # while opening into the numbered rows. Keep this arc continuous
        # across the two-bar link rather than restarting at the cue boundary.
        u = (2 * t if key == "1b" else 2 + 10 * t) / 12
        # Gradually leave the two-foot suspension. A linear start made
        # the smoothing solver move some feet ahead of their release.
        ramp = 0.16
        u = (0.5 * u * u / ramp if u < ramp else u - 0.5 * ramp) / (1 - 0.5 * ramp)
        angle = 1.21 * u + 2.15 * smooth(u)
        return mix(coil(angle), files(1), smooth(max(0, (u - 0.01) / 0.99))) + half * 0.4 * sin(
            pi * u
        )
    if key == "2a":
        return files(1 - smooth(t))
    if key in ("2b", "2f"):
        return files(0) + odd * half * 0.33 * sin(pi * t)

    def row():
        x = ["CBFG", "DAEH"][int(g in "DAEH")].index(g)
        return (
            (x - 1.5) * 4.0
            + 0.40 * (n - 2) * half
            + 1j * ((4.0 if g in "DAEH" else -4.0) + (n - 2) * 1.41)
        )

    if key in ("2c", "2g"):
        return files(0) + 1j * odd * 0.21 * sin(pi * t)
    if key == "2d":
        return files(0) + half * 0.8 * smooth(t)
    if key == "2e":
        return files(0) + half * 0.8 * (1 - smooth(t))
    if key == "3p":
        return mix(files(0), row(), 0.24 * smooth(t))
    if key.startswith("3"):
        # Opposed arcs let adjacent files pass. S on meeting line takes larger steps.
        a = "abcd".index(key[1])
        u = (a + t) / 4
        p = mix(files(0), row(), 0.24 + 0.76 * smooth(min(1, u * 2.15)))
        big = g in "BGCF"
        width = 1.38 if big else 0.67
        return p + half * width * (sin(4 * pi * u) + 0.62j * sin(8 * pi * u)) * (1 if big else -1)
    corner = 5.0 * basis * (1j - 1)
    # A5-D1, E5-H1, G5-F1 and C5-B1 near the middle of the file.
    axis = basis * cis(pi / 4) * (-1 if q in (0, 3) else 1)
    diag = corner + axis * 1.13137 * (d - 4.5)
    # Rotate both neighbouring files together into the diagonal, then open
    # their ranks. Interpolating directly folds one file through its neighbour.
    if key in ("4a", "4b"):
        start = -1 if q % 2 == 0 else 1
        sweep = np.angle(axis / start)
        if key == "4a":
            u = smooth(min(1, t / 0.91))
            c = mix(0.8 * corner, corner, u)
            return (
                c
                + 0.40 * (n - 2) * half * (1 - u)
                + ((side - 0.5) * start * mix(4, 5.25, u) + (n - 2) * 1.41j) * cis(sweep * u)
            )
        u = smooth(max(0, (t - 0.15) / 0.85))
        # Take the shorter arc to straighten each subgroup.
        direction = 1j * cis(sweep) * cis(np.angle(axis / (1j * cis(sweep))) * u)
        return (
            corner
            + axis * (side - 0.5) * mix(5.25, 5.66, u)
            + (n - 2) * direction * mix(1.41, 1.13137, u)
        )
    if key == "4c":
        return mix(diag, corner + 0.69 * (diag - corner), smooth(t)) + basis * 0.64 * sin(pi * t)

    def corner_coil(angle):
        return corner + basis * CORNER[9 - d] * cis(angle)

    if key == "5a":
        return mix(
            corner + 0.69 * (diag - corner), corner_coil(-5.9 + 6.3 * t), smooth(min(1, t * 1.65))
        )
    edge = basis * ((d - 4.5) * 1.34 + 6.8j)
    if key == "5b":
        return mix(corner_coil(0.4 + 2.4 * t), edge, smooth(t)) + basis * (0.98j * sin(pi * t))
    if key == "5c":
        return edge + basis * (
            0.85j * odd * sin(4 * pi * t) + 1.2 * smooth(t) + 0.82 * sin(4 * pi * t)
        )

    # Exchange advance/yield roles inside a pair while the four sections circulate.
    def wheel(turn, bend=1, rad=1):
        angle = -pi / 2 + q * (-pi / 2) + side * pi / 4
        return (rad * (2.15 + n * 1.52)) * cis(angle + (n - 4) * 0.188 * bend + turn)

    if key in ["6a", "6x", "6b"]:
        u = (["6a", "6x", "6b"].index(key) + t) / 3
        residual = pi * (1 - u)
        a = (edge + basis * 1.2) * cis(-pi * u)
        b = wheel(residual)
        big = (key == "6a") == bool(side)
        weave = 0 if key == "6b" else (1 if side else -1) * (1.12 if big else 0.5) * sin(2 * pi * t)
        return mix(a, b, smooth(u)) + basis * cis(-pi * u) * weave * 1j
    if key == "6c":
        return wheel(-1.5 * pi * t, cos(pi * t), 1 - 0.11 * sin(pi * t))
    wedge = WEDGE[d] * basis * 1.19
    if key == "6d":
        u = smooth(np.clip((t - 0.45) / 0.55, 0, 1))
        return mix(
            wheel(-1.5 * pi + pi * 0.5 * smooth(t), -1 + 1.6 * sin(pi * t)), wedge, u
        ) + basis * 0.8 * sin(pi * t)

    def cluster(turn=0, spin=0):
        tr = TRIOS[d]
        if not tr:
            return basis * cis(turn) * 3.0j
        arm, idx = tr
        center = [-2.25 + 6.45j, 4.35j, 2.25 + 6.45j][arm]
        return basis * cis(turn) * (center + cis(spin + idx * 2 * pi / 3 + arm * 2 * pi / 3) * 0.95)

    if key.startswith("7"):
        # Keep numbered subsets in their sectors. Paths into the wedges are estimated.
        k = "abcdx".index(key[1])
        strength = [
            g in "BDHF" and n >= 1,
            g in "CAEG" and n >= 2,
            (g in "CAEG" and n <= 1) or (g in "BDHF" and n == 0),
            not (n == 0 or (side == 0 and n == 1)),
            not ((n >= 2 and side == 0) or (n == 0 and side == 1)),
        ][k]
        v = 0.7 if strength else (0.0 if k < 3 else 0.22)
        base = wedge if k < 3 else mix(wedge, cluster(), smooth((k - 3 + t) / 2))
        freq = [1, 1, 1, 3, 2][k]
        return base + basis * (
            v * (sin(2 * pi * t * freq) + 1j * 0.7 * sin(pi * t * freq)) * (1 if side else -1)
        )
    if key == "8a":
        return cluster(spin=2 * pi * smooth(t))
    if key == "8b":
        return cluster(spin=0.78 * sin(4 * pi * t)) + basis * 0.38j * sin(4 * pi * t) * (
            1 if side else -1
        )
    if key == "8c":
        return cluster() + basis * 0.24 * odd * sin(2 * pi * t)
    if key == "8d":
        return cluster(-pi / 2 * t)

    # The four inward forks on sheet 9. Allocate the extra person to the junction.
    def fork():
        tr = TRIOS[d]
        if not tr:
            return -1j * basis * 5.56j
        arm, idx = tr
        ray = [-0.84 + 0.54j, -1j, 0.84 + 0.54j][arm]
        return -1j * basis * (5.56j + ray * (3 - idx) * 1.22)

    if key == "9a":
        return cluster(-pi / 2, pi * smooth(t))
    if key == "9b":
        return cluster(-pi / 2, pi + 2 * pi * smooth(t))
    if key == "9c":
        return mix(cluster(-pi / 2, pi), fork(), smooth(t))
    if key == "9d":
        return fork()
    raise ValueError(f"No floor reading for {key}")


def guides(cues):
    points = []
    for cue in cues:
        length = cue["bars"] * SUB
        for tick in range(length):
            points.append([geometry(p, cue["key"], tick / length) for p in CAST])
    points.append([geometry(p, cues[-1]["key"], 1) for p in CAST])
    return np.array(points)


def solve(guide):
    """Project separation and speed constraints on the whole space-time path.
    Smooth corrections across time to avoid dancer swaps and abrupt evasive jumps.
    """
    import ctypes as ct

    data = np.ascontiguousarray(guide.copy())
    solver = ct.CDLL("./routes.so")
    solver.relax(ct.c_void_p(data.ctypes.data), len(data), len(CAST), ct.c_double(BAR / SUB))
    return gaussian_filter1d(data, 0.72, axis=0)


def paths(cues):
    points = solve(guides(cues))
    curves = CubicSpline(np.arange(len(points)) / SUB, points, bc_type="clamped")
    clock = np.arange(round((len(points) - 1) * FPS * BAR / SUB)) / (FPS * BAR)
    # Uncoil at a more even travelling speed. Redistribute the floor travel
    # inside the two opening travel phrases without changing music, gestures
    # or anyone's path through space. Keep the two banks on a common clock.
    boundaries = np.cumsum([0] + [c["bars"] for c in cues])
    limits = {c["key"]: (boundaries[i], boundaries[i + 1]) for i, c in enumerate(cues)}
    motion = clock.copy()
    if "1b" in limits and "1c" in limits:
        start, stop = limits["1b"][0], limits["1c"][1]
        rows = (clock >= start) & (clock <= stop)
        u = clock[rows]
        speed = abs(curves(u, 1)).max(axis=1) / BAR
        weights = np.maximum(0.5, gaussian_filter1d(speed, 10))
        distance = np.r_[0, np.cumsum((weights[:-1] + weights[1:]) * 0.5)]
        paced = np.interp(u, start + (stop - start) * distance / distance[-1], u)
        envelope = np.minimum(1, np.minimum((u - start) / 0.9, (stop - u) / 1.2))
        motion[rows] += 0.7 * (paced - u) * envelope
        motion = clock + gaussian_filter1d(motion - clock, 10)
        assert np.all(np.diff(motion) > 0)
    return clock, curves(motion), curves(motion, 1) * np.gradient(motion, clock)[:, None] / BAR
