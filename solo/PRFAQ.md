# LabanVisualiser for scripted motion

**Status** Solo study implemented<br>
**Milestone** First reproducible solo study  
**Audience** Choreographers, movement researchers and developers

## Release story

### Edit one direction and watch the dancer respond

A dancer can now share a few lines of movement with a collaborator.
The collaborator can play the phrase in 3D, turn the camera to check which
arm leads and render the same phrase for someone who only has a video player.

### The problem

A sequence of still poses hides the transition between counts.
A recording fixes the viewpoint. Neither tells a developer which symbol to
edit to reverse a gesture. The 2013 JavaScript port contains the movement
rules but its file and graphics entry points still expect a desktop runtime.

### The experience

Start with a short solo. Read left and right from the dancer's perspective.
Move through the phrase a count at a time. Compare the direction and level
of a rising hand against the score. Change one field and rebuild.

```sh
npm ci
npm test
npm run build -- examples/study.score
npm run render -- examples/study.score study.mp4
```

The same score determines both outputs. A reviewer can keep the editable
source next to the finished clip and repeat the experiment offline.

### Design choice

A simple jointed figure exposes its axes and contacts. It lets us check
where the wrist actually ends up when a symbol changes. Rendering a realistic
face or clothing would add little to that check.

## Three release scenarios

1. **Rehearsal.** Open a single HTML file without a server. Seek backward
   and forward to the same count. Joint positions must agree within 0.001 m.
2. **Notation experiment.** Reverse one side gesture. The commanded arm
   must change direction while the opposite wrist stays within 0.001 m.
3. **Review.** Render 16 counts at 80 beats per minute. A decoder must find
   360 frames at 30 fps. Sample the body separately from the playhead.

### Limits

The initial milestone covers a single facing and one performer.
It excludes partner holds, floor work, scanned notation and full NUDES programs.
A symbolic target does not uniquely specify choreography. Weight shifts,
joint bends and timing between endpoints remain interpretations.

## Architecture

```text
text score or LED direction records
  -> validated staff columns and durations
  -> LINTEL direction routines
  -> joint targets and contact constraints
  -> Three.js scene
     -> offline player
     -> HyperFrames / FFmpeg
```

### Responsibilities

- The parser rejects unsupported vocabulary and competing commands.
- The compiler uses the original direction tables and rotation math.
- The pose sampler evaluates a count independently of previous seeks.
- The renderer owns the camera, lighting and appearance of the figure.
- The video timeline and the player use the same pose sampler.

### Data and dependencies

Score files live in the working directory. Generated output can be rebuilt.
Node and the locked dependencies build the player. Video encoding also
needs Chromium and FFmpeg. These are local tools. No hosted inference
service is involved.

## Questions from a dancer

### Will this read my printed score?

Printed scores require transcription. Enter a supported phrase by hand
and check it against the original one gesture at a time.

### What happens if an instruction cannot be expressed?

The compiler should identify the offending line. Silently dropping a
movement makes every later comparison suspect.

### Does the clip establish the correct interpretation?

A notation specialist still needs to check the phrase. The tests establish
software behavior, not agreement between performers.

### Can I send just the movie?

Yes. Keep the score if the recipient needs to change timing or direction.

## Questions from a developer

### Why keep the old code?

It provides a trace from a direction number to a specific rotation.
The original checkout remains available for comparison.

### What runs when a score is loaded?

Only the parser and the motion engine. Text is data. The build requires
no credentials and creates no public endpoint.

### What if a build fails?

Fix the reported input or runtime error and rebuild from source.
The original score remains intact. Use a fresh output name for a new take.

### Where is the project maintained?

This snapshot preserves the development fork. Upstream licensing still applies.
Any public release needs a separate review of assets and distribution terms.

## How we verify the milestone

Use numerical tests for side, elevation, planted feet and limb lengths.
Check the decoded video duration and visually review several distinct poses.
Also test a malformed score. A clean render of the example alone would
miss an implementation that ignored its input.

### Remaining gap

General Labanotation support will require more symbol families, verified
reference scores and independent review of the resulting movement.
