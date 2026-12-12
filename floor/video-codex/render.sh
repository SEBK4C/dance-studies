#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
g++ -std=c++17 -O3 -ffast-math -shared -fPIC raster.cpp -o raster.so
uv run --with numpy==2.5.5 --with pillow==13.0.0 python film.py
uv run --with numpy==2.5.5 --with pillow==13.0.0 python verify.py | tee verification.txt
