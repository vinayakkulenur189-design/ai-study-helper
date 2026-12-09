import html
import json

import anthropic
import streamlit as st
from pypdf import PdfReader

st.set_page_config(page_title="AI Study Helper", page_icon="icon.png")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700;12..96,800&family=DM+Sans:wght@400;500;600&display=swap');

:root {
  --ink: #3b5bdb;
  --ink-dark: #2f49b0;
  --margin: #e5484d;
  --rule: rgba(90, 130, 220, 0.18);
  --good: #2f9e44;
  --bad: #e03131;
}

footer { visibility: hidden; }

/* Ruled notebook paper */
.stApp {
  font-family: 'DM Sans', sans-serif;
  background-image: repeating-linear-gradient(
    to bottom, transparent 0, transparent 31px, var(--rule) 31px, var(--rule) 32px
  );
}

/* Red margin line, drawn once when the page loads */
.block-container {
  max-width: 720px;
  padding: 2.5rem 1.2rem 4rem 2.8rem !important;
  position: relative;
}
.block-container::before {
  content: "";
  position: absolute;
  left: 1.3rem;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--margin);
  opacity: 0.55;
  pointer-events: none;
  transform-origin: top;
  animation: draw-margin 1.2s ease-out;
}
@keyframes draw-margin {
  from { transform: scaleY(0); }
  to { transform: scaleY(1); }
}
@media (prefers-reduced-motion: reduce) {
  .block-container::before { animation: none; }
}

div.hero h1 {
  font-family: 'Bricolage Grotesque', sans-serif !important;
  font-weight: 800 !important;
  font-size: 3rem !important;
  line-height: 1.05 !important;
  letter-spacing: -0.02em;
  padding: 0 !important;
  margin: 0 0 0.7rem 0 !important;
}
div.hero p {
  font-size: 1.1rem;
  line-height: 1.5;
  opacity: 0.8;
  max-width: 34rem;
  margin: 0 0 1.4rem 0;
}

/* The input panel */
[data-testid="stVerticalBlockBorderWrapper"] {
  border-radius: 10px;
  background: rgba(128, 128, 128, 0.05);
  box-shadow: 0 10px 30px -18px rgba(0, 0, 0, 0.35);
}

.card {
  border: 1px solid rgba(128, 128, 128, 0.3);
  border-top: 3px solid var(--ink);
  border-radius: 8px;
  padding: 1rem 1.2rem;
  margin: 0.7rem 0;
  background: rgba(128, 128, 128, 0.06);
  box-shadow: 0 10px 30px -18px rgba(0, 0, 0, 0.35);
  line-height: 1.6;
}
.card.good { border-left: 5px solid var(--good); }
.card.bad { border-left: 5px solid var(--bad); }
.card .q { font-weight: 600; margin-bottom: 0.3rem; }

.flash {
  border: 1px solid rgba(128, 128, 128, 0.35);
  border-top: 3px solid var(--ink);
  border-radius: 10px;
  padding: 1.8rem 1.4rem;
  min-height: 8rem;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  font-family: 'Bricolage Grotesque', sans-serif;
  font-size: 1.35rem;
  font-weight: 700;
  line-height: 1.3;
  background: rgba(128, 128, 128, 0.06);
  box-shadow: 0 14px 34px -20px rgba(0, 0, 0, 0.45);
}
.flash.answer {
  border-top-color: var(--good);
  font-family: 'DM Sans', sans-serif;
  font-size: 1.1rem;
  font-weight: 600;
  min-height: 4rem;
  margin-top: 0.7rem;
}

.score {
  font-family: 'Bricolage Grotesque', sans-serif;
  font-size: 4rem;
  font-weight: 800;
  line-height: 1;
  text-align: center;
  margin: 0.4rem 0 0.8rem 0;
}
.score small { font-size: 1.4rem; font-weight: 600; opacity: 0.6; }

.steps p { margin: 0 0 0.7rem 0; line-height: 1.5; }

