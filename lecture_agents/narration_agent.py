"""
lecture_agents/narration_agent.py
-----------------------------------
Narration Agent — generates a spoken-word narration script for every slide.

WHY THIS IS THE MOST COMPLEX AGENT:
  This agent has the richest context window of any step in the pipeline.
  For each slide it receives:
    • The slide image (vision)       — what is on screen right now
    • style.json                     — how this professor speaks
    • premise.json                   — the big-picture purpose of the lecture
    • arc.json                       — where we are in the narrative journey
    • slide_description.json         — factual content of every slide
    • All prior narrations           — so this slide flows naturally from the last

  The title-slide narration is special: the narrator introduces themselves
  by name and gives a warm overview of the lecture topic.

INPUT:
  slide_images_dir, style.json, premise.json, arc.json,
  slide_description.json, and accumulated prior narrations (in memory).

OUTPUT:
  slide_description_narration.json — list of {slide_number, slide_description, narration}
"""

import json
from pathlib import Path
from typing import List, Dict

from .utils import (
    call_claude,
    write_json,
    read_json,
    parse_json_response,
    image_block,
    text_block,
)

SYSTEM = (
    "You are a professional lecture narrator. You write natural, spoken-word "
    "narration scripts that precisely match a given instructor's speaking style. "
    "Your narration is warm, clear, and guides the audience through ideas "
    "without ever sounding like you are reading bullet points aloud."
)


def _build_narration_prompt(
    slide_number: int,
    total_slides: int,
    style: Dict,
    premise: Dict,
    arc: Dict,
    all_descriptions: List[Dict],
    previous_narrations: List[Dict],
    is_title_slide: bool,
) -> str:
    """Construct the text portion of the narration prompt for one slide."""

    prior_block = ""
    if previous_narrations:
        prior_block = (
            "\n\n--- PRIOR SLIDE NARRATIONS (for continuity) ---\n"
            + json.dumps(previous_narrations, indent=2)
        )

    title_instruction = ""
    if is_title_slide:
        title_instruction = (
            "\n\n*** TITLE SLIDE SPECIAL RULE ***\n"
            "This is the opening title slide. The narration MUST begin with "
            "the speaker introducing themselves as the course instructor "
            "(e.g. 'Hi everyone, I'm [Instructor Name] and welcome to…'), "
            "then give a concise, engaging preview of what the lecture will cover."
        )

    return f"""\
Write the spoken narration for slide {slide_number} of {total_slides}.

--- SPEAKING STYLE ---
{json.dumps(style, indent=2)}

--- LECTURE PREMISE ---
{json.dumps(premise, indent=2)}

--- NARRATIVE ARC ---
{json.dumps(arc, indent=2)}

--- ALL SLIDE DESCRIPTIONS ---
{json.dumps(all_descriptions, indent=2)}{prior_block}{title_instruction}

RULES:
• Write in natural spoken English exactly as a professor would say it aloud.
• Match the tone, pacing, fillers, and characteristic phrases in the style profile.
• 3–6 sentences for a typical slide; longer is fine for dense or pivotal slides.
• Flow naturally FROM the prior narration — use bridging phrases where appropriate.
• Do NOT read bullet points verbatim; synthesise and explain.
• Do NOT include stage directions, parentheticals, or slide numbers.
• Output ONLY the narration text — no labels, no JSON, no extra commentary."""


def _narrate_one_slide(
    image_path: Path,
    slide_number: int,
    total_slides: int,
    style: Dict,
    premise: Dict,
    arc: Dict,
    all_descriptions: List[Dict],
    previous_narrations: List[Dict],
) -> str:
    """Call Claude with full context and return the narration string for one slide."""
    is_title = slide_number == 1

    prompt_text = _build_narration_prompt(
        slide_number=slide_number,
        total_slides=total_slides,
        style=style,
        premise=premise,
        arc=arc,
        all_descriptions=all_descriptions,
        previous_narrations=previous_narrations,
        is_title_slide=is_title,
    )

    content = [image_block(image_path), text_block(prompt_text)]

    raw = call_claude(
        messages=[{"role": "user", "content": content}],
        system=SYSTEM,
        max_tokens=1024,
    )
    return raw.strip()


def run_narration_agent(
    slide_images_dir: Path,
    style_path: Path,
    premise_path: Path,
    arc_path: Path,
    slide_desc_path: Path,
    output_path: Path,
) -> List[Dict]:
    """
    Generate narrations for every slide in sequence, chaining prior narrations.

    Args:
        slide_images_dir: Folder containing slide_001.png, slide_002.png, …
        style_path:       Path to style.json
        premise_path:     Path to premise.json
        arc_path:         Path to arc.json
        slide_desc_path:  Path to slide_description.json
        output_path:      Destination for slide_description_narration.json

    Returns:
        List of {slide_number, slide_description, narration} dicts.
    """
    style = read_json(style_path)
    premise = read_json(premise_path)
    arc = read_json(arc_path)
    descriptions = read_json(slide_desc_path)

    image_paths = sorted(slide_images_dir.glob("slide_*.png"))
    total = len(image_paths)

    results: List[Dict] = []
    # Only narration text is passed forward (keeps context window manageable)
    previous_narrations: List[Dict] = []

    for i, img_path in enumerate(image_paths):
        slide_num = i + 1
        print(f"  Narrating slide {slide_num}/{total} …")

        narration = _narrate_one_slide(
            image_path=img_path,
            slide_number=slide_num,
            total_slides=total,
            style=style,
            premise=premise,
            arc=arc,
            all_descriptions=descriptions,
            previous_narrations=previous_narrations,
        )

        # Find matching description by slide_number field, fall back to index
        slide_desc = next(
            (d for d in descriptions if d.get("slide_number") == slide_num),
            descriptions[i] if i < len(descriptions) else {},
        )

        entry = {
            "slide_number": slide_num,
            "slide_description": slide_desc,
            "narration": narration,
        }
        results.append(entry)

        # Chain only the narration text forward (not the full entry)
        previous_narrations.append(
            {"slide_number": slide_num, "narration": narration}
        )

    write_json(output_path, results)
    return results
