
import json
from datetime import datetime, timezone
from fastapi import Body
import hashlib
import uuid
from pathlib import Path
from app.services.knowledge_indexer import index_approved_version
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile
)
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document, DocumentVersion, User
from app.services.auth_dependencies import require_admin
from app.services.pdf_processor import (
    extract_pdf_text,
    PDFProcessingError
)
from app.services.version_manager import (
    get_document,
    get_next_version_number,
    find_duplicate_version,
    get_latest_approved_version
)

from app.services.change_detector import detect_changes
from app.services.storage_service import save_pdf,read_pdf, delete_pdf

router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)

STORAGE_DIR = Path(__file__).resolve().parents[2] / "storage" / "uploads"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024


@router.post("/upload")
async def upload_document(
    title: str = Form(...),
    department: str = Form(...),
    description: str = Form(""),
    document_id: int | None = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    # 1. Validate file extension
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    # 2. Read and validate file
    file_content = await file.read()

    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 20 MB limit."
        )

    if not file_content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid PDF."
        )

    # 3. Calculate file hash
    file_hash = hashlib.sha256(file_content).hexdigest()

    # 4. Decide whether this is a new or existing document
    previous_approved_version = None
    if document_id is None:
        document = Document(
            title=title,
            department=department,
            description=description
        )

        db.add(document)
        db.flush()

        version_number = 1

    else:
        document = get_document(db, document_id)

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        if document.title != title or document.department != department:
            raise HTTPException(
                status_code=400,
                detail="The title and department must match the existing document."
            )

        duplicate = find_duplicate_version(
            db,
            document_id,
            file_hash
        )

        if duplicate:
            raise HTTPException(
                status_code=409,
                detail="This PDF has already been uploaded for this document."
            )
        
        previous_approved_version = get_latest_approved_version(
            db,
            document_id
)
        version_number = get_next_version_number(
            db,
            document_id
        )

    # 5. Generate a unique storage filename
    stored_filename = f"{uuid.uuid4()}.pdf"
    saved_file_path = None

    try:
        # 6. Save the PDF using the configured storage backend
        saved_file_path = save_pdf(
            file_content,
            stored_filename
        )

        # 7. Extract text directly from PDF bytes
        extraction = extract_pdf_text(file_content)

        if not extraction["success"]:
            raise HTTPException(
                status_code=422,
                detail=extraction["message"]
            )

        # 7.1 Compare against the latest approved version
        if previous_approved_version:
            change_report = detect_changes(
                previous_approved_version.extracted_text,
                extraction["full_text"]
            )
        else:
            change_report = {
                "summary": {
                    "total_changes": 0,
                    "added": 0,
                    "removed": 0,
                    "modified": 0
                },
                "changes": []
            }

        # 8. Create version record
        version = DocumentVersion(
            document_id=document.id,
            version_number=version_number,
            original_filename=Path(file.filename).name,
            stored_filename=stored_filename,
            file_path=saved_file_path,
            file_hash=file_hash,
            status="pending_approval",
            extracted_text=extraction["full_text"],
            change_report=json.dumps(
                change_report,
                ensure_ascii=False
            ),
            uploaded_by=current_user.email
        )

        db.add(version)
        db.commit()
        db.refresh(version)

        return {
            "message": "Document uploaded successfully.",
            "document_id": document.id,
            "version_id": version.id,
            "version_number": version.version_number,
            "status": version.status,
            "page_count": extraction["page_count"],
            "extracted_text": extraction["full_text"],
            "change_report": change_report
        }

    except HTTPException:
        db.rollback()

        if saved_file_path:
            try:
                delete_pdf(saved_file_path)
            except Exception:
                pass

        raise

    except PDFProcessingError as error:
        db.rollback()

        if saved_file_path:
            try:
                delete_pdf(saved_file_path)
            except Exception:
                pass

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception as error:
        db.rollback()

        if saved_file_path:
            try:
                delete_pdf(saved_file_path)
            except Exception:
                pass

        raise HTTPException(
            status_code=500,
            detail=f"Document upload failed: {str(error)}"
        )

@router.post("/versions/{version_id}/approve")
def approve_document_version(
    version_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    # 1. Find the requested version
    version = db.query(DocumentVersion).filter(
        DocumentVersion.id == version_id
    ).first()

    if version is None:
        raise HTTPException(
            status_code=404,
            detail="Document version not found."
        )

    # 2. Only pending versions can be approved
    if version.status != "pending_approval":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve a version with status: {version.status}"
        )

    # 3. Find previously approved versions
    previous_versions = db.query(DocumentVersion).filter(
        DocumentVersion.document_id == version.document_id,
        DocumentVersion.status == "approved"
    ).all()

    # 4. Mark previous versions as superseded
    for previous_version in previous_versions:
        previous_version.status = "superseded"

    # 5. Approve the new version
    version.status = "approved"
    version.approved_by = current_user.email
    version.approved_at = datetime.now(timezone.utc)

    # 6. Save approval to the database
    try:
        db.commit()
        db.refresh(version)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to approve document version."
        )

    # 7. Index the newly approved manual in ChromaDB
    try:
        indexing_result = index_approved_version(db, version)

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "Document was approved, but knowledge indexing failed. "
                f"Indexing error: {str(error)}"
            )
        )

    # 8. Return approval and indexing results
    return {
        "message": "Document approved and indexed successfully.",
        "document_id": version.document_id,
        "version_id": version.id,
        "version_number": version.version_number,
        "status": version.status,
        "approved_by": version.approved_by,
        "approved_at": version.approved_at,
        "indexing": indexing_result
    }

