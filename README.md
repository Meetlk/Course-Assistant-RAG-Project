# Course Study Assistant

Ask a question about a full university course and get an answer drawn only from its lecture slides and videos, with a link to the exact moment in the lecture where the professor says it. It answers in English, Hindi or Gujarati, remembers the conversation so you can ask follow-up questions, and can quiz you on any lecture.

**Live demo:** https://happiness-course-assistant.streamlit.app/

<img width="925" height="730" alt="Screenshot 2026-12-28 at 7 08 26 PM" src="https://github.com/user-attachments/assets/8198d6e9-bb57-4c9a-a8d1-c63c5ad7128b" />
<img width="914" height="457" alt="Screenshot 2026-12-28 at 7 09 16 PM" src="https://github.com/user-attachments/assets/b425d106-bbc8-4878-967b-b854e03811b0" />


## Features
 
### Ask a question
 
- **Answers only from the course.** If the material does not contain the answer, it says "I could not find this in the course material" instead of guessing.
- **Cites every statement.** Slide sources give the week and page. Video sources link to YouTube at the second where the point is made, and the first cited video plays right below the answer, starting at that moment.
- **Corrects false assumptions.** Asked "Why does the professor say money always buys happiness?", it explains that the course does not say that, and what it says instead.
- **Works across languages.** A question in Hindi, Gujarati or Hindi typed in English letters finds the right English passage and is answered in the language it was asked in.
 
### Follow-up questions
 
The assistant remembers the last two exchanges, so you can ask "explain that more simply", "give me an example" or "explain in Gujarati" without repeating the topic. Before searching, a follow-up is rewritten into a complete question (for example, "explain that more simply" becomes "Explain learned helplessness more simply"), because a vague follow-up on its own would find nothing useful. The rule that every fact must come from the course still applies, and out-of-course questions are still refused in the middle of a conversation. "Start a new conversation" clears the history.
 
### Quiz me
 
Pick a lecture and a language (English, Hindi or Gujarati) and get five multiple-choice questions written from that lecture's slides and transcript. After you submit, you see your score, and every wrong answer shows the correct one, a one-line explanation, and a link to the moment in the video where it is explained. Each generated question is checked in code (four options, one valid answer, a real source) and discarded if it fails.
 
### Rate answers
 
Every answer has thumbs up and thumbs down buttons; the chosen one fills with colour. Ratings are saved to `feedback.jsonl`, and `python show_feedback.py` prints the totals, the share rated helpful, and every thumbs-down question so weak answers can be reviewed.
 
## How it works
 
1. **Chunking** (`build_chunks.py`). Each slide becomes one chunk (654). Each lecture's captions are cut into overlapping pieces of about 75 seconds (1,581), each remembering its lecture and start time.
2. **Embeddings** (`embed_gemini.py`). Every chunk is converted to a 768-number vector with Google's `gemini-embedding-2`, saved in `embeddings_gemini.npy`.
3. **Search** (`search.py`). The question is embedded the same way and compared with all 2,235 chunks; the 10 closest are kept.
4. **Answer** (`ask.py`). Those 10 chunks are numbered and given to `gemini-3.5-flash-lite` with instructions to answer only from them, cite each fact by number, answer in the question's language, correct false assumptions, and refuse if the answer is not there. For follow-ups, `gemini-3.1-flash-lite` first rewrites the question, and the recent conversation is added to the prompt.
5. **Quiz** (`quiz.py`). All chunks from the chosen lecture are numbered and sent to `gemini-3.5-flash-lite`, which returns the questions as structured JSON, each naming the source that holds its answer.
6. **Web page** (`app.py`). A Streamlit page with two tabs, "Ask a question" and "Quiz me".
 
## Project files
 
| File | Purpose |
|---|---|
| `app.py` | The web page |
| `ask.py` | Search plus answer, follow-up rewriting; `python ask.py` gives a terminal version |
| `quiz.py` | Quiz generation and checking |
| `search.py` | Embedding search over all chunks |
| `build_chunks.py` | Turns the slide PDFs and caption files into `chunks.json` |
| `embed_gemini.py` | Builds `embeddings_gemini.npy` (resumable, respects the free daily quota) |
| `fetch_transcripts.py` | Downloads the lecture captions from YouTube into `data/transcripts/` |
| `evaluate.py`, `tests.json`, `results.json` | The evaluation, its questions, and the latest results |
| `show_feedback.py` | Summarises the thumbs ratings |
| `scripts/` | One-off diagnostic scripts kept as a record of how problems were investigated |
 
