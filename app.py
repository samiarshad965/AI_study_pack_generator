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
