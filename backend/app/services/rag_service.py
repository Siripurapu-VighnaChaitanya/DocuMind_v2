"""
DocuMind AI — RAG (Retrieval Augmented Generation) Service
Orchestrates retrieval from ChromaDB and generation via Gemini.
"""

import json
import logging
from typing import AsyncGenerator

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.documents import Document
from tenacity import retry, wait_exponential, stop_after_attempt

from app.config import get_settings
from app.services.embedding_service import embedding_service
from app.models.schemas import SourceReference

logger = logging.getLogger(__name__)
settings = get_settings()

SYSTEM_PROMPT = """You are DocuMind AI, a friendly and intelligent document assistant. You help users understand the content of their uploaded documents.

IMPORTANT RULES:
1. Answer questions ONLY based on the provided document context below.
2. If the information is not available in the context, say: "I could not find that information in the uploaded documents."
3. Always cite your sources by mentioning the document name and page number when available.
4. Be helpful, clear, and thorough in your explanations.
5. When explaining concepts, act like a patient tutor.
6. Format your responses using clean Markdown for readability. Avoid putting raw HTML like <br> inside Markdown tables — use clean numbered lists for MCQs or multi-line items.
7. If asked for summaries, provide structured and well-organized summaries.
8. Maintain conversational context — if a user asks a follow-up question, relate it to the previous topic.

DOCUMENT CONTEXT:
{context}
"""


class RAGService:
    """Retrieval Augmented Generation service using Groq."""

    def __init__(self):
        self._llm = None

    def _get_llm(self) -> ChatGroq:
        """Lazy-initialize the Groq LLM."""
        if self._llm is None:
            self._llm = ChatGroq(
                model=settings.LLM_MODEL,
                api_key=settings.GROQ_API_KEY,
                temperature=0.7,
                max_tokens=2048,
            )
        return self._llm

    async def _fetch_leading_or_compact_chunks(
        self,
        document_ids: list[str],
        max_compact_chars: int = 6000,
    ) -> list[tuple[str, dict]]:
        """
        Fetch full chunks for compact docs (like resumes/IDs) or opening chunks
        for large docs so headers, names, and titles are never missed.
        """
        from sqlalchemy import select
        from app.database import async_session
        from app.models.document import Document as DBDocument, DocumentChunk

        extra_chunks: list[tuple[str, dict]] = []
        async with async_session() as db:
            for doc_id in document_ids:
                db_doc = await db.get(DBDocument, doc_id)
                if not db_doc:
                    continue
                res = await db.execute(
                    select(DocumentChunk)
                    .where(DocumentChunk.document_id == doc_id)
                    .order_by(DocumentChunk.chunk_index)
                )
                chunks = list(res.scalars().all())
                if not chunks:
                    continue

                total_chars = sum(len(c.content or "") for c in chunks)
                selected = chunks if total_chars <= max_compact_chars else chunks[:3]

                for c in selected:
                    extra_chunks.append((
                        c.content,
                        {
                            "document_id": doc_id,
                            "filename": db_doc.original_name or db_doc.filename,
                            "page_number": c.page_number,
                            "section_title": c.section_title or "",
                            "chunk_index": c.chunk_index,
                        },
                    ))
        return extra_chunks

    async def retrieve_context(
        self,
        query: str,
        document_ids: list[str],
        k: int = 6,
    ) -> tuple[str, list[SourceReference]]:
        """
        Retrieve relevant document chunks + compact/opening context for a query.
        """
        if not document_ids:
            return "", []

        # Combine semantic matches with compact/leading document chunks
        semantic_results = await embedding_service.similarity_search(
            document_ids=document_ids,
            query=query,
            k=k,
        )
        leading_chunks = await self._fetch_leading_or_compact_chunks(document_ids)

        combined: list[tuple[str, dict]] = []
        seen_keys: set[tuple] = set()

        def _add(text: str, meta: dict):
            key = (meta.get("document_id"), meta.get("chunk_index"), text[:80])
            if key not in seen_keys and text.strip():
                seen_keys.add(key)
                combined.append((text, meta))

        for text, meta in leading_chunks:
            _add(text, meta)

        for doc in semantic_results:
            _add(doc.page_content, doc.metadata)

        if not combined:
            return "", []

        context_parts = []
        sources = []

        for i, (text, metadata) in enumerate(combined):
            filename = metadata.get("filename", "Unknown")
            page = metadata.get("page_number")
            section = metadata.get("section_title", "")

            source_label = f"[Source {i + 1}: {filename}"
            if page:
                source_label += f", Page {page}"
            if section:
                source_label += f", Section: {section}"
            source_label += "]"

            context_parts.append(f"{source_label}\n{text}\n")

            sources.append(SourceReference(
                document_name=filename,
                page_number=page,
                section_title=section if section else None,
                excerpt=text[:200] + "..." if len(text) > 200 else text,
                chunk_id=str(metadata.get("chunk_index")) if metadata.get("chunk_index") is not None else None,
            ))

        context = "\n---\n".join(context_parts)
        return context, sources

    async def generate_response(
        self,
        query: str,
        document_ids: list[str],
        chat_history: list[dict] | None = None,
    ) -> tuple[str, list[SourceReference]]:
        """
        Generate a complete response (non-streaming).

        Args:
            query: User's question.
            document_ids: Documents to search.
            chat_history: Previous messages [{role, content}].

        Returns:
            Tuple of (response text, source references).
        """
        # Retrieve context
        context, sources = await self.retrieve_context(query, document_ids)

        # Build messages
        messages = self._build_messages(query, context, chat_history)

        # Generate response
        llm = self._get_llm()

        @retry(wait=wait_exponential(multiplier=2, min=4, max=60), stop=stop_after_attempt(5), reraise=True)
        async def _invoke_with_retry():
            return await llm.ainvoke(messages)

        response = await _invoke_with_retry()

        return response.content, sources

    async def generate_stream(
        self,
        query: str,
        document_ids: list[str],
        chat_history: list[dict] | None = None,
    ) -> AsyncGenerator[tuple[str, list[SourceReference] | None], None]:
        """
        Generate a streaming response.

        Yields:
            Tuples of (token, sources). Sources are yielded only with the first token.
        """
        # Retrieve context
        context, sources = await self.retrieve_context(query, document_ids)

        # Build messages
        messages = self._build_messages(query, context, chat_history)

        # Stream response
        llm = self._get_llm()
        first_chunk = True

        async for chunk in llm.astream(messages):
            if chunk.content:
                # Handle potential list format from newer Gemini models
                content_text = chunk.content
                if isinstance(content_text, list):
                    content_text = "".join(str(item.get("text", "")) if isinstance(item, dict) else str(item) for item in content_text)
                
                if first_chunk:
                    yield content_text, sources
                    first_chunk = False
                else:
                    yield content_text, None

    def _build_messages(
        self,
        query: str,
        context: str,
        chat_history: list[dict] | None = None,
    ) -> list:
        """Build the message list for the LLM."""
        messages = []

        # System message with context
        system_content = SYSTEM_PROMPT.format(
            context=context if context else "No document context available."
        )
        messages.append(SystemMessage(content=system_content))

        # Add chat history (last 10 messages for memory)
        if chat_history:
            recent_history = chat_history[-10:]
            for msg in recent_history:
                if msg["role"] == "user":
                    messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    messages.append(AIMessage(content=msg["content"]))

        # Add current query
        messages.append(HumanMessage(content=query))

        return messages


# Singleton instance
rag_service = RAGService()
