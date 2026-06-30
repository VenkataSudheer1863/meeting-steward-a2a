# Meeting Steward A2A - System Workflow

## 🎯 Overview

Meeting Steward A2A processes meeting recordings or transcripts through a multi-agent pipeline to extract:
- **Executive Summary** (key points)
- **Key Decisions** (what was decided)
- **Action Items** (tasks with owners and deadlines)

---

## 🔄 Complete Workflow Diagram

```mermaid
flowchart TD
    Start([User Input]) --> InputType{Input Type?}
    
    InputType -->|Audio File| Audio[Upload Audio File]
    InputType -->|Text| Text[Paste Transcript]
    
    Audio --> Transcriber[TRANSCRIBER Agent]
    Transcriber --> Convert[Convert Audio to 16kHz WAV]
    Convert --> Whisper[Transcribe with faster-whisper]
    Whisper --> Diarize[Diarize with pyannote.audio]
    Diarize --> Utterances[Create Utterances with Speaker Labels]
    
    Utterances --> Summarizer
    Text --> Summarizer[SUMMARIZER Agent]
    
    Summarizer --> LLM1[Call Ollama with Transcript]
    LLM1 --> Parse1[Parse JSON Response]
    Parse1 --> Validate1[Validate with Pydantic]
    Validate1 --> Summary[Executive Summary]
    
    Summary --> DecisionExt[DECISION_EXTRACTOR Agent]
    DecisionExt --> LLM2[Call Ollama]
    LLM2 --> Parse2[Parse JSON Array]
    Parse2 --> Validate2[Validate KeyDecisions]
    Validate2 --> Decisions[Key Decisions List]
    
    Decisions --> ActionAgent[ACTION_ITEM_AGENT]
    ActionAgent --> LLM3[Call Ollama]
    LLM3 --> Parse3[Parse JSON Array]
    Parse3 --> Validate3[Validate ActionItems]
    Validate3 --> ActionItems[Action Items List]
    
    ActionItems --> Storage[Save to SQLite]
    Storage --> Display[Display in Streamlit UI]
    
    Display --> End([Results Shown])
```

---

## 📋 Detailed Step-by-Step Workflow

### **Phase 1: Input Handling**

#### Option A: Audio Input
1. **User uploads audio** (.wav, .mp3, .m4a)
2. **File validation** (path exists, format supported)
3. **Create MeetingState** with `input_type="audio"`
4. **Initialize GraphState** for LangGraph

#### Option B: Text Input
1. **User pastes transcript text**
2. **Create MeetingState** with `input_type="text"`
3. **Skip to Phase 3** (no transcription needed)

---

### **Phase 2: Audio Processing** (Audio Input Only)

#### TRANSCRIBER Agent Workflow:

```
┌──────────────────────────────────────────────┐
│  TRANSCRIBER Agent (agents/transcriber/)     │
├──────────────────────────────────────────────┤
│                                              │
│  1. Audio Format Conversion                  │
│     ├─ Input: Any audio format               │
│     ├─ Tool: pydub                           │
│     └─ Output: 16kHz mono WAV                │
│                                              │
│  2. Speech-to-Text Transcription             │
│     ├─ Input: Normalized WAV                 │
│     ├─ Tool: faster-whisper                  │
│     └─ Output: Raw transcript text           │
│                                              │
│  3. Speaker Diarization                      │
│     ├─ Input: Audio + Transcript             │
│     ├─ Tool: pyannote.audio                  │
│     ├─ Fallback: Generic speaker labels      │
│     └─ Output: Utterances with speakers      │
│                                              │
│  4. Update State                             │
│     ├─ MeetingState.transcript_raw           │
│     ├─ MeetingState.segments (Utterances)    │
│     └─ Emit AgentMessage                     │
│                                              │
└──────────────────────────────────────────────┘
```

**Output:** Transcript with speaker labels
```
SPEAKER_00: We need to finalize the Q1 roadmap.
SPEAKER_01: I propose we focus on API integration.
```

---

### **Phase 3: LLM-Based Extraction**

All three extraction agents follow the same pattern:

```
┌─────────────────────────────────────────┐
│  Generic Agent Processing Pattern       │
├─────────────────────────────────────────┤
│                                         │
│  1. Receive State                       │
│     └─ GraphState with transcript       │
│                                         │
│  2. Build Prompt                        │
│     ├─ System prompt (instructions)     │
│     └─ User prompt (transcript)         │
│                                         │
│  3. Call Ollama LLM                     │
│     ├─ HTTP POST to localhost:11434     │
│     ├─ Model: llama3.2 (configurable)   │
│     ├─ Temperature: 0.3 (configurable)  │
│     └─ Timeout: 300 seconds             │
│                                         │
│  4. Parse JSON Response                 │
│     ├─ Extract JSON from response       │
│     ├─ Handle markdown code blocks      │
│     └─ Retry on parse failure (3x)      │
│                                         │
│  5. Validate with Pydantic              │
│     ├─ Check schema compliance          │
│     ├─ Convert types                    │
│     └─ Raise validation errors          │
│                                         │
│  6. Update State                        │
│     ├─ Add results to MeetingState      │
│     ├─ Append AgentMessage              │
│     └─ Return updated GraphState        │
│                                         │
└─────────────────────────────────────────┘
```

