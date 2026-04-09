"""
lecture_agents/utils.py
-----------------------
Shared helpers: OpenAI API client, JSON I/O, image encoding.

The pipeline uses gpt-4o-mini (cheapest OpenAI vision model) for all agent calls.
Set your key with:  export OPENAI_API_KEY="sk-proj-..."
"""

import base64
import json
import os
from pathlib import Path
from typing import Union, Dict, List, Any

from openai import OpenAI

# ── Model ─────────────────────────────────────────────────────────────────────
# gpt-4o-mini is the most cost-efficient OpenAI model with vision support —
# fewest limits, lowest cost, still fully capable of image + JSON generation.
MODEL = "gpt-4o-mini"


# ── API client ────────────────────────────────────────────────────────────────
def get_client() -> OpenAI:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "OPENAI_API_KEY is not set.\n"
            "Run: export OPENAI_API_KEY='sk-proj-...'"
        )
    return OpenAI(api_key=api_key)


# ── Core call ─────────────────────────────────────────────────────────────────
def call_model(
    messages: List[Dict],
    system: Union[str, None] = None,
    max_tokens: int = 2048,
) -> str:
    """
    Send messages to GPT-4o-mini and return the text response.

    OpenAI uses a 'system' message at the start of the messages list
    (unlike Anthropic which uses a separate system= kwarg).
    """
    client = get_client()

    full_messages: List[Dict] = []
    if system:
        full_messages.append({"role": "system", "content": system})
    full_messages.extend(messages)

    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=max_tokens,
        messages=full_messages,
    )
    return response.choices[0].message.content


# Keep the old name as an alias so every agent file "just works"
call_claude = call_model


# ── JSON helpers ──────────────────────────────────────────────────────────────
def read_json(path: Path) -> Union[Dict, List]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: Union[Dict, List]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def parse_json_response(raw: str) -> Union[Dict, List]:
    """
    Parse JSON from a model response, stripping markdown code fences if present.
    Falls back to wrapping the raw text if JSON parsing fails.
    """
    text = raw.strip()
    if text.startswith("```"):
        # remove opening fence
        text = text.split("```", 1)[1]
        # remove optional language tag
        if text.startswith("json"):
            text = text[4:]
        # remove closing fence
        if "```" in text:
            text = text.rsplit("```", 1)[0]
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        return {"raw_response": raw}


# ── Image helpers ─────────────────────────────────────────────────────────────
def encode_image(image_path: Path) -> str:
    """Base64-encode a PNG file for the OpenAI vision API."""
    with open(image_path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")


def image_block(image_path: Path) -> Dict:
    """
    Build an OpenAI content block for a PNG image.
    Used inside the `content` list of a user message.

    OpenAI format:
      {"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}
    """
    b64 = encode_image(image_path)
    return {
        "type": "image_url",
        "image_url": {
            "url": f"data:image/png;base64,{b64}",
        },
    }


def text_block(text: str) -> Dict:
    """Build a plain text content block."""
    return {"type": "text", "text": text}
