"""
lecture_agents/premise_agent.py
--------------------------------
Premise Agent — reads slide_description.json and writes premise.json.

WHY THIS EXISTS:
  The slide descriptions tell us *what* each slide contains, but not *why*
  this lecture exists as a whole. The premise agent zooms out and asks:
  "What is the central argument? Who is this for? What should students
  walk away understanding?" That high-level contract is then threaded
  through every downstream agent so the narration stays purposeful and
  on-message rather than just describing slides one by one.

INPUT:  slide_description.json
OUTPUT: premise.json
"""

import json
from pathlib import Path

from .utils import call_claude, write_json, read_json, parse_json_response

SYSTEM = (
    "You are an expert curriculum designer and educational content strategist. "
    "Given a complete set of slide descriptions, infer the deep pedagogical "
    "intent and produce a concise, structured lecture premise."
)

PROMPT_TEMPLATE = """\
Below are structured descriptions of every slide in a lecture deck.
Your job is to synthesise these into a coherent lecture premise — the
intellectual contract between the instructor and the audience.

=== SLIDE DESCRIPTIONS ===
{slide_descriptions}
=== END ===

Return ONLY a valid JSON object — no prose, no markdown fences — with
exactly these fields:

{{
  "thesis": "the central claim or insight the lecture argues for",
  "scope": "what the lecture covers and what it explicitly leaves out",
  "learning_objectives": [
    "By the end students will be able to … (objective 1)",
    "By the end students will be able to … (objective 2)",
    "By the end students will be able to … (objective 3)"
  ],
  "target_audience": "who this lecture is designed for and what they already know",
  "prerequisite_knowledge": ["concept or skill 1", "concept or skill 2"],
  "core_question": "the single driving question the lecture is built around",
  "significance": "why this topic matters in the broader field right now",
  "key_terms": ["term 1", "term 2", "term 3", "term 4"]
}}
"""


def run_premise_agent(slide_desc_path: Path, output_path: Path) -> dict:
    """
    Generate premise.json from the full set of slide descriptions.

    Args:
        slide_desc_path: Path to slide_description.json.
        output_path:     Destination for premise.json.

    Returns:
        Parsed premise dictionary.
    """
    slide_descriptions = read_json(slide_desc_path)
    prompt = PROMPT_TEMPLATE.format(
        slide_descriptions=json.dumps(slide_descriptions, indent=2)
    )

    raw = call_claude(
        messages=[{"role": "user", "content": prompt}],
        system=SYSTEM,
        max_tokens=1024,
    )

    premise = parse_json_response(raw)
    write_json(output_path, premise)
    return premise
