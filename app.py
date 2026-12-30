import json
from datetime import datetime, timezone
from pathlib import Path
import streamlit as st
from google.genai import errors
from search import describe, link
from ask import respond
from quiz import lectures, make_quiz

FEEDBACK_FILE = Path("feedback.jsonl")

st.set_page_config(page_title="Course Study Assistant")
st.title("Course Study Assistant")
st.caption(
    "Ask about the NPTEL course \"The Science of Happiness and Wellbeing\" in English, Hindi or Gujarati. "
    "Answers come only from the lecture slides and videos, and link to the exact moment in the lecture."
)

if "history" not in st.session_state:
    st.session_state.history = []

# ---------------------------------------------------------------- helpers

def show_message(text, sources, play_video=False):
    st.markdown(text.replace("$", "\\$"))
    if not sources:
        return
    st.markdown("**Sources**")
    for s in sources:
        if s["video_id"]:
            st.markdown(f"**{s['n']}.** [{s['label']}]({s['url']})")
        else:
            st.markdown(f"**{s['n']}.** {s['label']}")
    first_video = next((s for s in sources if s["video_id"]), None)
    if play_video and first_video:
        st.video(f"https://www.youtube.com/watch?v={first_video['video_id']}", start_time=first_video["start"])

def save_feedback(index):
    rating = st.session_state.get(f"feedback_{index}")
    if rating is None:
        return
    answer = st.session_state.history[index]
    question = st.session_state.history[index - 1]
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question": question["text"],
        "answer": answer["text"],
        "rating": "up" if rating == 1 else "down",
    }
    with FEEDBACK_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

def ask(question):
    past = [
        (st.session_state.history[i]["text"], st.session_state.history[i + 1]["text"])
        for i in range(0, len(st.session_state.history) - 1, 2)
    ]
    try:
        result = respond(question, past)
        sources = [
            {
                "n": n,
                "label": describe(result["found"][n - 1]),
                "url": link(result["found"][n - 1]),
                "video_id": result["found"][n - 1].get("video_id"),
                "start": result["found"][n - 1].get("start", 0),
            }
            for n in result["cited"]
        ]
        return result["reply"], sources
    except errors.ClientError:
        return "The assistant has reached its free usage limit for now. Please try again later.", []
    except Exception:
        return "Something went wrong while answering. Please try again.", []

# ---------------------------------------------------------------- pages

ask_tab, quiz_tab = st.tabs(["Ask a question", "Quiz me"])

with ask_tab:
    newest = len(st.session_state.history) - 1
    for index, item in enumerate(st.session_state.history):
        with st.chat_message(item["role"]):
            show_message(item["text"], item["sources"], play_video=(index == newest))
            if item["role"] == "assistant" and item["sources"]:
                st.feedback("thumbs", key=f"feedback_{index}", on_change=save_feedback, args=(index,))

    if st.session_state.history and st.button("Start a new conversation"):
        st.session_state.history = []
        st.rerun()

    question = st.chat_input("Ask a question about the course")
    if question:
        with st.spinner("Searching the lectures..."):
            reply, sources = ask(question)
        st.session_state.history.append({"role": "user", "text": question, "sources": []})
        st.session_state.history.append({"role": "assistant", "text": reply, "sources": sources})
        st.rerun()

with quiz_tab:
    titles = lectures()
    lecture = st.selectbox(
        "Lecture",
        sorted(titles),
        format_func=lambda n: f"Lecture {n}: {titles[n]}",
    )
    language = st.radio("Language", ["English", "Hindi", "Gujarati"], horizontal=True)

    if st.button("Make a quiz"):
        with st.spinner("Writing questions from the lecture..."):
            try:
                st.session_state.quiz = make_quiz(lecture, language)
            except errors.ClientError:
                st.session_state.quiz = None
                st.error("The assistant has reached its free usage limit for now. Please try again later.")
        st.session_state.quiz_lecture = lecture
        st.session_state.quiz_round = st.session_state.get("quiz_round", 0) + 1
        st.session_state.quiz_submitted = False

    quiz = st.session_state.get("quiz")
    if quiz == []:
        st.warning("Could not make a quiz this time. Please try again.")
    elif quiz:
        round_id = st.session_state.quiz_round
        st.subheader(f"Quiz on Lecture {st.session_state.quiz_lecture}")
        with st.form(f"quiz_{round_id}"):
            for i, q in enumerate(quiz):
                st.radio(f"**{i + 1}. {q['question']}**", q["options"], index=None, key=f"q_{round_id}_{i}")
            if st.form_submit_button("Check my answers"):
                st.session_state.quiz_submitted = True

        if st.session_state.quiz_submitted:
            score = 0
            for i, q in enumerate(quiz):
                chosen = st.session_state.get(f"q_{round_id}_{i}")
                correct = q["options"][q["answer"]]
                where = f"[{q['source_label']}]({q['source_link']})" if q["source_link"] else q["source_label"]
                if chosen == correct:
                    score += 1
                    st.success(f"{i + 1}. Correct. {q['explanation']}")
                else:
                    picked = f"You chose \"{chosen}\". " if chosen else "Not answered. "
                    st.error(f"{i + 1}. {picked}The answer is \"{correct}\". {q['explanation']} Review: {where}")
            st.markdown(f"### Score: {score} of {len(quiz)}")

