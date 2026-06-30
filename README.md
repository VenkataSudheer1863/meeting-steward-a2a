# Meeting Steward A2A 🎙️

**Intelligent, fully local multi-agent meeting transcription and analysis system**

Meeting Steward A2A is a comprehensive solution for processing meeting recordings and transcripts using a multi-agent architecture. It leverages local AI models (Whisper, pyannote.audio, Ollama) to transcribe audio, perform speaker diarization, and extract insights including executive summaries, key decisions, and action items—all without relying on external APIs.

## ✨ Features

- **🎧 Local Audio Processing**: Transcribe meetings using faster-whisper with no external API calls
- **👥 Speaker Diarization**: Identify and label speakers using pyannote.audio
- **🤖 Multi-Agent Architecture**: LangGraph-powered A2A protocol with specialized agents:
  - **TRANSCRIBER**: Audio → Text with speaker labels
  - **SUMMARIZER**: Executive summary generation
  - **DECISION_EXTRACTOR**: Key decisions identification
  - **ACTION_ITEM_AGENT**: Task extraction with owners and due dates
- **💾 Local Persistence**: SQLite database for meeting history
- **🎨 Streamlit UI**: Beautiful, intuitive interface for audio/text input and results visualization
- **🔧 CLI Tools**: Command-line utilities for batch processing
- **🔒 Privacy-First**: 100% local processing, no data sent to cloud services

## 🏗️ Architecture

```mermaid
graph LR
    A[Audio/Text Input] --> B{Input Type?}
    B -->|Audio| C[TRANSCRIBER]
    B -->|Text| D[SUMMARIZER]
    C --> D
    D --> E[DECISION_EXTRACTOR]
    E --> F[ACTION_ITEM_AGENT]
    F --> G[Results + DB Storage]
```

## 📋 Prerequisites

### Required Software

1. **Python 3.10+**
2. **Ollama** - Local LLM inference server
   - Download from: https://ollama.ai
   - Install and ensure it's running: `ollama serve`
   - Verify: `curl http://localhost:11434/api/tags`

3. **FFmpeg** - Audio processing (required by pydub)
   - Windows: `choco install ffmpeg` or download from https://ffmpeg.org
   - Linux: `sudo apt install ffmpeg`
   - macOS: `brew install ffmpeg`

### Optional (for Diarization)

4. **HuggingFace Token** - For pyannote.audio speaker diarization
   - Create account at https://huggingface.co
   - Accept terms at https://huggingface.co/pyannote/speaker-diarization
   - Generate token at https://huggingface.co/settings/tokens
   - Add to `.env` as `HF_TOKEN=your_token_here`
   - *Note: Diarization will fall back to generic speaker labels without this*

## 🚀 Installation

### 1. Clone or Create Project Directory

```bash
cd c:/Users/sudheer.pv/Documents/Project/demos/meeting-steward-a2a
```

### 2. Create Virtual Environment

```powershell
python -m venv venv
.\\venv\\Scripts\\Activate
```

### 3. Install Dependencies

```powershell
pip install -e .
```

This will install:
- Audio processing: faster-whisper, pyannote.audio, pydub
- LLM & Agents: langgraph, langchain, langchain-community
- Data: pydantic, sqlalchemy, python-dotenv
- UI: streamlit
- Testing: pytest

### 4. Configure Environment

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` with your settings:

```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.2
HF_TOKEN=your_huggingface_token_here  # Optional for diarization
DB_PATH=data/db.sqlite3
WHISPER_MODEL=base  # Options: tiny, base, small, medium, large-v2, large-v3
```

### 5. Pull Ollama Model

```powershell
ollama pull llama3.2
```

Or use a different model:
```powershell
ollama pull mistral
# Then update OLLAMA_MODEL in .env
```

## 🎯 Usage

### Streamlit UI (Recommended)

Launch the web interface:

```powershell
streamlit run ui/streamlit_app.py
```

Then:
1. Choose **Audio Upload** or **Text Input**
2. Upload a meeting recording (.wav, .mp3, .m4a) or paste transcript
3. Click **Run Meeting Steward**
4. View results: Summary, Decisions, Action Items, Agent Log, Transcript

### CLI Tools

#### Transcribe Audio

```powershell
python scripts/transcribe_audio.py path/to/meeting.mp3
```

Outputs JSON with transcript and speaker-labeled utterances.

#### Analyze Text Transcript

```powershell
python scripts/run_text_meeting.py path/to/transcript.txt
```

Runs full analysis pipeline and displays results in console.

### Python API

```python
from services import run_flow_from_audio, run_flow_from_text

