"""Pipeline orchestration for meeting processing."""

import logging
import time
from pathlib import Path

from a2a_protocol import GraphState, MeetingState
from agents.steward import meeting_graph
from app_config import settings
from services.storage import save_meeting

logger = logging.getLogger(__name__)


def run_flow_from_audio(
    audio_path: str,
    model: str | None = None,
    temperature: float | None = None,
    save_to_db: bool = True
) -> tuple[MeetingState, list]:
    """
    Run the complete meeting processing flow from audio.
    
    Args:
        audio_path: Path to audio file
        model: Ollama model to use (defaults to settings)
        temperature: LLM temperature (defaults to settings)
        save_to_db: Whether to save results to database
        
    Returns:
        Tuple of (meeting_state, agent_messages)
    """
    logger.info(f"Starting audio processing flow for: {audio_path}")
    start_time = time.time()
    
    # Validate audio file exists
    if not Path(audio_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    # Initialize meeting state
    meeting_state = MeetingState(
        input_type="audio",
        audio_path=audio_path,
        model_used=model or settings.groq_model
    )

    # Initialize graph state
    initial_state: GraphState = {
        "meeting_state": meeting_state,
        "agent_messages": [],
        "input_type": "audio",
        "current_step": "initialized",
        "error": None
    }
    
    try:
        # Run graph
        logger.info("Invoking LangGraph")
        result = meeting_graph.invoke(initial_state)
        
        # Extract results
        final_meeting_state = result["meeting_state"]
        agent_messages = result.get("agent_messages", [])
        
        # Calculate processing time
        processing_time = time.time() - start_time
        final_meeting_state.processing_time_seconds = processing_time
        
        logger.info(f"Processing complete in {processing_time:.2f}s")
        
        # Save to database
        if save_to_db and not final_meeting_state.error:
            save_meeting(final_meeting_state)
        
        return final_meeting_state, agent_messages
        
    except Exception as e:
        logger.error(f"Error in audio flow: {e}")
        meeting_state.error = str(e)
        meeting_state.processing_time_seconds = time.time() - start_time
        raise


def run_flow_from_text(
    transcript: str,
    model: str | None = None,
    temperature: float | None = None,
    save_to_db: bool = True
) -> tuple[MeetingState, list]:
    """
    Run the complete meeting processing flow from text transcript.
    
    Args:
        transcript: Meeting transcript text
        model: Ollama model to use (defaults to settings)
        temperature: LLM temperature (defaults to settings)
        save_to_db: Whether to save results to database
        
    Returns:
        Tuple of (meeting_state, agent_messages)
    """
    logger.info(f"Starting text processing flow ({len(transcript)} characters)")
    start_time = time.time()
    
    # Initialize meeting state
    meeting_state = MeetingState(
        input_type="text",
        transcript_raw=transcript,
        model_used=model or settings.groq_model
    )

    # Initialize graph state
    initial_state: GraphState = {
        "meeting_state": meeting_state,
        "agent_messages": [],
        "input_type": "text",
        "current_step": "initialized",
        "error": None
    }
    
    try:
        # Run graph
        logger.info("Invoking LangGraph")
        result = meeting_graph.invoke(initial_state)
        
        # Extract results
        final_meeting_state = result["meeting_state"]
        agent_messages = result.get("agent_messages", [])
        
        # Calculate processing time
        processing_time = time.time() - start_time
        final_meeting_state.processing_time_seconds = processing_time
        
        logger.info(f"Processing complete in {processing_time:.2f}s")
        
        # Save to database
        if save_to_db and not final_meeting_state.error:
            save_meeting(final_meeting_state)
        
        return final_meeting_state, agent_messages
        
    except Exception as e:
        logger.error(f"Error in text flow: {e}")
        meeting_state.error = str(e)
        meeting_state.processing_time_seconds = time.time() - start_time
        raise
