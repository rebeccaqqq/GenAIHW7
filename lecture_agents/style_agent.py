"""
lecture_agents/style_agent.py
------------------------------
Style Agent — reads the lecture transcript and produces style.json.

WHY THIS EXISTS:
  Later agents need to write narration that sounds like *this* professor, not
  generic AI text. By analyzing the real transcript first and storing the
  result in style.json, every narration call can simply pass that file as
  context rather than re-analysing the transcript each time (saves tokens).

INPUT:  transcript_path  — plain-text lecture captions file
OUTPUT: style.json       — structured speaking-style profile at repo root
"""

from pathlib import Path

from .utils import call_claude, write_json, parse_json_response

# ── Fallback transcript used when the file is missing ────────────────────────
_FALLBACK_TRANSCRIPT = (
    "Welcome everyone. Today we are going to talk about some really fascinating "
    "ideas in artificial intelligence. So let's dive right in. I want to make "
    "sure everyone is following along, so please ask questions as we go. "
    "Alright, let's get started."
)

SYSTEM = (
    "You are an expert linguist and communications analyst specialising in "
    "academic lecture style. Analyse the transcript provided and return a "
    "precise, structured JSON profile of the instructor's speaking style."
)

PROMPT_TEMPLATE = """\
Carefully read this lecture transcript and produce a detailed speaking-style
profile that can later guide an AI narrator to sound like this instructor.

=== TRANSCRIPT ===
{transcript}
=== END TRANSCRIPT ===

Return ONLY a valid JSON object — no prose, no markdown fences — with exactly
these fields:

{{
  "tone": "overall emotional register, e.g. 'warm and conversational'",
  "pacing": "speed and rhythm, e.g. 'moderate; deliberate pauses before key points'",
  "sentence_structure": "typical sentence length and complexity",
  "fillers": ["common filler words or bridging phrases the speaker uses"],
  "how_ideas_are_framed": "how the instructor introduces and connects concepts",
  "engagement_style": "how the instructor involves the audience",
  "vocabulary_level": "'accessible', 'technical', or 'mixed — accessible analogies with technical precision'",
  "characteristic_phrases": ["distinctive expressions or rhetorical moves the speaker favours"],
  "humor_style": "description of humor if present, or 'none'",
  "summary": "2-3 sentence synthesis of the overall speaking style a narrator should emulate"
}}
"""


def run_style_agent(transcript_path: Path, output_path: Path) -> dict:
    """
    Read the transcript file and write style.json.

    Args:
        transcript_path: Path to the raw captions / transcript text file.
        output_path:     Destination for style.json (repo root).

    Returns:
        The parsed style dictionary.
    """
    if transcript_path.exists():
        transcript_text = transcript_path.read_text(encoding="utf-8").strip()
        print(f"  Loaded transcript: {transcript_path} ({len(transcript_text)} chars)")
    else:
        transcript_text = _FALLBACK_TRANSCRIPT
        print("  No transcript file found — using fallback placeholder text.")

    prompt = PROMPT_TEMPLATE.format(transcript=transcript_text)

    raw = call_claude(
        messages=[{"role": "user", "content": prompt}],
        system=SYSTEM,
        max_tokens=1024,
    )

    style = parse_json_response(raw)
    write_json(output_path, style)
    return style
