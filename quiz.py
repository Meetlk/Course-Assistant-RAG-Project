import json
from google.genai import types
from search import chunks, describe, link
from ask import generate, MODEL

QUIZ = """You are writing a short quiz for a student of the course "The Science of Happiness and Wellbeing".
Using ONLY the numbered sources below, which come from one lecture, write {count} multiple-choice questions
that test understanding of the lecture's main ideas, not trivia such as names of slides or exact dates.
Mix easy and harder questions. Write everything in {language}.

Each question has exactly 4 options and exactly one correct option.
For each question, give the number of the source that contains the answer.

Reply with a JSON list, nothing else, in this form:
[{{"question": "...", "options": ["...", "...", "...", "..."], "answer": 0, "explanation": "one sentence", "source": 3}}]
"answer" is the position of the correct option, counting from 0.

Sources:
{context}
"""

QUIZ_CONFIG = types.GenerateContentConfig(
    response_mime_type="application/json",
    thinking_config=types.ThinkingConfig(thinking_level="low"),
)

def lectures():
    """Return {lecture number: title} for every lecture."""
    return {c["lecture"]: c["title"] for c in chunks if c.get("lecture")}

def make_quiz(lecture, language="English", count=5):
    material = [c for c in chunks if c["lecture"] == lecture]
    context = "\n\n".join(f"[{n}] {c['text']}" for n, c in enumerate(material, start=1))
    prompt = QUIZ.format(count=count, language=language, context=context)

    for attempt in range(2):
        text = generate(prompt, model=MODEL, config=QUIZ_CONFIG)
        try:
            raw = json.loads(text)
        except json.JSONDecodeError:
            continue
        questions = []
        for q in raw if isinstance(raw, list) else []:
            try:
                options = [str(o) for o in q["options"]]
                answer, source = int(q["answer"]), int(q["source"])
            except (KeyError, TypeError, ValueError):
                continue
            if len(options) == 4 and 0 <= answer < 4 and 1 <= source <= len(material) and q.get("question"):
                c = material[source - 1]
                questions.append({
                    "question": str(q["question"]),
                    "options": options,
                    "answer": answer,
                    "explanation": str(q.get("explanation", "")),
                    "source_label": describe(c),
                    "source_link": link(c) if c.get("source") == "video" else None,
                })
        if len(questions) >= 3:
            return questions[:count]
    return []




