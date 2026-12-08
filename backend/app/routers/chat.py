"""
DocuMind AI — Chat Router
Handles chat messaging with SSE streaming responses.
"""

import json
import logging
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.schemas import (
    ChatRequest, ChatResponse, ChatListResponse,
    MessageResponse, SourceReference,
)
from app.services.chat_service import chat_service
from app.services.rag_service import rag_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])


async def generate_sse_stream(
    query: str,
    document_ids: list[str],
    chat_id: str,
    chat_history: list[dict],
    db_session_factory,
) -> AsyncGenerator[str, None]:
    """
    Generate Server-Sent Events for streaming chat responses.

    SSE Format:
    - data: {"type": "sources", "sources": [...]}
    - data: {"type": "token", "content": "..."}
    - data: {"type": "done", "message_id": "..."}
    - data: {"type": "error", "message": "..."}
    """
    full_response = ""
    saved_sources: list[SourceReference] = []

    try:
        # Stream the response
        async for token, sources in rag_service.generate_stream(
            query=query,
            document_ids=document_ids,
            chat_history=chat_history,
        ):
            # Send sources with the first token
            if sources is not None:
                saved_sources = sources
                sources_data = [s.model_dump() for s in sources]
                yield f"data: {json.dumps({'type': 'sources', 'sources': sources_data})}\n\n"

            # Send token
            full_response += token
            yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

        if not full_response.strip():
            raise ValueError("Empty response received from AI model. Please try again.")

        # Save assistant message to database
        async with db_session_factory() as db:
            message = await chat_service.add_message(
                db=db,
                chat_id=chat_id,
                role="assistant",
                content=full_response,
                sources=saved_sources,
            )
            await db.commit()

            yield f"data: {json.dumps({'type': 'done', 'message_id': message.id})}\n\n"

    except Exception as e:
        logger.error(f"Streaming error: {e}")
        error_msg = str(e)
        if "ResourceExhausted" in error_msg or "429" in error_msg or "Quota" in error_msg:
            error_msg = "You have reached the free AI API rate limit. Please wait a minute and try again!"
        yield f"data: {json.dumps({'type': 'error', 'message': error_msg})}\n\n"


@router.post("/chat")
async def send_message(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message and get a streaming response via SSE.

    If no chat_id is provided, a new chat session is created.
    """
    from app.database import async_session

    # Get or create chat session
    chat_id = request.chat_id
    chat_history: list[dict] = []

    if not chat_id:
        # Create new chat
        chat = await chat_service.create_chat(
            db=db,
            document_ids=request.document_ids,
            title=request.message[:100],
        )
        chat_id = chat.id
        await db.commit()
    else:
        # Verify chat exists
        chat = await chat_service.get_chat(db, chat_id)
        if not chat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found."
            )
        chat_history = await chat_service.get_chat_history(db, chat_id)
        if request.document_ids:
            chat.document_ids = request.document_ids

    # Save user message
    await chat_service.add_message(
        db=db,
        chat_id=chat_id,
        role="user",
        content=request.message,
    )
    await db.commit()

    # Determine which documents to search
    document_ids = request.document_ids
    if not document_ids and chat:
        document_ids = chat.document_ids or []

    # Return streaming response
    return StreamingResponse(
        generate_sse_stream(
            query=request.message,
            document_ids=document_ids,
            chat_id=chat_id,
            chat_history=chat_history,
            db_session_factory=async_session,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Chat-Id": chat_id,
        },
    )


@router.get("/chats", response_model=ChatListResponse)
async def list_chats(db: AsyncSession = Depends(get_db)):
    """List all chat sessions."""
    chats = await chat_service.list_chats(db)

    chat_responses = []
    for chat in chats:
        chat_responses.append(ChatResponse(
            id=chat.id,
            title=chat.title,
            document_ids=chat.document_ids or [],
            messages=[],  # Don't include messages in list view
            created_at=chat.created_at,
            updated_at=chat.updated_at,
        ))

    return ChatListResponse(chats=chat_responses, total=len(chat_responses))


@router.get("/chats/{chat_id}", response_model=ChatResponse)
async def get_chat(chat_id: str, db: AsyncSession = Depends(get_db)):
    """Get a chat session with full message history."""
    chat = await chat_service.get_chat(db, chat_id)
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found."
        )

    messages = [
        MessageResponse(
            id=msg.id,
            role=msg.role,
            content=msg.content,
            sources=[SourceReference(**s) for s in (msg.sources_json or [])],
            created_at=msg.created_at,
        )
        for msg in chat.messages
    ]

    return ChatResponse(
        id=chat.id,
        title=chat.title,
        document_ids=chat.document_ids or [],
        messages=messages,
        created_at=chat.created_at,
        updated_at=chat.updated_at,
    )


@router.delete("/chats/{chat_id}")
async def delete_chat(chat_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a chat session and all its messages."""
    success = await chat_service.delete_chat(db, chat_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found."
        )
    return {"message": "Chat deleted successfully.", "id": chat_id}
