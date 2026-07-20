#!/usr/bin/env python3
"""Validate one-pager dimensions, DOM overflow, and required-content coverage."""

from __future__ import annotations

import argparse
import html
import json
import os
from pathlib import Path
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile


PROFILES = {
    "portrait": {"size": (1200, 1800)},
    "mobile": {"size": (1080, 1920)},
    "a4": {"size": (2480, 3508)},
}

PLACEHOLDERS = ("REPLACE_WITH_", "{{", "}}", "TODO")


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
        raise RuntimeError(f"Not a valid PNG: {path}")
    return struct.unpack(">II", header[16:24])


def strip_html(source: str) -> str:
    source = re.sub(r"<script\b[^>]*>.*?</script>", " ", source, flags=re.I | re.S)
    source = re.sub(r"<style\b[^>]*>.*?</style>", " ", source, flags=re.I | re.S)
    source = re.sub(r"<[^>]+>", " ", source)
    return re.sub(r"\s+", " ", html.unescape(source)).strip()


def extract_manifest(source: str) -> list[str]:
    match = re.search(
        r'<script\s+id=["\']content-manifest["\'][^>]*>(.*?)</script>',
        source,
        flags=re.I | re.S,
    )
    if not match:
        raise RuntimeError("Missing #content-manifest JSON block in HTML")
    payload = json.loads(match.group(1))
    required = payload.get("required")
    if not isinstance(required, list) or len(required) < 2:
        raise RuntimeError("content-manifest.required must contain at least two required phrases")
    if not all(isinstance(item, str) and item.strip() for item in required):
        raise RuntimeError("Every content-manifest required item must be a non-empty string")
    return [item.strip() for item in required]


