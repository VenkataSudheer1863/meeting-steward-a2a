"""Audio processing tools for transcription and diarization."""

import logging
import os
import tempfile
from pathlib import Path

from pydub import AudioSegment

from a2a_protocol.schemas import Utterance
from app_config import settings

logger = logging.getLogger(__name__)


def convert_audio(file_path: str) -> str:
    """
    Convert audio file to normalized 16kHz mono WAV format.
    
    Args:
        file_path: Path to input audio file
        
    Returns:
        Path to converted WAV file
    """
    logger.info(f"Converting audio file: {file_path}")
    
    try:
        # Load audio with pydub
        audio = AudioSegment.from_file(file_path)
        
        # Convert to mono
        if audio.channels > 1:
            audio = audio.set_channels(1)
        
        # Resample to target sample rate
        if audio.frame_rate != settings.audio_sample_rate:
            audio = audio.set_frame_rate(settings.audio_sample_rate)
        
        # Create output path
        output_path = tempfile.mktemp(suffix=".wav")
        
        # Export as WAV
        audio.export(output_path, format="wav")
        
        logger.info(f"Audio converted successfully to {output_path}")
        return output_path
        
    except Exception as e:
        logger.error(f"Error converting audio: {e}")
        raise


def transcribe_audio(file_path: str) -> tuple[str, list[dict]]:
    """
    Transcribe audio using faster-whisper.
    
    Args:
        file_path: Path to audio file (preferably 16kHz mono WAV)
        
    Returns:
        Tuple of (full_transcript, segments_with_timestamps)
    """
    logger.info(f"Transcribing audio with Whisper model: {settings.whisper_model}")
    
    try:
        from faster_whisper import WhisperModel
        
        # Initialize model
        model = WhisperModel(
            settings.whisper_model,
            device="cpu",  # Change to "cuda" if GPU available
            compute_type="int8"  # Optimize for CPU
        )
        
        # Transcribe
        segments, info = model.transcribe(
            file_path,
            language="en",  # Can be made configurable
            vad_filter=True,  # Voice activity detection
        )
        
        # Collect segments
        all_segments = []
        full_text = []
        
        for segment in segments:
            all_segments.append({
                "start": segment.start,
                "end": segment.end,
                "text": segment.text.strip()
            })
            full_text.append(segment.text.strip())
        
        transcript = " ".join(full_text)
        
        logger.info(f"Transcription complete: {len(all_segments)} segments, {len(transcript)} characters")
        return transcript, all_segments
        
    except Exception as e:
        logger.error(f"Error transcribing audio: {e}")
        raise


def diarize_audio(file_path: str, transcript_segments: list[dict]) -> list[Utterance]:
    """
    Perform speaker diarization using pyannote.audio.
    
    Args:
        file_path: Path to audio file
        transcript_segments: Segments from transcription with timestamps
        
    Returns:
        List of Utterances with speaker labels
    """
    logger.info("Performing speaker diarization")
    
    # Check if HF token is available
    if not settings.hf_token or settings.hf_token == "your_huggingface_token_here":
        logger.warning("HuggingFace token not configured. Skipping diarization, using generic speaker labels.")
        # Fallback: assign generic speaker to all segments
        return [
            Utterance(
                start=seg["start"],
                end=seg["end"],
                speaker="SPEAKER_00",
                text=seg["text"]
            )
            for seg in transcript_segments
        ]
    
    try:
        from pyannote.audio import Pipeline
        
        # Load diarization pipeline
        pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=settings.hf_token
        )
        
        # Run diarization
        diarization = pipeline(file_path)
        
        # Match transcript segments with speakers
        utterances = []
        
        for seg in transcript_segments:
            # Find speaker for this segment's midpoint
            midpoint = (seg["start"] + seg["end"]) / 2
            
            speaker = "SPEAKER_00"  # Default
            for turn, _, spk in diarization.itertracks(yield_label=True):
                if turn.start <= midpoint <= turn.end:
                    speaker = spk
                    break
            
            utterances.append(
                Utterance(
                    start=seg["start"],
                    end=seg["end"],
                    speaker=speaker,
                    text=seg["text"]
                )
            )
        
        logger.info(f"Diarization complete: {len(utterances)} utterances")
        return utterances
        
    except Exception as e:
        logger.error(f"Error in diarization: {e}")
        logger.warning("Falling back to generic speaker labels")
        
        # Fallback
        return [
            Utterance(
                start=seg["start"],
                end=seg["end"],
                speaker="SPEAKER_00",
                text=seg["text"]
            )
            for seg in transcript_segments
        ]


def process_audio_full(file_path: str) -> tuple[str, list[Utterance]]:
    """
    Complete audio processing pipeline: convert, transcribe, and diarize.
    
    Args:
        file_path: Path to input audio file
        
    Returns:
        Tuple of (full_transcript, diarized_utterances)
    """
    logger.info(f"Starting full audio processing for: {file_path}")
    
    # Convert audio
    wav_path = convert_audio(file_path)
    
    try:
        # Transcribe
        transcript, segments = transcribe_audio(wav_path)
        
        # Diarize
        utterances = diarize_audio(wav_path, segments)
        
        return transcript, utterances
        
    finally:
        # Clean up temporary WAV file
        if os.path.exists(wav_path) and wav_path != file_path:
            try:
                os.remove(wav_path)
            except Exception as e:
                logger.warning(f"Could not remove temporary file {wav_path}: {e}")
