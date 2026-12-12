#!/usr/bin/env python3
"""Deterministic frame-by-frame renderer for Labanotation 3D floor-work animation."""

import argparse
import functools
import http.server
import io
import os
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parents[1]
WORK_DIR = ROOT_DIR / "video-gemini"
OUT_MP4 = WORK_DIR / "labanotation-gemini.mp4"
CONTACT_SHEET = WORK_DIR / "contact-sheet.png"

FPS = 30
DURATION = 11.0  # 1.5s Prep + 4.0s M(7) + 4.0s M(8) + 1.5s Final Hold
TOTAL_FRAMES = int(round(DURATION * FPS))  # 330 frames

# 8 mandatory inspection keyframes: (label, timestamp_sec)
KEYFRAMES = [
    ("Prep (0.75s)", 0.75),
    ("M7.1 Roll (2.05s)", 2.05),
    ("M7.2 Knee+Arm (3.30s)", 3.30),
    ("M7.3 Left Hip Rise (4.10s)", 4.10),
    ("M7.4 Seated Upright (5.38s)", 5.38),
    ("M8.1 Roll-Down Start (6.15s)", 6.15),
    ("M8.2.5 Mid Roll-Down (7.25s)", 7.25),
    ("M8.4 Final Supine (9.45s)", 9.45),
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_static_server(directory: Path):
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def build_contact_sheet(images_with_labels, out_path: Path):
    """Assemble 8 frames (1280x720) into a crisp 2x4 or 4x2 contact sheet."""
    cols, rows = 2, 4
    tw, th = 640, 360
    pad = 12
    header_h = 26
    sheet_w = cols * tw + (cols + 1) * pad
    sheet_h = rows * (th + header_h) + (rows + 1) * pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (12, 16, 24))
    draw = ImageDraw.Draw(sheet)

    for idx, (label, img) in enumerate(images_with_labels):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + header_h + pad)
        draw.text((x0 + 4, y0 + 5), label, fill=(245, 158, 11))
        thumb = img.resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x0, y0 + header_h))

    sheet.save(out_path, "PNG")
    print(f"Saved contact sheet: {out_path} ({sheet_w}x{sheet_h})")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--keyframes-only", action="store_true", help="Render only 8 inspection keyframes")
    args = parser.parse_args()

    httpd, port = start_static_server(ROOT_DIR)
    url = f"http://127.0.0.1:{port}/video-gemini/scene.html"
    t0 = time.time()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/chromium",
                headless=True,
                args=[
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-webgl",
                    "--ignore-gpu-blocklist",
                    "--disable-dev-shm-usage",
                ],
            )
            page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("console", lambda msg: errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)

            page.goto(url, wait_until="networkidle")
            page.wait_for_function("() => window.__ready === true", timeout=15000)

            if errors:
                print("Browser errors detected:", errors, file=sys.stderr)
                sys.exit(1)

            if args.keyframes_only:
                kf_images = []
                for label, ts in KEYFRAMES:
                    page.evaluate("t => window.renderFrame(t)", ts)
                    png_bytes = page.screenshot(type="png")
                    kf_images.append((label, Image.open(io.BytesIO(png_bytes)).convert("RGB")))
                build_contact_sheet(kf_images, CONTACT_SHEET)
            else:
                ffmpeg_cmd = [
                    "/usr/bin/ffmpeg",
                    "-y",
                    "-f", "image2pipe",
                    "-vcodec", "png",
                    "-r", str(FPS),
                    "-i", "-",
                    "-c:v", "libx264",
                    "-preset", "medium",
                    "-crf", "17",
                    "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart",
                    str(OUT_MP4),
                ]
                proc = subprocess.Popen(
                    ffmpeg_cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )

                for f in range(TOTAL_FRAMES):
                    ts = f / FPS
                    page.evaluate("t => window.renderFrame(t)", ts)
                    png_bytes = page.screenshot(type="png")
                    proc.stdin.write(png_bytes)
                    if (f + 1) % 30 == 0 or f == TOTAL_FRAMES - 1:
                        print(f"Rendered {f + 1}/{TOTAL_FRAMES} frames ({ts:.2f}s) in {time.time() - t0:.1f}s", flush=True)

                proc.stdin.close()
                stderr_out = proc.stderr.read().decode("utf-8", errors="replace")
                ret = proc.wait()
                if ret != 0:
                    print("ffmpeg failed:", stderr_out, file=sys.stderr)
                    sys.exit(ret)

                print(f"Encoded {OUT_MP4} ({OUT_MP4.stat().st_size / 1024:.1f} KiB) in {time.time() - t0:.1f}s")

                # Extract the 8 mandatory keyframes directly from the final MP4 to verify the real video!
                kf_images = []
                for label, ts in KEYFRAMES:
                    extract = subprocess.run(
                        [
                            "/usr/bin/ffmpeg",
                            "-ss", f"{ts:.3f}",
                            "-i", str(OUT_MP4),
                            "-frames:v", "1",
                            "-f", "image2pipe",
                            "-vcodec", "png",
                            "-",
                        ],
                        capture_output=True,
                        check=True,
                    )
                    kf_images.append((label, Image.open(io.BytesIO(extract.stdout)).convert("RGB")))
                build_contact_sheet(kf_images, CONTACT_SHEET)

            browser.close()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
