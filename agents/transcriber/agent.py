"""Transcriber agent implementation."""

import logging

from a2a_protocol import AgentMessage, AgentRole, GraphState
from agents.transcriber.tools import process_audio_full

logger = logging.getLogger(__name__)


def transcriber_node(state: GraphState) -> GraphState:
    """
    Transcriber agent node: processes audio and updates meeting state.
    
    Args:
        state: Current graph state
        
    Returns:
        Updated graph state with transcript and segments
    """
    logger.info("Transcriber agent starting")
    
    meeting_state = state["meeting_state"]
    
    try:
        # Process audio file
        if not meeting_state.audio_path:
            raise ValueError("No audio path provided for transcription")
        
        transcript, utterances = process_audio_full(meeting_state.audio_path)
        
        # Update meeting state
        meeting_state.transcript_raw = transcript
        meeting_state.segments = utterances
        
        # Create agent message
        message = AgentMessage(
            from_agent=AgentRole.TRANSCRIBER.value,
            to_agent=AgentRole.SUMMARIZER.value,
            content=f"Transcription complete: {len(utterances)} utterances, {len(transcript)} characters",
            payload={
                "utterance_count": len(utterances),
                "char_count": len(transcript)
            }
        )
        
        logger.info(f"Transcriber complete: {len(utterances)} utterances")
        
        return {
            **state,
            "meeting_state": meeting_state,
            "agent_messages": state.get("agent_messages", []) + [message],
            "current_step": "transcription_complete"
        }
        
    except Exception as e:
        logger.error(f"Transcriber agent error: {e}")
        meeting_state.error = str(e)
        
        return {
            **state,
            "meeting_state": meeting_state,
            "error": str(e),
            "current_step": "transcription_failed"
        }
