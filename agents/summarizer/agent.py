"""Summarizer agent implementation."""

import json
import logging

from pydantic import ValidationError

from a2a_protocol import AgentMessage, AgentRole, ExecutiveSummary, GraphState
from app_config import settings
from llm_providers import get_summarizer_messages, ollama_client

logger = logging.getLogger(__name__)


def summarizer_node(state: GraphState) -> GraphState:
    """
    Summarizer agent node: generates executive summary from transcript.
    
    Args:
        state: Current graph state
        
    Returns:
        Updated graph state with executive summary
    """
    logger.info("Summarizer agent starting")
    
    meeting_state = state["meeting_state"]
    
    try:
        # Get transcript
        transcript = meeting_state.transcript_raw
        if not transcript:
            raise ValueError("No transcript available for summarization")
        
        # Prepare messages
        messages = get_summarizer_messages(transcript)
        
        # Call LLM with retries
        max_retries = settings.max_retries
        last_error = None
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Summarizer attempt {attempt + 1}/{max_retries}")
                
                # Get response from Ollama
                response = ollama_client.chat(messages)
                
                # Parse JSON
                json_data = ollama_client.parse_json_response(response)
                
                # Validate with Pydantic
                summary = ExecutiveSummary(**json_data)
                
                # Update meeting state
                meeting_state.summary = summary
                
                # Create agent message
                message = AgentMessage(
                    from_agent=AgentRole.SUMMARIZER.value,
                    to_agent=AgentRole.DECISION_EXTRACTOR.value,
                    content=f"Summary generated: {len(summary.bullets)} bullet points",
                    payload={"bullet_count": len(summary.bullets)}
                )
                
                logger.info(f"Summary complete: {len(summary.bullets)} bullets")
                
                return {
                    **state,
                    "meeting_state": meeting_state,
                    "agent_messages": state.get("agent_messages", []) + [message],
                    "current_step": "summary_complete"
                }
                
            except (json.JSONDecodeError, ValidationError) as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                continue
        
        # All retries failed
        raise RuntimeError(f"Summarizer failed after {max_retries} attempts: {last_error}")
        
    except Exception as e:
        logger.error(f"Summarizer agent error: {e}")
        meeting_state.error = str(e)
        
        return {
            **state,
            "meeting_state": meeting_state,
            "error": str(e),
            "current_step": "summary_failed"
        }
