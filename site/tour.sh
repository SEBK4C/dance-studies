#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p proof/tour/assets
cp tour.html proof/tour/index.html
cp proof/{home1440,study1440,cue1440,detail390}.png dist/*.woff2 ../visualiser/node_modules/gsap/dist/gsap.min.js proof/tour/assets/
export HYPERFRAMES_BROWSER_PATH=${CHROMIUM:-/usr/bin/chromium}
export PATH="$PWD/../visualiser/node_modules/.bin:$PATH"
cd proof/tour
hyperframes lint
hyperframes check
hyperframes snapshot --at 1,5,8,12 --output snaps
if [[ ${1:-} == render ]]; then
  hyperframes render --quality high --workers 1 --output ../dance-studies.mp4
fi
