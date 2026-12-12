"""A critical rehearsal reading, not automatic symbol recognition.

Each cue covers all 40 dancers in parallel. Boxes are xyxy in upright 1500 ×
2000 pixel photographs (rotate sheet 1 counterclockwise once). 'support'
and 'level' describe ONE characteristic support, not all the signs in a bar.
See reading.md for assumptions, alternatives and expanded repeat counts.
"""

import re
from copy import deepcopy

ALL = "ABCDEFGH"
X, Y = "CAEG", "BDHF"
CAST = [g + str(n) for g in ALL for n in range(1, 6)]
CUES = []


def cast(spec):
    """Expand e.g. 'CAEG15 BDHF3' into two disjoint sets of individual IDs."""
    members = []
    for token in spec.split():
        match = re.fullmatch(r"([A-H]+)([1-5]*)", token)
        if not match:
            raise ValueError(f"Bad cast selector {token}")
        groups, numbers = match.groups()
        members.extend(g + n for g in groups for n in numbers or "12345")
    return members


def role(spec, box, action, motif, arms, support, level="middle", mirror=False):
    """Arms are absolute elevations from down, anatomical left then right.

    The caller describes a base movement. Mirroring exchanges sides in
    the arm targets and the prose here. The renderer uses the flag only
    for foot and body phase. The chosen heights are staging estimates.
    """
    if mirror:
        arms = arms[::-1]
        action = re.sub(
            r"\b(left|right)\b", lambda m: "right" if m[0] == "left" else "left", action
        )
    return dict(
        ids=cast(spec),
        box=list(box),
        action=action,
        motif=motif,
        arms=list(arms),
        support=support,
        level=level,
        mirror=mirror,
    )


def cue(key, title, bars, doubt, *roles):
    CUES.append(
        dict(page=int(key[0]), key=key, title=title, bars=bars, doubt=doubt, roles=list(roles))
    )


# 1. The writing turns through a right angle relative to the title.
# A-D read as the model here, E-H as the reflection. The short even
# starting staff is side by side with the long odd one.
cue(
    "1a",
    "Two coils",
    10,
    "Do the even numbers sustain or follow the long staff?",
    *(
        role(bank + numbers, box, action, motif, arms, "place", level, reflected)
        for bank, reflected in [("ABCD", False), ("EFGH", True)]
        for numbers, box, action, motif, arms, level in [
            (
                "135",
                (866, 863, 1044, 1658),
                "Rise through both feet, lengthen the torso and lift both arms.",
                "rise",
                (142, 142),
                "high",
            ),
            (
                "24",
                (1056, 1539, 1264, 1663),
                "Hold the second starting shape, open both arms at middle level.",
                "hold",
                (82, 82),
                "middle",
            ),
        ]
    ),
)
cue(
    "1b",
    "Unwind",
    2,
    "Horizontal ties may cue contact or just a shared onset.",
    role(
        "ABCD135",
        (866, 536, 1002, 886),
        "Step forward low, release the left side, then recover to middle.",
        "low",
        (50, 90),
        "forward",
        "low",
    ),
    role(
        "EFGH135",
        (866, 536, 1002, 886),
        "Step forward low, release the left side, then recover to middle.",
        "low",
        (50, 90),
        "forward",
        "low",
        True,
    ),
    role(
        "ABCD24",
        (747, 689, 867, 840),
        "Turn out of the coil, reaching left at shoulder level.",
        "turn",
        (98, 42),
        "side",
        mirror=True,
    ),
    role(
        "EFGH24",
        (609, 689, 747, 840),
        "Turn out of the coil, reaching left at shoulder level.",
        "turn",
        (98, 42),
        "side",
    ),
)
cue(
    "1c",
    "Parallel routes",
    10,
    "Read the paired 5 signs as five two-bar passes.",
    *(
        role(
            bank,
            (845, 207, 1000, 558),
            "Alternate forward middle steps, following the curve out of the coil.",
            "travel",
            (38, 46),
            "forward",
            mirror=reflected,
        )
        for bank, reflected in [("ABCD", False), ("EFGH", True)]
    ),
)


