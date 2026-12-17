from pathlib import Path
from app.services.pdf_processor import extract_pdf_text

BASE_DIR = Path(__file__).resolve().parent
pdf_path = BASE_DIR / "storage" / "uploads" / "test.pdf"

result = extract_pdf_text(str(pdf_path))

print("Success:", result["success"])
print("Message:", result["message"])
print("Total pages:", result["page_count"])

for page in result["pages"]:
    print(f"\n--- PAGE {page['page_number']} ---")
    print(page["text"])