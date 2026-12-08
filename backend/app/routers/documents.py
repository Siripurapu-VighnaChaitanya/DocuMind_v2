"""
DocuMind AI — Documents Router
Handles file upload, listing, and deletion of documents.
"""

import logging
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.config import get_settings
from app.models.document import Document, DocumentChunk, DocumentStatus
from app.models.schemas import DocumentResponse, DocumentListResponse
from app.utils.file_validator import validate_file, sanitize_filename, get_file_type
from app.services.document_processor import DocumentProcessor
from app.services.ocr_service import OCRService
from app.services.image_service import ImageService
from app.services.embedding_service import embedding_service
from app.utils.text_splitter import create_chunks

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/api", tags=["documents"])

# Service instances
doc_processor = DocumentProcessor()
ocr_service = OCRService()
image_service = ImageService()


async def process_document_pipeline(document_id: str, file_path: Path, file_type: str):
    """
    Background task: Full document processing pipeline.
    Upload → Extract → OCR → Image Analysis → Chunk → Embed → Store
    """
    from app.database import async_session

    async with async_session() as db:
        try:
            # Update status to processing
            doc = await db.get(Document, document_id)
            if not doc:
                return
            doc.status = DocumentStatus.PROCESSING
            await db.commit()

            # Step 1: Extract content
            logger.info(f"[Pipeline] Extracting content from {file_path.name}")
            processed = await doc_processor.process(file_path, file_type)

            # Step 2: Conditionally run OCR for scanned PDFs
            if file_type == "pdf" and not processed.text_blocks:
                logger.info(f"[Pipeline] No text found. Running OCR on scanned PDF...")
                processed.text_blocks = await ocr_service.process_scanned_pdf(
                    file_path, processed.text_blocks
                )

            # Step 3: Conditionally run Image Analysis
            if processed.images and (file_type == "image" or not processed.text_blocks):
                logger.info(f"[Pipeline] Analyzing {len(processed.images)} images with Gemini...")
                image_blocks = await image_service.analyze_images(processed.images)
                processed.text_blocks.extend(image_blocks)

            # Step 4: Create chunks
            logger.info(f"[Pipeline] Creating chunks...")
            chunks = create_chunks(
                text_blocks=processed.text_blocks,
                filename=doc.original_name,
            )

            if not chunks:
                doc.status = DocumentStatus.READY
                doc.page_count = processed.page_count
                doc.metadata_json = processed.metadata
                await db.commit()
                logger.info(f"[Pipeline] No content to embed for {file_path.name}")
                return

            # Step 5: Generate embeddings and store in ChromaDB
            logger.info(f"[Pipeline] Storing {len(chunks)} chunks in ChromaDB...")
            embedding_ids = await embedding_service.store_chunks(document_id, chunks)

            # Step 6: Save chunks to SQLite
            for i, chunk in enumerate(chunks):
                db_chunk = DocumentChunk(
                    document_id=document_id,
                    chunk_index=i,
                    content=chunk.content,
                    page_number=chunk.metadata.get("page_number"),
                    section_title=chunk.metadata.get("section_title"),
                    chunk_type=chunk.metadata.get("chunk_type", "text"),
                    embedding_id=embedding_ids[i] if i < len(embedding_ids) else None,
                )
                db.add(db_chunk)

            # Update document status
            doc.status = DocumentStatus.READY
            doc.page_count = processed.page_count
            doc.metadata_json = processed.metadata
            await db.commit()

            logger.info(f"[Pipeline] ✅ Document processed successfully: {file_path.name}")

        except Exception as e:
            logger.error(f"[Pipeline] ❌ Error processing document: {e}")
            try:
                doc = await db.get(Document, document_id)
                if doc:
                    doc.status = DocumentStatus.ERROR
                    doc.error_message = str(e)[:500]
                    await db.commit()
            except Exception:
                pass


@router.post("/upload", response_model=list[DocumentResponse])
async def upload_documents(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload one or more documents for processing.
    Files are validated and saved, then processing runs in the background.
    """
    uploaded_docs = []

    for file in files:
        # Validate file
        validate_file(file)

        # Save file to disk
        safe_name = sanitize_filename(file.filename)
        file_path = settings.upload_path / safe_name

        content = await file.read()

        # Double-check size after reading
        if len(content) > settings.max_file_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File '{file.filename}' exceeds the maximum size of {settings.MAX_FILE_SIZE_MB}MB."
            )

        file_path.write_bytes(content)

        # Determine file type
        file_type = get_file_type(file.filename)

        # Create database record
        doc = Document(
            filename=safe_name,
            original_name=file.filename,
            file_type=file_type,
            file_size=len(content),
            status=DocumentStatus.PENDING,
        )
        db.add(doc)
        await db.flush()
        await db.refresh(doc)

        # Schedule background processing
        background_tasks.add_task(
            process_document_pipeline,
            doc.id,
            file_path,
            file_type,
        )

        uploaded_docs.append(doc)
        logger.info(f"Uploaded: {file.filename} → {safe_name} (ID: {doc.id})")

    await db.commit()

    return [DocumentResponse.model_validate(doc) for doc in uploaded_docs]


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(db: AsyncSession = Depends(get_db)):
    """List all uploaded documents."""
    result = await db.execute(
        select(Document).order_by(Document.upload_date.desc())
    )
    documents = list(result.scalars().all())
    total = len(documents)

    return DocumentListResponse(
        documents=[DocumentResponse.model_validate(doc) for doc in documents],
        total=total,
    )


@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: str, db: AsyncSession = Depends(get_db)):
    """Get details of a single document."""
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found."
        )
    return DocumentResponse.model_validate(doc)


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a document, its chunks, and its vector embeddings."""
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found."
        )

    # Delete file from disk
    file_path = settings.upload_path / doc.filename
    if file_path.exists():
        file_path.unlink()

    # Delete vectors from ChromaDB
    await embedding_service.delete_document(document_id)

    # Delete from database (cascades to chunks)
    await db.delete(doc)

    logger.info(f"Deleted document: {doc.original_name} (ID: {document_id})")
    return {"message": "Document deleted successfully.", "id": document_id}
