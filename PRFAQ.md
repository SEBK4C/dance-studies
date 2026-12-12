# Dance studies · Product release page

**Status** In progress  
**Audience** Movement researchers, dancers, teachers and implementers  
**Milestone** First public research edition

## A rehearsal room can challenge a digital reconstruction

Berlin · Antja Kennedy’s project

What makes a file of dancers yield to the people crossing its path?
For the forty people in Albrecht Knust’s Walzer, an answer can turn on
a slash through a single sign. This edition lets a reader stop the dance,
inspect that mark and try a different count.

### The problem

A convincing animation can obscure how little of an action is fixed.
Two people can share one written part and take different routes.
A return in the recording can support a repeat while leaving the
number of steps unresolved. Separating these claims requires access
to the photographed notation and the steps that generated the film.

### The reading experience

A dancer can begin with their number.
A historian can begin with a source sheet.
A musician can begin at a phrase boundary.
All three arrive at the same editorial cue and can compare their evidence.

### An example

1. Choose sheet 7 and open 7x.
2. Count the return on the commercial transfer.
3. Switch to the steady rehearsal traversal.
4. Compare the twelve assigned units with the shortened phrase.
5. Inspect which passages have been borrowed.
6. Bring a proposed shorter count to rehearsal.

### Editorial principle

The more definite a rendered body looks, the easier it should be to
recover the tentative decision that put it there. Even when a test
passes, the historical question remains available for review.

## Priority uses

### Follow one dancer

Every one of 40 identities must have exactly one assignment
at each of 39 cue boundaries. No new identity may be introduced
when a part changes direction or is reflected.

### Compare the films

The user can change between the pulse and the record without
leaving the current rehearsal unit. Check all 270 boundaries
using the mapping used to create the films.

### Review a crop

All 120 gesture regions must lead back to a sheet and position.
A return may cite a different sheet from the current cue.
Keep the local question visible in that case.

### Compare methods

Keep the separate floor exercise and the script-driven examples
available alongside their code. Their agreement cannot authenticate
an interpretation of the Walzer.

## Scope

The edition does not infer a complete score from photographs.
It does not certify person-to-person contact or room dimensions.
It does not resolve an uncertain year by assigning one from a related work.

## Architecture

    Photographs → reviewed rectangles → parts → paths → films
                                      ↓          ↓
    Recording → time landmarks → cue index → browser reader

The publication is static. A TypeScript program builds and displays
the research record using Effect 4. The motion work remains reproducible
in its original Python, C++ and JavaScript environments.

### Contracts

* The public time reference is the one-based rehearsal bar.
* The simulation starts at zero.
* A rectangle belongs to an upright 1500 by 2000 coordinate space.
* The recording has its own lead-in and closing resonance.
* A cue name stays stable across the two films.

## Questions

### Why include a steady rehearsal clock?

It provides time to examine a movement and identifies where the
recording compresses it. Tempo 144 is an editorial choice.

### What changes when a reading changes?

A borrowed gesture can change several later passages.
A revised repeat may require new paths, timing and both films.
The check must include each affected return.

### Can a reader reproduce the animation?

The sources expose the mapping, renderer and verification logic.
The music build requires the specific recording transfer.
Local software versions and available fonts can change raster output.

### What happens if a film is unavailable?

The written study, score details and timing comparisons remain
independently accessible. A missing video needs a media repair.

### What does a reader disclose?

No account, submitted photographs, analytics script or remote
inference service is required. The host serves ordinary static files.
External links take readers to the cited institutions and repositories.

### What happens after a bad deployment?

Rebuild and stage the prior revision. Check the index, deep links,
chapter starts and media responses before promoting it again.

### What counts as evidence of completion?

Evaluate coverage and timing programmatically. Check phone and
desktop layouts in Chromium. Exercise the media controls and inspect
the live host for byte-range playback. Check the public source revision
against the publishing repository.

### What still needs a specialist?

A dancer and notator must test the weave, support, contact and jump
choices. Music analysis cannot fix a grip or identify the fourth
person at a junction of an unlabelled diagram.
