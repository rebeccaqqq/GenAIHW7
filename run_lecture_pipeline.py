#!/usr/bin/env python3
"""
Agentic Video Lecture Pipeline — Main Entrypoint
-------------------------------------------------
Converts a PDF slide deck into a fully narrated MP4 video using a chain of AI agents.

Usage:
    python run_lecture_pipeline.py --pdf Lecture_17_AI_screenplays.pdf --transcript transcript.txt

    --pdf         Path to the lecture PDF (required)
    --transcript  Path to the lecture captions/transcript file (default: transcript.txt)
    --skip-style  Skip style agent if style.json already exists at repo root
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from lecture_agents.style_agent import run_style_agent
from lecture_agents.slide_description_agent import run_slide_description_agent
from lecture_agents.premise_agent import run_premise_agent
from lecture_agents.arc_agent import run_arc_agent
from lecture_agents.narration_agent import run_narration_agent
from lecture_agents.audio_step import run_audio_step
from lecture_agents.video_assembly import run_video_assembly


def banner(text: str) -> None:
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}")


def main():
    parser = argparse.ArgumentParser(
        description="Agentic Video Lecture Pipeline: PDF → narrated MP4"
    )
    parser.add_argument(
        "--pdf", required=True,
        help="Path to the lecture PDF file"
    )
    parser.add_argument(
        "--transcript", default="transcript.txt",
        help="Path to the lecture transcript/captions file (default: transcript.txt)"
    )
    parser.add_argument(
        "--skip-style", action="store_true",
        help="Skip the style agent if style.json already exists"
    )
    args = parser.parse_args()

    repo_root = Path(__file__).parent
    pdf_path = Path(args.pdf)
    transcript_path = Path(args.transcript)

    if not pdf_path.exists():
        print(f"[ERROR] PDF not found: {pdf_path}")
        sys.exit(1)

    # ------------------------------------------------------------------ #
    # Step 1 — Style Agent                                                 #
    # ------------------------------------------------------------------ #
    style_json = repo_root / "style.json"
    if style_json.exists() and args.skip_style:
        banner("Step 1: Style Agent — SKIPPED (style.json already exists)")
    else:
        banner("Step 1: Style Agent")
        if not transcript_path.exists():
            print(f"  [WARNING] Transcript not found at '{transcript_path}'.")
            print("  A generic style profile will be generated instead.")
        run_style_agent(transcript_path, style_json)
        print(f"  [OK] style.json written to {style_json}")

    # ------------------------------------------------------------------ #
    # Step 2 — Create timestamped project folder                          #
    # ------------------------------------------------------------------ #
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    project_dir = repo_root / "projects" / f"project_{timestamp}"
    project_dir.mkdir(parents=True, exist_ok=True)
    banner(f"Project folder: projects/project_{timestamp}")

    # ------------------------------------------------------------------ #
    # Step 3 — Slide Description Agent                                    #
    # ------------------------------------------------------------------ #
    banner("Step 2: Slide Description Agent")
    slide_images_dir = project_dir / "slide_images"
    slide_images_dir.mkdir(exist_ok=True)
    slide_desc_json = project_dir / "slide_description.json"
    run_slide_description_agent(pdf_path, slide_images_dir, slide_desc_json)
    print(f"  [OK] slide_description.json written")

    # ------------------------------------------------------------------ #
    # Step 4 — Premise Agent                                              #
    # ------------------------------------------------------------------ #
    banner("Step 3: Premise Agent")
    premise_json = project_dir / "premise.json"
    run_premise_agent(slide_desc_json, premise_json)
    print(f"  [OK] premise.json written")

    # ------------------------------------------------------------------ #
    # Step 5 — Arc Agent                                                  #
    # ------------------------------------------------------------------ #
    banner("Step 4: Arc Agent")
    arc_json = project_dir / "arc.json"
    run_arc_agent(premise_json, slide_desc_json, arc_json)
    print(f"  [OK] arc.json written")

    # ------------------------------------------------------------------ #
    # Step 6 — Narration Agent                                            #
    # ------------------------------------------------------------------ #
    banner("Step 5: Narration Agent")
    narration_json = project_dir / "slide_description_narration.json"
    run_narration_agent(
        slide_images_dir, style_json, premise_json,
        arc_json, slide_desc_json, narration_json
    )
    print(f"  [OK] slide_description_narration.json written")

    # ------------------------------------------------------------------ #
    # Step 7 — Audio Step (edge-tts, free)                                #
    # ------------------------------------------------------------------ #
    banner("Step 6: Audio Synthesis (edge-tts)")
    audio_dir = project_dir / "audio"
    audio_dir.mkdir(exist_ok=True)
    run_audio_step(narration_json, audio_dir)
    print(f"  [OK] Audio files written to audio/")

    # ------------------------------------------------------------------ #
    # Step 8 — Video Assembly (ffmpeg)                                    #
    # ------------------------------------------------------------------ #
    banner("Step 7: Video Assembly (ffmpeg)")
    output_mp4 = project_dir / (pdf_path.stem + ".mp4")
    run_video_assembly(slide_images_dir, audio_dir, output_mp4)

    banner("PIPELINE COMPLETE")
    print(f"  Output video : {output_mp4}")
    print(f"  Project dir  : {project_dir}\n")


if __name__ == "__main__":
    main()