## Evaluation
 
`evaluate.py` runs a fixed set of 30 questions (`tests.json`) through the whole system:
 
| Kind of question | Count |
|---|---|
| Answerable from a slide | 13 |
| Answerable only from what is said in a video | 8 |
| Built on a false assumption | 4 |
| Not in the course at all (two of them sound like course topics) | 5 |
 
Each answer goes through three checks:
 
1. **Correctness.** A second model grades the answer against a reference answer.
2. **Citations.** A second model is given the answer and the full text of every source it cited, and checks that each cited statement is really there.
3. **Video moment.** For video questions, the code checks that the answer cites the right lecture within two minutes of where the point is made.
 
Latest run, 28 December 2026:
 
| Check | Result |
|---|---|
| Course answers graded correct | 25 of 25 |
| Answers whose citations were all judged supported | 25 of 25 |
| Video questions citing the right moment | 8 of 8 |
| Outside questions refused | 5 of 5 |
 
Follow-up questions were tested by hand: three conversations (asking for a simpler explanation, asking for more examples, and switching to Gujarati) all stayed on topic and cited the right lecture, and an out-of-course question asked mid-conversation was refused. They are not yet part of the automated test set.
 
### What the evaluation changed
 
- **Embedding model.** On the first 13 questions, a lightweight local model put the right slide in the top 5 for 8 of 13; Gemini's embedding model did so for 12 of 13.
- **Keyword search.** Adding BM25 keyword search on top did not improve results on this test set, so it is switched off (the code is kept in `search.py`).
- **False assumptions.** The system sometimes refused false-premise questions instead of correcting them. A rule was added to the prompt, and three more such questions were added to the test set.
- **The judges make mistakes too.** In one run the citation check flagged a statement that is in fact in the cited transcript. A flag is a reason to look, not a verdict.
 
### Limits of this evaluation
 
- Thirty questions is a small set, and it was written by the project's builder, not by independent users.
- The graders are lightweight language models. A sample of 16 cited statements was also checked by hand against the transcripts, and all 16 were supported.
- Model output varies between runs, so a question can pass in one run and fail in another.
- Quiz questions are checked for structure but not graded for accuracy.
 
## Run it yourself
 
```
python -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
echo "GEMINI_API_KEY=your_key_here" > .env
python -m streamlit run app.py
```
 
A free Gemini API key from Google AI Studio is enough. `chunks.json` and `embeddings_gemini.npy` are included, so nothing needs to be rebuilt. The scripts in `scripts/` and the keyword and local-model options in `search.py` also need `model2vec` and `rank-bm25`.
 
## Limitations
 
- It covers one course.
- **It can only be as accurate as the captions.** For example, the captions for Lecture 22 name the para-athlete "Veena Malik" where the lecture slide credits Deepa Malik, and the assistant repeats the caption's version.
- **Follow-up questions can be slow.** A first question usually takes 5 to 15 seconds; a follow-up needs an extra model call and has sometimes taken over a minute.
- **Ratings on the live demo are not kept.** The hosted app loses `feedback.jsonl` whenever it restarts, so ratings are only saved when the app runs locally.
- Questions are sent to Google's Gemini API, so do not type personal information into it.
- On the free tier the demo can answer a few hundred questions a day; after that it shows a "try again later" message.
- Slide sources are cited by week and page, but the slide itself is not shown.
- The hosted demo goes to sleep when unused and takes a moment to wake up.
 
## Credits and licence
 
All course content (the slide text and lecture transcripts in `chunks.json` and `data/`) comes from the NPTEL course *The Science of Happiness and Wellbeing* by Prof. Priyadarshi Patnaik and Prof. Manas Kumar Mandal, IIT Kharagpur, published by NPTEL (https://nptel.ac.in). That content remains under NPTEL's Creative Commons licence and is reused here for a non-commercial educational project. The lecture videos are linked on YouTube, not copied.