# 2. Five simultaneous staves. The model changes banks: E-H, A-D sym.
# The numbered signs at the two ends of the top row may close a loop.
def numbered(top, bottom, readings):
    bounds = [(356, 538), (528, 713), (707, 903), (885, 1082), (1068, 1285)]
    for n, ((left, right), reading) in enumerate(zip(bounds, readings), 1):
        for bank, reflected in [("EFGH", False), ("ABCD", True)]:
            yield role(bank + str(n), (left, top, right, bottom), *reading, mirror=reflected)


def alternate(odd, even):
    return [odd, even, odd, even, odd]


cue(
    "2a",
    "Five parts",
    3,
    "The dotted slashes suggest a repeat with a changed ending.",
    *numbered(
        1048,
        1665,
        alternate(
            (
                "Step forward low, rise for two steps, open the right side.",
                "travel",
                (32, 75),
                "forward",
                "low",
            ),
            (
                "Answer on the opposite foot, lifting through the left side.",
                "rise",
                (75, 32),
                "forward",
                "high",
            ),
        ),
    ),
)
cue(
    "2b",
    "Cross and open",
    1,
    "The slanted sign gives no certain amount of turn.",
    *numbered(
        869,
        1068,
        alternate(
            (
                "Cross through the centre line, turn left and spread both arms.",
                "turn",
                (104, 127),
                "side",
            ),
            ("Cross the other way, turn right and spread both arms.", "turn", (127, 104), "side"),
        ),
    ),
)
cue(
    "2c",
    "Across the chain",
    2,
    "The links suggest hands. Grip and duration are unclear.",
    *numbered(
        509,
        886,
        [
            ("Keep the outer arm low. Reach right toward number 2.", "reach", (29, 94), "place"),
            (
                "Rise, stretching left high and right at middle level.",
                "rise",
                (126, 91),
                "place",
                "high",
            ),
            (
                "Sink over the supporting foot, arms open to both neighbours.",
                "low",
                (84, 84),
                "place",
                "low",
            ),
            ("Bend both knees, lifting left and reaching right.", "low", (127, 87), "place", "low"),
            (
                "Soften the knees and offer the left hand to number 4.",
                "reach",
                (88, 34),
                "place",
                "low",
            ),
        ],
    ),
)
cue(
    "2d",
    "The end hands",
    2,
    "Do numbers 1 and 5 meet within or across the files?",
    *numbered(
        163,
        532,
        [
            (
                "After a pause, shift low and offer the free left hand.",
                "sway",
                (88, 111),
                "side",
                "low",
            ),
            (
                "Shift inward with the right arm lifted and left arm open.",
                "sway",
                (90, 119),
                "side",
            ),
            ("Stay centred, extend left high and incline right low.", "reach", (130, 42), "place"),
            (
                "Rise through a close step, both hands reaching out.",
                "rise",
                (95, 98),
                "place",
                "high",
            ),
            ("Turn toward the end of the chain, extending right.", "turn", (114, 88), "side"),
        ],
    ),
)


# Provisional volta. The little 1 beside the top of sheet two and 2 at
# the foot of three suggest a second pass changing just the ending.

for key, original, title in [
    ("2e", "2a", "Five parts again"),
    ("2f", "2b", "Return crossing"),
    ("2g", "2c", "Renew the chain"),
]:
    model = next(c for c in CUES if c["key"] == original)
    cue(
        key,
        title,
        model["bars"],
        "Second pass assumed from the dotted slash and bracket 1.",
        *deepcopy(model["roles"]),
    )
cue(
    "3p",
    "Second ending",
    2,
    "Read bracket 2 as the alternative to the end of sheet 2.",
    *(
        role(spec, box, action, motif, arms, "place", "middle", reflected)
        for direct, reverse, box, action, motif, arms in [
            (
                "AH",
                "DE",
                (319, 1545, 550, 1767),
                "Rise through the left side and open both arms before the weave.",
                "rise",
                (128, 104),
            ),
            (
                "BG",
                "CF",
                (556, 1545, 741, 1767),
                "Lower the arms, soften the knees and prepare to pass.",
                "low",
                (39, 39),
            ),
        ]
        for spec, reflected in [(direct, False), (reverse, True)]
    ),
)


