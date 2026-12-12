"""Validate the editorial reading, split shared staves, then evaluate the company."""

import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.distance import pdist

from reading import CUES, variations
from staging import BAR, BPM, CAST, COIL_Y, FPS, PAIR, paths

PALETTE = ["#047C83", "#2361B4", "#794CA8", "#B73064", "#D55129", "#C0870C", "#498840", "#273864"]
COLORS = [tuple(bytes.fromhex(c[1:])) for c in PALETTE]
BUILD = Path("build")


def split(cues):
    result = {name: [] for name in CAST}
    seen = set()
    bar = 0
    for cue in cues:
        key = cue["key"]
        if key in seen or not isinstance(cue["bars"], int) or cue["bars"] < 1 or not cue["doubt"]:
            raise ValueError(f"Bad key, duration or uncertainty for {key}")
        seen.add(key)
        used = set()
        for role in cue["roles"]:
            x, y, r, b = role["box"]
            if not (0 <= x < r <= 1500 and 0 <= y < b <= 2000):
                raise ValueError(f"{key}: source box outside sheet")
            if role["support"] not in ["hold", "place", "forward", "back", "side"] or role[
                "level"
            ] not in ["low", "middle", "high"]:
                raise ValueError(f"{key}: unknown sign")
            for name in role["ids"]:
                if name in used or name not in result:
                    raise ValueError(f"{key}: duplicate or unknown dancer {name}")
                used.add(name)
                result[name].append(
                    dict(
                        start_bar=bar,
                        seconds=bar * BAR,
                        **{k: v for k, v in cue.items() if k != "roles"},
                        **{k: v for k, v in role.items() if k != "ids"},
                    )
                )
        if used != set(CAST):
            raise ValueError(f"{key}: missing dancers {sorted(set(CAST) - used)}")
        bar += cue["bars"]
    return result


def export_parts(parts):
    folder = BUILD / "parts"
    folder.mkdir(exist_ok=True, parents=True)
    for name in CAST:
        (folder / f"{name}.json").write_text(
            json.dumps(parts[name], indent=2, ensure_ascii=False) + "\n"
        )


