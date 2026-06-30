"""Action item agent implementation."""

import json
import logging

from pydantic import ValidationError

from a2a_protocol import ActionItem, AgentMessage, AgentRole, GraphState
from app_config import settings
from llm_providers import get_action_item_messages, ollama_client

logger = logging.getLogger(__name__)


def action_item_agent_node(state: GraphState) -> GraphState:
    """
    Action item agent node: extracts action items from transcript.
    
    Args:
        state: Current graph state
        
    Returns:
        Updated graph state with action items
    """
    logger.info("Action item agent starting")
    
    meeting_state = state["meeting_state"]
    
    try:
        # Get transcript
        transcript = meeting_state.transcript_raw
        if not transcript:
            raise ValueError("No transcript available for action item extraction")
        
        # Prepare messages
        messages = get_action_item_messages(transcript)
        
        # Call LLM with retries
        max_retries = settings.max_retries
        last_error = None
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Action item extraction attempt {attempt + 1}/{max_retries}")
                
                # Get response from Ollama
                response = ollama_client.chat(messages)
                
                # Parse JSON
                json_data = ollama_client.parse_json_response(response)
                
                # Ensure it's a list
                if isinstance(json_data, dict):
                    json_data = [json_data]
                
                # Validate with Pydantic
                action_items = [ActionItem(**item) for item in json_data]
                
                # Update meeting state
                meeting_state.action_items = action_items
                
                # Create final agent message (terminal node)
                message = AgentMessage(
                    from_agent=AgentRole.ACTION_ITEM_AGENT.value,
                    to_agent="END",
                    content=f"Extracted {len(action_items)} action items. Processing complete.",
                    payload={"action_item_count": len(action_items)}
                )
                
                logger.info(f"Action item extraction complete: {len(action_items)} items")
                
                return {
                    **state,
                    "meeting_state": meeting_state,
                    "agent_messages": state.get("agent_messages", []) + [message],
                    "current_step": "action_items_complete"
                }
                
            except (json.JSONDecodeError, ValidationError, TypeError) as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                continue
        
        # All retries failed
        raise RuntimeError(f"Action item agent failed after {max_retries} attempts: {last_error}")
        
    except Exception as e:
        logger.error(f"Action item agent error: {e}")
        meeting_state.error = str(e)
        
        return {
            **state,
            "meeting_state": meeting_state,
            "error": str(e),
            "current_step": "action_items_failed"
        }
