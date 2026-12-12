# LabanVisualiser

[Product release page](PRFAQ.md) · [16-count example](examples/study.score) · [LED example](examples/open.lbn)

Turn a solo movement score into an offline 3D player or a silent H.264 movie.
This fork uses the original [LabanVisualiser](https://github.com/CirilBohak/LabanVisualiser)
LINTEL routines to interpret directions. The text format below is a shorthand
for a subset of Labanotation.

## Play the study

Use Node.js 22.19 or newer and npm from the repository root.

```sh
npm ci
npm test
npm run build -- examples/study.score
```

Open `dist/player.html` in a WebGL 2 browser. The file embeds the score,
Three.js and the dancer. You can copy it to another computer and open it
offline. Drag the figure to orbit, scroll or pinch to zoom and use **Reset
view** to restore the initial angle. Press Space to toggle playback. Drag the
timeline to pause and seek, or use the arrow keys to step one beat. The
player starts paused if the system requests reduced motion.

At 3 seconds, the left leg is lifted and the right arm reaches diagonally
up. The displayed commands are the targets for the **current** count, so
the next commands appear just as the previous pose lands.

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
npm run render -- examples/study.score dist/study.mp4
node verify-player.mjs
ffprobe -v error -select_streams v:0 -count_frames \
  -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration dist/study.mp4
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
chains in metres. [Three.js](player/scene.mjs) draws the same pose for both
outputs. The figure faces +Z, with +Y up and the dancer's right along −X.
The tests measure wrist isolation, bone lengths, planted ankles and
repeatability after seeking.

This is a fixed-facing solo with gestures in place. Weight shifts, elbow
and knee bends, the head and the timing between targets are approximations.
There is no collision solver, so unusual combinations can intersect. Walking,
turns, partner holds, scanned scores and full NUDES programs are outside
this subset. The study has not been validated by a notation specialist.

The upstream [GPL license](LICENSE) applies. See also the
[original LINTEL reference](http://donhe.topcities.com/pubs/led.html).