# 3. Consecutive pairs of staves. The first pair begins below the others.
# The two S variants motivate different strides. The second system
# reflects the first in the dark and hatched columns of the AH part.
def weave3(other_system, upper):
    y0, y1 = (218, 881) if upper else (865, 1579)
    near = (826, y0, 977, y1) if other_system else (325, y0, 555, y1)
    far = (999, y0, 1170, y1) if other_system else (555, y0, 745, y1)
    for reflected, near_set, far_set in [(False, "AH", "BG"), (True, "DE", "CF")]:
        side = reflected ^ other_system
        yield role(
            near_set,
            near,
            "Yield with short side steps, left arm high as the right side drops."
            if upper
            else "Make room in small steps, lifting the left side over the right.",
            "sway" if upper else "rise",
            (132, 36),
            "side",
            "middle" if upper else "high",
            side,
        )
        yield role(
            far_set,
            far,
            "Pass the partner in broad steps, dipping before the return."
            if upper
            else "Weave forward with longer steps and lift both arms in the opening.",
            "turn" if upper else "travel",
            (116, 121),
            "forward",
            "low" if upper else "middle",
            reflected,
        )


cue(
    "3a",
    "The first weave",
    4,
    "Paired S signs may mean weaving with unequal strides.",
    *weave3(False, False),
)
cue(
    "3b",
    "Counterturn",
    4,
    "The small boxed 1 may reset the path or the count.",
    *weave3(False, True),
)
cue(
    "3c",
    "Reverse passage",
    4,
    "The dark bands swap sides. The weaving order is inferred.",
    *weave3(True, False),
)
cue(
    "3d",
    "Two ranks",
    4,
    "Hand signs suggest reconnection, with no certain grip.",
    *weave3(True, True),
)


# 4. One common left system then two simultaneous staves. The endpoint
# annotations pick out individual dancers, not entire five-person groups.
cue(
    "4a",
    "Opposing files",
    8,
    "Assume three passes, changing the ending on the last.",
    *(
        role(
            spec,
            (412, 497, 631, 1379),
            "Transfer weight low, sway to the right, then rise into a side step.",
            "sway",
            (67, 117),
            "side",
            "high",
            reflected,
        )
        for spec, reflected in [("ABHG", False), ("DCEF", True)]
    ),
)
cue(
    "4b",
    "Corner partners",
    8,
    "The eight tiny subscripts are read as paired endpoints.",
    *(
        role(spec, box, action, motif, arms, support, level, reflected)
        for direct, reverse, box, action, motif, arms, support, level in [
            (
                "A1234 H2345",
                "D2345 E1234",
                (740, 796, 915, 1660),
                "Step across the diagonal, rise and close toward the corner.",
                "rise",
                (65, 94),
                "forward",
                "high",
            ),
            (
                "B2345 G1234",
                "C1234 F2345",
                (980, 796, 1206, 1660),
                "Sway outward, returning through the supporting leg.",
                "sway",
                (107, 67),
                "side",
                "middle",
            ),
            (
                "A5 H1",
                "D1 E5",
                (740, 796, 915, 1660),
                "Approach the partner at the end of the file, reaching right.",
                "reach",
                (48, 96),
                "side",
                "middle",
            ),
            (
                "B1 G5",
                "C5 F1",
                (980, 796, 1206, 1660),
                "Angle toward the partner at the end of the file, reaching left.",
                "reach",
                (96, 48),
                "side",
                "middle",
            ),
        ]
        for spec, reflected in [(direct, False), (reverse, True)]
    ),
)
cue(
    "4c",
    "Four diagonals",
    8,
    "The dashed paths suggest a change of heading at each end.",
    role(
        "EHGF",
        (731, 159, 904, 516),
        "Step forward middle, rise on the next two steps along the diagonal.",
        "travel",
        (54, 74),
        "forward",
    ),
    role(
        "ADCB",
        (997, 159, 1185, 516),
        "Step forward middle, rise on the next two steps along the diagonal.",
        "travel",
        (54, 74),
        "forward",
        mirror=True,
    ),
)


