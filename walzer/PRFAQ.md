# Titan Walzer · Product release page

**Rehearsal edition 1** · First nine-sheet study · For dancers, dance historians and rehearsal directors

## Press release

### A company of forty can rehearse the Titan waltz from one score

A reader can follow a single person through a crowded passage and check the reason for every change against Herbert Vogel’s handwritten notation. Each rehearsal film is a proposed reading of the material, with visible editorial choices.

### The problem

The paper names different sets of people from one system to the next.
One staff may cover several groups, a mirrored part or just a particular position in a file.
Following the second member of group E through a change in formation takes more than reading one column.

### The experience

A reader brings a new sheet into the study.
They mark the systems and enter a reading of who moves, when, and how.
The compiler expands each shared instruction to the dancers it affects.
An ensemble film shows how the parts fit together.
When a mark admits several readings the film identifies the choice.
Changing the assignment regenerates the affected parts without renaming anyone.

### A rehearsal example

1. Read the five numbered columns of sheet two.
2. Follow E2 through the mirrored assignment to A2.
3. Check both against the same instant in the ensemble film.
4. Revisit the transition in the scan.
5. Revise the interpretation and rebuild.

### Design choice

Keep the score evidence and the staging decisions separate.
A credible movement can be a poor transcription.
The film must let a specialist see where to challenge a choice.

## Launch tests

- Every cue resolves to exactly one part for each of the 40 people.
- Every part carries its sheet and source location.
- All supplied sheets appear in the rendered timeline in order.
- A path audit measures excessive speed and close approaches through changes of formation.
- Encoded duration and chapter boundaries agree with the rehearsal clock to one frame.

## Architecture

Original scans → editable systems and readings → expanded parts → floor paths and joint poses → annotated film.

Originals and editorial data are versioned together in the study.
Derived frames can be rebuilt locally.
The renderer requires no hosted service.

## Frequently asked questions

**Will a photograph automatically yield a dance?**

A reader assigns meaning to symbols and repeat marks.
The computer handles expansion, timing, placement and consistency checks.
Automatic recognition of arbitrary historical scores is outside this edition.

**How do we know if a transition is right?**

Compare the floor diagrams on either side, the named groups and the staff.
A physically plausible transition still needs historical review.

**Which recording sets the tempo?**

The title names a shortened Faust waltz.
The musical edition follows a transfer of the Dajos Béla recording with a matching matrix, XXB 7767. Another uses a steady 144 bpm rehearsal pulse. Both alignments are editorial.

**Who can see the materials?**

The source photographs accompany this study.
Rendering works offline with installed dependencies.
No credentials are required to read a local copy.

**What happens if a reading fails?**

Retain the scan and fix the editable reading.
A failed check should stop export before a person silently disappears.

**What still needs review?**

The historical conventions, repeat counts, handedness, exact footwork and musical alignment remain open to correction.
See the README for the implemented workflow and measured results.
