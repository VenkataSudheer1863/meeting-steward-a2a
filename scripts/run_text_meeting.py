"""CLI script for running text meeting analysis."""

import json
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from services import run_flow_from_text

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    """Main function for run_text_meeting CLI."""
    if len(sys.argv) < 2:
        print("Usage: python run_text_meeting.py <transcript_file_path>")
        sys.exit(1)
    
    transcript_path = sys.argv[1]
    
    if not Path(transcript_path).exists():
        print(f"Error: File not found: {transcript_path}")
        sys.exit(1)
    
    # Read transcript
    with open(transcript_path, 'r', encoding='utf-8') as f:
        transcript = f.read()
    
    logger.info(f"Processing transcript from: {transcript_path}")
    logger.info(f"Transcript length: {len(transcript)} characters")
    
    try:
        # Run pipeline
        meeting_state, agent_messages = run_flow_from_text(
            transcript,
            save_to_db=False  # Don't save for CLI usage
        )
        
        # Prepare output
        output = {
            "summary": {
                "bullets": meeting_state.summary.bullets if meeting_state.summary else []
            },
            "decisions": [
                {
                    "description": d.description,
                    "owner": d.owner,
                    "timestamp": d.timestamp,
                    "rationale": d.rationale
                }
                for d in meeting_state.decisions
            ],
            "action_items": [
                {
                    "description": a.description,
                    "owner": a.owner,
                    "due_date": a.due_date,
                    "priority": a.priority.value,
                    "status": a.status.value
                }
                for a in meeting_state.action_items
            ],
            "metadata": {
                "meeting_id": str(meeting_state.id),
                "processing_time_seconds": meeting_state.processing_time_seconds,
                "model_used": meeting_state.model_used,
                "error": meeting_state.error
            }
        }
        
        # Print results
        print("\n" + "="*80)
        print("EXECUTIVE SUMMARY")
        print("="*80)
        if meeting_state.summary:
            for bullet in meeting_state.summary.bullets:
                print(f"  • {bullet}")
        else:
            print("  (No summary generated)")
        
        print("\n" + "="*80)
        print(f"KEY DECISIONS ({len(meeting_state.decisions)})")
        print("="*80)
        for i, decision in enumerate(meeting_state.decisions, 1):
            print(f"\n{i}. {decision.description}")
            if decision.owner:
                print(f"   Owner: {decision.owner}")
            if decision.rationale:
                print(f"   Rationale: {decision.rationale}")
        
        print("\n" + "="*80)
        print(f"ACTION ITEMS ({len(meeting_state.action_items)})")
        print("="*80)
        for i, item in enumerate(meeting_state.action_items, 1):
            print(f"\n{i}. {item.description}")
            print(f"   Owner: {item.owner or 'Unassigned'}")
            print(f"   Due: {item.due_date or 'Not specified'}")
            print(f"   Priority: {item.priority.value}")
        
        print("\n" + "="*80)
        print(f"Processing complete in {meeting_state.processing_time_seconds:.2f}s")
        print("="*80)
        
        # Also output as JSON for programmatic use
        print("\n\nJSON Output:")
        print(json.dumps(output, indent=2))
        
    except Exception as e:
        logger.error(f"Processing failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
