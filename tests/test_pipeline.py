"""Integration tests for the pipeline."""

import pytest
from unittest.mock import MagicMock, patch

from a2a_protocol import MeetingState


def test_meeting_state_initialization():
    """Test MeetingState initialization."""
    state = MeetingState(
        input_type="text",
        transcript_raw="Meeting transcript here"
    )
    
    assert state.input_type == "text"
    assert state.transcript_raw == "Meeting transcript here"
    assert state.id is not None
    assert state.created_at is not None


@patch("services.pipeline.meeting_graph")
def test_run_flow_from_text_mock(mock_graph):
    """Test text pipeline with mocked graph."""
    from services.pipeline import run_flow_from_text
    from a2a_protocol import ExecutiveSummary, MeetingState
    
    # Create mock result
    result_state = MeetingState(
        input_type="text",
        transcript_raw="Test transcript",
        summary=ExecutiveSummary(bullets=["Test summary"])
    )
    
    mock_graph.invoke.return_value = {
        "meeting_state": result_state,
        "agent_messages": []
    }
    
    # Run pipeline
    meeting_state, messages = run_flow_from_text(
        "Test transcript",
        save_to_db=False
    )
    
    # Verify
    assert meeting_state.summary is not None
    assert meeting_state.summary.bullets[0] == "Test summary"
    assert meeting_state.processing_time_seconds is not None


def test_graph_state_flow():
    """Test GraphState structure."""
    from a2a_protocol import GraphState, MeetingState
    
    state: GraphState = {
        "meeting_state": MeetingState(
            input_type="text",
            transcript_raw="Test"
        ),
        "agent_messages": [],
        "input_type": "text",
        "current_step": "initialized",
        "error": None
    }
    
    assert state["input_type"] == "text"
    assert state["current_step"] == "initialized"
    assert state["error"] is None


def test_storage_schema():
    """Test that storage models are compatible with schemas."""
    from a2a_protocol import ActionItem, KeyDecision, MeetingState, ExecutiveSummary
    
    # Create a meeting state
    state = MeetingState(
        input_type="text",
        transcript_raw="Test meeting",
        summary=ExecutiveSummary(bullets=["Point 1"]),
        decisions=[KeyDecision(description="Test decision")],
        action_items=[ActionItem(description="Test task")]
    )
    
    # Verify serialization works for storage
    summary_json = state.summary.model_dump() if state.summary else None
    assert summary_json is not None
    assert "bullets" in summary_json
    
    decision_json = state.decisions[0].model_dump()
    assert "description" in decision_json
    
    action_json = state.action_items[0].model_dump()
    assert "description" in action_json
