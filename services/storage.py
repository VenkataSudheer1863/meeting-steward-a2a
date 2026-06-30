"""SQLAlchemy storage layer for meetings."""

import json
import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import Column, DateTime, ForeignKey, String, Text, create_engine
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, relationship, sessionmaker

from a2a_protocol import MeetingState
from app_config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()


class MeetingModel(Base):
    """Database model for meetings."""
    
    __tablename__ = "meetings"
    
    id = Column(String, primary_key=True)
    created_at = Column(DateTime, default=datetime.now)
    input_type = Column(String)
    transcript_raw = Column(Text)
    summary_json = Column(SQLiteJSON)
    processing_time_seconds = Column(String)
    model_used = Column(String)
    error = Column(Text, nullable=True)
    
    # Relationships
    decisions = relationship("DecisionModel", back_populates="meeting", cascade="all, delete-orphan")
    action_items = relationship("ActionItemModel", back_populates="meeting", cascade="all, delete-orphan")
    segments = relationship("SegmentModel", back_populates="meeting", cascade="all, delete-orphan")


class DecisionModel(Base):
    """Database model for decisions."""
    
    __tablename__ = "decisions"
    
    id = Column(String, primary_key=True)
    meeting_id = Column(String, ForeignKey("meetings.id"))
    data_json = Column(SQLiteJSON)
    
    meeting = relationship("MeetingModel", back_populates="decisions")


class ActionItemModel(Base):
    """Database model for action items."""
    
    __tablename__ = "action_items"
    
    id = Column(String, primary_key=True)
    meeting_id = Column(String, ForeignKey("meetings.id"))
    data_json = Column(SQLiteJSON)
    
    meeting = relationship("MeetingModel", back_populates="action_items")


class SegmentModel(Base):
    """Database model for transcript segments."""
    
    __tablename__ = "segments"
    
    id = Column(String, primary_key=True)
    meeting_id = Column(String, ForeignKey("meetings.id"))
    start = Column(String)
    end = Column(String)
    speaker = Column(String)
    text = Column(Text)
    
    meeting = relationship("MeetingModel", back_populates="segments")


# Create engine and session
engine = create_engine(settings.db_url, echo=False)
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)


def save_meeting(meeting_state: MeetingState) -> str:
    """
    Save a meeting to the database.
    
    Args:
        meeting_state: Meeting state to save
        
    Returns:
        Meeting ID
    """
    logger.info(f"Saving meeting {meeting_state.id}")
    
    session = SessionLocal()
    try:
        # Create meeting record
        meeting = MeetingModel(
            id=str(meeting_state.id),
            created_at=meeting_state.created_at,
            input_type=meeting_state.input_type,
            transcript_raw=meeting_state.transcript_raw,
            summary_json=meeting_state.summary.model_dump(mode='json') if meeting_state.summary else None,
            processing_time_seconds=str(meeting_state.processing_time_seconds) if meeting_state.processing_time_seconds else None,
            model_used=meeting_state.model_used,
            error=meeting_state.error
        )
        session.add(meeting)
        
        # Save decisions
        for decision in meeting_state.decisions:
            decision_record = DecisionModel(
                id=str(decision.id),
                meeting_id=str(meeting_state.id),
                data_json=decision.model_dump(mode='json')  # Converts UUIDs and enums to JSON-serializable types
            )
            session.add(decision_record)
        
        # Save action items
        for item in meeting_state.action_items:
            item_record = ActionItemModel(
                id=str(item.id),
                meeting_id=str(meeting_state.id),
                data_json=item.model_dump(mode='json')  # Converts UUIDs and enums to JSON-serializable types
            )
            session.add(item_record)
        
        # Save segments
        for idx, segment in enumerate(meeting_state.segments):
            segment_record = SegmentModel(
                id=f"{meeting_state.id}_seg_{idx}",
                meeting_id=str(meeting_state.id),
                start=str(segment.start),
                end=str(segment.end),
                speaker=segment.speaker,
                text=segment.text
            )
            session.add(segment_record)
        
        session.commit()
        logger.info(f"Meeting {meeting_state.id} saved successfully")
        return str(meeting_state.id)
        
    except Exception as e:
        logger.error(f"Error saving meeting: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def list_meetings(limit: int = 50) -> List[dict]:
    """
    List all meetings.
    
    Args:
        limit: Maximum number of meetings to return
        
    Returns:
        List of meeting summaries
    """
    session = SessionLocal()
    try:
        meetings = session.query(MeetingModel).order_by(
            MeetingModel.created_at.desc()
        ).limit(limit).all()
        
        return [
            {
                "id": m.id,
                "created_at": m.created_at.isoformat(),
                "input_type": m.input_type,
                "decision_count": len(m.decisions),
                "action_item_count": len(m.action_items),
                "has_error": m.error is not None
            }
            for m in meetings
        ]
    finally:
        session.close()


def get_meeting(meeting_id: str) -> Optional[dict]:
    """
    Get a specific meeting with all data.
    
    Args:
        meeting_id: Meeting ID
        
    Returns:
        Meeting data dict or None
    """
    session = SessionLocal()
    try:
        meeting = session.query(MeetingModel).filter(
            MeetingModel.id == meeting_id
        ).first()
        
        if not meeting:
            return None
        
        return {
            "id": meeting.id,
            "created_at": meeting.created_at.isoformat(),
            "input_type": meeting.input_type,
            "transcript_raw": meeting.transcript_raw,
            "summary": meeting.summary_json,
            "decisions": [d.data_json for d in meeting.decisions],
            "action_items": [a.data_json for a in meeting.action_items],
            "segments": [
                {
                    "start": float(s.start),
                    "end": float(s.end),
                    "speaker": s.speaker,
                    "text": s.text
                }
                for s in sorted(meeting.segments, key=lambda x: float(x.start))
            ],
            "processing_time_seconds": meeting.processing_time_seconds,
            "model_used": meeting.model_used,
            "error": meeting.error
        }
    finally:
        session.close()
