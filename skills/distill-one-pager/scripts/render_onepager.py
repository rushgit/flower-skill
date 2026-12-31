#!/usr/bin/env python3
"""Render a fixed-size one-pager HTML file to PNG with headless Chrome."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import signal
import struct
import subprocess
import sys
import tempfile


PROFILES = {
    "portrait": (1200, 1800),
    "mobile": (1080, 1920),
    "a4": (2480, 3508),
}


def find_browser() -> str:
    candidates = [
        os.environ.get("ONEPAGER_BROWSER"),
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise RuntimeError(
        "No Chrome/Chromium executable found. Set ONEPAGER_BROWSER to its absolute path."
    )


def png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Renderer did not create a valid PNG: {path}")
    return struct.unpack(">II", header[16:24])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path, help="Input HTML file")
    parser.add_argument("output", type=Path, help="Output PNG file")
    parser.add_argument("--profile", choices=PROFILES, default="mobile")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    html_path = args.html.resolve()
    output_path = args.output.resolve()
    width, height = PROFILES[args.profile]

    if not html_path.is_file():
        raise RuntimeError(f"HTML file not found: {html_path}")

    html_text = html_path.read_text(encoding="utf-8")
    expected_marker = f'data-profile="{args.profile}"'
    if expected_marker not in html_text:
        raise RuntimeError(
            f"HTML profile does not match --profile {args.profile!r}; "
            f"expected {expected_marker}."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    browser = find_browser()

    with tempfile.TemporaryDirectory(prefix="onepager-chrome-") as profile_dir:
        command = [
            browser,
            "--headless",
            "--no-sandbox",
            "--disable-gpu",
            "--hide-scrollbars",
            "--allow-file-access-from-files",
            "--disable-background-networking",
            "--disable-component-update",
            "--disable-sync",
            "--metrics-recording-only",
            "--no-first-run",
            "--force-device-scale-factor=1",
            "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=1500",
            f"--window-size={width},{height}",
            f"--user-data-dir={profile_dir}",
            f"--screenshot={output_path}",
            html_path.as_uri(),
        ]
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )
        timed_out = False
        try:
            browser_output, _ = process.communicate(timeout=18)
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                tail_output, _ = process.communicate(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                tail_output, _ = process.communicate()
            partial_output = exc.stdout or ""
            if isinstance(partial_output, bytes):
                partial_output = partial_output.decode("utf-8", errors="replace")
            browser_output = partial_output + (tail_output or "")

    if not output_path.is_file():
        status = "timed out" if timed_out else f"exited {process.returncode}"
        raise RuntimeError(
            f"Chrome {status} without creating {output_path}:\n{browser_output}"
        )

    actual = png_dimensions(output_path)
    if actual != (width, height):
        raise RuntimeError(
            f"PNG size mismatch: expected {width}x{height}, got {actual[0]}x{actual[1]}"
        )

    print(f"Rendered {output_path} ({actual[0]}x{actual[1]})")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
