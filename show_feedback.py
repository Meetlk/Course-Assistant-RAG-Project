import json
from pathlib import Path

path = Path("feedback.jsonl")
if not path.exists():
    print("No feedback yet.")
    raise SystemExit

records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
up = sum(r["rating"] == "up" for r in records)
print(f"{len(records)} ratings: {up} up, {len(records) - up} down ({100 * up / len(records):.0f}% helpful)\n")

for r in records:
    if r["rating"] == "down":
        print(f"DOWN  {r['time']}  {r['question']}")
        print("      " + r["answer"][:200].replace("\n", " ") + "\n")