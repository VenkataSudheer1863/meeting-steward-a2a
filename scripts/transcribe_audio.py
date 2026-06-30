"""CLI script for audio transcription."""

import json
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from agents.transcriber.tools import process_audio_full
from app_config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    """Main function for transcribe_audio CLI."""
    if len(sys.argv) < 2:
        print("Usage: python transcribe_audio.py <audio_file_path>")
        sys.exit(1)
    
    audio_path = sys.argv[1]
    
    if not Path(audio_path).exists():
        print(f"Error: File not found: {audio_path}")
        sys.exit(1)
    
    logger.info(f"Transcribing: {audio_path}")
    
    try:
        # Process audio
        transcript, utterances = process_audio_full(audio_path)
        
        # Prepare output
        output = {
            "transcript": transcript,
            "utterances": [
                {
                    "start": utt.start,
                    "end": utt.end,
                    "speaker": utt.speaker,
                    "text": utt.text
                }
                for utt in utterances
            ],
            "metadata": {
                "audio_file": audio_path,
                "utterance_count": len(utterances),
                "character_count": len(transcript),
                "whisper_model": settings.whisper_model
            }
        }
        
        # Print as JSON
        print(json.dumps(output, indent=2))
        
        logger.info(f"Transcription complete: {len(utterances)} utterances")
        
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
