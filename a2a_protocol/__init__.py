"""A2A Protocol package."""

from a2a_protocol.roles import AgentRole
from a2a_protocol.routing import get_next_agent, is_valid_route
from a2a_protocol.schemas import (
    ActionItem,
    ActionItemPriority,
    ActionItemStatus,
    AgentMessage,
    ExecutiveSummary,
    KeyDecision,
    MeetingState,
    Utterance,
)
from a2a_protocol.state import GraphState

__all__ = [
    "AgentRole",
    "is_valid_route",
    "get_next_agent",
    "Utterance",
    "ExecutiveSummary",
    "KeyDecision",
    "ActionItem",
    "ActionItemPriority",
    "ActionItemStatus",
    "AgentMessage",
    "MeetingState",
    "GraphState",
]
