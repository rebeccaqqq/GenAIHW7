"""
lecture_agents/arc_agent.py
-----------------------------
Arc Agent — reads premise.json + slide_description.json and writes arc.json.

WHY THIS EXISTS:
  A good lecture isn't a flat list of facts — it's a *journey*. The arc agent
  maps out how the lecture's ideas build on each other: the opening hook,
  the conceptual escalation, the worked examples, the synthesis moment, the
  closing payoff. By capturing this structure up front, the narration agent
  can craft transitions like "now that we understand X, let's see why Y
  follows naturally" rather than treating every slide as standalone.

INPUTS:  premise.json + slide_description.json
OUTPUT:  arc.json
"""

import json
from pathlib import Path

from .utils import call_claude, write_json, read_json, parse_json_response

SYSTEM = (
    "You are an expert in educational narrative design and instructional "
    "sequencing. Given a lecture premise and its slide-by-slide content, "
    "map out the dramatic and intellectual arc that carries the audience "
    "from opening to resolution."
)

PROMPT_TEMPLATE = """\
You are given a lecture premise and a complete set of slide descriptions.
Identify the narrative arc — how ideas accumulate, tension builds, and
understanding crystallises across the lecture.

=== PREMISE ===
{premise}

=== SLIDE DESCRIPTIONS ===
{slide_descriptions}
=== END ===

Return ONLY a valid JSON object — no prose, no markdown fences — with
exactly these fields:

{{
  "overall_flow": "one paragraph describing the journey from opening to close",
  "phases": [
    {{
      "name": "phase label, e.g. 'Hook & Context'",
      "slide_range": "e.g. 'slides 1-2'",
      "purpose": "what this phase accomplishes for the audience",
      "key_ideas": ["idea A", "idea B"]
    }}
  ],
  "conceptual_progression": "how complexity or abstraction shifts across the lecture",
  "narrative_tension": "the central problem or open question that propels the lecture",
  "resolution": "how and where the lecture resolves that tension",
  "transitions": "the kinds of moves the lecture makes when shifting between major sections",
  "callback_moments": [
    "slide N revisits concept X from slide M — e.g. 'slide 8 applies the model introduced on slide 3'"
  ]
}}
"""


def run_arc_agent(
    premise_path: Path,
    slide_desc_path: Path,
    output_path: Path,
) -> dict:
    """
    Generate arc.json from premise and slide descriptions.

    Args:
        premise_path:    Path to premise.json.
        slide_desc_path: Path to slide_description.json.
        output_path:     Destination for arc.json.

    Returns:
        Parsed arc dictionary.
    """
    premise = read_json(premise_path)
    slide_descriptions = read_json(slide_desc_path)

    prompt = PROMPT_TEMPLATE.format(
        premise=json.dumps(premise, indent=2),
        slide_descriptions=json.dumps(slide_descriptions, indent=2),
    )

    raw = call_claude(
        messages=[{"role": "user", "content": prompt}],
        system=SYSTEM,
        max_tokens=1500,
    )

    arc = parse_json_response(raw)
    write_json(output_path, arc)
    return arc
