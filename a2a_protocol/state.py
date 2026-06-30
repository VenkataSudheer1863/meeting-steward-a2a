"""LangGraph state definition for the multi-agent system."""

from typing import TypedDict

from a2a_protocol.schemas import AgentMessage, MeetingState


class GraphState(TypedDict):
    """State object passed through the LangGraph nodes."""
    
    # Core meeting state
    meeting_state: MeetingState
    
    # Agent communication log (simple list, we'll append manually)
    agent_messages: list[AgentMessage]
    
    # Control flow
    input_type: str  # "audio" or "text"
    current_step: str
    error: str | None
