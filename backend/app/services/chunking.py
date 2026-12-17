
import re


def split_into_pages(text: str):
    """
    Split extracted PDF text into individual pages.
    The PDF processor uses markers such as [Page 1].
    """

    pattern = r"\[Page\s+(\d+)\]\s*"

    matches = list(re.finditer(pattern, text))

    if not matches:
        return [{
            "page_number": None,
            "text": text.strip()
        }]

    pages = []

    for index, match in enumerate(matches):

        start = match.end()

        if index + 1 < len(matches):
            end = matches[index + 1].start()
        else:
            end = len(text)

        page_text = text[start:end].strip()

        if page_text:
            pages.append({
                "page_number": int(match.group(1)),
                "text": page_text
            })

    return pages


def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 80
):
    """
    Divide document text into smaller chunks.

    chunk_size: Maximum approximate number of words.
    overlap: Number of words shared between consecutive chunks.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size."
        )

    pages = split_into_pages(text)

    chunks = []
    chunk_index = 0

    for page in pages:

        words = page["text"].split()

        start = 0

        while start < len(words):

            end = min(start + chunk_size, len(words))

            chunk_content = " ".join(words[start:end])

            chunks.append({
                "chunk_index": chunk_index,
                "page_number": page["page_number"],
                "content": chunk_content,
                "word_count": len(words[start:end])
            })

            chunk_index += 1

            if end == len(words):
                break

            start = end - overlap

    return chunks
