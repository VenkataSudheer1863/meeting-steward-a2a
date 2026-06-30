"""Streamlit UI for Meeting Steward A2A."""

import logging
import os
import sys
from datetime import datetime
from pathlib import Path

# Add project root to Python path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st

from a2a_protocol import MeetingState
from app_config import settings
from services import run_flow_from_audio, run_flow_from_text

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Page config
st.set_page_config(
    page_title="Meeting Steward A2A",
    page_icon="🎙️",
    layout="wide"
)

# Initialize session state
if "current_meeting_state" not in st.session_state:
    st.session_state.current_meeting_state = None
if "agent_messages" not in st.session_state:
    st.session_state.agent_messages = []
if "processing_metadata" not in st.session_state:
    st.session_state.processing_metadata = {}


def main():
    """Main Streamlit app."""
    
    # Title
    st.title("🎙️ Meeting Steward A2A")
    st.markdown("*Intelligent multi-agent meeting transcription and analysis*")
    
    # Sidebar configuration
    st.sidebar.header("⚙️ Configuration")
    
    model = st.sidebar.text_input(
        "Groq Model",
        value=settings.groq_model,
        help="Groq model to use for LLM inference"
    )

    temperature = st.sidebar.slider(
        "Temperature",
        min_value=0.0,
        max_value=1.0,
        value=settings.llm_temperature,
        step=0.1,
        help="LLM sampling temperature"
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown(f"**Whisper Model:** `{settings.whisper_model}`")
    
    # Main content
    st.header("📥 Input")
    
    # Input mode selector
    input_mode = st.radio(
        "Input Type",
        options=["Audio Upload", "Text Input"],
        horizontal=True
    )
    
    audio_file = None
    transcript_text = None
    
    if input_mode == "Audio Upload":
        st.markdown("Upload an audio file (.wav, .mp3, .m4a)")
        
        audio_file = st.file_uploader(
            "Choose audio file",
            type=["wav", "mp3", "m4a"],
            help="Upload a meeting recording"
        )
        
        if audio_file:
            st.audio(audio_file, format=f"audio/{audio_file.name.split('.')[-1]}")
    
    else:  # Text Input
        st.markdown("Paste or type a meeting transcript")
        
        transcript_text = st.text_area(
            "Transcript",
            height=200,
            placeholder="Enter the meeting transcript here..."
        )
    
    # Process button
    col1, col2, col3 = st.columns([1, 1, 2])
    
    with col1:
        process_button = st.button(
            "🚀 Run Meeting Steward",
            type="primary",
            use_container_width=True
        )
    
    # Processing logic
    if process_button:
        if input_mode == "Audio Upload" and not audio_file:
            st.error("Please upload an audio file first")
            return
        
        if input_mode == "Text Input" and not transcript_text:
            st.error("Please enter a transcript first")
            return
        
        # Process
        with st.spinner("Processing meeting... This may take a few minutes."):
            try:
                if input_mode == "Audio Upload":
                    # Save uploaded file temporarily
                    temp_path = settings.uploads_dir / audio_file.name
                    with open(temp_path, "wb") as f:
                        f.write(audio_file.getbuffer())
                    
                    # Run pipeline
                    meeting_state, agent_messages = run_flow_from_audio(
                        str(temp_path),
                        model=model,
                        temperature=temperature
                    )
                else:
                    # Run pipeline
                    meeting_state, agent_messages = run_flow_from_text(
                        transcript_text,
                        model=model,
                        temperature=temperature
                    )
                
                # Store in session state
                st.session_state.current_meeting_state = meeting_state
                st.session_state.agent_messages = agent_messages
                st.session_state.processing_metadata = {
                    "model": model,
                    "temperature": temperature,
                    "processing_time": meeting_state.processing_time_seconds
                }
                
                st.success("✅ Processing complete!")
                
            except Exception as e:
                st.error(f"Error processing meeting: {e}")
                logger.exception("Error in processing")
                return
    
    # Display results
    if st.session_state.current_meeting_state:
        meeting_state: MeetingState = st.session_state.current_meeting_state
        
        st.markdown("---")
        st.header("📊 Results")
        
        # Metadata
        with st.expander("ℹ️ Processing Metadata", expanded=False):
            meta = st.session_state.processing_metadata
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Model Used", meta.get("model", "N/A"))
            with col2:
                st.metric("Temperature", meta.get("temperature", "N/A"))
            with col3:
                st.metric("Processing Time", f"{meta.get('processing_time', 0):.2f}s")
        
        # Executive Summary
        st.subheader("📝 Executive Summary")
        if meeting_state.summary and meeting_state.summary.bullets:
            for bullet in meeting_state.summary.bullets:
                st.markdown(f"- {bullet}")
        else:
            st.info("No summary generated")
        
        # Key Decisions
        st.subheader("🎯 Key Decisions")
        if meeting_state.decisions:
            decisions_data = [
                {
                    "Description": d.description,
                    "Owner": d.owner or "N/A",
                    "Rationale": d.rationale or "N/A",
                    "Timestamp": d.timestamp or "N/A"
                }
                for d in meeting_state.decisions
            ]
            st.dataframe(decisions_data, use_container_width=True)
        else:
            st.info("No key decisions identified")
        
        # Action Items
        st.subheader("✅ Action Items")
        if meeting_state.action_items:
            action_items_data = [
                {
                    "Description": a.description,
                    "Owner": a.owner or "Unassigned",
                    "Due Date": a.due_date or "Not specified",
                    "Priority": a.priority.value,
                    "Status": a.status.value
                }
                for a in meeting_state.action_items
            ]
            st.dataframe(action_items_data, use_container_width=True)
        else:
            st.info("No action items identified")
        
        # Agent Coordination Log
        with st.expander("🤖 Agent Coordination Log", expanded=False):
            if st.session_state.agent_messages:
                log_data = [
                    {
                        "Time": msg.timestamp.strftime("%H:%M:%S"),
                        "From": msg.from_agent,
                        "To": msg.to_agent,
                        "Content": msg.content[:100] + "..." if len(msg.content) > 100 else msg.content
                    }
                    for msg in st.session_state.agent_messages
                ]
                st.dataframe(log_data, use_container_width=True)
            else:
                st.info("No agent messages logged")
        
        # Diarized Transcript
        if meeting_state.segments:
            with st.expander("📄 Diarized Transcript", expanded=False):
                # Group by speaker
                current_speaker = None
                speaker_text = []
                
                for seg in meeting_state.segments:
                    if seg.speaker != current_speaker:
                        if speaker_text:
                            st.markdown(f"**{current_speaker}** ({start_time:.1f}s - {end_time:.1f}s)")
                            st.markdown(" ".join(speaker_text))
                            st.markdown("")
                        current_speaker = seg.speaker
                        speaker_text = [seg.text]
                        start_time = seg.start
                        end_time = seg.end
                    else:
                        speaker_text.append(seg.text)
                        end_time = seg.end
                
                # Last speaker
                if speaker_text:
                    st.markdown(f"**{current_speaker}** ({start_time:.1f}s - {end_time:.1f}s)")
                    st.markdown(" ".join(speaker_text))
        elif meeting_state.transcript_raw:
            with st.expander("📄 Full Transcript", expanded=False):
                st.text(meeting_state.transcript_raw)


if __name__ == "__main__":
    main()
