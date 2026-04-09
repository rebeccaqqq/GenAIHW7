# Agentic Video Lecture Pipeline

Turns a PDF slide deck into a fully narrated `.mp4` video using a chain of AI agents.

```
PDF  →  slide images  →  descriptions  →  premise  →  arc  →  narrations  →  audio  →  video
```

---

## Prerequisites

### 1. Python 3.11+
### 2. ffmpeg & ffprobe
```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html and add to PATH
```

### 3. Poppler (required by pdf2image)
```bash
# macOS
brew install poppler

# Ubuntu / Debian
sudo apt install poppler-utils

# Windows
# Download from https://github.com/oschwartz10612/poppler-windows/releases
# and add the bin/ folder to PATH
```

---

## Setup

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd <your-repo>

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Set your OpenAI API key
export OPENAI_API_KEY="sk-proj-..."   # Windows: set OPENAI_API_KEY=sk-proj-...
```

---

## Files you need to provide

| File | Description |
|------|-------------|
| `Lecture_17_AI_screenplays.pdf` | The lecture slide deck (place in repo root) |
| `transcript.txt` | Lecture 11 Section 2 captions (plain text; download from course site) |

---

## Running the pipeline

```bash
python run_lecture_pipeline.py \
    --pdf Lecture_17_AI_screenplays.pdf \
    --transcript transcript.txt
```

The pipeline runs all 7 stages automatically and prints progress for each one.

**Options**

| Flag | Description |
|------|-------------|
| `--pdf PATH` | Path to the lecture PDF (required) |
| `--transcript PATH` | Path to captions file (default: `transcript.txt`) |
| `--skip-style` | Skip style agent if `style.json` already exists |

---

## Output structure

```
your-repo/
├── style.json                          ← generated once at repo root
├── projects/
│   └── project_YYYYMMDD_HHMMSS/
│       ├── premise.json
│       ├── arc.json
│       ├── slide_description.json
│       ├── slide_description_narration.json
│       ├── slide_images/               ← .gitignored (large PNGs)
│       ├── audio/                      ← .gitignored (MP3s)
│       ├── _segments/                  ← .gitignored (temp clips)
│       └── Lecture_17_AI_screenplays.mp4   ← .gitignored (final video)
```

---

## Pipeline stages explained

| Step | Agent | Input → Output |
|------|-------|----------------|
| 1 | Style Agent | `transcript.txt` → `style.json` |
| 2 | Slide Description Agent | PDF images + prior descriptions → `slide_description.json` |
| 3 | Premise Agent | `slide_description.json` → `premise.json` |
| 4 | Arc Agent | `premise.json` + `slide_description.json` → `arc.json` |
| 5 | Narration Agent | slide images + all JSON + prior narrations → `slide_description_narration.json` |
| 6 | Audio Step | narration strings → `audio/slide_NNN.mp3` (via edge-tts, free) |
| 7 | Video Assembly | PNGs + MP3s → `<pdf_stem>.mp4` (via ffmpeg) |

**Model used:** `gpt-4o-mini` — the most cost-efficient OpenAI model with vision support.
**TTS:** `edge-tts` (Microsoft Edge neural voices — completely free, no API key needed).

---

## Troubleshooting

**`OPENAI_API_KEY is not set`** — run `export OPENAI_API_KEY="sk-proj-..."` before the pipeline.

**`pdf2image` / poppler errors** — make sure poppler is installed and on your PATH.

**`ffmpeg not found`** — install ffmpeg and ensure it is accessible from your terminal.

**`edge-tts` not working** — try `pip install --upgrade edge-tts` or fall back by uninstalling it (gTTS will be used automatically).
