"""Agent role definitions for the A2A protocol."""

from enum import Enum


class AgentRole(str, Enum):
    """Enumeration of all agent roles in the system."""
    
    STEWARD = "STEWARD"
    TRANSCRIBER = "TRANSCRIBER"
    SUMMARIZER = "SUMMARIZER"
    DECISION_EXTRACTOR = "DECISION_EXTRACTOR"
    ACTION_ITEM_AGENT = "ACTION_ITEM_AGENT"
    
    @property
    def description(self) -> str:
        """Get a human-readable description of this role."""
        descriptions = {
            AgentRole.STEWARD: "Coordinator and orchestrator of the multi-agent pipeline",
            AgentRole.TRANSCRIBER: "Audio transcription and speaker diarization",
            AgentRole.SUMMARIZER: "Generates executive summaries from transcripts",
            AgentRole.DECISION_EXTRACTOR: "Extracts key decisions from meeting content",
            AgentRole.ACTION_ITEM_AGENT: "Identifies and structures action items with owners and due dates",
        }
        return descriptions.get(self, "Unknown role")
