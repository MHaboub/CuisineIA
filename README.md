# 🍳 CuisinierIA — AI-Powered Cooking Assistant

Transform your ingredients into complete cooking tutorial experiences using 100% FREE AI.

CuisinierIA is a full‑stack application that takes a list of ingredients and generates:
- Multiple recipe suggestions
- High‑quality food images
- Cinematic step‑by‑step video tutorials with narration

All services are free: no paid APIs required.

## ✨ Features

### 🤖 AI‑Powered Recipe Generation
- Multiple recipe suggestions from your ingredients
- Considers dietary preferences (vegetarian, low‑carb, etc.)
- Structured output with ingredients, steps, and timing
- Robust fallback system ensures recipes always generate

### 🎨 Image Generation
- Professional food photography using Stable Diffusion
- Enhanced prompts for appetizing visuals
- Multiple model fallbacks for reliability
- Base64 encoding for seamless integration

### 🎬 Video Tutorial Creation
- Automated video generation from recipe steps
- Text‑to‑speech narration (Coqui TTS)
- Ken Burns effects on static images
- Title cards and professional transitions
- Export‑ready MP4 format

### 🔄 Robust Fallback System
Every service implements multiple fallback strategies:
- Primary AI model → Secondary models → Emergency fallbacks
- Graceful degradation keeps functionality even when APIs fail
- Detailed logging for debugging and monitoring

## 🏗️ Architecture

Frontend: React + Vite + TailwindCSS

Backend: FastAPI

AI/Media:
- Text generation: Groq Llama 3.3 70B (primary) → Hugging Face Mistral‑7B (fallback)
- Image generation: Pollinations.AI Stable Diffusion Flux (primary) → Hugging Face Stable Diffusion (fallback)
- Narration: Coqui TTS (offline)
- Video composition: MoviePy (effects, transitions, assembly)

## 🚀 Quick Start

### Prerequisites
- Windows with PowerShell
- Python `>= 3.10`
- Node.js `>= 18`
- FFmpeg installed and available on `PATH` (required by MoviePy)

Install FFmpeg on Windows:
- Via Winget: `winget install --id Gyan.FFmpeg` (or `winget install FFmpeg.FFmpeg`)
- Or download from `https://www.gyan.dev/ffmpeg/builds/` and add `bin` to `PATH`

### 1) Backend (FastAPI)
```
# Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\activate

# Install dependencies
pip install fastapi uvicorn[standard] requests pydantic moviepy Pillow numpy
# Optional: offline TTS
pip install TTS

# Run the server (example module path)
uvicorn app.main:app --reload --port 8000
```

### 2) Frontend (React + Vite)
```
# Initialize if not already created
npm create vite@latest frontend -- --template react
cd frontend
npm install
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p

# Start dev server
npm run dev
```

### 3) Configuration
Create a `.env` file for the backend (same directory as the FastAPI app) and set only the variables you plan to use:
```
GROQ_API_KEY=your_groq_api_key                # optional if Groq is used as primary
HF_TOKEN=your_huggingface_token               # optional for Hugging Face fallbacks
COQUI_TTS_MODEL=tts_models/en/ljspeech/tacotron2  # change to preferred voice/model
VIDEO_FPS=30
VIDEO_WIDTH=1280
VIDEO_HEIGHT=720
```

No secrets are committed to the repository. Keep API keys in local environment only.

## 🔍 How It Works
- You enter ingredients in the UI.
- Backend selects a text model (Groq → HF fallback) to generate multiple structured recipes.
- For each recipe, an image prompt is enhanced and sent to image generation (Pollinations → HF fallback).
- MoviePy assembles a video: title card, per‑step captions, Ken Burns effects, transitions.
- Coqui TTS synthesizes narration; audio is mixed into the final MP4.

## 🧩 API Overview

Base URL: `http://localhost:8000`

- `POST /api/recipes/generate`
  - Body: `{ "ingredients": ["tomato", "basil", "garlic"], "preferences": { "vegetarian": true } }`
  - Returns: structured recipes array with steps and timing

- `POST /api/images/generate`
  - Body: `{ "prompt": "Italian tomato basil pasta, plated, studio lighting" }`
  - Returns: `{ "image_base64": "..." }`

- `POST /api/videos/generate`
  - Body: `{ "recipe": { /* structured recipe */ }, "voice": "en" }`
  - Returns: `{ "video_path": "path_to_output.mp4" }`

## 📦 Usage Examples

Generate recipes:
```
curl -X POST http://localhost:8000/api/recipes/generate \
  -H "Content-Type: application/json" \
  -d "{ \"ingredients\": [\"tomato\", \"basil\", \"garlic\"] }"
```

Generate image:
```
curl -X POST http://localhost:8000/api/images/generate \
  -H "Content-Type: application/json" \
  -d "{ \"prompt\": \"Italian tomato basil pasta, plated, studio lighting\" }"
```

Generate video:
```
curl -X POST http://localhost:8000/api/videos/generate \
  -H "Content-Type: application/json" \
  -d "{ \"recipe\": { /* steps */ }, \"voice\": \"en\" }"
```

## 🛠️ Troubleshooting
- FFmpeg not found: ensure FFmpeg is installed and on `PATH`.
- TTS model download slow/fails: pre‑download models or choose a smaller model name.
- Image generation timeouts: switch to fallback provider or reduce resolution.
- GPU errors: Stable Diffusion providers run remotely; local GPU is not required.
- Long video generation: reduce `VIDEO_WIDTH/HEIGHT` or `VIDEO_FPS` in `.env`.

## ⚡ Performance Tips
- Cache prompts and results to avoid repeated generation.
- Prefer smaller TTS models for faster synthesis.
- Batch image requests when generating multiple recipes.
- Limit video duration by trimming narration pauses.

## 🤝 Contributing
- Fork the repo, create a feature branch, open a PR.
- Follow existing patterns and avoid committing secrets.

## 📄 License
MIT

---

## ✅ Improvements In This Update
- Fixed typos and unified wording across sections.
- Clarified the tech stack and fallback strategy (Groq → HF; Pollinations → HF).
- Added Windows‑friendly Quick Start for backend and frontend.
- Documented environment variables with safe, optional usage.
- Added API overview with example requests.
- Added troubleshooting and performance guidance.

If you want deeper technical docs, we can add `DETAILED_DOCUMENTATION.md` next. Let me know if you prefer that and share any exact module paths (e.g., `app.main:app`) and current package lists so I can tailor commands precisely.