# 5. The bottom two staves differ: triangular signs on the left,
# alternating cut corners on the right. The four short upper parts
# divide the two sets into odd and even numbers.
cue(
    "5a",
    "Four coils",
    16,
    "Spiral radii and how tightly to wind are unspecified.",
    role(
        "EHGF",
        (445, 1253, 670, 1675),
        "Travel sideways around the coil, springing up on steps two and three.",
        "rise",
        (85, 67),
        "side",
        "high",
    ),
    role(
        "ADCB",
        (683, 1253, 952, 1675),
        "Run forward on the curve, lightening the second and third steps.",
        "travel",
        (67, 85),
        "forward",
        "high",
    ),
)
cue(
    "5b",
    "Around the square",
    8,
    "Do the boxed marks indicate a facing or an arrival?",
    *(
        role(
            spec,
            box,
            "Travel forward, rise twice, extend the right arm along the chain.",
            "travel",
            arms,
            "forward",
            "middle",
            reflected,
        )
        for spec, box, arms, reflected in [
            ("EFGH135", (250, 752, 616, 1285), (72, 96), False),
            ("EFGH24", (451, 752, 674, 1285), (92, 96), False),
            ("ABCD135", (677, 752, 961, 1285), (72, 96), True),
            ("ABCD24", (701, 752, 1121, 1285), (92, 96), True),
        ]
    ),
)
cue(
    "5c",
    "Two answers",
    16,
    "Read the double slash as sheet 2 with a new ending.",
    role(
        "AEGC135",
        (234, 245, 456, 436),
        "Pivot left on the supporting foot and open the arms high.",
        "turn",
        (134, 117),
        "place",
    ),
    role(
        "AEGC24",
        (459, 245, 673, 436),
        "Rock to the other foot, lift and open the arms high.",
        "rise",
        (117, 134),
        "side",
        "high",
    ),
    role(
        "DHFB135",
        (683, 245, 905, 436),
        "Pivot with a low transfer, drawing the arms beside the body.",
        "turn",
        (37, 26),
        "place",
        "low",
    ),
    role(
        "DHFB24",
        (911, 245, 1146, 436),
        "Yield through the knees with both arms lowered.",
        "low",
        (26, 37),
        "place",
        "low",
    ),
)


# 6. The upright S interchanges with the S around a slant. Following
# Penrose, let the upright part take the longer weaving steps.
for key, title, top, bottom, active, doubt in [
    (
        "6a",
        "Pass and yield",
        1148,
        1615,
        "DHFB",
        "The long slash may recall all or part of sheet 3.",
    ),
    (
        "6x",
        "Exchange the lead",
        714,
        1196,
        "AEGC",
        "The paired S signs switch. Exchange of stride is inferred.",
    ),
]:
    cue(
        key,
        title,
        8,
        doubt,
        *(
            role(
                bank,
                (left, top, right, bottom),
                "Weave forward with a longer stride, opening through the chest."
                if bank == active
                else "Give way with smaller side steps and gather the arms.",
                "travel" if bank == active else "sway",
                (85, 109) if bank == active else (48, 62),
                "forward" if bank == active else "side",
            )
            for bank, left, right in [("AEGC", 298, 587), ("DHFB", 593, 928)]
        ),
    )
cue(
    "6b",
    "Eight curved rays",
    8,
    "The plan gives group order. Ray leaders are a guess.",
    role(
        "AEGC",
        (293, 209, 575, 741),
        "Recover from low support, opening both arms as the file bends.",
        "rise",
        (117, 117),
        "place",
        "high",
    ),
    role(
        "DHFB",
        (596, 546, 1030, 741),
        "Step low to the side, lift the right arm and face along the ray.",
        "reach",
        (55, 119),
        "side",
        "low",
    ),
)
cue(
    "6c",
    "The wheel turns",
    16,
    "A curl may describe each file or the whole wheel.",
    role(
        "ABCDEFGH1",
        (1040, 889, 1323, 1624),
        "Lead in forward triples, rising on two and three.",
        "travel",
        (74, 54),
        "forward",
    ),
    role(
        "ABCDEFGH2345",
        (1040, 889, 1323, 1624),
        "Follow the curve in successive triples and lift on the last two steps.",
        "turn",
        (68, 61),
        "forward",
        "high",
    ),
)
cue(
    "6d",
    "Uncurl",
    16,
    "The second curl reverses. Its turning radius is a guess.",
    role(
        ALL,
        (1041, 210, 1250, 914),
        "Follow the countercurve, stepping forward middle and rising twice.",
        "travel",
        (57, 78),
        "forward",
    ),
)