#### Agent 1: SUMMARIZER

**Input:** Raw transcript  
**Process:**
1. Send transcript to Ollama with summarization prompt
2. LLM generates JSON: `{"bullets": ["point 1", "point 2", ...]}`
3. Parse and validate as `ExecutiveSummary`
4. Store in `MeetingState.summary`

**Output Example:**
```json
{
  "bullets": [
    "Team decided to prioritize API integration for Q1",
    "OAuth 2.0 chosen for authentication",
    "Mike will lead API development, due end of January",
    "Dashboard UI depends on API completion",
    "Target 200ms response time with load testing"
  ]
}
```

---

#### Agent 2: DECISION_EXTRACTOR

**Input:** Raw transcript  
**Process:**
1. Send transcript to Ollama with decision extraction prompt
2. LLM generates JSON array of decisions
3. Parse and validate each as `KeyDecision`
4. Store in `MeetingState.decisions`

**Output Example:**
```json
[
  {
    "id": "uuid-1",
    "description": "Use OAuth 2.0 for authentication",
    "owner": "Mike",
    "timestamp": null,
    "rationale": "More secure and flexible for future integrations"
  },
  {
    "id": "uuid-2",
    "description": "Prioritize API integration for Q1",
    "owner": null,
    "timestamp": "beginning of meeting",
    "rationale": "Mobile app depends on API"
  }
]
```

---

#### Agent 3: ACTION_ITEM_AGENT

**Input:** Raw transcript  
**Process:**
1. Send transcript to Ollama with action item extraction prompt
2. LLM generates JSON array of action items
3. Parse and validate each as `ActionItem`
4. Store in `MeetingState.action_items`

**Output Example:**
```json
[
  {
    "id": "uuid-1",
    "description": "Complete API integration",
    "owner": "Mike",
    "due_date": "end of January",
    "priority": "HIGH",
    "status": "TODO"
  },
  {
    "id": "uuid-2",
    "description": "Submit test plan",
    "owner": "Tom",
    "due_date": "Thursday",
    "priority": "MEDIUM",
    "status": "TODO"
  }
]
```

---

### **Phase 4: Data Persistence**

#### SQLite Storage Workflow:

```
┌────────────────────────────────────────┐
│  Database Storage (services/storage)   │
├────────────────────────────────────────┤
│                                        │
│  1. Create Meeting Record              │
│     ├─ ID, timestamp, input type       │
│     ├─ Transcript text                 │
│     ├─ Summary JSON                    │
│     └─ Processing metadata             │
│                                        │
│  2. Save Decisions                     │
│     ├─ Loop through decisions list     │
│     ├─ Convert to JSON (mode='json')   │
│     └─ Insert into decisions table     │
│                                        │
│  3. Save Action Items                  │
│     ├─ Loop through action items       │
│     ├─ Convert to JSON (mode='json')   │
│     └─ Insert into action_items table  │
│                                        │
│  4. Save Transcript Segments           │
│     ├─ Loop through utterances         │
│     └─ Insert into segments table      │
│                                        │
│  5. Commit Transaction                 │
│     └─ Rollback on error               │
│                                        │
└────────────────────────────────────────┘
```

**Database Schema:**
```
meetings
├─ id (PK)
├─ created_at
├─ transcript_raw (text)
├─ summary_json (JSON)
└─ relationships to:
    ├─ decisions (1:many)
    ├─ action_items (1:many)
    └─ segments (1:many)
```

---

### **Phase 5: UI Display**

#### Streamlit UI Workflow:

```
┌──────────────────────────────────────────┐
│  Streamlit UI (ui/streamlit_app.py)      │
├──────────────────────────────────────────┤
│                                          │
│  1. Input Section                        │
│     ├─ Radio: Audio Upload vs Text       │
│     ├─ File uploader (audio mode)        │
│     └─ Text area (text mode)             │
│                                          │
│  2. Configuration Sidebar                │
│     ├─ Model selection dropdown          │
│     └─ Temperature slider                │
│                                          │
│  3. Process Button                       │
│     ├─ Validate input                    │
│     ├─ Show progress spinner             │
│     ├─ Call run_flow_from_*              │
│     └─ Store in session_state            │
│                                          │
│  4. Results Display                      │
│     ├─ Executive Summary (bullets)       │
│     ├─ Key Decisions (table)             │
│     ├─ Action Items (table)              │
│     ├─ Agent Log (expandable)            │
│     └─ Transcript (expandable)           │
│                                          │
└──────────────────────────────────────────┘
```

