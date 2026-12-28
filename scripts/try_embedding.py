from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()

for name in ("gemini-embedding-2", "gemini-embedding-001"):
    try:
        result = client.models.embed_content(model=name, contents="What is happiness?")
        print(name, "works, vector length:", len(result.embeddings[0].values))
    except Exception as error:
        print(name, "failed:", str(error)[:200])