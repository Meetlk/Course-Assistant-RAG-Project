from pypdf import PdfReader

reader = PdfReader("data/WEEK 1.pdf")
print("Total pages:", len(reader.pages))

for number, page in enumerate(reader.pages[:3], start=1):
    text = page.extract_text()
    print(f"\n--- Page {number} ({len(text)} characters) ---")
    print(text[:500])