def faces(xy, v, cues, starts, parts):
    # Paths and facings are distinct. Face the chain, an orbit, or the inside of a trio.
    look = -xy.copy()
    turns = np.zeros(xy.shape)
    for k, c in enumerate(cues):
        key = c["key"]
        start, end = starts[k : k + 2]
        sl = slice(start, end)
        u = np.arange(end - start) / (end - start)
        for j, name in enumerate(CAST):
            role = parts[name][k]
            g = name[0]
            q = next(m for m, p in enumerate(PAIR) if g in p)
            basis = (-1j) ** q
            side = 1 if g in "ABCD" else -1
            r = xy[sl, j]
            vel = v[sl, j]
            if key in ("1a", "1b"):
                f = (COIL_Y * 1j - side * 4.15 - r) * side * 1j
            elif key in ("2c", "2g") and name[1] in "15":
                step = 1 if name[1] == "1" else -1
                f = (xy[sl, j + step] - r) * side * step * 1j
            elif key.startswith("2"):
                f = -side + 0j
            elif key == "4b" and role["motif"] == "reach":
                partner = PAIR[q][int(name[1] == "5")] + ("1" if name[1] == "5" else "5")
                f = xy[sl, CAST.index(partner)] - r
            elif key == "5a" and role["support"] == "side":
                f = 5 * basis * (1j - 1) - r
            elif key.startswith("7"):
                f = -basis * 1j
            elif key in ("9a", "9b", "8a") and name not in ("A4", "E4", "G4", "C4"):
                from staging import TRIOS

                sector = PAIR[q]
                trio = TRIOS[sector.index(g) * 5 + int(name[1]) - 1][0]
                members = [
                    CAST.index(sector[i // 5] + str(i % 5 + 1))
                    for i, tr in enumerate(TRIOS)
                    if tr and tr[0] == trio
                ]
                f = xy[sl][:, members].mean(axis=1) - r
            elif key.startswith("9"):
                f = -1j * basis * (-1j)
            elif role["support"] == "forward":
                f = vel - 0.014 * r
            else:
                f = -r
            look[sl, j] = f
            if role["motif"] == "turn" and key not in ("6c", "9a", "8a", "3b", "3d"):
                sign = -1 if role["mirror"] else 1
                if key in ("2b", "2f") and name[1] in "24":
                    sign *= -1
                turns[sl, j] = sign * (
                    2 * np.pi * u * u * (3 - 2 * u)
                    if key[0] == "7"
                    else 1.48 * np.sin(np.pi * u) ** 2
                )
    look /= np.maximum(abs(look), 1e-5)
    heading = np.unwrap(np.angle(look.imag + 1j * look.real), axis=0)
    return gaussian_filter1d(heading, FPS * 0.43, axis=0) + np.cumsum(
        np.angle(np.exp(1j * np.diff(turns, axis=0, prepend=0))), axis=0
    )


class Scene:
    fps = FPS
    bpm = BPM

    def __init__(self, cues=CUES):
        self.cues = cues
        self.parts = split(cues)
        self.starts = np.rint(np.cumsum([0] + [c["bars"] * BAR * FPS for c in cues])).astype(int)
        self.clock, self.xy, self.v = paths(cues)
        self.index = np.searchsorted(self.starts[1:], np.arange(len(self.clock)), side="right")
        self.yaw = faces(self.xy, self.v, cues, self.starts, self.parts)
        self.roles = [[self.parts[name][i] for name in CAST] for i in range(len(cues))]
        self.mirrors = np.array([[r["mirror"] for r in row] for row in self.roles])[self.index]
        for k, cue in enumerate(cues):
            if cue["key"] in ("2a", "2e"):
                self.mirrors[self.starts[k] : self.starts[k + 1], 1::5] ^= True
                self.mirrors[self.starts[k] : self.starts[k + 1], 3::5] ^= True
        # Coalesce successive bars with the same interpretation. A new
        # gesture starts its own visual playhead, preserving the local cue.
        self.bar_roles = []
        self.gestures = {name: [] for name in CAST}
        for k, c in enumerate(cues):
            for bar in range(c["bars"]):
                row = []
                for j, name in enumerate(CAST):
                    base = self.roles[k][j]
                    update = variations(c["key"], name, bar) or {}
                    pose = {**base, "source_page": c["page"], **update}
                    blocks = self.gestures[name]
                    if not blocks or blocks[-1]["pose"] != pose:
                        blocks.append(dict(start=len(self.bar_roles), length=0, pose=pose))
                    blocks[-1]["length"] += 1
                    row.append(blocks[-1])
                self.bar_roles.append(row)
        self.motifs = np.array([[item["pose"]["motif"] for item in row] for row in self.bar_roles])[
            self.clock.astype(int)
        ]
        self.contacts = None
        self.adjust = None

    def phase(self, i):
        k = self.index[i]
        return (i - self.starts[k]) / (self.starts[k + 1] - self.starts[k])

    def people(self, i):
        row = self.bar_roles[int(self.clock[i])]
        out = []
        for j, block in enumerate(row):
            r = block["pose"]
            prev = self.bar_roles[max(0, block["start"] - 1)][j]["pose"]
            z, w = self.xy[i, j], self.v[i, j]
            p = dict(
                x=z.real,
                z=z.imag,
                yaw=self.yaw[i, j],
                beat=self.clock[i] * 3,
                speed=abs(w),
                vx=w.real,
                vz=w.imag,
                bpm=BPM,
                color=COLORS[j // 5],
                phase=(self.clock[i] - block["start"]) / block["length"],
                cue_beats=block["length"] * 3,
            )
            for attr in ["arms", "motif", "mirror", "level"]:
                p[attr] = r[attr]
                p["prev_" + attr] = prev[attr]
            if self.adjust is not None:
                for attr in ("arms", "prev_arms"):
                    p[attr] = [a + b for a, b in zip(p[attr], self.adjust[i, j])]
            if self.contacts is not None:
                p.update(self.contacts(i, j))
            out.append(p)
        return out

    def audit(self):
        xy = self.xy
        assert np.isfinite(xy).all() and np.isfinite(self.yaw).all()
        sep = np.array([pdist(np.column_stack([p.real, p.imag])).min() for p in xy])
        speed = abs(self.v)
        rates = abs(np.diff(self.yaw, axis=0)) * FPS
        assert xy.shape == (self.starts[-1], 40)
        assert speed.max() < 2.4 and sep.min() > 0.90
        report = dict(
            people=len(CAST),
            sheets=len(set(c["page"] for c in self.cues)),
            cues=len(self.cues),
            assignments=len(CAST) * len(self.cues),
            frames=len(xy),
            seconds=len(xy) / FPS,
            min_root_distance_m=round(float(sep.min()), 3),
            max_root_speed_m_s=round(float(speed.max()), 3),
            max_yaw_degrees_s=round(float(np.degrees(rates.max())), 1),
            max_acceleration_m_s2=round(float(abs(np.diff(self.v, axis=0)).max() * FPS), 2),
        )
        print(json.dumps(report, indent=2))
        (BUILD / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
        return report

    def export(self):
        export_parts(self.gestures)
        np.savez_compressed(
            BUILD / "company.npz", cast=CAST, clock=self.clock, xy=self.xy, yaw=self.yaw
        )
        changes = [
            dict(
                key=c["key"],
                title=c["title"],
                page=c["page"],
                frame=int(start),
                seconds=start / FPS,
            )
            for c, start in zip(self.cues, self.starts)
        ]
        (BUILD / "cues.json").write_text(json.dumps(changes, indent=2) + "\n")
        return self.audit()


if __name__ == "__main__":
    Scene().export()
