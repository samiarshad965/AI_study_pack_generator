# AI_study_pack_generator
# AI Study Pack Generator

A Python application that uses the Google AI Studio Gemini API and Streamlit to generate personalized study packs through a five-stage AI workflow.

## Main project files

- `app.py` — main application, Streamlit interface, Gemini API calls, and all five workflow stages.
- `requirements.txt` — Python dependencies.
- `README.md` — project setup, workflow explanation, and deployment instructions.

## AI workflow

The application runs five sequential AI stages:

1. **Planning:** analyzes the topic and learner preferences, then creates learning objectives, prerequisites, a topic outline, and an assessment blueprint.
2. **Content Generation:** uses the plan to create study notes, examples, flashcards, practice questions, answers, and a study schedule.
3. **Assessment:** evaluates coverage, clarity, learner-level fit, quiz quality, and possible concerns.
4. **Review:** identifies gaps, confusing explanations, repeated information, and recommended fixes.
5. **Refinement:** combines the plan, original draft, assessment, and review feedback to create the final study pack.

Each stage's output is passed to later stages as context. If a stage fails or the planning response is invalid, the workflow stops and displays an error.

## Features

- Personalized by topic, level, language, goal, and available study time.
- Optional pasted lecture notes or chapter material.
- Complete Study Pack, Study Notes, Exam Preparation, and Quick Revision modes.
- Progress indicator for the five AI stages.
- Expandable workflow stage outputs.
- Downloadable final study pack in Markdown format.
- API key entered in the sidebar or supplied through Streamlit Secrets.

## 1. Get a Google AI Studio API key

Create an API key at:

https://aistudio.google.com/apikey

Keep the key private. Do not place it directly in Python source code or commit it to GitHub.

## 2. Run locally

Install Python, then open a terminal in the project folder.

Create and activate a virtual environment if desired:

```bash
python -m venv .venv
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Start the app:

```bash
streamlit run app.py
```

Enter your Google AI Studio API key in the application sidebar.

## 3. Develop or test in Google Colab

Upload all three project files to your Colab session. Install dependencies:

```python
!pip install -r requirements.txt
```

For a temporary browser preview, you can start Streamlit and expose port 8501 using a suitable tunnel. A local Streamlit run or Streamlit Community Cloud is preferable for normal use and deployment.

## 4. Deploy with Streamlit Community Cloud

1. Create a GitHub repository, for example `AI-Study-Pack-Generator`.
2. Upload `app.py`, `requirements.txt`, and `README.md`.
3. Visit https://share.streamlit.io/ and sign in with GitHub.
4. Choose **Create app** and select your repository.
5. Set the main file path to `app.py`.
6. Deploy the app.

### Recommended API key configuration for deployment

In your Streamlit app's settings, open **Secrets** and add:

```toml
GEMINI_API_KEY = "paste-your-google-ai-studio-api-key-here"
```

Save the secret and reboot the app if necessary. The application reads this secret automatically. It also allows a key to be entered in the sidebar.

Never upload your real API key in `app.py`, `requirements.txt`, `README.md`, or a public GitHub repository.

## Notes

- This is a sequential multi-stage workflow. It makes multiple Gemini API calls, so generation can take longer and use more API quota than a single-prompt application.
- The model selector includes Gemini model options; availability depends on the models enabled for your Google AI Studio API key.
- AI-generated content may contain mistakes. Students should verify important facts, formulas, and exam requirements against their course materials.