# Process audio
meeting_state, messages = run_flow_from_audio(
    "meeting.mp3",
    model="llama3.2",
    temperature=0.7
)

print(meeting_state.summary.bullets)
print(meeting_state.decisions)
print(meeting_state.action_items)

# Process text
meeting_state, messages = run_flow_from_text(
    "Meeting transcript here...",
    model="llama3.2"
)
```

## 🧪 Testing

Run the test suite:

```powershell
pytest tests/ -v
```

Tests cover:
- Schema validation
- Audio processing (with mocks)
- Agent logic
- Pipeline integration
- Database operations

## 📁 Project Structure

```
meeting-steward-a2a/
├── app_config/         # Configuration management
├── a2a_protocol/       # Agent schemas, roles, routing
├── llm_providers/      # Ollama client and prompts
├── agents/
│   ├── steward/        # LangGraph orchestration
│   ├── transcriber/    # Audio processing
│   ├── summarizer/     # Summary generation
│   ├── decision_extractor/
│   └── action_item_agent/
├── services/           # Pipeline & storage
├── ui/                 # Streamlit app
├── scripts/            # CLI utilities
├── tests/              # Unit & integration tests
├── data/
│   ├── uploads/        # Audio file uploads
│   └── db.sqlite3      # Meeting database
├── pyproject.toml
├── .env
└── README.md
```

## 🛠️ Configuration Options

### Whisper Models

| Model | Size | Speed | Accuracy |
|-------|------|-------|----------|
| `tiny` | 39M | Fastest | Low |
| `base` | 74M | Fast | Good |
| `small` | 244M | Medium | Better |
| `medium` | 769M | Slow | High |
| `large-v3` | 1550M | Slowest | Best |

Set in `.env`: `WHISPER_MODEL=base`

### Ollama Models

Popular models:
- `llama3.2` (3B) - Fast, good quality
- `mistral` (7B) - Better accuracy, slower
- `llama3.2:1b` - Fastest, lower quality

### Temperature

- `0.0` - Deterministic, focused
- `0.7` - Balanced (default)
- `1.0` - Creative, varied

## 🔧 Troubleshooting

### Ollama Not Running

```powershell
# Check if Ollama is running
curl http://localhost:11434/api/tags

# If not, start it
ollama serve
```

### Model Not Found

```powershell
# List available models
ollama list

# Pull missing model
ollama pull llama3.2
```

### Diarization Not Working

1. Verify HF token in `.env`
2. Accept model terms: https://huggingface.co/pyannote/speaker-diarization
3. System will fall back to generic speaker labels without token

### Audio Format Errors

Ensure FFmpeg is installed:
```powershell
ffmpeg -version
```

### Slow Processing

- Use smaller Whisper model (`tiny` or `base`)
- Use smaller Ollama model (`llama3.2:1b`)
- Consider GPU acceleration (change `device="cpu"` to `device="cuda"` in `transcriber/tools.py`)

## 📊 Performance

Typical processing times (on CPU):

| Input | Duration | Processing Time |
|-------|----------|-----------------|
| Audio (10 min) | - | 2-5 min |
| Text (5000 chars) | - | 30-60 sec |

*Times vary based on hardware and model selection*

## 🗺️ Roadmap

- [ ] GPU acceleration support
- [ ] Additional LLM providers (llama.cpp, vLLM)
- [ ] Semantic search across meetings
- [ ] Export to various formats (PDF, DOCX, MD)
- [ ] Real-time streaming transcription
- [ ] Multi-language support

## 📄 License

This project is provided as-is for educational and personal use.

## 🙏 Acknowledgments

Built with:
- [faster-whisper](https://github.com/guillaumekln/faster-whisper) - Fast Whisper inference
- [pyannote.audio](https://github.com/pyannote/pyannote-audio) - Speaker diarization
- [Ollama](https://ollama.ai) - Local LLM inference
- [LangGraph](https://github.com/langchain-ai/langgraph) - Agent orchestration
- [Streamlit](https://streamlit.io) - Web UI framework

## 📞 Support

For issues or questions, please check:
1. This README's troubleshooting section
2. Project issues/discussions (if applicable)
3. Component documentation links above

---

**Made with ❤️ for privacy-conscious meeting analysis**
