import re
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from search import search, chunks, describe, link

load_dotenv()
client = genai.Client(http_options=types.HttpOptions(timeout=60000))
MODEL = "gemini-3.5-flash-lite"

PROMPT = """You are a study assistant for the course "The Science of Happiness and Wellbeing".
Answer the question using ONLY the numbered sources below. They are lecture slides and transcripts of what the professor said.
After each fact, cite the source number in square brackets, like [3].
Write your answer in the same language as the question (for example Hindi or Gujarati), keeping the source numbers like [3].
If the question assumes something that the sources contradict, say that the course does not say this, then explain what the sources actually say, with citations.
If the sources do not contain the answer, reply exactly: "I could not find this in the course material."
Do not use any outside knowledge.

Sources:
{context}

Question: {question}
"""

CONFIG = types.GenerateContentConfig(
    thinking_config=types.ThinkingConfig(thinking_level="low"),
)

def generate(prompt, model=MODEL):
    for attempt in range(3):
        try:
            text = client.models.generate_content(model=model, contents=prompt, config=CONFIG).text
            if text:
                return text
        except errors.ClientError:
            raise
        except Exception:
            time.sleep(5 * (attempt + 1))
    return "The model is busy right now. Please try again in a minute."

def normalize_citations(reply):
    def fix(match):
        return "[" + "".join(str(int(ch)) if ch.isdigit() else ch for ch in match.group(1)) + "]"
    return re.sub(r"\[([\d,\s]+)\]", fix, reply)

def answer_details(question):
    found = [chunks[i] for i in search(question, k=10, embedder="gemini", use_keywords=False)]
    context = "\n\n".join(f"[{n}] {describe(c)}\n{c['text']}" for n, c in enumerate(found, start=1))
    reply = normalize_citations(generate(PROMPT.format(context=context, question=question)))
    numbers = {int(n) for group in re.findall(r"\[([\d,\s]+)\]", reply) for n in re.findall(r"\d+", group)}
    cited = sorted(n for n in numbers if 1 <= n <= len(found))
    return reply, found, cited

def answer(question):
    reply, found, cited = answer_details(question)
    sources = "\n".join(f"[{n}] {describe(found[n - 1])}: {link(found[n - 1])}" for n in cited)
    return reply + ("\n\nSources:\n" + sources if sources else "")

if __name__ == "__main__":
    while True:
        question = input("\nQuestion (or 'quit'): ")
        if question == "quit":
            break
        if not question.strip():
            continue
        print("\n" + answer(question))