.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
  border-radius: 8px;
  font-weight: 600;
  width: 100%;
  padding: 0.65rem 1rem;
  transition: transform 0.12s ease, box-shadow 0.12s ease;
}
button[kind="primary"],
button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"] {
  background: var(--ink) !important;
  border-color: var(--ink) !important;
  color: #ffffff !important;
  box-shadow: 0 8px 20px -10px var(--ink);
}
button[kind="primary"]:hover,
button[kind="primaryFormSubmit"]:hover,
[data-testid="stBaseButton-primary"]:hover,
[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background: var(--ink-dark) !important;
  border-color: var(--ink-dark) !important;
  transform: translateY(-1px);
}

textarea { border-radius: 8px !important; }
div[role="dialog"] { border-radius: 14px; }

@media (max-width: 640px) {
  div.hero h1 { font-size: 2.2rem !important; }
  .block-container { padding-left: 2.2rem !important; }
  .block-container::before { left: 1rem; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

st.markdown(
    """
<div class="hero">
  <h1>Turn your notes into a quiz</h1>
  <p>Paste your notes or upload a PDF. Get a summary, practice questions and flashcards in seconds.</p>
</div>
""",
    unsafe_allow_html=True,
)

SAMPLE_NOTES = """The water cycle describes how water moves between the Earth's surface and the atmosphere.

Evaporation: The Sun heats water in oceans, lakes and rivers, turning liquid water into water vapour that rises into the air. Plants also release water vapour through their leaves; this is called transpiration.

Condensation: As water vapour rises, it cools and turns back into tiny liquid droplets. These droplets gather to form clouds.

Precipitation: When the droplets in clouds grow heavy, they fall as rain, snow, sleet or hail.

Collection: Water that falls collects in oceans, lakes and rivers, or soaks into the ground as groundwater. Water that flows over land into rivers and seas is called runoff.

The Sun is the main source of energy that drives the water cycle. About 97% of Earth's water is in the oceans, which is salty."""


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


def ask_ai(text, n_questions, difficulty):
    client = anthropic.Anthropic(
        api_key=api_key.strip() or None,
        base_url=base_url.strip() or None,
    )
    prompt = f"""You are a study helper. Read the material below and reply with ONLY valid JSON
(no extra text, no code fences) in exactly this shape:
{{
  "summary": "a short summary in 4-6 sentences",
  "key_points": ["3 to 5 short key points"],
  "quiz": [
    {{
      "question": "...",
      "options": ["A", "B", "C", "D"],
      "answer": "must be exactly one of the options",
      "explanation": "one sentence on why"
    }}
  ]
}}
Write {n_questions} multiple-choice questions at {difficulty} difficulty.
Easy means direct recall, Medium means understanding, Hard means applying and comparing ideas.
Only ask about what is in the material.

MATERIAL:
{text[:12000]}"""
    response = client.messages.create(
        model=model.strip(),
        max_tokens=1000 + n_questions * 300,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = response.content[0].text.strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start != -1 and end != -1:
        raw = raw[start : end + 1]
    return json.loads(raw)


def clean_quiz(result):
    quiz = []
    items = result.get("quiz", []) if isinstance(result, dict) else []
    for q in items:
        if (
            isinstance(q, dict)
            and q.get("question")
            and q.get("answer")
            and isinstance(q.get("options"), list)
            and len(q["options"]) >= 2
        ):
            q["options"] = [str(o) for o in q["options"]]
            quiz.append(q)
    return quiz


def is_correct(pick, answer):
    return pick is not None and str(pick).strip().lower() == str(answer).strip().lower()


def build_download(result, quiz):
    lines = ["STUDY PACK", "", "SUMMARY", str(result.get("summary", "")), ""]
    points = result.get("key_points") or []
    if points:
        lines.append("KEY POINTS")
        lines += [f"- {p}" for p in points]
        lines.append("")
    lines.append("QUIZ")
    for i, q in enumerate(quiz, 1):
        lines.append(f"{i}. {q['question']}")
        lines += [f"   - {o}" for o in q["options"]]
        lines.append(f"   Answer: {q['answer']}")
        if q.get("explanation"):
            lines.append(f"   Why: {q['explanation']}")
        lines.append("")
    return "\n".join(lines)


esc = html.escape


# ---------- Pop-ups ----------
@st.dialog("How it works")
def welcome_dialog():
    st.markdown(
        """
<div class="steps">
<p><b>1.</b> Paste your notes or upload a PDF.</p>
<p><b>2.</b> Pick how many questions you want and how hard they should be.</p>
<p><b>3.</b> Get a summary, a quiz and flashcards to practise with.</p>
</div>
""",
        unsafe_allow_html=True,
    )
    st.caption("Tip: click Use example notes to see it work in one click.")
    if st.button("Start studying", type="primary"):
        st.rerun()


@st.dialog("Your score")
def results_dialog(score, total, review_html):
    st.markdown(
        f'<div class="score">{score}<small> / {total}</small></div>',
        unsafe_allow_html=True,
    )
    st.progress(score / total)
    if score / total >= 0.8:
        st.success("Great work. You know this material.")
    elif score / total >= 0.5:
        st.info("Good start. Review the questions you missed and try again.")
    else:
        st.info("Read the summary again, then retry the quiz.")
    st.markdown(review_html, unsafe_allow_html=True)


def card_move(step, total):
    current = st.session_state.get("card_i", 0)
    st.session_state["card_i"] = max(0, min(total - 1, current + step))
    st.session_state["card_show"] = False


def card_toggle():
    st.session_state["card_show"] = not st.session_state.get("card_show", False)


@st.dialog("Flashcards")
def flashcard_dialog(quiz):
    total = len(quiz)
    i = min(st.session_state.get("card_i", 0), total - 1)
    shown = st.session_state.get("card_show", False)
    q = quiz[i]
    st.progress((i + 1) / total)
    st.caption(f"Card {i + 1} of {total}")
    st.markdown(f'<div class="flash">{esc(str(q["question"]))}</div>', unsafe_allow_html=True)
    if shown:
        extra = f"<br><small>{esc(str(q['explanation']))}</small>" if q.get("explanation") else ""
        st.markdown(
            f'<div class="flash answer"><div>{esc(str(q["answer"]))}{extra}</div></div>',
            unsafe_allow_html=True,
        )
    c1, c2, c3 = st.columns(3)
    c1.button("Back", on_click=card_move, args=(-1, total), disabled=(i == 0))
    c2.button("Hide answer" if shown else "Show answer", on_click=card_toggle)
    c3.button("Next", on_click=card_move, args=(1, total), disabled=(i == total - 1))


# ---------- State ----------
if "notes_text" not in st.session_state:
    st.session_state["notes_text"] = ""
if "quiz_id" not in st.session_state:
    st.session_state["quiz_id"] = 0


def use_example():
    st.session_state["notes_text"] = SAMPLE_NOTES


# ---------- Input panel ----------
with st.container(border=True):
    tab_notes, tab_pdf = st.tabs(["Paste notes", "Upload PDF"])
    with tab_notes:
        notes = st.text_area(
            "Your notes",
            key="notes_text",
            height=190,
            placeholder="Paste what you are studying here...",
            label_visibility="collapsed",
        )
        st.button("Use example notes", on_click=use_example)
    with tab_pdf:
        pdf = st.file_uploader("Upload a PDF", type="pdf", label_visibility="collapsed")
        st.caption("The PDF needs selectable text. If you upload one, it is used instead of the pasted notes.")

    col1, col2 = st.columns(2)
    with col1:
        n_questions = st.slider("Questions", 3, 25, 5)
    with col2:
        difficulty = st.select_slider("Difficulty", options=["Easy", "Medium", "Hard"], value="Medium")

    go = st.button("Make my study pack", type="primary")

if go:
    text = ""
    pdf_failed = False
    if not api_key.strip():
        st.warning("Paste your API key in the sidebar on the left first.")
    else:
        if pdf is not None:
            try:
                text = read_pdf(pdf)
            except Exception:
                pdf_failed = True
                st.error("Could not read that PDF. Try pasting the text instead.")
        else:
            text = notes
        if not text.strip() and not pdf_failed:
            st.warning("Add some notes or a PDF with selectable text first.")
        elif text.strip():
            with st.status("Building your study pack...", expanded=False) as status:
                try:
                    st.session_state["result"] = ask_ai(text, n_questions, difficulty)
                    st.session_state["result_difficulty"] = difficulty
                    st.session_state["quiz_id"] += 1
                    status.update(label="Study pack ready", state="complete")
                    st.toast("Your study pack is ready.")
                except Exception as e:
                    status.update(label="Could not build the study pack", state="error", expanded=True)
                    st.error("Check your key and try again.")
                    st.code(str(e))

# ---------- Results ----------
result = st.session_state.get("result")
if result:
    quiz = clean_quiz(result)
    points = result.get("key_points") or []
    st.divider()

    m1, m2, m3 = st.columns(3)
    m1.metric("Questions", len(quiz))
    m2.metric("Key points", len(points))
    m3.metric("Difficulty", st.session_state.get("result_difficulty", "Medium"))

    t_sum, t_quiz, t_cards = st.tabs(["Summary", "Quiz", "Flashcards"])

    with t_sum:
        st.markdown(
            f'<div class="card">{esc(str(result.get("summary", "")))}</div>',
            unsafe_allow_html=True,
        )
        if points:
            st.subheader("Key points")
            for p in points:
                st.markdown(f"- {p}")

    with t_quiz:
        if not quiz:
            st.info("No quiz questions came back. Click Make my study pack to try again.")
        else:
            qid = st.session_state["quiz_id"]
            with st.form(f"quiz_{qid}"):
                picks = []
                for i, q in enumerate(quiz):
                    picks.append(
                        st.radio(
                            f"{i + 1}. {q['question']}",
                            q["options"],
                            index=None,
                            key=f"q{qid}_{i}",
                        )
                    )
                submitted = st.form_submit_button("Check answers", type="primary")

            if submitted:
                score = 0
                review = []
                for i, (q, pick) in enumerate(zip(quiz, picks), 1):
                    ok = is_correct(pick, q["answer"])
                    score += 1 if ok else 0
                    why = esc(str(q.get("explanation", "")))
                    if ok:
                        review.append(
                            f'<div class="card good"><div class="q">{i}. {esc(str(q["question"]))}</div>'
                            f"Correct: {esc(str(q['answer']))}</div>"
                        )
                    else:
                        yours = esc(str(pick)) if pick else "No answer"
                        review.append(
                            f'<div class="card bad"><div class="q">{i}. {esc(str(q["question"]))}</div>'
                            f"Your answer: {yours}<br>Correct answer: {esc(str(q['answer']))}<br>{why}</div>"
                        )
                if score / len(quiz) >= 0.8:
                    st.balloons()
                results_dialog(score, len(quiz), "".join(review))

    with t_cards:
        if not quiz:
            st.info("No flashcards yet.")
        else:
            st.caption("Read the question, say your answer out loud, then show the answer.")
            if st.button("Study as flashcards", type="primary"):
                st.session_state["card_i"] = 0
                st.session_state["card_show"] = False
                flashcard_dialog(quiz)

    st.download_button(
        "Download study pack (.txt)",
        data=build_download(result, quiz),
        file_name="study_pack.txt",
    )

st.caption("AI can make mistakes. Check important facts against your textbook.")

# Welcome pop-up, shown once per visit
if "seen_welcome" not in st.session_state:
    st.session_state["seen_welcome"] = True
    welcome_dialog()
