"""
lecture_agents/video_assembly.py
----------------------------------
Video Assembly Step — combines per-slide PNGs + MP3s into a single MP4.

HOW IT WORKS (two-pass approach):
  Pass 1 — For each slide, ffmpeg loops the static PNG image for exactly as
            long as the matching MP3 lasts (duration = audio length).
            This gives us one short video clip per slide with no silent tail.
  Pass 2 — ffmpeg's concat demuxer stitches all clips into one final MP4
            whose basename matches the original PDF filename.

WHY ffmpeg:
  ffmpeg is the industry-standard, free, cross-platform video tool.
  It ships with most Linux distros and is a one-liner install on Mac/Windows.
  Using it via subprocess keeps the Python code simple and dependency-light.

INPUT:
  slide_images/slide_001.png … and audio/slide_001.mp3 …
OUTPUT:
  <pdf_stem>.mp4  (e.g. Lecture_17_AI_screenplays.mp4) inside the project folder
"""

import subprocess
import tempfile
from pathlib import Path
from typing import List


# ── ffmpeg helpers ────────────────────────────────────────────────────────────

def _check_ffmpeg() -> None:
    """Raise a clear error if ffmpeg / ffprobe are not on PATH."""
    for tool in ("ffmpeg", "ffprobe"):
        result = subprocess.run(
            [tool, "-version"], capture_output=True
        )
        if result.returncode != 0:
            raise EnvironmentError(
                f"'{tool}' not found. Install it:\n"
                "  macOS:  brew install ffmpeg\n"
                "  Ubuntu: sudo apt install ffmpeg\n"
                "  Windows: https://ffmpeg.org/download.html"
            )


def _audio_duration(audio_path: Path) -> float:
    """Return the duration of an audio file in seconds using ffprobe."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        capture_output=True,
        text=True,
    )
    try:
        return float(result.stdout.strip())
    except ValueError:
        return 5.0  # safe fallback if ffprobe can't read the file


def _make_segment(image_path: Path, audio_path: Path, output_path: Path) -> Path:
    """
    Combine one PNG + one MP3 into a video segment.

    Key flags:
      -loop 1          — loop the static image (it has no duration on its own)
      -t <duration>    — stop exactly when the audio ends (no silent tail)
      -tune stillimage — h264 tuning optimised for static content
      scale filter     — ensure width/height are even (h264 requirement)
    """
    duration = _audio_duration(audio_path)

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(image_path),
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-t", str(duration),
        # Ensure even pixel dimensions (required by libx264)
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"ffmpeg failed building segment for {image_path.name}:\n"
            f"{result.stderr[-1000:]}"
        )
    return output_path


def _concatenate(segment_paths: List[Path], output_path: Path) -> Path:
    """
    Concatenate all segment MP4s into one final file using the concat demuxer.

    The concat demuxer reads a plain-text file list and joins streams without
    re-encoding (-c copy), making it fast and lossless.
    """
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".txt", delete=False, encoding="utf-8"
    ) as f:
        for seg in segment_paths:
            # Use absolute paths; 'safe 0' allows them
            f.write(f"file '{seg.resolve()}'\n")
        list_file = f.name

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", list_file,
        "-c", "copy",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"ffmpeg concat failed:\n{result.stderr[-1000:]}"
        )
    return output_path


# ── Main step ─────────────────────────────────────────────────────────────────

def run_video_assembly(
    slide_images_dir: Path,
    audio_dir: Path,
    output_mp4: Path,
) -> Path:
    """
    Assemble per-slide PNGs and MP3s into a single MP4.

    Args:
        slide_images_dir: Folder containing slide_001.png, slide_002.png, …
        audio_dir:        Folder containing slide_001.mp3, slide_002.mp3, …
        output_mp4:       Destination path for the final video file.

    Returns:
        Path to the finished MP4.

    Raises:
        ValueError  if the number of images and audio files don't match.
        RuntimeError if ffmpeg fails at any step.
    """
    _check_ffmpeg()

    image_paths = sorted(slide_images_dir.glob("slide_*.png"))
    audio_paths = sorted(audio_dir.glob("slide_*.mp3"))

    if len(image_paths) != len(audio_paths):
        raise ValueError(
            f"Slide/audio count mismatch: "
            f"{len(image_paths)} PNGs vs {len(audio_paths)} MP3s"
        )

    total = len(image_paths)

    # Build per-slide segments in a temp subfolder
    segments_dir = output_mp4.parent / "_segments"
    segments_dir.mkdir(exist_ok=True)

    segment_paths: List[Path] = []
    for i, (img, aud) in enumerate(zip(image_paths, audio_paths)):
        seg_path = segments_dir / f"segment_{i + 1:03d}.mp4"
        print(f"  Building segment {i + 1}/{total} …")
        _make_segment(img, aud, seg_path)
        segment_paths.append(seg_path)

    print(f"  Concatenating {total} segments → {output_mp4.name} …")
    _concatenate(segment_paths, output_mp4)

    print(f"  Done. Final video: {output_mp4}")
    return output_mp4
