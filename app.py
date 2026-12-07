import json

import anthropic
import streamlit as st
from pypdf import PdfReader

st.set_page_config(page_title="AI Study Helper", page_icon="📚")
st.title("📚 AI Study Helper")
st.write("Paste your notes or upload a PDF to get a summary and a quiz.")


def secret(name, default=""):
    # Reads a value from the hosting site's secure Secrets (online), or returns the default
    try:
        return st.secrets[name]
    except Exception:
        return default


api_key = secret("API_KEY")
base_url = secret("BASE_URL")
model = secret("MODEL", "claude-sonnet-5-5")

# On your own computer there are no secrets, so show boxes in the sidebar instead
if not api_key:
    api_key = st.sidebar.text_input("API key", type="password", placeholder="sk-...")
    base_url = st.sidebar.text_input("Base URL (optional)", placeholder="https://...")
    model = st.sidebar.text_input("Model name", value=model)


def read_pdf(file):
    reader = PdfReader(file)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def ask_ai(text, n_questions):
    client = anthropic.Anthropic(
        api_key=api_key.strip() or None,
        base_url=base_url.strip() or None,
    )
    prompt = f"""You are a study helper. Read the material below and reply with ONLY valid JSON
(no extra text, no code fences) in exactly this shape:
{{
  "summary": "a short summary in 4-6 sentences",
  "quiz": [
    {{
      "question": "...",
      "options": ["A", "B", "C", "D"],
      "answer": "must be exactly one of the options",
      "explanation": "one sentence on why"
    }}
  ]
}}
Write {n_questions} multiple-choice questions.

MATERIAL:
{text[:12000]}"""
    response = client.messages.create(
        model=model.strip(),
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = response.content[0].text.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


notes = st.text_area("Paste your notes here", height=200)
pdf = st.file_uploader("...or upload a PDF", type="pdf")
n_questions = st.slider("Number of questions", 3, 10, 5)

if st.button("Generate"):
    text = read_pdf(pdf) if pdf else notes
    if not api_key.strip():
        st.warning("Please paste your API key in the sidebar on the left first.")
    elif not text.strip():
        st.warning("Please paste some notes or upload a PDF first.")
    else:
        with st.spinner("Thinking..."):
            try:
                st.session_state["result"] = ask_ai(text, n_questions)
            except Exception as e:
                st.error(f"Something went wrong: {e}")

result = st.session_state.get("result")
if result:
    st.subheader("Summary")
    st.write(result["summary"])

    st.subheader("Quiz")
    answers = []
    for i, q in enumerate(result["quiz"]):
        choice = st.radio(f"{i + 1}. {q['question']}", q["options"], index=None, key=f"q{i}")
        answers.append(choice)

    if st.button("Check answers"):
        score = 0
        for q, a in zip(result["quiz"], answers):
            if a == q["answer"]:
                score += 1
                st.success(f"Correct: {q['question']}")
            else:
                st.error(f"Wrong: {q['question']}\nAnswer: {q['answer']}. {q['explanation']}")
        st.info(f"Your score: {score} / {len(result['quiz'])}")