import streamlit as st
from google.genai import errors
from search import describe, link
from ask import answer_details

st.set_page_config(page_title="Course Study Assistant")
st.title("Course Study Assistant")
st.caption(
    "Ask about the NPTEL course \"The Science of Happiness and Wellbeing\" in English, Hindi or Gujarati. "
    "Answers come only from the lecture slides and videos, and link to the exact moment in the lecture."
)

if "history" not in st.session_state:
    st.session_state.history = []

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

for item in st.session_state.history:
    with st.chat_message(item["role"]):
        show_message(item["text"], item["sources"])

question = st.chat_input("Ask a question about the course")
if question:
    st.session_state.history.append({"role": "user", "text": question, "sources": []})
    with st.chat_message("user"):
        show_message(question, [])

    with st.chat_message("assistant"):
        with st.spinner("Searching the lectures..."):
            try:
                reply, found, cited = answer_details(question)
                sources = [
                    {
                        "n": n,
                        "label": describe(found[n - 1]),
                        "url": link(found[n - 1]),
                        "video_id": found[n - 1].get("video_id"),
                        "start": found[n - 1].get("start", 0),
                    }
                    for n in cited
                ]
            except errors.ClientError:
                reply, sources = "The assistant has reached its free usage limit for now. Please try again later.", []
            except Exception:
                reply, sources = "Something went wrong while answering. Please try again.", []
        show_message(reply, sources, play_video=True)
    st.session_state.history.append({"role": "assistant", "text": reply, "sources": sources})
