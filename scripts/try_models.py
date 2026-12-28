import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(http_options=types.HttpOptions(timeout=60000))
config = types.GenerateContentConfig(thinking_config=types.ThinkingConfig(thinking_level="low"))

names = sorted(
    m.name.replace("models/", "") for m in client.models.list()
    if ("flash-lite" in m.name or "gemma" in m.name)
    and "generateContent" in (m.supported_actions or [])
)
print("Candidates:", names)

for name in names:
    start = time.time()
    try:
        reply = client.models.generate_content(
            model=name, contents="Reply with the single word: ready", config=config
        ).text
        print(f"{name}: OK in {time.time() - start:.1f}s -> {reply!r}")
    except Exception as error:
        print(f"{name}: FAILED -> {str(error)[:150]}")
    time.sleep(5)