---

## 🔀 LangGraph Orchestration

### Graph Structure:

```
START
  │
  ▼
should_transcribe() ◄─── Conditional entry point
  │
  ├─── Yes (audio) ──► TRANSCRIBER
  │                        │
  └─── No (text) ───────────┴──► SUMMARIZER
                                      │
                                      ▼
                            DECISION_EXTRACTOR
                                      │
                                      ▼
                            ACTION_ITEM_AGENT
                                      │
                                      ▼
                                    END
```

### State Management:

**GraphState** contains:
```python
{
    "meeting_state": MeetingState,      # Core data
    "agent_messages": [AgentMessage],   # Communication log
    "input_type": "audio" | "text",     # Routing flag
    "current_step": str,                # Progress tracking
    "error": str | None                 # Error state
}
```

---

## ⚙️ Configuration Flow

### Environment Variables (.env):
```
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.2
HF_TOKEN=your_token
LLM_TEMPERATURE=0.3
TIMEOUT_SECONDS=300
WHISPER_MODEL=base
```

### Load Order:
1. `.env` file → Environment variables
2. `app_config/settings.py` → Pydantic Settings
3. Agents access via `from app_config import settings`

---

## 📊 Data Flow Summary

```
Audio/Text Input
    ▼
[TRANSCRIBER] (if audio)
    ▼
[SUMMARIZER] → Summary
    ▼
[DECISION_EXTRACTOR] → Decisions
    ▼
[ACTION_ITEM_AGENT] → Action Items
    ▼
[SQLite Storage] → Database
    ▼
[Streamlit UI] → User sees results
```

---

## 🎯 Key Components

| Component | Location | Purpose |
|-----------|----------|---------|
| **Streamlit UI** | `ui/streamlit_app.py` | User interface |
| **Pipeline** | `services/pipeline.py` | Orchestration logic |
| **LangGraph** | `agents/steward/graph.py` | Agent workflow |
| **Transcriber** | `agents/transcriber/` | Audio → Text |
| **Summarizer** | `agents/summarizer/` | Text → Summary |
| **Decision Extractor** | `agents/decision_extractor/` | Text → Decisions |
| **Action Item Agent** | `agents/action_item_agent/` | Text → Tasks |
| **Ollama Client** | `llm_providers/ollama_client.py` | LLM interface |
| **Prompts** | `llm_providers/prompts.py` | Agent instructions |
| **Storage** | `services/storage.py` | Database operations |
| **Schemas** | `a2a_protocol/schemas.py` | Data models |

---

## ⏱️ Typical Processing Times

| Stage | Duration (llama3.2 CPU) |
|-------|-------------------------|
| Audio Processing | 1-3 min |
| Summarizer | 1-2 min |
| Decision Extractor | 1-2 min |
| Action Item Agent | 1-3 min |
| **Total (Audio)** | **4-10 min** |
| **Total (Text)** | **3-7 min** |

---

## 🔄 Error Handling & Retry Logic

Each LLM agent includes:
1. **Max Retries**: 3 attempts (configurable)
2. **Timeout**: 300 seconds per call
3. **Error Propagation**: Errors stored in `MeetingState.error`
4. **Graceful Degradation**: Partial results still saved

---

## 🎓 Usage Examples

### Example 1: Process Audio
```python
from services import run_flow_from_audio

meeting_state, messages = run_flow_from_audio(
    "recording.mp3",
    model="llama3.2",
    temperature=0.3
)
print(f"Found {len(meeting_state.action_items)} action items")
```

### Example 2: Process Text
```python
from services import run_flow_from_text

transcript = "Meeting transcript here..."
meeting_state, messages = run_flow_from_text(
    transcript,
    save_to_db=True
)
print(meeting_state.summary.bullets)
```

---

## 📝 System Flow Chart (Simplified)

```
User Interface (Streamlit)
        ↓
Pipeline Orchestrator
        ↓
LangGraph State Machine
        ↓
    ┌───────┼───────┐
    ▼       ▼       ▼
Transcriber Summarizer Decision
    Agent     Agent    Extractor
              ↓         Agent
          Summary       ↓
                    Decisions
                        ↓
                   Action Item
                      Agent
                        ↓
                   All Results
                        ↓
                SQLite Database
                        ↓
             Display in UI
```

---

**This workflow ensures consistent, reliable processing of meetings with full traceability and error handling at every step!** 🚀
