import datetime
import html
import json
import threading

import anthropic
import streamlit as st
from pypdf import PdfReader

st.set_page_config(page_title="AI Study Helper", page_icon="icon.png")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Caveat:wght@500;600;700&family=DM+Sans:wght@400;500;600&display=swap');

:root {
  --ink: #1f2a44;
  --pen: #1b2f8f;
  --red: #d6303a;
  --margin: #e5484d;
  --rule: rgba(86, 128, 205, 0.28);
  --paper: #fffef8;
  --desk: #c7d2e0;
  --good: #2f9e44;
  --bad: #d6303a;
}

footer { visibility: hidden; }

/* The desk */
.stApp {
  font-family: 'DM Sans', sans-serif;
  background-image: repeating-linear-gradient(
    90deg, rgba(0, 0, 0, 0.035) 0, rgba(0, 0, 0, 0.035) 2px, transparent 2px, transparent 9px
  );
}

/* The sheet of paper: texture, ruled lines, stacked pages underneath */
.block-container {
  max-width: 780px;
  margin: 1.5rem auto 3rem auto !important;
  padding: 2.6rem 1.8rem 3rem 4.6rem !important;
  position: relative;
  background-color: var(--paper);
  background-image:
    url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.8' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.4 0 0 0 0 0.35 0 0 0 0 0.3 0 0 0 0.08 0'/></filter><rect width='100%25' height='100%25' filter='url(%23n)'/></svg>"),
    repeating-linear-gradient(to bottom, transparent 0, transparent 31px, var(--rule) 31px, var(--rule) 32px);
  background-size: 160px 160px, auto;
  background-position: 0 0, 0 5.4rem;
  border-radius: 3px;
  box-shadow:
    0 0 0 1px rgba(0, 0, 0, 0.06),
    3px 4px 0 0 #f4f0e6,
    6px 8px 0 0 #e9e3d3,
    0 22px 40px -14px rgba(0, 0, 0, 0.45);
}

/* Double red margin line, drawn once on load */
.block-container::before {
  content: "";
  position: absolute;
  left: 3.3rem;
  top: 0;
  bottom: 0;
  width: 7px;
  background: linear-gradient(90deg, var(--margin) 0 2px, transparent 2px 5px, var(--margin) 5px 7px);
  opacity: 0.6;
  pointer-events: none;
  transform-origin: top;
  animation: draw-margin 1.2s ease-out;
}
@keyframes draw-margin {
  from { transform: scaleY(0); }
  to { transform: scaleY(1); }
}

/* Three punched binder holes */
.block-container::after {
  content: "";
  position: absolute;
  left: 0.7rem;
  top: 0;
  bottom: 0;
  width: 30px;
  pointer-events: none;
  background:
    radial-gradient(circle at 50% 110px, var(--desk) 0 9px, rgba(0, 0, 0, 0.3) 9px 11px, transparent 11.5px),
    radial-gradient(circle at 50% 50%, var(--desk) 0 9px, rgba(0, 0, 0, 0.3) 9px 11px, transparent 11.5px),
    radial-gradient(circle at 50% calc(100% - 110px), var(--desk) 0 9px, rgba(0, 0, 0, 0.3) 9px 11px, transparent 11.5px);
}

@media (prefers-reduced-motion: reduce) {
  .block-container::before { animation: none; }
}

/* Title, written by hand */
div.hero { position: relative; }
div.hero h1 {
  font-family: 'Caveat', cursive !important;
  font-weight: 700 !important;
  font-size: 3.6rem !important;
  line-height: 0.95 !important;
  color: var(--pen) !important;
  padding: 0 9rem 0 0 !important;
  margin: 0 0 0.5rem 0 !important;
  transform: rotate(-0.8deg);
}
div.hero h1::after {
  content: "";
  display: block;
  height: 10px;
  margin-top: 6px;
  width: min(100%, 360px);
  background: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='60' height='10' viewBox='0 0 60 10'><path d='M0 5 Q7.5 0 15 5 T30 5 T45 5 T60 5' fill='none' stroke='%23E5484D' stroke-width='2.2' stroke-linecap='round'/></svg>") repeat-x;
  background-size: 60px 10px;
}
div.hero p {
  font-size: 1.1rem;
  line-height: 1.5;
  max-width: 32rem;
  margin: 0.8rem 0 1.6rem 0;
}

