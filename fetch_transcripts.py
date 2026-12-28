import csv
import json
import time
from pathlib import Path
from youtube_transcript_api import YouTubeTranscriptApi, CouldNotRetrieveTranscript, IpBlocked, RequestBlocked

api = YouTubeTranscriptApi()
out_dir = Path("data/transcripts")
out_dir.mkdir(exist_ok=True)

with open("data/videos.csv", newline="") as f:
    videos = list(csv.DictReader(f))

for row in videos:
    lecture = int(row["lecture"])
    out_path = out_dir / f"lecture_{lecture:02d}.json"
    if out_path.exists():
        continue
    video_id = row["url"].split("v=")[1]
    try:
        transcript = api.fetch(video_id, languages=["en"])
    except CouldNotRetrieveTranscript as error:
        print(f"Lecture {lecture}: FAILED ({type(error).__name__})")
        if isinstance(error, (IpBlocked, RequestBlocked)):
            print("YouTube is refusing requests. Stopping here; try again later.")
            break
        break
    lines = transcript.to_raw_data()
    out_path.write_text(json.dumps({
        "lecture": lecture,
        "title": row["title"],
        "video_id": video_id,
        "auto_generated": transcript.is_generated,
        "lines": lines,
    }, indent=2, ensure_ascii=False))
    minutes = round((lines[-1]["start"] + lines[-1]["duration"]) / 60)
    kind = "auto-generated" if transcript.is_generated else "verified"
    print(f"Lecture {lecture}: {len(lines)} lines, {minutes} minutes, {kind}")
    time.sleep(2)

print("\nSaved:", len(list(out_dir.glob("lecture_*.json"))), "of", len(videos))