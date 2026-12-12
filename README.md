# Dance studies · Titan Walzer

[Read the edition](https://k4c.dev/dance-studies/) · [Product release page](PRFAQ.md)

A critical study for Antja Kennedy in Berlin. Follow a person across nine sheets of Herbert Vogel’s score, switch between the rehearsal pulse and the proposed Dajos Béla alignment, and inspect the evidence behind the staging.

## Contents

* [Walzer](walzer/) contains the reading, timing, scan intake, motion model and film sources.
* [Floor study](floor/) compares two implementations of a separate eight-count score.
* [LabanVisualiser](visualiser/) includes the ensemble player and examples. [Earlier solo implementation](solo/) preserves the first rig.
* [Web edition](site/) uses TypeScript and Effect 4. The site uses relative links and needs only static hosting.

Consult the credits and licenses within each component. Publication for study does not grant blanket reuse rights to the score photographs, music or third-party assets.

## Rebuild the static edition

Use Node 24 or newer, npm, ImageMagick 7, FFmpeg with ffprobe and the [Walzer Python environment](walzer/README.md). The site compares the hand-entered score with the same exported parts and MP4 chapters as the films. Pre-rendered media are distributed through the site separately from Git.

```sh
cd walzer
uv venv --python 3.13
uv pip install -r requirements.txt
make test
cd ../site
npm ci
node media.mjs
npm run build
npm test
```

If you already have the media files, put them in `site/media/` using the names and hashes from [the manifest](site/media.json) and omit the download. The tests expect Chromium on PATH at /usr/bin/chromium or in the CHROMIUM environment variable. The build looks for .venv/bin/python relative to walzer, or an absolute path in PYTHON. The resulting site/dist/index.html opens from disk and uses no backend. Serve the entire output directory with byte-range support for MP4s.

### What the tests establish

The exporter recomputes all 10,800 dancer-bar assignments and compares them against the 4,692 consecutive blocks in the booklets archive. Both chapter tables must match the cue index to a millisecond. The browser test checks time conversion, media switching, bar steps, source location, the 120 gesture excerpts, local links and phone and desktop widths. The film inset is fixed at encode time. The adjacent reader can follow a different dancer.

### Components and credits

The score model and renderer reproduce the Walzer study at revision fabbc50. The [solo](solo/) and [ensemble](visualiser/) snapshots correspond to 18d8fa8 and c796f61 in the development fork of [LabanVisualiser](https://github.com/CirilBohak/LabanVisualiser). Each preserves its GPL license. See [model credits](visualiser/models/README.md). The floor study contains two independent renderer implementations with a shared reading. The digital staging is a proposal for expert review.

For the short walkthrough, run `npm ci` in visualiser, run the site tests, then run `bash tour.sh render` in site. The command uses the actual browser screenshots from the test and writes a new video under proof. The published media manifest pins the reviewed cut.
