# Meeting Steward A2A — Setup & Run Guide

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.11+ | Required for `str \| None` syntax |
| ffmpeg | Latest | Required by faster-whisper for audio decoding |
| HuggingFace account | — | Required for pyannote speaker diarization |
| Groq API key | — | Free at https://console.groq.com |

## 1. Install Dependencies

```bash
cd "1.AI_Services_meeting-steward-a2a"
pip install -r requirements.txt
```

> **Note:** `pyannote.audio` requires accepting the HuggingFace model license at  
> `pyannote/speaker-diarization-3.1` before it will download.

## 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and fill in:

```env
GROQ_API_KEY=gsk_...          # Your Groq API key
GROQ_MODEL=llama-3.3-70b-versatile
HUGGINGFACE_TOKEN=hf_...      # Required for speaker diarization
WHISPER_MODEL=base             # or: tiny, small, medium, large-v2
LLM_TEMPERATURE=0.3
```

## 3. Initialize the Database

```bash
python -c "from services.storage import init_db; init_db()"
```

## 4. Run the Application

**Streamlit UI (recommended):**
```bash
streamlit run ui/streamlit_app.py
```

**API server only:**
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The UI opens at `http://localhost:8501`.

## 5. Usage

1. Upload an `.mp3`/`.wav`/`.m4a` file **or** paste a transcript directly
2. Click **Process Meeting**
3. Agents run in sequence: transcribe → summarise → extract decisions → extract action items
4. Download the structured output as JSON or view in the UI

## 6. Troubleshooting

| Problem | Fix |
|---|---|
| `GroqAuthenticationError` | Check `GROQ_API_KEY` in `.env` |
| `pyannote model not found` | Accept license on HuggingFace; set `HUGGINGFACE_TOKEN` |
| `ffmpeg not found` | Install ffmpeg: `winget install ffmpeg` or `brew install ffmpeg` |
| `AttributeError: settings has no attribute ollama_*` | Pull latest code — migration is complete |
