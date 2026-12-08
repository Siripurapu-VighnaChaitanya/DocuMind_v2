"""
DocuMind AI — Embedding & Vector Storage Service
Manages ChromaDB collections and embedding generation via Google Gemini.
"""

import logging
from pathlib import Path

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from tenacity import retry, wait_exponential, stop_after_attempt

from app.config import get_settings
from app.utils.text_splitter import ChunkWithMetadata

logger = logging.getLogger(__name__)
settings = get_settings()


class EmbeddingService:
    """Manages document embeddings and ChromaDB vector storage."""

    def __init__(self):
        self._embeddings = None
        self._vectorstores: dict[str, Chroma] = {}

    def _get_embeddings(self) -> GoogleGenerativeAIEmbeddings:
        """Lazy-initialize the embedding model."""
        if self._embeddings is None:
            self._embeddings = GoogleGenerativeAIEmbeddings(
                model=settings.EMBEDDING_MODEL,
                google_api_key=settings.GOOGLE_API_KEY,
            )
        return self._embeddings

    def _get_collection_name(self, document_id: str) -> str:
        """Generate a ChromaDB collection name from document ID."""
        # ChromaDB collection names must be 3-63 chars, alphanumeric + underscores/hyphens
        clean = document_id.replace("-", "_")[:60]
        return f"doc_{clean}"

    def _get_vectorstore(self, document_id: str) -> Chroma:
        """Get or create a ChromaDB vectorstore for a document."""
        if document_id not in self._vectorstores:
            collection_name = self._get_collection_name(document_id)
            self._vectorstores[document_id] = Chroma(
                collection_name=collection_name,
                embedding_function=self._get_embeddings(),
                persist_directory=str(settings.vector_db_path),
            )
        return self._vectorstores[document_id]

    async def store_chunks(
        self,
        document_id: str,
        chunks: list[ChunkWithMetadata],
    ) -> list[str]:
        """
        Generate embeddings and store chunks in ChromaDB.

        Args:
            document_id: ID of the document these chunks belong to.
            chunks: List of ChunkWithMetadata to embed and store.

        Returns:
            List of embedding IDs.
        """
        if not chunks:
            return []

        vectorstore = self._get_vectorstore(document_id)

        # Convert to LangChain Documents
        documents = []
        for chunk in chunks:
            doc = Document(
                page_content=chunk.content,
                metadata={
                    **chunk.metadata,
                    "document_id": document_id,
                },
            )
            documents.append(doc)

        # Add to vectorstore in batches
        batch_size = 50
        all_ids = []

        @retry(wait=wait_exponential(multiplier=2, min=4, max=60), stop=stop_after_attempt(5), reraise=True)
        async def _add_documents_with_retry(batch):
            return await vectorstore.aadd_documents(batch)

        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            ids = await _add_documents_with_retry(batch)
            all_ids.extend(ids)
            logger.info(f"Stored batch {i // batch_size + 1} ({len(batch)} chunks)")

        logger.info(
            f"Stored {len(all_ids)} chunks for document {document_id}"
        )
        return all_ids

    def get_retriever(
        self,
        document_ids: list[str],
        k: int = 5,
    ):
        """
        Get a retriever that searches across specified documents.

        Args:
            document_ids: List of document IDs to search across.
            k: Number of results to retrieve.

        Returns:
            A LangChain retriever.
        """
        if len(document_ids) == 1:
            # Single document — use its collection directly
            vectorstore = self._get_vectorstore(document_ids[0])
            return vectorstore.as_retriever(
                search_type="similarity",
                search_kwargs={"k": k},
            )
        else:
            # Multiple documents — search across all collections
            # For simplicity, merge results from each collection
            return MultiDocRetriever(
                embedding_service=self,
                document_ids=document_ids,
                k=k,
            )

    async def similarity_search(
        self,
        document_ids: list[str],
        query: str,
        k: int = 6,
    ) -> list[Document]:
        """
        Search for similar documents across multiple collections,
        ensuring fair representation from every selected document.
        """
        if not document_ids:
            return []

        per_doc_k = max(3, k // len(document_ids) + 1)
        per_doc_results: list[list[Document]] = []

        for doc_id in document_ids:
            try:
                vectorstore = self._get_vectorstore(doc_id)
                results = await vectorstore.asimilarity_search_with_score(query, k=per_doc_k)
                results.sort(key=lambda x: x[1])
                per_doc_results.append([doc for doc, _ in results])
            except Exception as e:
                logger.warning(f"Search failed for document {doc_id}: {e}")

        # Interleave results across documents so no selected document is starved
        merged: list[Document] = []
        max_len = max((len(r) for r in per_doc_results), default=0)
        for idx in range(max_len):
            for doc_list in per_doc_results:
                if idx < len(doc_list):
                    merged.append(doc_list[idx])

        return merged[: max(k, len(document_ids) * 3)]

    async def delete_document(self, document_id: str) -> None:
        """Delete all vectors for a document from ChromaDB."""
        try:
            collection_name = self._get_collection_name(document_id)
            # Create a client-level reference to delete the collection
            import chromadb
            client = chromadb.PersistentClient(
                path=str(settings.vector_db_path)
            )
            try:
                client.delete_collection(collection_name)
                logger.info(f"Deleted vector collection for document {document_id}")
            except ValueError:
                logger.info(f"Collection {collection_name} does not exist, nothing to delete")

            # Remove from cache
            self._vectorstores.pop(document_id, None)

        except Exception as e:
            logger.error(f"Failed to delete vectors for document {document_id}: {e}")


class MultiDocRetriever:
    """Custom retriever that searches across multiple ChromaDB collections."""

    def __init__(self, embedding_service: EmbeddingService, document_ids: list[str], k: int = 5):
        self.embedding_service = embedding_service
        self.document_ids = document_ids
        self.k = k

    async def ainvoke(self, query: str) -> list[Document]:
        """Retrieve documents matching the query."""
        return await self.embedding_service.similarity_search(
            self.document_ids, query, self.k
        )

    def invoke(self, query: str) -> list[Document]:
        """Synchronous retrieval (fallback)."""
        import asyncio
        return asyncio.run(self.ainvoke(query))


# Singleton instance
embedding_service = EmbeddingService()