# 7. 'A-H' spans two very different looking streams at the bottom of
# each system. Pair an active part with sustained support for the rest.
for key, title, selection, resting, y0, y1, doubt in [
    (
        "7a",
        "Outer numbers",
        "BDHF2345",
        "BDHF1 CAEG",
        894,
        1612,
        "The four dashed tracks suggest turns of unequal size.",
    ),
    (
        "7b",
        "The answering files",
        "CAEG345",
        "CAEG12 BDHF",
        241,
        902,
        "The 5-3 range is taken to include numbers 5, 4 and 3.",
    ),
]:
    cue(
        key,
        title,
        4,
        doubt,
        role(
            selection,
            (307, y0, 568, y1),
            "Turn through alternating side steps, changing weight on each beat.",
            "turn",
            (93, 65),
            "side",
        ),
        role(
            resting,
            (569, y0, 731, y1),
            "Sustain the weight on both feet while the outer numbers pass.",
            "hold",
            (37, 37),
            "hold",
        ),
    )
cue(
    "7c",
    "Inner numbers",
    4,
    "Individual places in the tiny wedge plan are uncertain.",
    role(
        "BDHF1 CAEG12",
        (724, 883, 966, 1612),
        "Turn the inner line, alternating side steps at middle level.",
        "turn",
        (64, 86),
        "side",
    ),
    role(
        "BDHF2345 CAEG345",
        (1090, 883, 1190, 1612),
        "Hold both supports and leave space for the inner line.",
        "hold",
        (44, 44),
        "hold",
    ),
)
cue(
    "7d",
    "Echo one and five",
    16,
    "Double slash read as the return of sheet 2 in new groups.",
    role(
        "CAEG12 BDHF1",
        (780, 553, 1047, 919),
        "Repeat the inward path of number 1 on small measured steps.",
        "sway",
        (57, 80),
        "side",
    ),
    role(
        "CAEG345 BDHF2345",
        (1026, 553, 1251, 919),
        "Take the outer route of number 5 with a fuller forward step.",
        "travel",
        (97, 72),
        "forward",
    ),
)
cue(
    "7x",
    "Change partners",
    12,
    "Faint 5–3. Twelve units fit about ten musical bars.",
    role(
        "CAEG345 BDHF1",
        (795, 241, 1044, 602),
        "Give way on a shorter step and turn toward the new partner.",
        "sway",
        (48, 68),
        "side",
    ),
    role(
        "BDHF2345 CAEG12",
        (1028, 241, 1253, 602),
        "Pass the new partner in long steps, then close the feet.",
        "travel",
        (82, 105),
        "forward",
    ),
)


