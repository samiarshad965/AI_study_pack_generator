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
    placeholder=(
        "Paste your lecture notes, chapter, or course material here. "
        "The AI will prioritize the supplied material."
    ),
    height=160,
)

with st.expander("Understand the five-stage AI workflow"):
    st.markdown(
        """
        1. **Planning:** creates learning objectives, prerequisites, and a topic outline.
        2. **Generation:** creates the first version of the study pack.
        3. **Assessment:** checks coverage, clarity, learner level, and quiz quality.
        4. **Review:** identifies gaps, confusing explanations, and possible errors.
        5. **Refinement:** improves the study pack using the earlier stage outputs.

        Each stage passes its results forward as context to the next stage.
        """
    )


# -------------------------- Shared context --------------------------
def build_learner_context() -> str:
    source = source_material.strip() or (
        "No source material was supplied. Use reliable general educational knowledge."
    )
    return f"""
TOPIC: {topic.strip()}
LEARNER LEVEL: {level}
OUTPUT LANGUAGE: {language}
TOTAL AVAILABLE TIME: {total_time}
DAILY STUDY TIME: {daily_time}
STUDY PACK TYPE: {pack_type}
EXPLANATION DETAIL: {detail}
LEARNING GOAL: {learning_goal.strip() or "Understand and revise the topic"}
SOURCE MATERIAL:
{source}

Instructions:
- Match explanations to the learner's level and requested language.
- Prioritize supplied source material when present.
- Do not invent facts, citations, or references.
- Clearly identify uncertainty or information that should be checked
  against the student's official course material.
""".strip()


# -------------------------- Gemini call helper --------------------------
def ask_gemini(
    client: genai.Client,
    model: str,
    stage_name: str,
    prompt: str,
) -> str:
    """Run one stage and raise a clear error if the API call fails."""
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.3,
                max_output_tokens=8192,
            ),
        )
        answer = getattr(response, "text", None)
        if not answer or not answer.strip():
            raise ValueError("Gemini returned an empty response.")
        return answer.strip()
    except Exception as exc:
        raise RuntimeError(f"{stage_name} stage failed: {exc}") from exc


def parse_planning_json(raw_text: str) -> dict[str, Any]:
    """Parse the planning agent's JSON response, including fenced JSON."""
    cleaned = re.sub(
        r"^\s*```(?:json)?\s*|\s*```\s*$",
        "",
        raw_text.strip(),
        flags=re.IGNORECASE,
    )
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise ValueError(
                "Planning stage returned invalid JSON. Please try generating again."
            )
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise ValueError(
                "Planning stage returned invalid JSON. Please try generating again."
            ) from exc

    if not isinstance(parsed, dict):
        raise ValueError("Planning stage returned an unexpected data format.")
    return parsed


