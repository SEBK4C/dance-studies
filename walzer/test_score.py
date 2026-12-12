"""Regression targets read from the photographed plans and the working edition."""

import unittest
from copy import deepcopy
from itertools import groupby

import numpy as np

from edition import CAST, Scene, split
from reading import CUES
from soundtrack import anchors
from staging import PAIR, TRIOS
from uncertainty import MARKS


class ReadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = Scene()
        cls.by_key = {c["key"]: k for k, c in enumerate(CUES)}

    def end(self, key):
        row = self.scene.xy[self.scene.starts[self.by_key[key] + 1] - 1]
        return dict(zip(CAST, row))

    def test_fixed_inset(self):
        from film import Film, focus_order

        for person in CAST:
            frame_focus = focus_order(self.scene, person)[self.scene.index]
            self.assertTrue(np.all(frame_focus == CAST.index(person)))
        film = Film(self.scene, follow="E2")
        self.assertIsNone(film.spare)
        self.assertEqual(film.frame(800).size, (1920, 1080))

    def test_exact_coverage(self):
        self.assertEqual(CAST, [g + n for g in "ABCDEFGH" for n in "12345"])
        self.assertEqual([p for p, _ in groupby(c["page"] for c in CUES)], list(range(1, 10)))
        self.assertEqual(len(CUES), 39)
        self.assertEqual(len(self.scene.bar_roles), 270)
        self.assertEqual(set(MARKS), set(self.by_key))
        for name in CAST:
            t = 0
            for b in self.scene.gestures[name]:
                self.assertEqual(t, b["start"])
                t += b["length"]
                role = b["pose"]
                x, y, r, d = role["box"]
                self.assertTrue(0 <= x < r <= 1500 and 0 <= y < d <= 2000)
                self.assertTrue(1 <= role["source_page"] <= 9 and role["action"] and role["doubt"])
            self.assertEqual(t, 270)

    def test_missing_duplicate_or_unknown(self):
        for op in ("missing", "duplicate", "unknown"):
            c = deepcopy(CUES[0])
            tags = c["roles"][0]["ids"]
            if op == "missing":
                tags.pop()
            elif op == "unknown":
                tags[0] = "A6"
            else:
                tags.append(tags[0])
            with self.assertRaises(ValueError):
                split([c])

    def test_banks_and_numbered_parts(self):
        pos = dict(zip(CAST, self.scene.xy[0]))
        self.assertTrue(all(pos[n].real < 0 for n in CAST[:20]))
        self.assertTrue(all(pos[n].real > 0 for n in CAST[20:]))
        self.assertLess(abs(pos["A1"] - pos["E1"]), 1.65)
        self.assertGreater(pos["A1"].imag, 8)
        self.assertLess(abs(pos["A2"].imag - pos["A1"].imag), 0.2)
        i = self.by_key["2a"]
        for n in "12345":
            base = self.scene.parts["E" + n][i]
            mirrored = self.scene.parts["A" + n][i]
            self.assertFalse(base["mirror"])
            self.assertTrue(mirrored["mirror"])
            self.assertEqual(base["box"], mirrored["box"])
            self.assertEqual(base["arms"], mirrored["arms"][::-1])
        self.assertEqual(len({tuple(self.scene.parts["E" + n][i]["box"]) for n in "12345"}), 5)
        self.assertEqual(self.scene.parts["E2"][self.by_key["3a"]]["mirror"], True)

    def test_corner_transitions(self):
        pos = self.end("4b")
        for a, b in [("A5", "D1"), ("B1", "C5"), ("G5", "F1"), ("E5", "H1")]:
            self.assertLess(abs(pos[a] - pos[b]), 1.6)
        pos = self.end("5c")
        for sector, direction in zip(["AD", "EH", "GF", "CB"], [1j, 1, -1j, -1]):
            self.assertTrue(all((p / direction).real > 5 for n, p in pos.items() if n[0] in sector))

    def test_eight_rays_and_ten_place_wedges(self):
        pos = self.end("6b")
        for k, g in enumerate("ADCBGFEH"):
            ray = pos[g + "5"] / np.exp(1j * (k - 2) * np.pi / 4)
            self.assertLess(abs(np.angle(ray)), np.pi / 16)
            self.assertGreater(abs(ray), 7)
        pos = self.end("7a")
        for first, second, turn in [("A", "D", 1), ("E", "H", -1j), ("G", "F", -1), ("C", "B", 1j)]:
            last = 0
            for row in [
                [second + "1"],
                [first + n for n in "12"],
                [first + n for n in "345"],
                [second + n for n in "2345"],
            ]:
                pts = np.array([pos[n] / turn for n in row])
                self.assertGreater(min(pts.imag), last + 0.3)
                self.assertTrue(np.all(np.diff(pts.real) > 0))
                last = max(pts.imag)

    def test_trios_and_junctions(self):
        self.assertEqual(PAIR, ["AD", "EH", "GF", "CB"])
        groups = [
            [
                n
                for n, entry in zip("A1 A2 A3 A4 A5 D1 D2 D3 D4 D5".split(), TRIOS)
                if entry and entry[0] == k
            ]
            for k in range(3)
        ]
        self.assertEqual(groups, [["A1", "A2", "D1"], ["A3", "D2", "D3"], ["A5", "D4", "D5"]])
        self.assertEqual([len(r["ids"]) for r in CUES[self.by_key["8c"]]["roles"]], [12, 12, 12, 4])
        self.assertEqual(set(CUES[self.by_key["9a"]]["roles"][0]["ids"]), {"A4", "C4", "E4", "G4"})
        pos = self.end("9d")
        for person, ray in [("A4", 1), ("C4", 1j), ("E4", -1j), ("G4", -1)]:
            self.assertLess(abs(pos[person] - 5.56 * ray), 0.1)

    def test_record_landmarks(self):
        grid = anchors(CUES)
        self.assertEqual(len(grid), 271)
        for bar, value in [
            (0, 4.10),
            (22, 23.87),
            (102, 91.03),
            (186, 160.24),
            (250, 202.58),
            (268, 213.01),
            (270, 215.7),
        ]:
            self.assertAlmostEqual(grid[bar], value)


if __name__ == "__main__":
    unittest.main()
