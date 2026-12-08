"""
DocuMind AI — Study Tools Router
Generates summaries, MCQs, notes, and interview questions from documents.
"""

import json
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from tenacity import retry, wait_exponential, stop_after_attempt

from app.database import get_db
from app.config import get_settings
from app.models.document import Document, DocumentChunk, DocumentStatus
from app.models.schemas import (
    SummaryResponse, MCQRequest, MCQResponse, MCQItem,
    NotesResponse, InterviewRequest, InterviewResponse, InterviewQA,
)

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/api", tags=["study"])


async def get_document_content(db: AsyncSession, document_id: str) -> str:
    """Retrieve all text content for a document."""
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found."
        )
    if doc.status != DocumentStatus.READY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document is still being processed."
        )

    result = await db.execute(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
    )
    chunks = list(result.scalars().all())

    if not chunks:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No content found for this document."
        )

    # Concatenate content (limit to ~10000 chars to respect Groq token limits)
    content = "\n\n".join([c.content for c in chunks])
    if len(content) > 10000:
        content = content[:10000] + "\n\n[Content truncated for processing...]"

    return content


def get_llm() -> ChatGroq:
    """Get the Groq LLM instance with JSON mode enabled."""
    return ChatGroq(
        model=settings.LLM_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0.7,
        max_tokens=2048,
        model_kwargs={"response_format": {"type": "json_object"}}
    )

@retry(wait=wait_exponential(multiplier=2, min=4, max=60), stop=stop_after_attempt(5), reraise=True)
async def _do_ainvoke(llm, messages):
    return await llm.ainvoke(messages)

async def ainvoke_with_retry(llm, messages):
    try:
        return await _do_ainvoke(llm, messages)
    except Exception as e:
        error_msg = str(e)
        if "ResourceExhausted" in error_msg or "429" in error_msg or "Quota" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="You have reached the free AI API rate limit. Please wait a minute and try again!"
            )
        raise e


@router.get("/summary/{document_id}", response_model=SummaryResponse)
async def generate_summary(document_id: str, db: AsyncSession = Depends(get_db)):
    """Generate short and detailed summaries of a document."""
    content = await get_document_content(db, document_id)
    llm = get_llm()

    response = await ainvoke_with_retry(llm, [
        SystemMessage(content=(
            "You are a document summarizer. Respond ONLY with a valid json object. "
            "Do not include any other text. The json must have exactly this format: "
            '{"short_summary": "string containing 2-3 paragraphs", "detailed_summary": "string containing comprehensive summary with headings"}'
        )),
        HumanMessage(content=f"Create a summary for this document:\n\n{content}"),
    ])

    try:
        # Parse JSON
        import re
        text = response.content.strip()
        # Find the first { and the last }
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        if start_idx != -1 and end_idx != -1 and end_idx >= start_idx:
            text = text[start_idx:end_idx+1]
        else:
            text = "{}"
        
        data = json.loads(text)
        short_summary = data.get("short_summary", "Summary not available.")
        detailed_summary = data.get("detailed_summary", "Detailed summary not available.")
    except Exception as e:
        logger.error(f"Failed to parse summary JSON: {e}")
        short_summary = "Failed to parse short summary."
        detailed_summary = response.content

    return SummaryResponse(
        document_id=document_id,
        short_summary=short_summary,
        detailed_summary=detailed_summary,
    )


