"""
DocuMind AI — Chat Management Service
Manages chat sessions, message persistence, and conversation memory.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.chat import Chat, Message
from app.models.schemas import SourceReference

logger = logging.getLogger(__name__)


class ChatService:
    """Manages chat sessions and message history."""

    async def create_chat(
        self,
        db: AsyncSession,
        document_ids: list[str],
        title: str = "New Chat",
    ) -> Chat:
        """Create a new chat session."""
        chat = Chat(
            title=title,
            document_ids=document_ids,
        )
        db.add(chat)
        await db.flush()
        await db.refresh(chat)
        logger.info(f"Created chat session: {chat.id}")
        return chat

    async def get_chat(
        self,
        db: AsyncSession,
        chat_id: str,
    ) -> Chat | None:
        """Get a chat session with its messages."""
        result = await db.execute(
            select(Chat)
            .options(selectinload(Chat.messages))
            .where(Chat.id == chat_id)
        )
        return result.scalar_one_or_none()

    async def list_chats(
        self,
        db: AsyncSession,
        limit: int = 50,
    ) -> list[Chat]:
        """List all chat sessions, most recent first."""
        result = await db.execute(
            select(Chat)
            .order_by(desc(Chat.updated_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def delete_chat(
        self,
        db: AsyncSession,
        chat_id: str,
    ) -> bool:
        """Delete a chat session and all its messages."""
        chat = await self.get_chat(db, chat_id)
        if not chat:
            return False

        await db.delete(chat)
        logger.info(f"Deleted chat session: {chat_id}")
        return True

    async def add_message(
        self,
        db: AsyncSession,
        chat_id: str,
        role: str,
        content: str,
        sources: list[SourceReference] | None = None,
    ) -> Message:
        """Add a message to a chat session."""
        sources_json = []
        if sources:
            sources_json = [s.model_dump() for s in sources]

        message = Message(
            chat_id=chat_id,
            role=role,
            content=content,
            sources_json=sources_json,
        )
        db.add(message)

        # Update chat's updated_at timestamp
        chat = await db.get(Chat, chat_id)
        if chat:
            chat.updated_at = datetime.now(timezone.utc)
            # Auto-title from first user message
            if role == "user" and chat.title == "New Chat":
                chat.title = content[:100].strip()

        await db.flush()
        await db.refresh(message)
        return message

    async def get_chat_history(
        self,
        db: AsyncSession,
        chat_id: str,
        limit: int = 20,
    ) -> list[dict]:
        """
        Get recent chat history as a list of {role, content} dicts.
        Used for conversation memory in the RAG pipeline.
        """
        result = await db.execute(
            select(Message)
            .where(Message.chat_id == chat_id)
            .order_by(desc(Message.created_at))
            .limit(limit)
        )
        messages = list(result.scalars().all())
        messages.reverse()  # Chronological order

        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]


# Singleton instance
chat_service = ChatService()
