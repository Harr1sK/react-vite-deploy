
from sqlalchemy.orm import Session

from app.models import Document
from app.services.chunking import chunk_text
from app.services.embedding_service import embedding_service
from app.services.vector_store import (
    store_chunks,
    delete_other_versions
)


def index_approved_version(db: Session, version):
    # Never index pending or rejected documents.
    if version.status != "approved":
        raise ValueError("Only approved versions can be indexed.")

    if not version.extracted_text:
        raise ValueError("This document has no extracted text.")

    document = db.query(Document).filter(
        Document.id == version.document_id
    ).first()

    if document is None:
        raise ValueError("Document not found.")

    # Split the manual into smaller chunks.
    chunks = chunk_text(version.extracted_text)

    if not chunks:
        raise ValueError("No chunks could be generated.")

    # Generate embeddings for every chunk.
    embeddings = embedding_service.generate_embeddings(
        [chunk["content"] for chunk in chunks]
    )

    metadata = {
        "document_id": version.document_id,
        "version_id": version.id,
        "version_number": version.version_number,
        "title": document.title,
        "department": document.department,
        "status": "approved"
    }

    # Store the new approved version first.
    stored_count = store_chunks(chunks, embeddings, metadata)

        # Then remove older indexed versions.
    delete_other_versions(
        document_id=version.document_id,
        keep_version_id=version.id
    )

    return {
        "success": True,
        "document_id": version.document_id,
        "version_id": version.id,
        "chunks_indexed": stored_count
    }
