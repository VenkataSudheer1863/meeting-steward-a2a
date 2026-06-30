"""Routing logic for agent-to-agent communication."""

from a2a_protocol.roles import AgentRole


# Define allowed agent transitions in the graph
ALLOWED_ROUTES = {
    # Audio flow
    AgentRole.TRANSCRIBER: [AgentRole.SUMMARIZER],
    
    # Common flow for both audio and text
    AgentRole.SUMMARIZER: [AgentRole.DECISION_EXTRACTOR],
    AgentRole.DECISION_EXTRACTOR: [AgentRole.ACTION_ITEM_AGENT],
    AgentRole.ACTION_ITEM_AGENT: [],  # Terminal node
    
    # STEWARD can route to any agent
    AgentRole.STEWARD: [
        AgentRole.TRANSCRIBER,
        AgentRole.SUMMARIZER,
        AgentRole.DECISION_EXTRACTOR,
        AgentRole.ACTION_ITEM_AGENT,
    ],
}


def is_valid_route(from_agent: str, to_agent: str) -> bool:
    """
    Check if a message route is allowed.
    
    Args:
        from_agent: Source agent role
        to_agent: Destination agent role
        
    Returns:
        True if route is allowed, False otherwise
    """
    try:
        from_role = AgentRole(from_agent)
        to_role = AgentRole(to_agent)
        return to_role in ALLOWED_ROUTES.get(from_role, [])
    except (ValueError, KeyError):
        return False


def get_next_agent(current_agent: str) -> str | None:
    """
    Get the next agent in the standard flow.
    
    Args:
        current_agent: Current agent role
        
    Returns:
        Next agent role, or None if terminal
    """
    try:
        role = AgentRole(current_agent)
        allowed = ALLOWED_ROUTES.get(role, [])
        return allowed[0].value if allowed else None
    except (ValueError, KeyError, IndexError):
        return None
