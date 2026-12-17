from app.database import SessionLocal
from app.models import DocumentVersion
from app.services.knowledge_indexer import index_approved_version

db = SessionLocal()

try:
    approved_versions = db.query(DocumentVersion).filter(
        DocumentVersion.status == "approved"
    ).all()

    print(f"Found {len(approved_versions)} approved versions.")

    for version in approved_versions:
        result = index_approved_version(db, version)

        print(
            f"Document {version.document_id}, "
            f"Version {version.version_number}: "
            f"{result['chunks_indexed']} chunks indexed."
        )

    print("Re-indexing completed successfully.")

finally:
    db.close()