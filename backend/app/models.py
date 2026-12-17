
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Index
)
from sqlalchemy.orm import relationship

from app.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    department = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)

    is_archived = Column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    versions = relationship(
        "DocumentVersion",
        back_populates="document",
        cascade="all, delete-orphan"
    )


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        nullable=False
    )

    version_number = Column(Integer, nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_hash = Column(String(64), nullable=False)

    status = Column(
        String(30),
        default="pending_approval",
        nullable=False
    )

    extracted_text = Column(Text, nullable=True)
    change_report = Column(Text, nullable=True)

    uploaded_by = Column(String(100), nullable=True)
    uploaded_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    approved_by = Column(String(100), nullable=True)
    approved_at = Column(DateTime, nullable=True)

    rejection_reason = Column(Text, nullable=True)

    document = relationship(
        "Document",
        back_populates="versions"
    )

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "version_number",
            name="unique_document_version"
        ),
        CheckConstraint(
            "status IN ('pending_approval', 'approved', 'rejected', 'superseded')",
            name="valid_document_status"
        ),
        Index("idx_document_status", "document_id", "status")
    )

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    full_name = Column(
        String(150),
        nullable=False
    )

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password = Column(
        String(255),
        nullable=False
    )

    role = Column(
        String(20),
        default="employee",
        nullable=False
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('admin', 'employee')",
            name="valid_user_role"
        ),
    )