@router.post("/mcq/{document_id}", response_model=MCQResponse)
async def generate_mcqs(
    document_id: str,
    request: MCQRequest,
    db: AsyncSession = Depends(get_db),
):
    """Generate multiple choice questions from a document."""
    content = await get_document_content(db, document_id)
    llm = get_llm()

    topic_instruction = f" Focus on the topic: {request.topic}." if request.topic else ""

    response = await ainvoke_with_retry(llm, [
        SystemMessage(content=(
            "You are an expert quiz generator. Generate MCQs in valid json format. "
            "Each question must have exactly 4 options. "
            "Respond ONLY with a valid json object containing a 'questions' array. "
            "Do not include any other text."
        )),
        HumanMessage(content=(
            f"Generate {request.num_questions} multiple-choice questions from this document.{topic_instruction}\n\n"
            f"Document content:\n{content}\n\n"
            f"Respond with a json object in this exact format: "
            f'{{"questions": [{{"question": "text", "options": ["A", "B", "C", "D"], "correct_answer": "full option text", "explanation": "brief"}}]}}'
        )),
    ])

    # Parse the JSON response
    try:
        import re
        response_text = response.content.strip()
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}')
        if start_idx != -1 and end_idx != -1 and end_idx >= start_idx:
            response_text = response_text[start_idx:end_idx+1]
        else:
            response_text = '{"questions": []}'

        data = json.loads(response_text)
        questions_data = data.get("questions", [])
        questions = [MCQItem(**q) for q in questions_data]
    except (json.JSONDecodeError, Exception) as e:
        logger.error(f"Failed to parse MCQ response: {e}")
        # Fallback: return raw content as a single question
        questions = [MCQItem(
            question="Could not parse generated questions. Raw response below:",
            options=[response.content[:200], "N/A", "N/A", "N/A"],
            correct_answer="N/A",
            explanation="The AI response could not be parsed into structured MCQs. Please try again."
        )]

    return MCQResponse(
        document_id=document_id,
        topic=request.topic,
        questions=questions,
    )


@router.get("/notes/{document_id}", response_model=NotesResponse)
async def generate_notes(document_id: str, db: AsyncSession = Depends(get_db)):
    """Generate quick notes and revision notes from a document."""
    content = await get_document_content(db, document_id)
    llm = get_llm()

    response = await ainvoke_with_retry(llm, [
        SystemMessage(content=(
            "You are a study notes generator. Respond ONLY with a valid json object. "
            "Do not include any other text. The json must have exactly this format: "
            '{"quick_notes": "string with bullet points", "revision_notes": "string with detailed notes"}'
        )),
        HumanMessage(content=f"Create study notes for this document:\n\n{content}"),
    ])

    try:
        # Parse JSON
        import re
        text = response.content.strip()
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        if start_idx != -1 and end_idx != -1 and end_idx >= start_idx:
            text = text[start_idx:end_idx+1]
        else:
            text = "{}"
        
        data = json.loads(text)
        quick_notes = data.get("quick_notes", "Quick notes not available.")
        revision_notes = data.get("revision_notes", "Revision notes not available.")
    except Exception as e:
        logger.error(f"Failed to parse notes JSON: {e}")
        quick_notes = "Failed to parse quick notes."
        revision_notes = response.content

    return NotesResponse(
        document_id=document_id,
        quick_notes=quick_notes,
        revision_notes=revision_notes,
    )


@router.post("/interview/{document_id}", response_model=InterviewResponse)
async def generate_interview_questions(
    document_id: str,
    request: InterviewRequest,
    db: AsyncSession = Depends(get_db),
):
    """Generate interview questions and answers from a document."""
    content = await get_document_content(db, document_id)
    llm = get_llm()

    role_instruction = f" for a {request.role} position" if request.role else ""

    response = await ainvoke_with_retry(llm, [
        SystemMessage(content=(
            "You are an expert interview preparation assistant. "
            "Generate interview questions and detailed answers in valid json format. "
            "Respond ONLY with a valid json object containing a 'questions' array. "
            "Do not include any other text."
        )),
        HumanMessage(content=(
            f"Generate {request.num_questions} interview questions and answers{role_instruction} "
            f"based on this document:\n\n{content}\n\n"
            f"Respond with a json object in this exact format: "
            f'{{"questions": [{{"question": "text", "answer": "text"}}]}}'
        )),
    ])

    # Parse the JSON response
    try:
        import re
        response_text = response.content.strip()
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}')
        if start_idx != -1 and end_idx != -1 and end_idx >= start_idx:
            response_text = response_text[start_idx:end_idx+1]
        else:
            response_text = '{"questions": []}'

        data = json.loads(response_text)
        qa_data = data.get("questions", [])
        questions = [InterviewQA(**qa) for qa in qa_data]
    except (json.JSONDecodeError, Exception) as e:
        logger.error(f"Failed to parse interview response: {e}")
        questions = [InterviewQA(
            question="Could not parse generated questions.",
            answer=response.content,
        )]

    return InterviewResponse(
        document_id=document_id,
        role=request.role,
        questions=questions,
    )
