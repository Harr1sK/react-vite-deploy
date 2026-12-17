
import pymupdf
from pathlib import Path


# ==================================================
# PDF PROCESSOR
# ==================================================

class PDFProcessingError(Exception):
    """Raised when a PDF cannot be processed."""
    pass


def extract_pdf_text(source):

    try:
        # Support both local files and PDF bytes.
        if isinstance(source, (bytes, bytearray)):
            pdf = pymupdf.open(
                stream=bytes(source),
                filetype="pdf"
            )
        else:
            path = Path(source)

            if not path.exists():
                raise PDFProcessingError(
                    f"PDF file not found: {source}"
                )

            pdf = pymupdf.open(str(path))

        # Check whether the PDF is encrypted.
        if pdf.is_encrypted:
            pdf.close()

            raise PDFProcessingError(
                "Password-protected PDFs are not supported."
            )

        pages = []
        full_text = []

        # Extract text page by page.
        for page_number, page in enumerate(pdf, start=1):

            text = page.get_text("text").strip()

            page_data = {
                "page_number": page_number,
                "text": text
            }

            pages.append(page_data)

            if text:
                full_text.append(
                    f"[Page {page_number}]\n{text}"
                )

        page_count = len(pdf)
        pdf.close()

        combined_text = "\n\n".join(full_text)

        # Detect empty or scanned PDFs.
        if not combined_text.strip():

            return {
                "success": False,
                "message": (
                    "No extractable text found. "
                    "This PDF may contain scanned pages "
                    "and require OCR."
                ),
                "page_count": page_count,
                "pages": pages,
                "full_text": ""
            }

        return {
            "success": True,
            "message": "PDF text extracted successfully.",
            "page_count": page_count,
            "pages": pages,
            "full_text": combined_text
        }

    except PDFProcessingError:
        raise

    except Exception as error:

        raise PDFProcessingError(
            f"Failed to process PDF: {str(error)}"
        )
