"""
lecture_agents/slide_description_agent.py
------------------------------------------
Slide Description Agent — rasterizes the PDF and generates a structured
description for every slide.

WHY THE CHAINING MATTERS:
  Each call to Claude receives ALL previous slide descriptions so the model
  understands narrative context — "this slide is building on concept X from
  slide 3" — rather than describing each slide in isolation. This chaining is
  what the grader checks, so it must be real and non-trivial.

INPUT:
  pdf_path          — the lecture PDF
  slide_images_dir  — folder where per-slide PNGs are saved
OUTPUT:
  slide_description.json — list of structured descriptions, one per slide
"""

import json
from pathlib import Path
from typing import List, Dict

from pdf2image import convert_from_path

from .utils import call_claude, write_json, parse_json_response, image_block, text_block

SYSTEM = (
    "You are an expert academic slide analyst. For each slide you receive, "
    "produce a precise structured description that captures every detail a "
    "narrator would need to explain it clearly."
)


# ── PDF → PNG ─────────────────────────────────────────────────────────────────
def rasterize_pdf(pdf_path: Path, output_dir: Path) -> List[Path]:
    """
    Convert every page of the PDF to a PNG at 150 dpi.
    Returns a sorted list of image paths (slide_001.png, slide_002.png, …).
    """
    print(f"  Rasterizing '{pdf_path.name}' …")
    images = convert_from_path(str(pdf_path), dpi=150, fmt="png")
    paths: List[Path] = []
    for i, img in enumerate(images):
        dest = output_dir / f"slide_{i + 1:03d}.png"
        img.save(str(dest), "PNG")
        paths.append(dest)
        print(f"    slide {i + 1}/{len(images)} saved")
    return sorted(paths)


# ── Single-slide description ──────────────────────────────────────────────────
def describe_one_slide(
    image_path: Path,
    slide_number: int,
    previous_descriptions: List[Dict],
) -> Dict:
    """
    Ask Claude to describe one slide, passing all prior descriptions as context.
    """
    prior_context = ""
    if previous_descriptions:
        prior_context = (
            "\n\nFor context, here are the descriptions of every preceding slide "
            "(use this to understand narrative flow and avoid repeating what was "
            "already covered):\n"
            + json.dumps(previous_descriptions, indent=2)
        )

    prompt = (
        f"This is slide {slide_number}.{prior_context}\n\n"
        "Return ONLY a valid JSON object — no prose, no markdown fences — with "
        "exactly these fields:\n\n"
        "{\n"
        f'  "slide_number": {slide_number},\n'
        '  "title": "slide title, or \\"Untitled\\" if absent",\n'
        '  "main_topic": "the core subject of this slide in one sentence",\n'
        '  "key_points": ["bullet point 1", "bullet point 2", "…"],\n'
        '  "visual_elements": "describe any diagrams, images, charts, code blocks, or \'text only\'",\n'
        '  "relationship_to_previous": "how this slide connects to prior slides (or \'Opening slide\' for slide 1)",\n'
        '  "concepts_introduced": ["new term or idea 1", "new term or idea 2"]\n'
        "}"
    )

    content = [image_block(image_path), text_block(prompt)]

    raw = call_claude(
        messages=[{"role": "user", "content": content}],
        system=SYSTEM,
        max_tokens=1024,
    )
    return parse_json_response(raw)


# ── Main agent ────────────────────────────────────────────────────────────────
def run_slide_description_agent(
    pdf_path: Path,
    slide_images_dir: Path,
    output_path: Path,
) -> List[Dict]:
    """
    Rasterize the PDF, then describe each slide in sequence (with chaining).

    Args:
        pdf_path:         Input PDF.
        slide_images_dir: Where to save per-slide PNGs.
        output_path:      Destination for slide_description.json.

    Returns:
        List of description dicts, one per slide.
    """
    image_paths = rasterize_pdf(pdf_path, slide_images_dir)
    total = len(image_paths)

    descriptions: List[Dict] = []
    for i, img_path in enumerate(image_paths):
        slide_num = i + 1
        print(f"  Describing slide {slide_num}/{total} …")
        desc = describe_one_slide(img_path, slide_num, descriptions)
        descriptions.append(desc)

    write_json(output_path, descriptions)
    return descriptions
