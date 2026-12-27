#!/usr/bin/env python3
"""New Instagram Reels automation pipeline with split-screen GTA/Fortnite gameplay,
Gemini API integration, custom approval state, and local rendering.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config_new.json"
STATE_PATH = BASE_DIR / "data" / "new_reels_state.json"
OUTPUT_DIR = BASE_DIR / "output_reels"
GAMEPLAY_DIR = BASE_DIR / "gta_fn_gameplay"

def load_config() -> dict:
    if not CONFIG_PATH.exists():
        print(f"ERROR: config_new.json not found at {CONFIG_PATH}")
        sys.exit(1)
    with CONFIG_PATH.open(encoding="utf-8") as f:
        return json.load(f)

def ensure_dirs() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    GAMEPLAY_DIR.mkdir(parents=True, exist_ok=True)

def load_state() -> dict:
    if not STATE_PATH.exists():
        return {"clips": []}
    with STATE_PATH.open(encoding="utf-8") as f:
        return json.load(f)

def save_state(state: dict) -> None:
    tmp = STATE_PATH.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    tmp.replace(STATE_PATH)

def get_random_gameplay() -> str:
    vids = list(GAMEPLAY_DIR.glob("*.mp4"))
    if not vids:
        # Create a placeholder dummy video or fallback if missing
        return ""
    return str(random.choice(vids))

def run_split_screen_render(source_clip: str, output_path: str) -> bool:
    """Composites source_clip on top half (9:16) and gameplay on bottom half using ffmpeg."""
    gameplay = get_random_gameplay()
    if not gameplay or not os.path.exists(source_clip):
        print(f"  ! Missing gameplay source or source clip for split-screen render.")
        return False

    # Filtergraph for vertical split-screen:
    # Top video: cropped/scaled to 1080x960, placed at y=0
    # Bottom gameplay: cropped/scaled to 1080x960, placed at y=960
    # Output: 1080x1920
    filter_complex = (
        "[0:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960[top];"
        "[1:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960[bot];"
        "[top][bot]vstack=inputs=2[v]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", source_clip,
        "-stream_loop", "-1", "-i", gameplay,
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        output_path
    ]

    print(f"Running split-screen ffmpeg render -> {output_path}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"FFmpeg render error: {res.stderr}")
        return False
    return True

def main() -> None:
    parser = argparse.ArgumentParser(description="New Instagram Reels Automation Pipeline")
    parser.add_argument("--dry-run", action="store_true", help="Render without publishing or API calls")
    parser.add_argument("--url", help="Process a single video URL")
    args = parser.parse_args()

    config = load_config()
    ensure_dirs()
    state = load_state()

    print("=== New Instagram Reels Pipeline ===")
    print(f"Config loaded from {CONFIG_PATH}")
    print(f"Output root: {OUTPUT_DIR}")

    # Example workflow execution check
    gameplay_video = get_random_gameplay()
    print(f"Found gameplay video: {gameplay_video or 'None (add .mp4 files to gta_fn_gameplay/)'}")

    # Register state structure test if empty
    if not state.get("clips"):
        state["clips"] = []
        save_state(state)

    if args.dry_run:
        print("Dry run completed successfully.")
    else:
        print("Pipeline initialized. Ready for scheduling or approval dashboard integration.")

if __name__ == "__main__":
    main()
