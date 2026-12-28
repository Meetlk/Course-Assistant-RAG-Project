import json
import time
from pathlib import Path
import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()
client = genai.Client()
MODEL = "gemini-embedding-2"

def embed_gemini(texts):
    contents = [types.Content(parts=[types.Part.from_text(text=t)]) for t in texts]
    result = client.models.embed_content(
        model=MODEL,
        contents=contents,
        config=types.EmbedContentConfig(output_dimensionality=768),
    )
    if len(result.embeddings) != len(texts):
        raise ValueError(f"Sent {len(texts)} texts but got {len(result.embeddings)} vectors back")
    vectors = np.array([e.values for e in result.embeddings])
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)

if __name__ == "__main__":
    chunks = json.loads(Path("chunks.json").read_text())
    docs = [f"title: {c['title']} | text: {c['text']}" for c in chunks]
    out = Path("embeddings_gemini.npy")
    done = list(np.load(out)) if out.exists() else []
    failures = 0

    while len(done) < len(docs) and failures < 5:
        batch = docs[len(done):len(done) + 20]
        try:
            done.extend(embed_gemini(batch))
        except errors.APIError as error:
            failures += 1
            print(f"API refused ({str(error)[:100]}). Waiting 60 seconds, attempt {failures} of 5")
            time.sleep(60)
            continue
        failures = 0
        np.save(out, np.array(done))
        print(f"{len(done)}/{len(docs)} embedded")
        time.sleep(15)

    if len(done) == len(docs):
        print("Finished.")
    else:
        print("Stopped early. Progress is saved; run this again later to continue.")