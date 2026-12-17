from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document, DocumentVersion, User
from app.services.auth_dependencies import require_admin
from app.services.vector_store import delete_document_chunks

router = APIRouter(
    prefix="/documents",
    tags=["Document Archive"]
)

BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = (BASE_DIR / "storage" / "uploads").resolve()


@router.patch("/{document_id}/archive")
def archive_document(
    document_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    if document.is_archived:
        raise HTTPException(
            status_code=400,
            detail="Document is already archived."
        )

    document.is_archived = True
    db.commit()

    return {
        "success": True,
        "message": "Document archived successfully.",
        "document_id": document.id,
        "is_archived": document.is_archived
    }


@router.patch("/{document_id}/restore")
def restore_document(
    document_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    if not document.is_archived:
        raise HTTPException(
            status_code=400,
            detail="Document is not archived."
        )

    document.is_archived = False
    db.commit()

    return {
        "success": True,
        "message": "Document restored successfully.",
        "document_id": document.id,
        "is_archived": document.is_archived
    }


# ==========================================
# PERMANENT DOCUMENT DELETION
# ==========================================

@router.delete("/{document_id}/permanent")
def permanently_delete_document(
    document_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    # Only archived documents can be permanently deleted.
    if not document.is_archived:
        raise HTTPException(
            status_code=400,
            detail="Document must be archived before permanent deletion."
        )

    # Get all versions before deleting the database record.
    versions = db.query(DocumentVersion).filter(
        DocumentVersion.document_id == document_id
    ).all()

    file_paths = [
        version.file_path
        for version in versions
        if version.file_path
    ]

    # Delete the document's ChromaDB embeddings.
    try:
        deleted_chunks = delete_document_chunks(document_id)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete document embeddings: {str(error)}"
        )

    # Delete the document and its versions.
    # The SQLAlchemy relationship cascade handles the versions.
    db.delete(document)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database deletion failed."
        )

    # Delete uploaded PDFs, restricted to the uploads directory.
    deleted_files = 0

    for stored_path in file_paths:
        try:
            path = Path(stored_path)

            if not path.is_absolute():
                path = BASE_DIR / path

            path = path.resolve()

            if (
                path.is_relative_to(UPLOAD_DIR)
                and path.is_file()
            ):
                path.unlink()
                deleted_files += 1

        except OSError:
            continue

    return {
        "success": True,
        "message": "Document permanently deleted.",
        "document_id": document_id,
        "deleted_versions": len(versions),
        "deleted_vector_chunks": deleted_chunks,
        "deleted_files": deleted_files
    }
