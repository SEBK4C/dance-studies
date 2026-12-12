# LabanVisualiser

[Product release page](PRFAQ.md) · [Duet](examples/duet.json) · [Solo](examples/study.score) · [LED example](examples/open.lbn)

Turn one or more movement scores into an offline 3D player or a silent H.264 movie.
This fork uses the original [LabanVisualiser](https://github.com/CirilBohak/LabanVisualiser)
LINTEL routines to interpret directions. The text format below is a shorthand
for a subset of Labanotation.

## Play the duet

Use Node.js 22.19 or newer and npm from the repository root.

```sh
npm ci
npm test
npm run build -- examples/duet.json
```

Open `dist/player.html` in a modern browser with WebGL 2 and DecompressionStream.
The file embeds the scores, Three.js and the clothed human models. You can copy it to another computer and open it
offline. Drag the figure to orbit, scroll or pinch to zoom and use **Reset
view** to restore the initial angle. Press Space to toggle playback. Drag the
timeline to pause and seek, or use the arrow keys to step one beat. The
player starts paused if the system requests reduced motion.

Click a performer's name to hide or show that person while the shared
clock keeps running. Mei opens first. Kai answers one beat later. At nine
seconds, Mei balances on her left foot and Kai is lowering his left leg.
The cues show targets for the **current** count, so the next commands
appear just as the previous pose lands.

## Stage an ensemble

The default build plays [Call and response](examples/duet.json).
Give each performer a unique name, a model and a score file relative to
the JSON file. To try the [three-person example](examples/canon.json),
run `npm run build -- examples/canon.json`.

```json
{
  "title": "Canon",
  "cast": [
    { "name": "First", "model": "mei", "score": "study.score", "facing": 12 },
    { "name": "Second", "model": "kai", "score": "answer.score", "delay": 1 },
    { "name": "Third", "model": "mei", "score": "study.score", "delay": 2, "facing": -12 }
  ]
}
```

- The two bundled models are `mei` and `kai`. Reusing a model gives each
  performer a separate skeleton. Only one copy of each asset is embedded.
- Optional `x` and `z` positions are in metres. Positive X is right on screen
  in the default front view. Positive Z is toward the camera. Omit both to
  space the cast 2.1 m apart in one row. Set `facing` in degrees around Y.
- `delay` is measured in beats. All parts must use the same tempo. The last
  part to finish sets the duration. Earlier parts hold their final pose.
- Each score can be a text file or an LED file in the supported subset.
  Pass a single file directly to build a solo with Mei.
- For casts larger than two, the video shows names without live cues to
  leave space for the dancers. The offline player retains individual cues.


## Write a score

Save this as `reach.score` and run `npm run build -- reach.score`.
Change `right low` to `right high` and rebuild. At the end of the first
beat, the right wrist should be higher while the left stays put.

```text
bpm 80
# count  beats  limb   direction  level
1        1      L.arm  forward    middle
1        1      R.arm  right      low
2        1      L.arm  place      low
2        1      R.arm  place      low
```

- Counts begin at 1. Durations are in beats. Fractions are allowed.
  The tempo applies to the whole score and defaults to 80 bpm (20–300).
- Left and right are the dancer's. Use `L.arm`, `R.arm`, `L.leg` or `R.leg`.
  Each limb holds its last target until another command starts.
- Use `forward`, `back`, the limb's own side (`left` or `right`), a diagonal
  (`left-forward`, `right-forward`, `left-back`, `right-back`) or `place`.
- Arms take `low`, `middle` or `high`. Use `place low` to lower the arms
  and `place high` to reach overhead. Legs take low or middle directions.
  Return a free leg to `place low` before lifting the other.
- Concurrent commands on different limbs are allowed. Commands on the
  same limb cannot overlap. A score can span up to 1,024 beats.

### LED records

Run `npm run build -- examples/open.lbn` to build a three-second arm study.
The extension selects the LED reader. It accepts three distinct `Stav`
lines and `Dirn` records in the form `menu item x y step width height shade`.
The median staff X is the centre. Symbol centres use 12-unit columns,
arms at ±5 and legs at ±3. Negative columns are left. Y begins at zero,
with 23 units per beat for both onset and height. Shades are L, M and H.
Other symbol families and support-step columns are unsupported.

## Export and verify

Install Chromium, FFmpeg and ffprobe. The video command rebuilds both
outputs and runs HyperFrames lint and browser checks before encoding.
Set `HYPERFRAMES_BROWSER_PATH` if Chromium isn't detected automatically.
The optional offline browser test uses `CHROMIUM` or `/usr/bin/chromium`.

```sh
npm run render -- examples/duet.json dist/duet.mp4
node verify-player.mjs
ffprobe -v error -select_streams v:0 -count_frames \
  -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration dist/duet.mp4
```

Expect 360 frames at 1920 × 1080, 30 fps, 12 seconds. The final two
beats last 1.5 seconds, so HyperFrames may flag their live score labels
as short closing text. Their timing follows the score.

## Interpretation and limits

The 2013 JavaScript port retains desktop graphics calls and a blocking file
reader. [score.mjs](score.mjs) loads its checked-in scripts in a Node VM and
runs `lcolx`, `ldoarms`, `lleggesture`, `mkquat` and `rotget`. Two fixes
restore integer staff columns and the right leg's direction check.
The score is parsed as data.

[Pose sampling](player/pose.mjs) interpolates rotations and solves two-bone
chains in metres. [The rig adapter](player/rig.mjs) maps the pose onto each
model, solving the knees from its own bone lengths and planted foot targets.
[Three.js](player/scene.mjs) draws the same pose for both outputs. At zero
rotation each figure faces +Z, with +Y up and the dancer's right along −X.
See [model sources and credits](models/README.md) for asset details.
The tests measure wrist isolation, bone lengths, planted ankles and
repeatability after seeking.

Each performer gestures in place at a fixed facing. Weight shifts, elbow
and knee bends, the head and the timing between targets are approximations.
There is no collision solver, so performers can intersect if staged too close. Walking,
turns, partner holds, scanned scores and full NUDES programs are outside
this subset. The study has not been validated by a notation specialist.

The upstream [GPL license](LICENSE) applies. See also the
[original LINTEL reference](http://donhe.topcities.com/pubs/led.html).