@router.get("/{document_id}/versions")
def get_document_versions(
    document_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    # 1. Check whether the document exists
    document = get_document(db, document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    # 2. Retrieve all versions, newest first
    versions = db.query(DocumentVersion).filter(
        DocumentVersion.document_id == document_id
    ).order_by(
        DocumentVersion.version_number.desc()
    ).all()

    # 3. Prepare the response
    version_history = []

    for version in versions:

        # Convert stored JSON text back into a Python dictionary
        if version.change_report:
            try:
                change_report = json.loads(version.change_report)
            except json.JSONDecodeError:
                change_report = None
        else:
            change_report = None

        version_history.append({
            "version_id": version.id,
            "version_number": version.version_number,
            "original_filename": version.original_filename,
            "status": version.status,
            "uploaded_by": version.uploaded_by,
            "uploaded_at": version.uploaded_at,
            "approved_by": version.approved_by,
            "approved_at": version.approved_at,
            "rejection_reason": version.rejection_reason,
            "change_report": change_report
        })

    return {
        "document_id": document.id,
        "title": document.title,
        "department": document.department,
        "total_versions": len(version_history),
        "versions": version_history
    }

@router.get("/{document_id}/versions/{version_id}/preview")
def preview_document_version(
    document_id: int,
    version_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    version = db.query(DocumentVersion).filter(
        DocumentVersion.id == version_id,
        DocumentVersion.document_id == document_id
    ).first()

    if version is None:
        raise HTTPException(
            status_code=404,
            detail="Document version not found."
        )

    try:
        pdf_content = read_pdf(version.file_path)

        return Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'inline; filename="{version.original_filename}"'
                )
            }
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="PDF file not found."
        )

    except PermissionError:
        raise HTTPException(
            status_code=403,
            detail="Access to this file is not permitted."
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve PDF: {str(error)}"
        )


@router.post("/versions/{version_id}/reject")
def reject_document_version(
    version_id: int,
    rejection_reason: str = Body(..., embed=True),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    # 1. Find the document version
    version = db.query(DocumentVersion).filter(
        DocumentVersion.id == version_id
    ).first()

    if version is None:
        raise HTTPException(
            status_code=404,
            detail="Document version not found."
        )

    # 2. Only pending versions can be rejected
    if version.status != "pending_approval":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot reject a version with status: {version.status}"
        )

    # 3. Validate rejection reason
    rejection_reason = rejection_reason.strip()

    if not rejection_reason:
        raise HTTPException(
            status_code=400,
            detail="A rejection reason is required."
        )

    # 4. Update the version
    version.status = "rejected"
    version.rejection_reason = rejection_reason

    # 5. Save changes
    try:
        db.commit()
        db.refresh(version)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to reject document version."
        )

    return {
        "message": "Document version rejected successfully.",
        "document_id": version.document_id,
        "version_id": version.id,
        "version_number": version.version_number,
        "status": version.status,
        "rejection_reason": version.rejection_reason
    }

# ==========================================
#  DOCUMENT MANAGEMENT
# ==========================================

# 1. LIST ALL DOCUMENTS

@router.get("/")
def list_documents(
    include_archived: bool = True,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):

    query = db.query(Document)

    if not include_archived:
        query = query.filter(
            Document.is_archived == False
        )

    documents = query.order_by(
        Document.created_at.desc()
    ).all()

    result = []

    for document in documents:

        total_versions = db.query(DocumentVersion).filter(
            DocumentVersion.document_id == document.id
        ).count()

        latest_version = db.query(DocumentVersion).filter(
            DocumentVersion.document_id == document.id
        ).order_by(
            DocumentVersion.version_number.desc()
        ).first()

        result.append({
            "document_id": document.id,
            "title": document.title,
            "department": document.department,
            "description": document.description,
            "is_archived": document.is_archived,
            "total_versions": total_versions,
            "latest_version": (
                latest_version.version_number
                if latest_version else None
            ),
            "latest_version_status": (
                latest_version.status
                if latest_version else None
            ),
            "created_at": document.created_at,
            "updated_at": document.updated_at
        })

    return {
        "total_documents": len(result),
        "documents": result
    }


# 2. GET INDIVIDUAL DOCUMENT DETAILS

@router.get("/{document_id}")
def get_document_details(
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

    versions = db.query(DocumentVersion).filter(
        DocumentVersion.document_id == document_id
    ).order_by(
        DocumentVersion.version_number.desc()
    ).all()

    return {
        "document_id": document.id,
        "title": document.title,
        "department": document.department,
        "description": document.description,
        "is_archived": document.is_archived,
        "created_at": document.created_at,
        "updated_at": document.updated_at,
        "total_versions": len(versions),
        "versions": [
            {
                "version_id": version.id,
                "version_number": version.version_number,
                "status": version.status,
                "original_filename": version.original_filename,
                "uploaded_at": version.uploaded_at,
                "approved_at": version.approved_at,
                "approved_by": version.approved_by
            }
            for version in versions
        ]
    }