/* Sticky note with a piece of tape */
.sticky {
  position: absolute;
  right: -0.4rem;
  top: -0.6rem;
  width: 8.6rem;
  padding: 1.1rem 0.9rem 1rem 0.9rem;
  background: #fff176;
  color: #4a3b00;
  font-family: 'Caveat', cursive;
  font-size: 1.3rem;
  line-height: 1.1;
  transform: rotate(4deg);
  box-shadow: 0 1px 1px rgba(0, 0, 0, 0.15), 0 10px 16px -8px rgba(0, 0, 0, 0.4);
}
.sticky::before {
  content: "";
  position: absolute;
  top: -10px;
  left: 50%;
  width: 3.4rem;
  height: 20px;
  transform: translateX(-50%) rotate(-3deg);
  background: rgba(255, 255, 255, 0.6);
  border: 1px solid rgba(0, 0, 0, 0.05);
}

/* Handwritten headings and tabs */
div[data-testid="stMarkdownContainer"] h3 {
  font-family: 'Caveat', cursive !important;
  font-size: 2rem !important;
  font-weight: 700 !important;
  color: var(--pen) !important;
}
button[data-baseweb="tab"] p {
  font-family: 'Caveat', cursive !important;
  font-size: 1.45rem !important;
  font-weight: 600 !important;
}
hr { border-top: 2px dashed rgba(60, 80, 150, 0.3) !important; }

/* Fill-in box with a pencil outline */
[data-testid="stVerticalBlockBorderWrapper"] {
  border: 1.5px dashed rgba(60, 80, 150, 0.4) !important;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.55);
}

/* Index-card notes */
.card {
  border: 1px solid #e3dccb;
  border-radius: 3px;
  padding: 1rem 1.2rem;
  margin: 0.8rem 0;
  background: #ffffff;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.12), 0 10px 18px -12px rgba(0, 0, 0, 0.3);
  line-height: 1.6;
}
.card.note { position: relative; margin-top: 1.5rem; }
.card.note::before {
  content: "";
  position: absolute;
  top: -12px;
  left: 50%;
  width: 90px;
  height: 22px;
  transform: translateX(-50%) rotate(-2deg);
  background: rgba(255, 244, 170, 0.8);
  border: 1px solid rgba(0, 0, 0, 0.05);
}
.card.good { border-left: 5px solid var(--good); }
.card.bad { border-left: 5px solid var(--bad); }
.card .q { font-weight: 600; margin-bottom: 0.3rem; }

/* Highlighter */
.hl {
  background: linear-gradient(to bottom, transparent 40%, rgba(255, 235, 59, 0.75) 40%, rgba(255, 235, 59, 0.75) 90%, transparent 90%);
  padding: 0 0.15rem;
}

/* Flashcards */
.flash {
  position: relative;
  border: 1px solid #dad3c1;
  border-radius: 6px;
  min-height: 9rem;
  padding: 2.6rem 1.4rem 1.4rem 1.4rem;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  font-family: 'Caveat', cursive;
  font-size: 1.9rem;
  font-weight: 600;
  line-height: 1.15;
  color: var(--pen);
  background-color: #ffffff;
  background-image: repeating-linear-gradient(to bottom, transparent 0, transparent 31px, var(--rule) 31px, var(--rule) 32px);
  background-position: 0 2.4rem;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.15), 0 14px 26px -16px rgba(0, 0, 0, 0.5);
}
.flash::before {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  top: 2.1rem;
  height: 2px;
  background: var(--margin);
  opacity: 0.6;
}
.flash.answer {
  background-color: #fff9c4;
  background-image: none;
  min-height: 5rem;
  margin-top: 0.8rem;
  padding: 1.2rem;
  font-size: 1.6rem;
  color: #4a3b00;
}
.flash.answer::before { display: none; }
.flash small { font-family: 'DM Sans', sans-serif; font-size: 0.9rem; font-weight: 400; }

/* Red pen grading */
.grade-wrap { text-align: center; margin: 0.8rem 0 0.4rem 0; }
.grade {
  display: inline-block;
  font-family: 'Caveat', cursive;
  font-size: 4rem;
  font-weight: 700;
  line-height: 1.1;
  color: var(--red);
  padding: 0.1rem 1.5rem;
  border: 3px solid var(--red);
  border-radius: 55% 45% 52% 48% / 48% 55% 45% 52%;
  transform: rotate(-4deg);
}
.grade span { font-size: 2rem; opacity: 0.8; }
.pen {
  font-family: 'Caveat', cursive;
  font-size: 1.8rem;
  color: var(--red);
  text-align: center;
  transform: rotate(-1deg);
  margin: 0.4rem 0 0.8rem 0;
}

.steps p {
  font-family: 'Caveat', cursive;
  font-size: 1.5rem;
  line-height: 1.2;
  margin: 0 0 0.6rem 0;
  color: var(--pen);
}

