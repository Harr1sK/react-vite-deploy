
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import Document, DocumentVersion


def get_document(db: Session, document_id: int):
    """Find an existing document using its ID."""

    return db.query(Document).filter(
        Document.id == document_id
    ).first()


def get_next_version_number(db: Session, document_id: int) -> int:
    """Calculate the next version number."""

    latest_version = db.query(
        func.max(DocumentVersion.version_number)
    ).filter(
        DocumentVersion.document_id == document_id
    ).scalar()

    if latest_version is None:
        return 1

    return latest_version + 1


def find_duplicate_version(
    db: Session,
    document_id: int,
    file_hash: str
):
    """Check whether the same PDF was uploaded before."""

    return db.query(DocumentVersion).filter(
        DocumentVersion.document_id == document_id,
        DocumentVersion.file_hash == file_hash
    ).first()


def get_latest_approved_version(db: Session, document_id: int):
    """Find the latest approved version."""

    return db.query(DocumentVersion).filter(
        DocumentVersion.document_id == document_id,
        DocumentVersion.status == "approved"
    ).order_by(
        DocumentVersion.version_number.desc()
    ).first()
