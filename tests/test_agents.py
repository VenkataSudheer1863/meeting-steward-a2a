"""Tests for agent logic and schemas."""

import json
import pytest
from unittest.mock import MagicMock, patch

from a2a_protocol import (
    ActionItem,
    ActionItemPriority,
    ActionItemStatus,
    ExecutiveSummary,
    KeyDecision,
    MeetingState,
)


def test_executive_summary_schema():
    """Test ExecutiveSummary schema."""
    summary = ExecutiveSummary(
        bullets=[
            "First point",
            "Second point",
            "Third point"
        ]
    )
    
    assert len(summary.bullets) == 3
    assert summary.bullets[0] == "First point"


def test_key_decision_schema():
    """Test KeyDecision schema."""
    decision = KeyDecision(
        description="We will use Python for the project",
        owner="John Doe",
        timestamp="10:30 AM",
        rationale="Python has good library support"
    )
    
    assert decision.description == "We will use Python for the project"
    assert decision.owner == "John Doe"
    assert decision.id is not None  # UUID auto-generated


def test_action_item_schema():
    """Test ActionItem schema."""
    item = ActionItem(
        description="Create database schema",
        owner="Jane Smith",
        due_date="Next week",
        priority=ActionItemPriority.HIGH,
        status=ActionItemStatus.TODO
    )
    
    assert item.description == "Create database schema"
    assert item.priority == ActionItemPriority.HIGH
    assert item.status == ActionItemStatus.TODO
    assert item.id is not None


def test_meeting_state_schema():
    """Test MeetingState schema."""
    state = MeetingState(
        input_type="text",
        transcript_raw="This is a test meeting transcript.",
        summary=ExecutiveSummary(bullets=["Main point"]),
        decisions=[
            KeyDecision(description="Test decision")
        ],
        action_items=[
            ActionItem(description="Test task")
        ]
    )
    
    assert state.input_type == "text"
    assert state.summary.bullets[0] == "Main point"
    assert len(state.decisions) == 1
    assert len(state.action_items) == 1


def test_meeting_state_serialization():
    """Test MeetingState JSON serialization."""
    state = MeetingState(
        input_type="text",
        transcript_raw="Test"
    )
    
    # Should be able to serialize
    data = state.model_dump()
    assert "id" in data
    assert "created_at" in data
    assert "input_type" in data


@patch("llm_providers.ollama_client.ollama_client.chat")
def test_summarizer_agent_mock(mock_chat):
    """Test summarizer agent with mocked LLM."""
    from agents.summarizer import summarizer_node
    from a2a_protocol import GraphState, MeetingState
    
    # Mock LLM response
    mock_chat.return_value = json.dumps({
        "bullets": [
            "First summary point",
            "Second summary point"
        ]
    })
    
    # Create test state
    meeting_state = MeetingState(
        input_type="text",
        transcript_raw="Test meeting about project planning."
    )
    
    state: GraphState = {
        "meeting_state": meeting_state,
        "agent_messages": [],
        "input_type": "text",
        "current_step": "initialized",
        "error": None
    }
    
    # Run agent
    result = summarizer_node(state)
    
    # Verify
    assert result["meeting_state"].summary is not None
    assert len(result["meeting_state"].summary.bullets) == 2
    assert result["current_step"] == "summary_complete"


def test_json_parsing_with_code_blocks():
    """Test JSON parsing from markdown code blocks."""
    from llm_providers.ollama_client import OllamaClient
    
    client = OllamaClient()
    
    # Test with code block
    response = """
    Here is the JSON:
    ```json
    {
      "bullets": ["Point 1", "Point 2"]
    }
    ```
    """
    
    result = client.parse_json_response(response)
    assert "bullets" in result
    assert len(result["bullets"]) == 2
    
    # Test with plain JSON
    response2 = '{"bullets": ["Point A"]}'
    result2 = client.parse_json_response(response2)
    assert result2["bullets"][0] == "Point A"