def dump_dom(html_path: Path, viewport: tuple[int, int]) -> str:
    browser = find_browser()
    with tempfile.TemporaryDirectory(prefix="onepager-qa-") as profile_dir:
        screenshot_path = Path(profile_dir) / "qa.png"
        command = [
            browser,
            "--headless",
            "--disable-gpu",
            "--allow-file-access-from-files",
            "--disable-background-networking",
            "--disable-component-update",
            "--disable-sync",
            "--metrics-recording-only",
            "--no-first-run",
            "--force-device-scale-factor=1",
            "--virtual-time-budget=2000",
            f"--window-size={viewport[0]},{viewport[1]}",
            f"--user-data-dir={profile_dir}",
            f"--screenshot={screenshot_path}",
            "--dump-dom",
            html_path.resolve().as_uri(),
        ]
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            stdout, stderr = process.communicate(timeout=15)
        except subprocess.TimeoutExpired as exc:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                tail_stdout, tail_stderr = process.communicate(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                tail_stdout, tail_stderr = process.communicate()
            partial_stdout = exc.stdout or ""
            partial_stderr = exc.stderr or ""
            if isinstance(partial_stdout, bytes):
                partial_stdout = partial_stdout.decode("utf-8", errors="replace")
            if isinstance(partial_stderr, bytes):
                partial_stderr = partial_stderr.decode("utf-8", errors="replace")
            stdout = partial_stdout + (tail_stdout or "")
            stderr = partial_stderr + (tail_stderr or "")

    if "<html" not in stdout.lower() or "</html>" not in stdout.lower():
        raise RuntimeError(f"Chrome DOM inspection produced no complete DOM:\n{stderr}")
    return stdout


def root_data(dom: str, name: str) -> str | None:
    root = re.search(r"<html\b([^>]*)>", dom, flags=re.I | re.S)
    if not root:
        return None
    match = re.search(rf'data-{re.escape(name)}=["\']([^"\']*)["\']', root.group(1))
    return match.group(1) if match else None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--markdown", required=True, type=Path)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--profile", choices=PROFILES, default="mobile")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    paths = (args.markdown, args.html, args.image)
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        raise RuntimeError(f"Missing required files: {', '.join(missing)}")

    markdown_text = args.markdown.read_text(encoding="utf-8")
    html_text = args.html.read_text(encoding="utf-8")
    issues: list[str] = []
    warnings: list[str] = []

    for label, source in (("Markdown", markdown_text), ("HTML", html_text)):
        inspected = strip_html(source) if label == "HTML" else source
        found = [token for token in PLACEHOLDERS if token in inspected]
        if found:
            issues.append(f"{label} still contains placeholders: {', '.join(found)}")

    visible_source = strip_html(html_text)
    if "`" in visible_source:
        issues.append(
            "Visible image text contains Markdown backticks; style code terms without showing markup"
        )

    global_steps = [
        int(value)
        for value in re.findall(r'data-global-step=["\'](\d+)["\']', html_text)
    ]
    if global_steps and global_steps != list(range(1, len(global_steps) + 1)):
        issues.append(
            "Global step markers are not continuous from 1: "
            + ", ".join(str(value) for value in global_steps)
        )

    profile = PROFILES[args.profile]
    actual_size = png_dimensions(args.image)
    if actual_size != profile["size"]:
        issues.append(
            f"PNG size is {actual_size[0]}x{actual_size[1]}, expected "
            f"{profile['size'][0]}x{profile['size'][1]}"
        )

    expected_marker = f'data-profile="{args.profile}"'
    if expected_marker not in html_text:
        issues.append(f"HTML does not contain {expected_marker}")

    required = extract_manifest(html_text)
    visible_html = strip_html(html_text)
    for phrase in required:
        if phrase not in markdown_text:
            issues.append(f"Required phrase missing from Markdown: {phrase}")
        if phrase not in visible_html:
            issues.append(f"Required phrase missing from visible HTML: {phrase}")

    if re.search(r'class=["\'][^"\']*\bsource-note\b', html_text, flags=re.I):
        issues.append("Image HTML contains a source-note area; keep sources in Markdown")

    if "policy-analysis-reference.jpg" in html_text:
        issues.append("Image HTML embeds the excellent reference image instead of rebuilding the layout")

    dom = dump_dom(args.html, profile["size"])
    if root_data(dom, "qa-ready") != "true":
        issues.append("HTML diagnostics did not complete (data-qa-ready is not true)")

    overflow = root_data(dom, "overflow-count")
    if overflow is None:
        issues.append("HTML diagnostics did not report overflow count")
    elif int(float(overflow)) > 0:
        overflow_list = root_data(dom, "overflow-list")
        overflow_metrics = root_data(dom, "overflow-metrics")
        reported = overflow_metrics or overflow_list
        detail = f": {reported}" if reported else ""
        issues.append(f"DOM reports {overflow} overflowing layout container(s){detail}")

    min_font = root_data(dom, "min-body-font-px")
    if min_font is None:
        warnings.append("HTML diagnostics did not report minimum body font size")

    atomic_wraps = root_data(dom, "atomic-wrap-count")
    if atomic_wraps is None:
        warnings.append("HTML diagnostics did not report atomic wrap count")
    elif int(float(atomic_wraps)) > 0:
        detail = root_data(dom, "atomic-wrap-list")
        issues.append(
            f"DOM reports {atomic_wraps} wrapped atomic item(s): {detail or 'unnamed'}"
        )

    runt_lines = root_data(dom, "runt-line-count")
    if runt_lines is None:
        warnings.append("HTML diagnostics did not report marked short-tail lines")
    elif int(float(runt_lines)) > 0:
        detail = root_data(dom, "runt-line-list")
        issues.append(
            f"DOM reports {runt_lines} marked element(s) with a one-character tail: "
            f"{detail or 'unnamed'}"
        )

    distorted_text = root_data(dom, "distorted-text-count")
    if distorted_text is None:
        warnings.append("HTML diagnostics did not report distorted text transform count")
    elif int(float(distorted_text)) > 0:
        detail = root_data(dom, "distorted-text-list")
        issues.append(
            f"DOM reports {distorted_text} text element(s) with non-uniform or mirrored "
            f"transforms: {detail or 'unnamed'}"
        )

    canvas_width = root_data(dom, "canvas-width")
    canvas_height = root_data(dom, "canvas-height")
    expected_width, expected_height = profile["size"]
    if (canvas_width, canvas_height) != (str(expected_width), str(expected_height)):
        issues.append(
            f"DOM canvas is {canvas_width}x{canvas_height}, expected "
            f"{expected_width}x{expected_height}"
        )

    for warning in warnings:
        print(f"warning: {warning}")
    if issues:
        for issue in issues:
            print(f"error: {issue}", file=sys.stderr)
        return 1

    font_report = ""
    if min_font is not None:
        minimum = float(min_font)
        equivalent = minimum * 600 / actual_size[0]
        font_report = (
            f", minimum body font {minimum:g}px "
            f"({equivalent:.1f}px at 600px preview)"
        )
        if equivalent < 9:
            print(
                f"warning: minimum reported body text is only {equivalent:.1f}px at a "
                "600px preview; perform thumbnail review and enlarge or reprioritize "
                "if it carries key content"
            )
    print(
        f"Passed: {args.profile}, {actual_size[0]}x{actual_size[1]}, "
        f"{len(required)} required phrases{font_report}"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
