import numpy as np
from search import chunks, embeddings, embed, bm25, tokenize, search

question = "what is mindfulness?"
target = next(i for i, c in enumerate(chunks) if c["week"] == 6 and c["page"] == 21)

meaning = list(np.argsort(embeddings @ embed([question])[0])[::-1])
keyword = list(np.argsort(bm25.get_scores(tokenize(question)))[::-1])
combined = list(search(question, k=len(chunks)))

print("Target slide text:\n" + chunks[target]["text"])
print("\nRank by meaning: ", meaning.index(target) + 1)
print("Rank by keywords:", keyword.index(target) + 1)
print("Rank combined:   ", combined.index(target) + 1)

print("\nTop 10 combined:")
for i in combined[:10]:
    c = chunks[i]
    print(f"  Lecture {c['lecture']}, Week {c['week']} page {c['page']}: {c['text'][:60]!r}")