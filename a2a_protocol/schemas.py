"""Core Pydantic schemas for Meeting Steward A2A protocol."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Utterance(BaseModel):
    """A single utterance from the transcript with speaker and timing."""
    
    start: float = Field(description="Start time in seconds")
    end: float = Field(description="End time in seconds")
    speaker: str = Field(description="Speaker label (e.g., SPEAKER_00)")
    text: str = Field(description="Transcribed text")


class ExecutiveSummary(BaseModel):
    """Executive summary of the meeting."""
    
    bullets: list[str] = Field(
        default_factory=list,
        description="List of summary bullet points"
    )


class KeyDecision(BaseModel):
    """A key decision made during the meeting."""
    
    id: UUID = Field(default_factory=uuid4)
    description: str = Field(description="What was decided")
    owner: Optional[str] = Field(None, description="Person responsible")
    timestamp: Optional[str] = Field(None, description="When it was decided")
    rationale: Optional[str] = Field(None, description="Why this decision was made")


class ActionItemStatus(str, Enum):
    """Status of an action item."""
    
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"
    CANCELLED = "CANCELLED"


class ActionItemPriority(str, Enum):
    """Priority level of an action item."""
    
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class ActionItem(BaseModel):
    """An action item extracted from the meeting."""
    
    id: UUID = Field(default_factory=uuid4)
    description: str = Field(description="What needs to be done")
    owner: Optional[str] = Field(None, description="Person assigned to this task")
    due_date: Optional[str] = Field(None, description="When it's due (flexible format)")
    priority: ActionItemPriority = Field(
        default=ActionItemPriority.MEDIUM,
        description="Priority level"
    )
    status: ActionItemStatus = Field(
        default=ActionItemStatus.TODO,
        description="Current status"
    )


class AgentMessage(BaseModel):
    """Message exchanged between agents in the A2A protocol."""
    
    id: UUID = Field(default_factory=uuid4)
    from_agent: str = Field(description="Sending agent role")
    to_agent: str = Field(description="Receiving agent role")
    content: str = Field(description="Human-readable message content")
    payload: Optional[dict] = Field(
        None,
        description="Structured payload data"
    )
    timestamp: datetime = Field(default_factory=datetime.now)


class MeetingState(BaseModel):
    """Central state object for the entire meeting processing pipeline."""
    
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)
    
    # Input
    input_type: str = Field(description="'audio' or 'text'")
    audio_path: Optional[str] = Field(None, description="Path to audio file if input is audio")
    
    # Transcript
    transcript_raw: str = Field(default="", description="Full raw transcript text")
    segments: list[Utterance] = Field(
        default_factory=list,
        description="Diarized utterances with speaker labels"
    )
    
    # Analysis Results
    summary: Optional[ExecutiveSummary] = None
    decisions: list[KeyDecision] = Field(default_factory=list)
    action_items: list[ActionItem] = Field(default_factory=list)
    
    # Metadata
    processing_time_seconds: Optional[float] = None
    model_used: Optional[str] = None
    error: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v),
        }
