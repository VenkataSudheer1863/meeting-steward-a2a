"""Decision extractor agent implementation."""

import json
import logging

from pydantic import ValidationError

from a2a_protocol import AgentMessage, AgentRole, GraphState, KeyDecision
from app_config import settings
from llm_providers import get_decision_extractor_messages, ollama_client

logger = logging.getLogger(__name__)


def decision_extractor_node(state: GraphState) -> GraphState:
    """
    Decision extractor agent node: extracts key decisions from transcript.
    
    Args:
        state: Current graph state
        
    Returns:
        Updated graph state with decisions
    """
    logger.info("Decision extractor agent starting")
    
    meeting_state = state["meeting_state"]
    
    try:
        # Get transcript
        transcript = meeting_state.transcript_raw
        if not transcript:
            raise ValueError("No transcript available for decision extraction")
        
        # Prepare messages
        messages = get_decision_extractor_messages(transcript)
        
        # Call LLM with retries
        max_retries = settings.max_retries
        last_error = None
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Decision extraction attempt {attempt + 1}/{max_retries}")
                
                # Get response from Ollama
                response = ollama_client.chat(messages)
                
                # Parse JSON
                json_data = ollama_client.parse_json_response(response)
                
                # Ensure it's a list
                if isinstance(json_data, dict):
                    json_data = [json_data]
                
                # Validate with Pydantic
                decisions = [KeyDecision(**item) for item in json_data]
                
                # Update meeting state
                meeting_state.decisions = decisions
                
                # Create agent message
                message = AgentMessage(
                    from_agent=AgentRole.DECISION_EXTRACTOR.value,
                    to_agent=AgentRole.ACTION_ITEM_AGENT.value,
                    content=f"Extracted {len(decisions)} key decisions",
                    payload={"decision_count": len(decisions)}
                )
                
                logger.info(f"Decision extraction complete: {len(decisions)} decisions")
                
                return {
                    **state,
                    "meeting_state": meeting_state,
                    "agent_messages": state.get("agent_messages", []) + [message],
                    "current_step": "decisions_complete"
                }
                
            except (json.JSONDecodeError, ValidationError, TypeError) as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                continue
        
        # All retries failed
        raise RuntimeError(f"Decision extractor failed after {max_retries} attempts: {last_error}")
        
    except Exception as e:
        logger.error(f"Decision extractor agent error: {e}")
        meeting_state.error = str(e)
        
        return {
            **state,
            "meeting_state": meeting_state,
            "error": str(e),
            "current_step": "decisions_failed"
        }
