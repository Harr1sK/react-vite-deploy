
from app.services.chunking import chunk_text

sample_text = """
[Page 1]
IT SUPPORT POLICY

Employees must contact the IT department
for technical support.

Password Policy

Employees must change their passwords
every 60 days.

[Page 2]
REMOTE WORKING POLICY

Employees may work remotely up to
three days per week with manager approval.

DATA SECURITY

All employees must enable MFA.
"""

chunks = chunk_text(
    sample_text,
    chunk_size=15,
    overlap=3
)

print("TOTAL CHUNKS:", len(chunks))

for chunk in chunks:

    print("\n-------------------------")

    print("Chunk:", chunk["chunk_index"])
    print("Page:", chunk["page_number"])
    print("Words:", chunk["word_count"])
    print("Content:", chunk["content"])
