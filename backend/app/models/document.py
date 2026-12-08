"""
DocuMind AI — Document Database Models
SQLAlchemy models for documents and document chunks.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Integer, Float, Text, DateTime,
    ForeignKey, Enum as SAEnum, JSON
)
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class DocumentStatus(str, enum.Enum):
    """Document processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"


class ChunkType(str, enum.Enum):
    """Type of content chunk."""
    TEXT = "text"
    IMAGE_DESCRIPTION = "image_description"
    TABLE = "table"


def generate_uuid() -> str:
    return str(uuid.uuid4())


class Document(Base):
    """Uploaded document metadata."""
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=generate_uuid)
    filename = Column(String(500), nullable=False)
    original_name = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)
    file_size = Column(Integer, nullable=False)  # bytes
    page_count = Column(Integer, default=0)
    status = Column(
        SAEnum(DocumentStatus),
        default=DocumentStatus.PENDING,
        nullable=False
    )
    error_message = Column(Text, nullable=True)
    metadata_json = Column(JSON, default=dict)
    upload_date = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationships
    chunks = relationship(
        "DocumentChunk",
        back_populates="document",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Document(id={self.id}, name={self.original_name}, status={self.status})>"


class DocumentChunk(Base):
    """Individual content chunk from a document."""
    __tablename__ = "document_chunks"

    id = Column(String, primary_key=True, default=generate_uuid)
    document_id = Column(
        String,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False
    )
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    section_title = Column(String(500), nullable=True)
    chunk_type = Column(
        SAEnum(ChunkType),
        default=ChunkType.TEXT,
        nullable=False
    )
    embedding_id = Column(String(200), nullable=True)

    # Relationships
    document = relationship("Document", back_populates="chunks")

    def __repr__(self):
        return f"<DocumentChunk(id={self.id}, doc={self.document_id}, index={self.chunk_index})>"
