"""
DocuMind AI — Text Splitting Utilities
Chunks text with metadata preservation using LangChain splitters.
"""

from dataclasses import dataclass, field
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import get_settings

settings = get_settings()


@dataclass
class TextBlock:
    """A block of extracted text with metadata."""
    content: str
    page_number: int | None = None
    section_title: str | None = None
    block_type: str = "text"  # text, image_description, table


@dataclass
class ChunkWithMetadata:
    """A text chunk with its associated metadata."""
    content: str
    metadata: dict = field(default_factory=dict)


def _merge_small_blocks(text_blocks: list[TextBlock], max_chars: int) -> list[TextBlock]:
    """Merge consecutive small blocks (e.g. DOCX headings & paragraphs) on the same page."""
    merged: list[TextBlock] = []
    for block in text_blocks:
        text = (block.content or "").strip()
        if not text:
            continue

        if (
            merged
            and merged[-1].page_number == block.page_number
            and merged[-1].block_type == block.block_type
            and len(merged[-1].content) + len(text) + 2 <= max_chars
        ):
            merged[-1].content = f"{merged[-1].content}\n\n{text}"
            if not merged[-1].section_title and block.section_title:
                merged[-1].section_title = block.section_title
        else:
            merged.append(
                TextBlock(
                    content=text,
                    page_number=block.page_number,
                    section_title=block.section_title,
                    block_type=block.block_type,
                )
            )
    return merged


def create_chunks(
    text_blocks: list[TextBlock],
    filename: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[ChunkWithMetadata]:
    """
    Split text blocks into overlapping chunks while preserving metadata.
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    merged_blocks = _merge_small_blocks(text_blocks, chunk_size)
    all_chunks: list[ChunkWithMetadata] = []
    chunk_index = 0

    for block in merged_blocks:
        texts = splitter.split_text(block.content)
        for text in texts:
            chunk = ChunkWithMetadata(
                content=text,
                metadata={
                    "filename": filename,
                    "page_number": block.page_number,
                    "section_title": block.section_title or "",
                    "chunk_type": block.block_type,
                    "chunk_index": chunk_index,
                },
            )
            all_chunks.append(chunk)
            chunk_index += 1

    return all_chunks
