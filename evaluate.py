import json
import time
from pathlib import Path
from google.genai import errors
from search import describe
from ask import answer_details, generate

JUDGE_MODEL = "gemini-3.1-flash-lite"
PAUSE = 4

JUDGE = """You are grading a study assistant's answer.

Question: {question}
Reference answer: {reference}
Assistant's answer: {reply}

Grade the assistant's answer:
- CORRECT: it contains the key facts of the reference answer and does not contradict it. Extra correct detail is fine.
- PARTIAL: it contains some of the key facts but misses an important one.
- WRONG: it misses the key facts, contradicts the reference, or says it could not find the answer.

Reply with one word: CORRECT, PARTIAL or WRONG.
"""

CHECK = """You are checking the citations in a study assistant's answer.

Below are numbered sources, then the answer, which cites them like [2].
For every statement in the answer, check that the source it cites really says it.

Sources:
{sources}

Answer:
{reply}

If every cited statement is supported by its source, reply with one word: SUPPORTED.
Otherwise reply UNSUPPORTED, followed by the statement that is not supported.
"""

def first_word(text, allowed):
    words = text.strip().strip("*.:").split()
    word = words[0].strip("*.:,").upper() if words else ""
    return word if word in allowed else None

tests = json.loads(Path("tests.json").read_text())
results_path = Path("results.json")
results = json.loads(results_path.read_text()) if results_path.exists() else {}

for t in tests:
    q = t["question"]
    if q in results:
        continue
    print("Working on:", q, flush=True)
    try:
        reply, found, cited = answer_details(q)
        time.sleep(PAUSE)
        if reply.startswith("The model is busy"):
            print("   skipped (model busy), will retry on the next run")
            continue
        cited_chunks = [found[n - 1] for n in cited]
        result = {"reply": reply, "cited": [describe(c) for c in cited_chunks]}

        if t["lecture"] is None:
            result["grade"] = "CORRECT" if "could not find this" in reply.lower() else "WRONG"
        else:
            verdict = generate(JUDGE.format(question=q, reference=t["answer"], reply=reply), model=JUDGE_MODEL)
            result["grade"] = first_word(verdict, ("CORRECT", "PARTIAL", "WRONG"))
            result["right_lecture_found"] = any(c["lecture"] == t["lecture"] for c in found)
            time.sleep(PAUSE)
            if cited_chunks:
                sources = "\n\n".join(f"[{n}] {found[n - 1]['text']}" for n in cited)
                check = generate(CHECK.format(sources=sources, reply=reply), model=JUDGE_MODEL)
                result["citations"] = first_word(check, ("SUPPORTED", "UNSUPPORTED"))
                result["citation_note"] = check.strip()[:400]
                time.sleep(PAUSE)
            if "start" in t:
                result["video_moment_cited"] = any(
                    c.get("source") == "video"
                    and c["lecture"] == t["lecture"]
                    and abs(c["start"] - t["start"]) <= 120
                    for c in cited_chunks
                )
    except errors.ClientError as error:
        print("Google refused the request:", str(error))
        break
    except Exception as error:
        print(f"   skipped ({type(error).__name__}), will retry on the next run")
        continue

    if result["grade"] is None or result.get("citations", "ok") is None:
        print("   skipped (no clear verdict from the judge), will retry on the next run")
        continue
    results[q] = result
    results_path.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    extras = [f"citations {result['citations']}"] if "citations" in result else []
    if "video_moment_cited" in result:
        extras.append("right video moment cited" if result["video_moment_cited"] else "RIGHT VIDEO MOMENT NOT CITED")
    print(f"   {result['grade']}" + (", " + ", ".join(extras) if extras else ""))

done = [(t, results[t["question"]]) for t in tests if t["question"] in results]
course = [r for t, r in done if t["lecture"] is not None]
outside = [r for t, r in done if t["lecture"] is None]
with_citations = [r for r in course if "citations" in r]
video = [r for r in course if "video_moment_cited" in r]

print(f"\nGraded {len(done)} of {len(tests)} questions")
for g in ("CORRECT", "PARTIAL", "WRONG"):
    print(f"  Course answers {g}: {sum(r['grade'] == g for r in course)}/{len(course)}")
print(f"  Right lecture in top 10: {sum(r['right_lecture_found'] for r in course)}/{len(course)}")
print(f"  Answers whose citations are all supported: {sum(r['citations'] == 'SUPPORTED' for r in with_citations)}/{len(with_citations)}")
print(f"  Video questions citing the right moment: {sum(r['video_moment_cited'] for r in video)}/{len(video)}")
print(f"  Outside questions correctly refused: {sum(r['grade'] == 'CORRECT' for r in outside)}/{len(outside)}")

print("\nTo look at by hand:")
for t, r in done:
    problems = []
    if r["grade"] != "CORRECT":
        problems.append(r["grade"])
    if r.get("citations") == "UNSUPPORTED":
        problems.append("citation: " + r["citation_note"][:150])
    if r.get("video_moment_cited") is False:
        problems.append("right video moment not cited")
    if problems:
        print(f"  {t['question']}\n     " + "; ".join(problems))