# 8. Separate the exception CAEG4 before assigning the other 36.
# Lower right: 12 + 12 + 12 + 4. Upper right: 12 triads + 4 leaders.
cue(
    "8a",
    "Two lengths of step",
    4,
    "The earlier weave appears again. Its size may differ.",
    role(
        "CAEG345 BDHF1",
        (226, 1066, 401, 1585),
        "Rock high, turn through the supporting leg and sink to one side.",
        "turn",
        (131, 43),
        "place",
        "high",
    ),
    role(
        "BDHF2345 CAEG12",
        (397, 1066, 568, 1585),
        "Travel in alternating steps, extending through the lifted torso.",
        "travel",
        (116, 113),
        "forward",
    ),
)
cue(
    "8b",
    "Four apart",
    16,
    "Two musical phrases suggest repeating the quick steps.",
    role(
        "CAEG1235 BDHF",
        (387, 180, 567, 1090),
        "Pulse low on alternating feet, then quicken to light rising steps.",
        "pulse",
        (92, 92),
        "place",
        "low",
    ),
    role(
        "CAEG4",
        (564, 180, 755, 1090),
        "Sustain on both feet, lengthen upward and gather into a low bend.",
        "rise",
        (138, 138),
        "place",
        "high",
    ),
)
cue(
    "8c",
    "Three voices",
    8,
    "The hooked signs beside the middle staff may modify turns.",
    role(
        "BDHF125",
        (740, 1008, 926, 1585),
        "Keep both feet in place and lift the arms to high side diagonals.",
        "reach",
        (134, 134),
        "place",
    ),
    *(
        role(
            spec,
            (949, 1008, 1158, 1585),
            "Turn onto the right foot in a low bend, stretching left high.",
            "turn",
            (131, 27),
            "place",
            "low",
            reflected,
        )
        for spec, reflected in [("CAEG15 BDHF3", False), ("CAEG23 BDHF4", True)]
    ),
    role(
        "CAEG4",
        (1159, 1008, 1294, 1585),
        "Lower evenly to both feet and draw the arms down.",
        "low",
        (16, 16),
        "place",
        "low",
    ),
)
cue(
    "8d",
    "Twelve trios",
    8,
    "Twelve circles read as trios. The fourths stand apart.",
    role(
        "CAEG1235 BDHF",
        (763, 182, 931, 1034),
        "Open at middle level, step sideways and gather in threes.",
        "reach",
        (93, 93),
        "side",
    ),
    role(
        "CAEG4",
        (1093, 182, 1284, 1034),
        "Rise with both arms high, stepping forward into the open space.",
        "rise",
        (139, 139),
        "forward",
        "high",
    ),
)


# 9. A-H is the common part with one explicit exception, always applied
# first. The four inward stems of the last plan take the four exceptions.
cue(
    "9a",
    "The fourths lead",
    4,
    "The accented fourths may jump or simply rise.",
    role(
        "CAEG4",
        (205, 1026, 453, 1694),
        "Alternate a grounded pulse and a light rise on the supporting leg.",
        "pulse",
        (73, 91),
        "place",
        "high",
    ),
    role(
        "CAEG1235 BDHF",
        (465, 1026, 765, 1694),
        "Step sideways, then travel around the trio in alternating steps.",
        "turn",
        (94, 72),
        "side",
    ),
)
cue(
    "9b",
    "Trio turns",
    6,
    "The brackets give endings but no secure amount of turn.",
    role(
        "CAEG4",
        (200, 156, 450, 1058),
        "Sustain a middle stance with both arms out at shoulder level.",
        "hold",
        (90, 90),
        "hold",
    ),
    role(
        "CAEG1235 BDHF",
        (438, 156, 674, 1058),
        "Transfer low from side to side and incline the torso with the step.",
        "sway",
        (61, 93),
        "side",
        "low",
    ),
)
cue(
    "9c",
    "Four forks",
    8,
    "Long dark signs indicate lowering. The depth is inferred.",
    role(
        "CAEG4",
        (786, 446, 970, 1705),
        "Reach wide, settle low at the inner junction and lower both arms.",
        "low",
        (22, 22),
        "place",
        "low",
    ),
    role(
        "CAEG1235 BDHF",
        (1022, 446, 1221, 1705),
        "Let the trio fan into a branch, sinking through the knees.",
        "low",
        (31, 31),
        "side",
        "low",
    ),
)
cue(
    "9d",
    "Final suspension",
    2,
    "The four Y shapes omit names. The last hold is timed here.",
    role(
        "CAEG4",
        (801, 161, 938, 475),
        "Keep both supports, facing into the centre of the four forks.",
        "hold",
        (22, 22),
        "hold",
        "low",
    ),
    role(
        "CAEG1235 BDHF",
        (1035, 161, 1184, 475),
        "Stay on both feet in the final branch of three.",
        "hold",
        (31, 31),
        "hold",
        "low",
    ),
)


# Within-cue reading. A borrowed staff can describe the step without
# changing the dancer's route, name or bank in the current formation.
_BY_KEY = {c["key"]: c for c in CUES}
_PART = {(c["key"], name): r for c in CUES for r in c["roles"] for name in r["ids"]}
_FIELDS = ("arms", "motif", "level", "action", "support", "box")


