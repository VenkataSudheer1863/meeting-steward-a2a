"""Tests for transcriber agent and audio processing."""

import pytest
from unittest.mock import MagicMock, patch

from a2a_protocol import Utterance


def test_utterance_schema():
    """Test Utterance schema validation."""
    utt = Utterance(
        start=0.0,
        end=5.0,
        speaker="SPEAKER_00",
        text="Hello world"
    )
    
    assert utt.start == 0.0
    assert utt.end == 5.0
    assert utt.speaker == "SPEAKER_00"
    assert utt.text == "Hello world"


def test_utterance_validation():
    """Test Utterance validation."""
    # Should work with valid data
    utt = Utterance(start=0, end=10, speaker="A", text="test")
    assert utt is not None
    
    # Test serialization
    data = utt.model_dump()
    assert "start" in data
    assert "end" in data
    assert "speaker" in data
    assert "text" in data


@patch("agents.transcriber.tools.WhisperModel")
def test_transcribe_audio_mock(mock_whisper_model):
    """Test transcribe_audio with mocked Whisper."""
    from agents.transcriber.tools import transcribe_audio
    
    # Mock segments
    mock_segment_1 = MagicMock()
    mock_segment_1.start = 0.0
    mock_segment_1.end = 2.5
    mock_segment_1.text = "Hello"
    
    mock_segment_2 = MagicMock()
    mock_segment_2.start = 2.5
    mock_segment_2.end = 5.0
    mock_segment_2.text = "World"
    
    # Mock model
    mock_instance = MagicMock()
    mock_instance.transcribe.return_value = ([mock_segment_1, mock_segment_2], {})
    mock_whisper_model.return_value = mock_instance
    
    # Test
    transcript, segments = transcribe_audio("dummy.wav")
    
    assert "Hello" in transcript
    assert "World" in transcript
    assert len(segments) == 2
    assert segments[0]["text"] == "Hello"
    assert segments[1]["text"] == "World"


def test_process_audio_diarization_fallback():
    """Test that diarization falls back gracefully without HF token."""
    from a2a_protocol import Utterance
    from agents.transcriber.tools import diarize_audio
    
    # Mock segments
    segments = [
        {"start": 0.0, "end": 2.0, "text": "First segment"},
        {"start": 2.0, "end": 4.0, "text": "Second segment"}
    ]
    
    # Should not crash without HF token
    utterances = diarize_audio("dummy.wav", segments)
    
    assert len(utterances) == 2
    assert all(isinstance(u, Utterance) for u in utterances)
    # Should use generic speaker when HF token not available
    assert all(u.speaker == "SPEAKER_00" for u in utterances)
