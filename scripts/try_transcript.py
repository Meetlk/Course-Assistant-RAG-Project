from youtube_transcript_api import YouTubeTranscriptApi

video_id = "5LT0AlIWz0U"   # Lecture 18: Money and Happiness
api = YouTubeTranscriptApi()

print("Available captions:")
for t in api.list(video_id):
    kind = "auto-generated" if t.is_generated else "written by a person"
    print(f"  {t.language} ({t.language_code}), {kind}")

lines = api.fetch(video_id, languages=["en"]).to_raw_data()
print("\nCaption lines:", len(lines))
print("Video length covered:", round((lines[-1]["start"] + lines[-1]["duration"]) / 60), "minutes")
for line in lines[:8]:
    print(f"  [{line['start']:7.1f}s] {line['text']}")