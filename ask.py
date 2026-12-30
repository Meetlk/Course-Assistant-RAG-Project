import re
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from search import search, chunks, describe, link

load_dotenv()
client = genai.Client(http_options=types.HttpOptions(timeout=60000))
MODEL = "gemini-3.5-flash-lite"
HELPER_MODEL = "gemini-3.1-flash-lite"

PROMPT = """You are a study assistant for the course "The Science of Happiness and Wellbeing".
Answer the question using ONLY the numbered sources below. They are lecture slides and transcripts of what the professor said.
After each fact, cite the source number in square brackets, like [3].
Write your answer in the same language as the question (for example Hindi or Gujarati), keeping the source numbers like [3].
If the question assumes something that the sources contradict, say that the course does not say this, then explain what the sources actually say, with citations.
If the sources do not contain the answer, reply exactly: "I could not find this in the course material."
Do not use any outside knowledge.
{conversation}
Sources:
{context}

Question: {question}
"""

CONVERSATION = """
The conversation so far is below, so you can understand what the question refers to.
Facts in your answer must still come only from the sources.

{history}
"""

REWRITE = """Below is a conversation between a student and a study assistant, followed by the student's new message.
Rewrite the new message as one complete question that can be understood without the conversation.
Keep it in the same language as the new message. If it is already complete on its own, return it unchanged.
Reply with only the question.

Conversation:
{history}

New message: {question}
"""

CONFIG = types.GenerateContentConfig(
    thinking_config=types.ThinkingConfig(thinking_level="low"),
)

def generate(prompt, model=MODEL, config=CONFIG):
    for attempt in range(3):
        try:
            text = client.models.generate_content(model=model, contents=prompt, config=config).text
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

def format_history(history, turns=2):
    lines = []
    for question, reply in history[-turns:]:
        lines.append(f"Student: {question}")
        lines.append(f"Assistant: {reply[:1200]}")
    return "\n".join(lines)

def respond(question, history=None):
    """Answer a question. history is a list of (question, answer) pairs from earlier in the chat."""
    search_query = question
    conversation = ""
    if history:
        past = format_history(history)
        rewritten = generate(REWRITE.format(history=past, question=question), model=HELPER_MODEL).strip()
        if rewritten and not rewritten.startswith("The model is busy"):
            search_query = rewritten
        conversation = CONVERSATION.format(history=past)

    found = [chunks[i] for i in search(search_query, k=10, embedder="gemini", use_keywords=False)]
    context = "\n\n".join(f"[{n}] {describe(c)}\n{c['text']}" for n, c in enumerate(found, start=1))
    prompt = PROMPT.format(conversation=conversation, context=context, question=question)
    reply = normalize_citations(generate(prompt))
    numbers = {int(n) for group in re.findall(r"\[([\d,\s]+)\]", reply) for n in re.findall(r"\d+", group)}
    cited = sorted(n for n in numbers if 1 <= n <= len(found))
    return {"reply": reply, "found": found, "cited": cited, "search_query": search_query}

def answer_details(question):
    result = respond(question)
    return result["reply"], result["found"], result["cited"]

def answer(question):
    reply, found, cited = answer_details(question)
    sources = "\n".join(f"[{n}] {describe(found[n - 1])}: {link(found[n - 1])}" for n in cited)
    return reply + ("\n\nSources:\n" + sources if sources else "")

if __name__ == "__main__":
    history = []
    while True:
        question = input("\nQuestion (or 'quit'): ")
        if question == "quit":
            break
        if not question.strip():
            continue
        result = respond(question, history)
        if result["search_query"] != question:
            print(f"(searched for: {result['search_query']})")
        sources = "\n".join(f"[{n}] {describe(result['found'][n - 1])}: {link(result['found'][n - 1])}" for n in result["cited"])
        print("\n" + result["reply"] + ("\n\nSources:\n" + sources if sources else ""))
        history.append((question, result["reply"]))