# Walzer · A rehearsal edition for forty dancers

[Product release page](PRFAQ.md) · [Research edition](https://k4c.dev/dance-studies/) · [Read all nine sheets](reading.md) · [Historical and musical evidence](sources.md) · [Bring in a scan](scanning.md)

Albrecht Knust arranged this waltz from motifs in the third *Reigen* of Rudolf von Laban’s *Titan*. Herbert Vogel wrote the score. This study follows the nine photographs from the two opening coils to the four final forks. The photographs give us the people and many of the spatial relationships. The movement between them is an editorial reconstruction.

## Watch a part change hands

Open **Walzer-Bela.html** from the research edition in a current browser. It works offline. Select **E2**, jump to **sheet 2**, then compare **A2**. The orange rectangle stays on the second staff and the proposed action changes sides. Jump to **sheet 3**. E2 now uses the mirrored part shared with group D. Select the scan for a full-page view or save the selected person's sequence as a CSV. Choose **Béla** for recorded sound or **Pulse** for a silent, steady traversal.

| Download | Use |
|---|---|
| `titan-walzer-bela-7767.mp4` | 3:36.71 with the Dajos Béla Orchestra. The solo inset follows the highlighted dancer. The source runs 3:41.93 with surface noise. The film fades out after the final chord. |
| `titan-walzer-rehearsal.mp4` | 5:37.50 with a click at 144 quarter notes per minute. All forty identifiers stay on screen. |
| `Walzer-Bela.html` | Inspect paths, joint movements, source details, mirror assignments and times on both clocks. |
| `Walzer-parts.zip` | Forty nine-page booklets, CSVs and JSON tracks, 120 shared gesture excerpts, the scans and the near-contact reports. The CSV source paths are relative to the unzipped folder. |
| `walzer-guide.mp4` | A 20-second tour of the reader. |

Both films have 39 chapters, run at 24 frames per second in 1080p and follow the same 40 trajectories. Each person appears in the solo inset at least once. The orange outline marks a source region. The pink line estimates progress through it. The amber detail identifies a specific doubt. Read the modern sign as **one proposed support or hold** within the action. It omits the other simultaneous signs needed in a full modern staff.

The movement and both clocks are provisional. The main timing problem is 7x, where twelve rehearsal units fit about ten audible bars. The final drawing gives no names. In this reading, A4, C4, E4 and G4 form the junctions because the preceding handwritten trios account for the other 36. Arm reaches leave grips and releases open. Use the films to compare possibilities before setting choreography in the room.

## Rebuild locally

Use Linux with a C++17 compiler, GNU Make, FFmpeg with libx264 and AAC, ffprobe and the Noto Sans, Sans Mono and Serif TrueType files under `/usr/share/fonts/noto`. The reference build uses Python 3.13 and uv. Poppler's pdfinfo and pdftotext are used for booklet checks.

```sh
uv venv --python 3.13
uv pip install -r requirements.txt
make test
make study
.venv/bin/python checkparts.py
make rehearsal
```

The study target generates the silent `build/Walzer.html`, a compact version for the thread, the booklets and all pose checks. The films go in `build/walzer-rehearsal.mp4` and `build/walzer-music.mp4`. Generated files stay outside Git. To include the matching archival recording in the study, run the following. The download checks its SHA-256 before saving `build/faust.mp3`. Preserve its leading noise for the alignment.

```sh
make music
.venv/bin/python viewer.py --audio
make verify
```

To hold the inset on E2 for all nine sheets, run `.venv/bin/python film.py --follow E2 --out build/E2.mp4`. Add `--music` for the recorded clock. Add `--cue 4b` for a short silent picture proof.

### How the parts fit together

1. [Scan intake](scan.py) preserves the raw bytes, rotates sheet 1, suggests staffs from line geometry and requires reviewed assignments. Use `scan.py company` for all parts of an intake. The detector cannot infer who dances, what a symbol means or how long a repeat lasts.
2. [The reading](reading.py) gives the staff boxes, named groups, mirrors, repetitions, characteristic signs and questions. [Expansion](edition.py) rejects missing, overlapping and unknown IDs. A borrowed phrase retains its original source box. Each block's `start` and `length` count zero-based rehearsal bars and duration. Nested `pose.start_bar` and `pose.seconds` identify the parent cue. Booklet and CSV bar numbers begin at one.
3. [Floor plans](staging.py) assign continuous routes to fixed IDs. [Route relaxation](routes.cpp) balances separation, speeds and departures from those plans. The [body rig](figures.py) places foot contacts and the [mesh renderer](figures.cpp) solves knee bends and projects the bodies with shadows. A [spacing pass](clearance.py) adjusts arm elevations by up to 13° in tight crossings.
4. [The recording grid](music.json) associates 270 rehearsal units and the ending with measured or estimated seconds. The recording plays at its transfer rate. [The synchronizer](soundtrack.py) retimes movement, preserving the order of the cues. The [film](film.py), [reader](viewer.py) and [booklets](booklets.py) share the assignments.
5. For a new scan, [review and export the parts](scanning.md) first. Staging a new sheet also requires floor paths, a source detail in [the uncertainty index](uncertainty.py) and updated timing. The current reader, booklets and film layout target nine sheets.

## Checks and limits

[Regression tests](test_score.py) check the numbered parts, reflected banks, corner partners, sector positions, eight-ray order, numbered wedges, final trios and recording returns. The intake test matched 84 of 86 reference regions automatically. Both missed branches on sheet 5 are present in the manual reading. All 86 company crops and 120 finer excerpts matched the rotated source pixels. The print export test compares 4,692 movement blocks across 360 pages and forty CSV and JSON files each.

[Pose checks](checkfilm.py) evaluated 324,000 rehearsal poses and 208,040 recording poses. Minimum centre separation was 1.1985 m on the model floor. Maximum centre speed was 1.99 m/s at rehearsal tempo and 3.01 m/s to the record. The largest planted forefoot drift was under 0.000002 m per frame. These are properties of the simulation. The score does not supply the room dimensions.

The files `review/rehearsal-passes.csv` and `review/music-passes.csv` list 423 and 352 intervals where samples on two forearms or hands came within 6 cm. Each row gives the two people, arms, time interval, closest cue and model distance. Some arms can intersect. Inspect 5a, 6c–d and 7d in particular. The test samples limb centres and cannot certify skin contact, grip or clearance.

[Film verification](verify.py) decodes both streams end to end and compares their dimensions, durations, frame counts and all chapter starts to the score and recording grid. A successful test establishes internal consistency. Historical certainty still depends on comparison with sources and rehearsal with dancers.

### Optional guide build

Use Chromium, Node.js, Puppeteer Core 25.14.0, GSAP 3.14.2 and HyperFrames 0.9.40. Install the three npm packages in the checkout with `npm install --no-save --package-lock=false puppeteer-core@25.14.0 gsap@3.14.2 hyperframes@0.9.40`. Run `PATH="$PWD/node_modules/.bin:$PATH" make guide`. [The browser check](guide/check.cjs) exercises both tempos, page and dancer selection, full-sheet view, CSV export and narrow layout. It captures the actual reader screens for [the guide](guide/index.html).

Consult the originating collections about rights before redistributing them.
