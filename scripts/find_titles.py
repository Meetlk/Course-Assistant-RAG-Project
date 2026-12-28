from pathlib import Path
from pypdf import PdfReader

for pdf_path in sorted(Path("data").glob("*.pdf")):
    reader = PdfReader(pdf_path)
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text()
        if "Indian Institute of Technology" in text:
            first_lines = [l.strip() for l in text.splitlines() if l.strip()][:2]
            print(pdf_path.name, "page", page_number, "->", " | ".join(first_lines))