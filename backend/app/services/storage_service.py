
import os
from pathlib import Path

from supabase import create_client


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

UPLOAD_DIR = BASE_DIR / "storage" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local").lower()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

SUPABASE_BUCKET = os.getenv(
    "SUPABASE_STORAGE_BUCKET",
    "knowflow-documents"
)

_supabase_client = None


# ==========================================
# SUPABASE CLIENT
# ==========================================

def get_supabase_client():
    global _supabase_client

    if _supabase_client is None:
        if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
            raise RuntimeError(
                "Supabase URL and service role key must be configured."
            )

        _supabase_client = create_client(
            SUPABASE_URL,
            SUPABASE_SERVICE_ROLE_KEY
        )

    return _supabase_client


# ==========================================
# SAVE PDF
# ==========================================

def save_pdf(file_content: bytes, stored_filename: str) -> str:

    if not file_content:
        raise ValueError("PDF content cannot be empty.")

    if STORAGE_BACKEND == "local":

        file_path = UPLOAD_DIR / stored_filename

        file_path.write_bytes(file_content)

        return str(file_path.resolve())

    if STORAGE_BACKEND == "supabase":

        client = get_supabase_client()

        object_path = f"documents/{stored_filename}"

        client.storage.from_(SUPABASE_BUCKET).upload(
            object_path,
            file_content,
            file_options={
                "content-type": "application/pdf",
                "upsert": "false"
            }
        )

        return f"supabase:{object_path}"

    raise RuntimeError(
        f"Unsupported storage backend: {STORAGE_BACKEND}"
    )


# ==========================================
# READ PDF
# ==========================================

def read_pdf(file_path: str) -> bytes:

    if file_path.startswith("supabase:"):

        object_path = file_path.removeprefix("supabase:")

        client = get_supabase_client()

        return client.storage.from_(SUPABASE_BUCKET).download(
            object_path
        )

    local_path = Path(file_path).resolve()

    storage_path = UPLOAD_DIR.resolve()

    if not local_path.is_relative_to(storage_path):
        raise PermissionError(
            "Access to this file is not permitted."
        )

    if not local_path.is_file():
        raise FileNotFoundError("PDF file not found.")

    if local_path.suffix.lower() != ".pdf":
        raise ValueError("This file is not a PDF.")

    return local_path.read_bytes()


# ==========================================
# DELETE PDF
# ==========================================

def delete_pdf(file_path: str) -> bool:

    if file_path.startswith("supabase:"):

        object_path = file_path.removeprefix("supabase:")

        client = get_supabase_client()

        client.storage.from_(SUPABASE_BUCKET).remove(
            [object_path]
        )

        return True

    local_path = Path(file_path).resolve()

    storage_path = UPLOAD_DIR.resolve()

    if not local_path.is_relative_to(storage_path):
        raise PermissionError(
            "Access to this file is not permitted."
        )

    if local_path.is_file():
        local_path.unlink()
        return True

    return False