def _pose(key, name, **changes):
    reading = _PART[key, name]
    result = {k: reading[k] for k in _FIELDS}
    result.update(source_page=_BY_KEY[key]["page"], **changes)
    result["arms"] = list(result["arms"])
    result["box"] = list(result["box"])
    return result


def _five_parts(name, bar):
    """Return to the first seven bars, including the first ending at 6–7."""
    first_pass = bar < 8
    b = bar % 8
    if b < 3:
        model = "2a" if first_pass else "2e"
    elif b == 3:
        model = "2b" if first_pass else "2f"
    elif b < 6:
        model = "2c" if first_pass else "2g"
    else:
        model = "2d"
    # The number identifies the borrowed staff. Its neighbour need not
    # keep the same number in the new formation.
    proposal = _pose(model, name)
    proposal["action"] = re.sub(r"number [24]", "the neighbour", proposal["action"])
    return proposal


def _weave_step(key, name, bar):
    """Trace the side-changing outer band and the inner support accents."""
    part = _PART[key, name]
    left, top, right, bottom = part["box"]
    # Measured barline ordinates in each pair of staves.
    edges = [bottom, 1393, 1214, 1043, top] if key in ("3a", "3c") else [bottom, 706, 542, 386, top]
    region = (left, edges[bar + 1] - 6, right, edges[bar] + 6)
    if name[0] in "AHDE":
        if bar == 1:
            return _pose(
                key,
                name,
                box=region,
                arms=(90, 90),
                motif="sway",
                level="middle",
                action="Pass through centre and give way to the longer step.",
            )
        if bar >= 2:
            high_left = part["mirror"]
            return _pose(
                key,
                name,
                box=region,
                arms=part["arms"][::-1],
                motif="sway",
                level="low",
                action="Yield low and carry the left side high."
                if high_left
                else "Yield low and carry the right side high.",
            )
        return _pose(key, name, box=region, motif="rise", level="high")
    if bar % 2:
        return _pose(
            key,
            name,
            box=region,
            motif="low",
            level="low",
            action="Lower into the next forward transfer, keeping both arms high.",
        )
    return _pose(
        key,
        name,
        box=region,
        motif="travel",
        level="middle",
        action="Take the longer step through the gap between the two files.",
    )


