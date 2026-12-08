"""
DocuMind AI — Pydantic Schemas
Request and response schemas for all API endpoints.
"""

from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional


# ============================================
# Document Schemas
# ============================================

class DocumentResponse(BaseModel):
    """Response schema for a single document."""
    id: str
    filename: str
    original_name: str
    file_type: str
    file_size: int
    page_count: int
    status: str
    error_message: Optional[str] = None
    metadata_json: dict = {}
    upload_date: datetime

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Response schema for list of documents."""
    documents: list[DocumentResponse]
    total: int


# ============================================
# Source / Citation Schemas
# ============================================

class SourceReference(BaseModel):
    """A source citation from a document."""
    document_name: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    excerpt: str = ""
    chunk_id: Optional[str] = None


# ============================================
# Chat Schemas
# ============================================

class ChatRequest(BaseModel):
    """Request schema for sending a chat message."""
    message: str = Field(..., min_length=1, max_length=5000)
    chat_id: Optional[str] = None
    document_ids: list[str] = Field(default_factory=list)


class MessageResponse(BaseModel):
    """Response schema for a single message."""
    id: str
    role: str
    content: str
    sources: list[SourceReference] = []
    created_at: datetime

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    """Response schema for a chat session."""
    id: str
    title: str
    document_ids: list[str] = []
    messages: list[MessageResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ChatListResponse(BaseModel):
    """Response schema for list of chats."""
    chats: list[ChatResponse]
    total: int


# ============================================
# Study / Generation Schemas
# ============================================

class SummaryResponse(BaseModel):
    """Response schema for document summaries."""
    document_id: str
    short_summary: str
    detailed_summary: str


class MCQItem(BaseModel):
    """A single multiple-choice question."""
    question: str
    options: list[str]
    correct_answer: str
    explanation: str


class MCQRequest(BaseModel):
    """Request schema for MCQ generation."""
    num_questions: int = Field(default=5, ge=1, le=20)
    topic: Optional[str] = None


class MCQResponse(BaseModel):
    """Response schema for generated MCQs."""
    document_id: str
    topic: Optional[str] = None
    questions: list[MCQItem]


class NotesResponse(BaseModel):
    """Response schema for generated notes."""
    document_id: str
    quick_notes: str
    revision_notes: str


class InterviewRequest(BaseModel):
    """Request schema for interview question generation."""
    num_questions: int = Field(default=5, ge=1, le=20)
    role: Optional[str] = None


class InterviewQA(BaseModel):
    """A single interview question and answer."""
    question: str
    answer: str


class InterviewResponse(BaseModel):
    """Response schema for generated interview Q&A."""
    document_id: str
    role: Optional[str] = None
    questions: list[InterviewQA]
