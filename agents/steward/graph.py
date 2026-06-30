"""Main LangGraph orchestration for Meeting Steward A2A."""

import logging

from langgraph.graph import StateGraph, END

from a2a_protocol import GraphState
from agents.action_item_agent import action_item_agent_node
from agents.decision_extractor import decision_extractor_node
from agents.summarizer import summarizer_node
from agents.transcriber import transcriber_node

logger = logging.getLogger(__name__)


def should_transcribe(state: GraphState) -> str:
    """
    Conditional edge: determine if we need transcription.
    
    Args:
        state: Current graph state
        
    Returns:
        Next node name
    """
    if state["input_type"] == "audio":
        return "transcriber"
    else:
        return "summarizer"


def build_meeting_graph():
    """
    Build the LangGraph workflow for meeting processing.
    
    Returns:
        Compiled StateGraph
    """
    logger.info("Building meeting processing graph")
    
    # Create graph
    workflow = StateGraph(GraphState)
    
    # Add nodes
    workflow.add_node("transcriber", transcriber_node)
    workflow.add_node("summarizer", summarizer_node)
    workflow.add_node("decision_extractor", decision_extractor_node)
    workflow.add_node("action_item_agent", action_item_agent_node)
    
    # Set entry point with conditional routing
    workflow.set_conditional_entry_point(
        should_transcribe,
        {
            "transcriber": "transcriber",
            "summarizer": "summarizer"
        }
    )
    
    # Add edges for audio flow
    workflow.add_edge("transcriber", "summarizer")
    
    # Add edges for common flow
    workflow.add_edge("summarizer", "decision_extractor")
    workflow.add_edge("decision_extractor", "action_item_agent")
    
    # Terminal edge
    workflow.add_edge("action_item_agent", END)
    
    # Compile
    graph = workflow.compile()
    
    logger.info("Graph compiled successfully")
    return graph


# Create global graph instance
meeting_graph = build_meeting_graph()
