import json
import re
from functools import lru_cache
from pathlib import Path
import numpy as np
from embed_gemini import embed_gemini

chunks = json.loads(Path("chunks.json").read_text())
gemini_embeddings = np.load("embeddings_gemini.npy")
assert len(gemini_embeddings) == len(chunks), "embeddings_gemini.npy does not match chunks.json; run embed_gemini.py"

def describe(c):
    if c.get("source") == "video":
        minutes, seconds = divmod(c["start"], 60)
        return f"Lecture {c['lecture']} video at {minutes}:{seconds:02d}"
    return f"Lecture {c['lecture']} slides, Week {c['week']} page {c['page']}"

def link(c):
    if c.get("source") == "video":
        return f"https://www.youtube.com/watch?v={c['video_id']}&t={c['start']}s"
    return f"{c['file']}, page {c['page']}"

@lru_cache(maxsize=512)
def embed_question(question):
    return embed_gemini([f"task: search result | query: {question}"])[0]

# ---------------------------------------------------------------------------
# Optional parts, used only for experiments. They load the first time they are
# asked for, so the web app never pays for them.
# ---------------------------------------------------------------------------

STOP = set("a an the is are was were do does did what which who why how where when "
           "of in on to for and or from with by it its be been being that this these "
           "those as at not no can could would should will have has had people even".split())

def stem(word):
    for ending in ("iness", "ing", "ies", "es", "s", "y"):
        if word.endswith(ending) and len(word) - len(ending) >= 4:
            return word[:-len(ending)]
    return word

def tokenize(text):
    words = re.findall(r"[a-z]+", text.lower())
    return [stem(w) for w in words if w not in STOP]

def documents():
    return [f"{c['title']}\n{c['text']}" for c in chunks]

@lru_cache(maxsize=1)
def keyword_index():
    from rank_bm25 import BM25Okapi
    return BM25Okapi([tokenize(d) for d in documents()], b=0.3)

@lru_cache(maxsize=1)
def local_model():
    from model2vec import StaticModel
    model = StaticModel.from_pretrained("minishlab/potion-retrieval-32M")

    def embed(texts):
        vectors = model.encode(texts)
        norms = np.linalg.norm(vectors, axis=-1, keepdims=True)
        norms[norms == 0] = 1
        return vectors / norms

    path = Path("embeddings.npy")
    embeddings = np.load(path) if path.exists() else None
    if embeddings is None or len(embeddings) != len(chunks):
        embeddings = embed(documents())
        np.save(path, embeddings)
    return embed, embeddings

def search(question, k=10, embedder="gemini", use_keywords=False):
    if embedder == "gemini":
        meaning_scores = gemini_embeddings @ embed_question(question)
    else:
        embed, embeddings = local_model()
        meaning_scores = embeddings @ embed([question])[0]

    rankings = [np.argsort(meaning_scores)[::-1]]
    if use_keywords:
        rankings.append(np.argsort(keyword_index().get_scores(tokenize(question)))[::-1])

    combined = np.zeros(len(chunks))
    for ranking in rankings:
        for position, i in enumerate(ranking):
            combined[i] += 1 / (60 + position)
    return np.argsort(combined)[::-1][:k]

if __name__ == "__main__":
    while True:
        question = input("\nQuestion (or 'quit'): ")
        if question == "quit":
            break
        if not question.strip():
            continue
        for i in search(question):
            c = chunks[i]
            print(f"\n{describe(c)}: {c['title']}")
            print(c["text"][:200])
