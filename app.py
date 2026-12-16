import json
import re
from typing import Any, Callable

import streamlit as st
from google import genai
from google.genai import types

# ============================================================
# AI Study Pack Generator
# Main application file: app.py
# AI provider: Google AI Studio (Gemini API)
# UI + deployment: Streamlit
# ============================================================

st.set_page_config(
    page_title="AI Study Pack Generator",
    page_icon="📚",
    layout="wide",
)

st.title("📚 AI Study Pack Generator")
st.write(
    "Create personalized study materials through a five-stage AI workflow: "
    "Planning → Generation → Assessment → Review → Refinement."
)

# -------------------------- API configuration --------------------------
def get_api_key() -> str:
    """Read key from Streamlit Secrets/environment, or use sidebar input."""
    try:
        secret_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        secret_key = ""
    return secret_key or st.session_state.get("sidebar_api_key", "")


with st.sidebar:
    st.header("⚙️ AI Configuration")
    st.caption("Get your API key from Google AI Studio.")
    st.text_input(
        "Google AI Studio API key",
        type="password",
        key="sidebar_api_key",
        help="You can also configure GEMINI_API_KEY in Streamlit Secrets.",
    )
    # Use the current Gemini Flash model listed in Google AI Studio.
    # If this model is not enabled for your API key, check the Models page
    # in Google AI Studio and select an ID available to your project.
    model_name = "gemini-3.8-flash"
    st.caption(f"Model: {model_name}")
    st.caption("Never paste your API key into app.py or commit it to GitHub.")

# -------------------------- Learner inputs --------------------------
st.subheader("1. Personalize your study pack")

left, right = st.columns(2)

with left:
    topic = st.text_input(
        "Subject or topic *",
        placeholder="e.g. Data Structures – Circular Queue",
    )
    level = st.selectbox(
        "Current knowledge level",
        ["Beginner", "Intermediate", "Advanced"],
    )
    language = st.selectbox(
        "Output language",
        ["Simple English", "Urdu", "Roman Urdu", "English + Roman Urdu"],
    )
    learning_goal = st.text_input(
        "Learning goal (optional)",
        placeholder="e.g. Prepare for a university exam",
    )

with right:
    total_time = st.selectbox(
        "Time available to learn this topic",
        ["30 minutes", "1 hour", "2 hours", "1 day", "1 week"],
    )
    daily_time = st.selectbox(
        "Daily study time",
        ["30 minutes", "1 hour", "2 hours", "3 hours", "More than 3 hours"],
    )
    pack_type = st.selectbox(
        "Study pack type",
        ["Complete Study Pack", "Study Notes", "Exam Preparation", "Quick Revision"],
    )
    detail = st.selectbox(
        "Explanation detail",
        ["Easy and concise", "Balanced", "Detailed"],
    )

source_material = st.text_area(
    "Learning material (optional)",
