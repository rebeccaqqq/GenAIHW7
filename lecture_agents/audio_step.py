"""
lecture_agents/audio_step.py
------------------------------
Audio Step — converts each slide's narration text into an MP3 file.

WHY edge-tts (and why it's free):
  edge-tts is a Python library that talks to Microsoft Edge's built-in
  neural TTS engine. It requires NO API key, NO account, and has NO
  per-character billing. The voices (e.g. en-US-GuyNeural) are high-quality
  neural voices — far better than old-school gTTS. It's the lowest-friction,
  zero-cost TTS option available.

  If edge-tts is unavailable for any reason the step falls back to gTTS
  (also free, also no API key required).

INPUT:  slide_description_narration.json
OUTPUT: audio/slide_001.mp3, audio/slide_002.mp3, … (one per slide)
"""

import asyncio
from pathlib import Path
from typing import List

from .utils import read_json

# ── Voice selection ───────────────────────────────────────────────────────────
# en-US-GuyNeural  — clear, measured American male; works well for lectures.
# Alternatives: "en-US-JennyNeural", "en-GB-RyanNeural"
EDGE_TTS_VOICE = "en-US-GuyNeural"


# ── edge-tts (primary, free) ──────────────────────────────────────────────────
async def _synthesise_edge(text: str, output_path: Path) -> None:
    """Async helper: synthesise `text` to `output_path` via edge-tts."""
    import edge_tts  # imported here so missing install gives a clear error
    communicate = edge_tts.Communicate(text, EDGE_TTS_VOICE)
    await communicate.save(str(output_path))


def _synthesise_with_edge_tts(text: str, output_path: Path) -> None:
    """Synchronous wrapper around the async edge-tts call."""
    asyncio.run(_synthesise_edge(text, output_path))


# ── gTTS fallback (also free) ─────────────────────────────────────────────────
def _synthesise_with_gtts(text: str, output_path: Path) -> None:
    """Fallback: use gTTS (Google Translate TTS) — no API key needed."""
    from gtts import gTTS  # noqa: PLC0415
    tts = gTTS(text=text, lang="en", slow=False)
    tts.save(str(output_path))


# ── Detect available backend ──────────────────────────────────────────────────
def _get_synthesise_fn():
    """Return the best available TTS function, in priority order."""
    try:
        import edge_tts  # noqa: F401
        return _synthesise_with_edge_tts, "edge-tts"
    except ImportError:
        pass
    try:
        from gtts import gTTS  # noqa: F401
        return _synthesise_with_gtts, "gTTS"
    except ImportError:
        pass
    raise RuntimeError(
        "No TTS backend found.\n"
        "Install one of:\n"
        "  pip install edge-tts        # recommended (free, neural voices)\n"
        "  pip install gTTS            # fallback (free, standard quality)\n"
    )


# ── Main step ─────────────────────────────────────────────────────────────────
def run_audio_step(narration_json_path: Path, audio_dir: Path) -> List[Path]:
    """
    Synthesise speech for every slide narration and write MP3 files.

    Each slide's narration string is taken from slide_description_narration.json
    and saved as audio/slide_NNN.mp3 (zero-padded three-digit index).

    Args:
        narration_json_path: Path to slide_description_narration.json.
        audio_dir:           Folder where MP3 files are written.

    Returns:
        Sorted list of paths to the generated MP3 files.
    """
    synthesise, backend_name = _get_synthesise_fn()
    print(f"  TTS backend: {backend_name}")

    narrations = read_json(narration_json_path)
    audio_paths: List[Path] = []

    for entry in narrations:
        slide_num: int = entry["slide_number"]
        text: str = entry["narration"]

        output_path = audio_dir / f"slide_{slide_num:03d}.mp3"
        print(f"  Synthesising slide {slide_num}/{len(narrations)} → {output_path.name}")

        synthesise(text, output_path)
        audio_paths.append(output_path)

    return sorted(audio_paths)
