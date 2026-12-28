import json
import re
from pathlib import Path
from pypdf import PdfReader

import csv

titles = {}
with open("data/videos.csv", newline="") as f:
    for row in csv.DictReader(f):
        titles[int(row["lecture"])] = row["title"]

def is_title_slide(lines):
    top = " ".join(lines[:3])
    return (
        re.match(r"Lecture\s*\d+", top) is not None
        or "Prof." in top
        or "Indian Institute of Technology" in " ".join(lines)
    )

chunks = []

for pdf_path in sorted(Path("data").glob("*.pdf")):
    week = int(re.search(r"\d+", pdf_path.stem).group())
    reader = PdfReader(pdf_path)
    lecture = None
    title_pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        lines = page.extract_text().splitlines()
        lines = [l.strip() for l in lines if len(l.strip()) > 1 and l.strip() != "NPTEL"]
        text = "\n".join(lines)

        if is_title_slide(lines):
            title_pages.append(page_number)
            lecture = (week - 1) * 5 + len(title_pages)

        if len(text) < 20:
            continue

        chunks.append({
            "file": pdf_path.name,
            "week": week,
            "page": page_number,
            "lecture": lecture,
            "text": text,
            "title": titles.get(lecture, ""),
            "source": "slide",
        })

    status = "OK" if len(title_pages) == 5 else "CHECK"
    print(f"Week {week}: {len(title_pages)} title slides at pages {title_pages} -> {status}")

LINES_PER_CHUNK = 10
STEP = 8

video_count = 0
for path in sorted(Path("data/transcripts").glob("lecture_*.json")):
    t = json.loads(path.read_text())
    lines = t["lines"]
    for i in range(0, len(lines), STEP):
        window = lines[i:i + LINES_PER_CHUNK]
        if i > 0 and len(window) <= LINES_PER_CHUNK - STEP:
            continue  # these last lines are already inside the previous chunk
        chunks.append({
            "source": "video",
            "week": (t["lecture"] - 1) // 5 + 1,
            "lecture": t["lecture"],
            "title": t["title"],
            "video_id": t["video_id"],
            "start": int(window[0]["start"]),
            "text": " ".join(l["text"].replace("\n", " ") for l in window),
        })
        video_count += 1
print("Video chunks:", video_count)

Path("chunks.json").write_text(json.dumps(chunks, indent=2, ensure_ascii=False))
print("Total chunks:", len(chunks))