# -------------------------- Five-stage AI workflow --------------------------
def run_ai_workflow(
    client: genai.Client,
    model: str,
    learner_context: str,
    update_progress: Callable[[float, str], None],
) -> dict[str, str]:
    """Run planning, generation, assessment, review, and refinement in order."""
    workflow: dict[str, str] = {}

    # Stage 1: Planning
    update_progress(0.05, "Stage 1 of 5: Planning the learning journey")
    planning_prompt = f"""
You are the PLANNING AGENT in an educational AI workflow.
Analyze the learner context and return ONLY valid JSON using these keys:
- topic_understanding: string
- learning_objectives: array of strings
- prerequisites: array of strings
- topic_outline: array of objects with title, key_points (array), estimated_minutes (number)
- teaching_approach: string
- assessment_blueprint: array of strings

Make the plan realistic for the learner's level and available time.
Do not write the complete study notes yet.

LEARNER CONTEXT:
{learner_context}
"""
    workflow["planning"] = ask_gemini(
        client, model, "Planning", planning_prompt
    )
    plan_data = parse_planning_json(workflow["planning"])
    plan_context = json.dumps(plan_data, ensure_ascii=False, indent=2)

    # Stage 2: Content generation
    update_progress(0.25, "Stage 2 of 5: Generating study content")
    generation_prompt = f"""
You are the CONTENT GENERATION AGENT.
Create a student-friendly study pack in Markdown using the learner context
and approved plan below.

For Complete Study Pack, include:
1. Topic overview and learning objectives
2. Organized notes following the plan
3. Simple step-by-step explanations and examples
4. Key definitions and important points
5. Common mistakes or confusing concepts
6. At least 8 flashcards in Question / Answer format
7. 8 to 10 practice questions (mix of MCQs and short answers)
8. Answer key with brief explanations
9. Quick revision summary
10. A realistic study schedule

For Study Notes, focus on structured explanatory notes and examples.
For Exam Preparation, emphasize learning outcomes, exam-style practice,
and explained answers.
For Quick Revision, focus on concise notes, key terms, and recall questions.

Use the requested language. Do not fabricate references or claim external
fact-checking. Keep the material appropriate to the learner's level.

LEARNER CONTEXT:
{learner_context}

PLANNING AGENT OUTPUT:
{plan_context}
"""
    workflow["generation"] = ask_gemini(
        client, model, "Content generation", generation_prompt
    )

    # Stage 3: Assessment
    update_progress(0.45, "Stage 3 of 5: Assessing the generated content")
    assessment_prompt = f"""
You are the ASSESSMENT AGENT. Independently evaluate the generated study pack.
Check:
- Coverage of the learning objectives
- Clarity and logical order
- Suitability for the learner's level and language
- Quality and relevance of examples
- Quiz question quality and answer-key consistency
- Whether the study schedule fits the available time
- Possible factual or reasoning concerns

Return a readable report with:
1. Overall quality score out of 100
2. Strengths
3. Missing or weak areas
4. Possible errors or claims needing verification
5. Quiz and answer-key issues
6. Prioritized recommendations
7. Decision: PASS or NEEDS REVISION

Do not claim certainty about factual errors unless supported by the supplied material.

LEARNER CONTEXT:
{learner_context}
PLAN:
{plan_context}
GENERATED STUDY PACK:
{workflow["generation"]}
"""
    workflow["assessment"] = ask_gemini(
        client, model, "Assessment", assessment_prompt
    )

    # Stage 4: Review
    update_progress(0.65, "Stage 4 of 5: Reviewing gaps and improvements")
    review_prompt = f"""
You are the REVIEW AGENT. Review the draft and assessment report.
Identify confusing explanations, missing steps, repeated information,
difficulty mismatches, unsupported claims, and formatting problems.

Return:
1. Critical issues to fix
2. Recommended improvements
3. Useful content that should be retained
4. Uncertainties that should be disclosed
5. Clear instructions for the refinement agent

Do not rewrite the complete study pack.

LEARNER CONTEXT:
{learner_context}
PLAN:
{plan_context}
ASSESSMENT REPORT:
{workflow["assessment"]}
ORIGINAL STUDY PACK:
{workflow["generation"]}
"""
    workflow["review"] = ask_gemini(
        client, model, "Review", review_prompt
    )

    # Stage 5: Refinement
    update_progress(0.85, "Stage 5 of 5: Refining the final study pack")
    refinement_prompt = f"""
You are the REFINEMENT AGENT and final stage of this AI workflow.
Create the final, complete, polished study pack in Markdown.

Use all the context below. Fix important issues identified by assessment
and review, fill reasonable gaps, improve clarity, and retain useful content.
Keep the material suitable for the learner's level, language, and available time.
Do not invent citations, references, or external verification.
If something remains uncertain, clearly tell the student to verify it
against their official course material.

LEARNER CONTEXT:
{learner_context}
PLANNING OUTPUT:
{plan_context}
ORIGINAL GENERATED STUDY PACK:
{workflow["generation"]}
ASSESSMENT REPORT:
{workflow["assessment"]}
REVIEW REPORT:
{workflow["review"]}

Return only the final study pack, with useful Markdown headings.
"""
    workflow["final"] = ask_gemini(
        client, model, "Refinement", refinement_prompt
    )

    update_progress(1.0, "All five AI stages completed successfully")
    return workflow


# -------------------------- Generate button --------------------------
if st.button(
    "🚀 Generate My Study Pack",
    type="primary",
    use_container_width=True,
):
    api_key = get_api_key()

    if not api_key:
        st.error(
            "Please enter your Google AI Studio API key in the sidebar, "
            "or configure GEMINI_API_KEY in Streamlit Secrets."
        )
    elif not topic.strip():
        st.error("Please enter a subject or topic before generating.")
    else:
        progress_bar = st.progress(0)
        status_message = st.empty()

        try:
            gemini_client = genai.Client(api_key=api_key.strip())
            context = build_learner_context()

            with st.spinner("The five AI stages are running. Please wait..."):
                results = run_ai_workflow(
                    gemini_client,
                    model_name,
                    context,
                    lambda value, message: (
                        progress_bar.progress(value, text=message),
                        status_message.info(message),
                    ),
                )

            st.session_state["workflow_results"] = results
            st.session_state["workflow_topic"] = topic.strip()
            st.success("Your study pack has been generated and refined!")

        except (RuntimeError, ValueError) as exc:
            st.error(str(exc))
            st.warning(
                "The workflow stopped safely. Check your API key, model access, "
                "internet connection, and API quota before trying again."
            )
        except Exception as exc:
            st.error("An unexpected error stopped the workflow.")
            st.caption(f"Technical details: {exc}")
            st.info(
                "Please check your API configuration and try again. "
                "The application has not marked this run as successful."
            )

# -------------------------- Display results --------------------------
if st.session_state.get("workflow_results"):
    results = st.session_state["workflow_results"]

    st.divider()
    st.header(
        f"📖 Final Study Pack: {st.session_state.get('workflow_topic', '')}"
    )
    st.markdown(results["final"])

    st.download_button(
        label="⬇️ Download Final Study Pack",
        data=results["final"],
        file_name="AI_Study_Pack.md",
        mime="text/markdown",
        use_container_width=True,
    )

    with st.expander("View individual AI workflow stages"):
        planning_tab, generation_tab, assessment_tab, review_tab = st.tabs(
            ["Planning", "Generation", "Assessment", "Review"]
        )
        with planning_tab:
            st.markdown(results["planning"])
        with generation_tab:
            st.markdown(results["generation"])
        with assessment_tab:
            st.markdown(results["assessment"])
        with review_tab:
            st.markdown(results["review"])

st.divider()
st.caption(
    "AI Study Pack Generator | Python + Google AI Studio Gemini API + Streamlit"
)