def variations(key, name, bar):
    """Proposed intra-cue poses at a zero-based local rehearsal bar.

    None retains the local part. Otherwise source_page and box point to
    the staff supplying the pose. 'mirror' and the floor route remain
    those of the local part even when the pose quotes an earlier staff.
    No proposal below changes another person's identity or repeats time.
    """
    group, number = name
    part = _PART[key, name]
    if not 0 <= bar < _BY_KEY[key]["bars"]:
        raise IndexError(f"{key} has no local bar {bar}")
    if part["motif"] == "hold":
        return None

    if key == "1a":
        if bar == 0:
            return _pose(
                key,
                name,
                box=(865, 1393, 1040, 1658),
                arms=(24, 24),
                level="middle",
                motif="reach",
                action="Begin on both feet with arms low and shoulders released.",
            )
        if bar == 1:
            return _pose(
                key,
                name,
                box=(865, 1210, 1040, 1419),
                arms=(96, 96),
                action="Rise through both feet, opening arms to the sides.",
            )
        # Two lifted bars recur four times. Let the torso alternate as
        # the support changes while the long outside signs stay high.
        first = (bar - 2) % 2 == 0
        high_left = first ^ part["mirror"] ^ bool(((bar - 2) // 2) % 2)
        return _pose(
            key,
            name,
            arms=(153, 125) if high_left else (125, 153),
            box=(869, 1030, 1035, 1235) if first else (869, 862, 1035, 1058),
            action="Lengthen the left side with both arms high."
            if high_left
            else "Lengthen the right side with both arms high.",
        )
    if key == "2d" and bar == 0:
        left, _, right, bottom = part["box"]
        return _pose(
            "2c",
            name,
            motif="hold",
            support="hold",
            box=(left, 336, right, bottom),
            action="Retain the weight and the reach from the previous phrase.",
        )
    if key in ("3a", "3b", "3c", "3d"):
        return _weave_step(key, name, bar)
    if key in ("4a", "4b"):
        # Two opening bars and three paired bars with the last ending
        # substituted. Keep the eight named endpoints for the last pair.
        if bar < 2:
            return _pose(
                key,
                name,
                arms=(43, 43),
                motif="low",
                support="place",
                level="low",
                action="Drop the weight through one leg and prepare the sway.",
            )
        if bar < 6 or part["motif"] != "reach":
            left = bool(bar % 2) ^ part["mirror"]
            return _pose(
                key,
                name,
                arms=(114, 64) if left else (64, 114),
                motif="sway",
                support="side",
                level="middle",
                action="Transfer sideways with the left arm lifted."
                if left
                else "Transfer sideways with the right arm lifted.",
            )
    if key == "5b":
        odd = number in "135"
        if bar < 7:
            region = (452, 917, 672, 1285) if group in "EFGH" else (674, 917, 956, 1285)
            return _pose(
                key,
                name,
                box=region,
                arms=(60, 60),
                motif="travel",
                action="Run on the line, lifting on the second and third steps.",
            )
        left, right = (
            ((246, 434) if odd else (445, 675))
            if group in "EFGH"
            else ((672, 916) if odd else (936, 1128))
        )
        return _pose(key, name, box=(left, 742, right, 952), motif="reach")
    if key == "5c" and bar < 14:
        # Page 2's staves are indexed by dancer number. Project them
        # onto the current two families. Finish on the local bracket 2.
        return _five_parts(("E" if group in X else "A") + number, bar)
    if key in ("6a", "6x", "7x"):
        # Large steps use the upright-S part BG. Small steps use AH.
        # The second set of staves reverses the upper-body accent.
        offset = 2 if key == "6x" else 0
        model = "3" + "abcd"[offset + bar // 4]
        source_name = ("B" if part["motif"] == "travel" else "A") + number
        return _weave_step(model, source_name, bar % 4)
    if key in ("6c", "6d"):
        # Centre two pairs of bars flank the reversal of the two curls.
        # Let the outer files bank toward the curve then return upright.
        first = bar < 8
        top, bottom = (
            ((1247, 1624) if first else (892, 1266))
            if key == "6c"
            else ((549, 914) if first else (210, 569))
        )
        region = (1040, top, 1323, bottom)
        if (key == "6c") != first:
            left = key == "6d"
            return _pose(
                key,
                name,
                box=region,
                arms=(99, 49) if left else (49, 99),
                motif="sway",
                action="Incline with the curve, lifting the inside arm.",
            )
        return _pose(key, name, box=region)
    if key == "7d":
        # The local signs literally reference numbers 1 and 5.
        model = "E1" if part["motif"] == "sway" else "E5"
        return _five_parts(model, bar)
    if key == "8b":
        # A pair of eight-bar musical phrases supports repeating this
        # reading. The last narrow support signs are appreciably faster.
        b = bar % 8
        x0, _, x1, _ = part["box"]
        top, bottom = [(670, 1092), (438, 689), (178, 466)][min(2, b // 3)]
        region = (x0, top, x1, bottom)
        if group in X and number == "4":
            if b >= 6:
                return _pose(
                    key,
                    name,
                    box=region,
                    arms=(37, 37),
                    motif="low",
                    level="low",
                    action="Gather down over both feet as the others quicken.",
                )
            return _pose(key, name, box=region)
        if b >= 6:
            return _pose(
                key,
                name,
                box=region,
                motif="rise",
                level="high",
                action="Quicken the changes of weight on lifted feet.",
            )
        return _pose(key, name, box=region)
    if key == "8d" and bar < 4 and group in X and number == "4":
        return _pose(
            key,
            name,
            arms=(116, 116),
            support="place",
            level="middle",
            motif="reach",
            action="Stay tall and open the arms before stepping in.",
        )
    if key == "9c" and bar < 2:
        x0, _, x1, bottom = part["box"]
        return _pose(
            key,
            name,
            box=(x0, 1340, x1, bottom),
            arms=(91, 91),
            motif="reach",
            level="middle",
            action="Open through the torso with arms extended before the descent.",
        )
    return None