/* Buttons: a ballpoint-blue primary, a pencil outline for the rest */
.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
  border-radius: 6px;
  font-weight: 600;
  width: 100%;
  padding: 0.65rem 1rem;
  background: #fbf8ef;
  border: 1.5px solid rgba(31, 42, 68, 0.35);
  transition: transform 0.12s ease, box-shadow 0.12s ease;
}
button[kind="primary"],
button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"] {
  background: #2b4acb !important;
  border-color: #2b4acb !important;
  color: #ffffff !important;
  box-shadow: 0 3px 0 #1d338f;
}
button[kind="primary"]:hover,
button[kind="primaryFormSubmit"]:hover,
[data-testid="stBaseButton-primary"]:hover,
[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background: #2440b3 !important;
  transform: translateY(1px);
  box-shadow: 0 2px 0 #1d338f;
}

textarea { border-radius: 6px !important; }
div[role="dialog"] { border-radius: 10px; background: var(--paper) !important; }

@media (max-width: 640px) {
  div.hero h1 { font-size: 2.7rem !important; padding-right: 0 !important; }
  .sticky { display: none; }
  .block-container { padding-left: 3.5rem !important; padding-right: 1rem !important; }
  .block-container::before { left: 2.4rem; }
  .block-container::after { left: 0.2rem; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

st.markdown(
    """
<div class="hero">
  <div class="sticky">Try the example notes first!</div>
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

# Usage limits only apply to the online app (where your key is in Secrets)
limits_on = bool(api_key)
try:
    SESSION_LIMIT = int(secret("SESSION_LIMIT", 5))  # study packs per visitor per visit
    DAILY_LIMIT = int(secret("DAILY_LIMIT", 100))  # study packs per day, all visitors together
except Exception:
    SESSION_LIMIT, DAILY_LIMIT = 5, 100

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


@st.cache_resource
def usage_store():
    # Lives in the app's memory, shared by all visitors. It resets if the app restarts.
    return {"lock": threading.Lock(), "day": "", "count": 0}


def reserve_slot():
    """Returns a message if the visitor is blocked, or None if they may continue."""
    store = usage_store()
    with store["lock"]:
        today = datetime.date.today().isoformat()
        if store["day"] != today:
            store["day"], store["count"] = today, 0
        if store["count"] >= DAILY_LIMIT:
            return "Today's free study packs are all used up. Please come back tomorrow."
        if st.session_state.get("used", 0) >= SESSION_LIMIT:
            return "You have used your free study packs for this visit. Please come back later."
        store["count"] += 1
        st.session_state["used"] = st.session_state.get("used", 0) + 1
    return None


def release_slot():
    # Give the slot back if the AI call failed, so errors do not use up the limit
    store = usage_store()
    with store["lock"]:
        store["count"] = max(0, store["count"] - 1)
        st.session_state["used"] = max(0, st.session_state.get("used", 0) - 1)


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
    pct = score / total
    st.markdown(
        f'<div class="grade-wrap"><div class="grade">{score}<span> / {total}</span></div></div>',
        unsafe_allow_html=True,
    )
    if pct >= 0.8:
        note = "Great work. You know this material."
    elif pct >= 0.5:
        note = "Good start. Review the ones you missed."
    else:
        note = "Read the summary again, then retry."
    st.markdown(f'<div class="pen">{note}</div>', unsafe_allow_html=True)
    st.progress(pct)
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
            blocked = reserve_slot() if limits_on else None
            if blocked:
                st.warning(blocked)
            else:
                with st.status("Building your study pack...", expanded=False) as status:
                    try:
                        st.session_state["result"] = ask_ai(text, n_questions, difficulty)
                        st.session_state["result_difficulty"] = difficulty
                        st.session_state["quiz_id"] += 1
                        status.update(label="Study pack ready", state="complete")
                        st.toast("Your study pack is ready.")
                    except Exception as e:
                        if limits_on:
                            release_slot()
                        status.update(label="Could not build the study pack", state="error", expanded=True)
                        st.error("Something went wrong. Please try again in a moment.")
                        if not limits_on:
                            st.code(str(e))  # technical details only when testing on your own computer

if limits_on:
    left = max(0, SESSION_LIMIT - st.session_state.get("used", 0))
    st.caption(f"Free study packs left in this visit: {left}")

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
            f'<div class="card note">{esc(str(result.get("summary", "")))}</div>',
            unsafe_allow_html=True,
        )
        if points:
            st.subheader("Key points")
            for p in points:
                st.markdown(f'- <span class="hl">{esc(str(p))}</span>', unsafe_allow_html=True)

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
