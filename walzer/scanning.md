# Adding one photographed sheet

Run the commands from the repository root in the project Python environment.
The default intake lives under `build/intake`. For a permanent archive, choose
a backed-up directory with `python scan.py --root /path/to/intake …` before
the subcommand. Keep that directory private with the source photographs.

## Try the numbered parts on sheet 2

```sh
python scan.py add scans/02.jpg --page 2
python scan.py review 2 --edition
python scan.py company --page 2
python scan.py export E2 --page 2
```

Open `build/intake/0002/overlay.png` to see the five proposed staff regions
from left to right. The final command prints the path to an index with one
PNG per cue, a source rectangle, a proposed action and the uncertainty.
For E2 the assignment follows the second printed staff. Compare A2 to see
the mirror flag change while the source stays the same.

For the full set of supplied photographs, repeat the same operations in order.

```sh
for page in 1 2 3 4 5 6 7 8 9
do
    python scan.py add "scans/0${page}.jpg" --page "$page" || exit 1
    python scan.py review "$page" --edition || exit 1
done
python scan.py company
python scan.py export E2
```

The company command writes one index and 40 JSON parts in a revision directory. Each row points to a PNG relative to the index. The file names encode the coordinates. Dancers reading the same staff share one lossless crop. Use `--page 2` to process only sheet 2. A later review gets a separate directory, preserving older exports.

The edition option checks the original file hash against the repository scan
and checks its rotation before copying that sheet's reading from `reading.py`.
Use the same command after changes to the editorial assignments to register a
new review. Each distinct review has a separate content-addressed file.

## Add a different photograph

```sh
python scan.py add /path/to/new-photo.jpg --page 10 --rotate none
```

Accepted input is one still JPEG, PNG or TIFF. Rotation refers to the encoded
pixels. EXIF orientation is ignored. The choices are `none`, `cw`, `ccw` and
`half`. The default for sheet 1 is counterclockwise, so time runs upward
on the staff and the title becomes vertical. Other sheets default to no rotation.
The normalized image is RGB at 1500 × 2000, the film's coordinate system.
For differently proportioned scans, the resize fits that full rectangle.
It does not deskew or remove perspective.

The importer copies the original bytes and writes `upright.png`, an annotated
`overlay.png`, the candidate boxes in `suggestions.json` and an editable
`draft.json`. Read-only copies and SHA-256 checks protect the original and
upright image from accidental replacement. The manifest tracks the current
review. Reimporting the same file with the same settings is safe. For a rescan
or a corrected rotation, choose a fresh intake directory.

Inspect the photograph and overlay before editing `build/intake/0010/draft.json`.
Keep the source hash, rotation and page. The first proposed box is a placeholder.
Enter cues in performance order. Each cue has a unique key beginning with
its sheet number and a letter, a title, a positive integer number of waltz
bars, a short statement of doubt and a list of simultaneous roles.

Each role needs all eight fields.

| Field | Reading |
| --- | --- |
| `ids` | Explicit dancer names such as `["E2","F2","G2","H2"]`. Cover A1 through H5 exactly once per cue. |
| `box` | `[left, top, right, bottom]` in upright pixels from the top left. Right and bottom are exclusive. Include ties or neighboring parts as needed. |
| `action` | A short proposed movement in ordinary language. |
| `motif` | `travel`, `rise`, `sway`, `turn`, `reach`, `low`, `hold` or `pulse`. |
| `arms` | Anatomical left and right elevations in degrees after mirroring. Down is 0, shoulder height 90 and overhead 180. |
| `mirror` | Boolean flag for the reflected foot and trunk interpretation. |
| `support` | A sample support sign, one of `place`, `forward`, `back`, `side` or `hold`. |
| `level` | `low`, `middle` or `high`. |

Use separate roles if the same source applies to multiple groups with
different mirroring. Record repeats as separate cues when the assignments
change. The following commands register the reviewed reading and extract a part.

```sh
python scan.py review 10 --file build/intake/0010/draft.json
python scan.py export G4 --page 10
```

Without a page filter, export requires every imported sheet to have a
review. It concatenates the imported pages in numerical order. Start bars
and seconds are relative to the selected pages, beginning at zero.
Missing page numbers contribute no time. A review is an editorial decision.
The validator checks coverage and coordinates but cannot verify what a sign meant.

Export uses the cue-level assignments. The film also has bar-specific
interpretations and floor paths. To stage a new page, integrate the reviewed
cues into `reading.py` and supply their trajectories in `staging.py`. The
intake never rewrites those files or the source scans.

## Detection check on these nine photographs

`python scan.py check` runs in a temporary intake. It compares all nine
upright images pixel for pixel against the originals with the first sheet
rotated. It verifies the company assignments, all 86 shared crops and all 39 individual E2 crops against the edition,
then tests rejection and manual review of an unfamiliar page.

The detector thresholds local contrast, extracts nearly vertical runs,
looks for parallel pairs and triples, and checks for a crossing bar. Faint
dashed lines can bridge gaps. The geometry is tuned to the supplied page
scale. Printed titles, diagrams and branch lines can resemble staves.

Within each cue, one proposed staff can match at most one distinct reviewed
box. The proposal's horizontal centre must fall inside the source box and
the intersection must cover at least 60% of the source box height.
Repeated source boxes are counted once per page.

| Sheet | Proposals | Matched reference boxes | Unmatched proposals |
| --- | ---: | ---: | ---: |
| 1 | 5 | 6 / 6 | 1 |
| 2 | 5 | 20 / 20 | 0 |
| 3 | 4 | 10 / 10 | 0 |
| 4 | 6 | 5 / 5 | 1 |
| 5 | 7 | 8 / 10 | 2 |
| 6 | 4 | 8 / 8 | 1 |
| 7 | 4 | 10 / 10 | 0 |
| 8 | 6 | 9 / 9 | 0 |
| 9 | 4 | 8 / 8 | 0 |
| **Total** | **45** | **84 / 86** | **5** |

The two misses are the outer branches of 5b. Their short staff segments
cover too little of the taller reviewed boxes, which include shared material.
The manual assignments retain both. The resulting 97.7% is a measure of
region coverage on the development photographs. It does not measure individual
symbol recognition, cast assignment, musical timing or generalization to
unseen sheets.
