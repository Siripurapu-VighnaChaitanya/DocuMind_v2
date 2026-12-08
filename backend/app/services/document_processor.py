"""
DocuMind AI — Document Processing Service
Extracts text, images, tables, and metadata from PDF, DOCX, PPTX, TXT, and images.
"""

import io
import logging
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF
from docx import Document as DocxDocument
from pptx import Presentation
from PIL import Image

from app.utils.text_splitter import TextBlock

logger = logging.getLogger(__name__)


@dataclass
class ExtractedImage:
    """An image extracted from a document."""
    image_bytes: bytes
    page_number: int | None = None
    image_format: str = "png"
    description: str = ""


@dataclass
class ProcessedDocument:
    """Result of processing a document."""
    text_blocks: list[TextBlock] = field(default_factory=list)
    images: list[ExtractedImage] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    page_count: int = 0


class DocumentProcessor:
    """Processes various document types and extracts content."""

    SUPPORTED_IMAGE_FORMATS = {".png", ".jpg", ".jpeg"}

    async def process(self, file_path: Path, file_type: str) -> ProcessedDocument:
        """
        Process a document and extract all content.

        Args:
            file_path: Path to the uploaded file.
            file_type: Type of file (pdf, docx, pptx, txt, image).

        Returns:
            ProcessedDocument with text blocks, images, and metadata.
        """
        processors = {
            "pdf": self._process_pdf,
            "docx": self._process_docx,
            "pptx": self._process_pptx,
            "txt": self._process_txt,
            "image": self._process_image,
        }

        processor = processors.get(file_type)
        if not processor:
            raise ValueError(f"Unsupported file type: {file_type}")

        logger.info(f"Processing {file_type} file: {file_path.name}")
        return await processor(file_path)

    async def _process_pdf(self, file_path: Path) -> ProcessedDocument:
        """Extract text, images, tables, and metadata from a PDF."""
        result = ProcessedDocument()

        try:
            doc = fitz.open(str(file_path))
            result.page_count = len(doc)
            result.metadata = {
                "title": doc.metadata.get("title", ""),
                "author": doc.metadata.get("author", ""),
                "subject": doc.metadata.get("subject", ""),
                "creator": doc.metadata.get("creator", ""),
                "page_count": len(doc),
            }

            for page_num in range(len(doc)):
                page = doc[page_num]
                page_number = page_num + 1

                # --- Extract text ---
                text = page.get_text("text")
                if text and text.strip():
                    # Try to detect headings from font size analysis
                    blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
                    current_section = self._detect_section_title(blocks)

                    result.text_blocks.append(TextBlock(
                        content=text.strip(),
                        page_number=page_number,
                        section_title=current_section,
                        block_type="text",
                    ))

                # --- Extract tables (via text blocks analysis) ---
                tables_text = self._extract_tables_from_page(page)
                if tables_text:
                    result.text_blocks.append(TextBlock(
                        content=tables_text,
                        page_number=page_number,
                        section_title="Table",
                        block_type="table",
                    ))

                # --- Extract images ---
                image_list = page.get_images(full=True)
                for img_index, img_info in enumerate(image_list):
                    try:
                        xref = img_info[0]
                        base_image = doc.extract_image(xref)
                        if base_image and base_image["image"]:
                            # Only include images above a minimum size (skip tiny icons)
                            if len(base_image["image"]) > 5000:
                                result.images.append(ExtractedImage(
                                    image_bytes=base_image["image"],
                                    page_number=page_number,
                                    image_format=base_image.get("ext", "png"),
                                ))
                    except Exception as e:
                        logger.warning(f"Failed to extract image {img_index} from page {page_number}: {e}")

            doc.close()

        except Exception as e:
            logger.error(f"Error processing PDF: {e}")
            raise

        return result

    def _detect_section_title(self, blocks: dict) -> str | None:
        """Detect section titles based on font size analysis."""
        if "blocks" not in blocks:
            return None

        max_font_size = 0
        title_text = None

        for block in blocks["blocks"]:
            if "lines" not in block:
                continue
            for line in block["lines"]:
                for span in line["spans"]:
                    font_size = span.get("size", 0)
                    text = span.get("text", "").strip()
                    if text and font_size > max_font_size and len(text) < 200:
                        max_font_size = font_size
                        title_text = text

        # Only return if the largest text is significantly bigger than body text
        if max_font_size > 14 and title_text:
            return title_text
        return None

    def _extract_tables_from_page(self, page) -> str:
        """Extract table-like content from a PDF page."""
        try:
            # Use PyMuPDF's built-in table finder
            tables = page.find_tables()
            if not tables or len(tables.tables) == 0:
                return ""

            table_texts = []
            for table in tables:
                extracted = table.extract()
                if extracted:
                    rows = []
                    for row in extracted:
                        cells = [str(cell) if cell else "" for cell in row]
                        rows.append(" | ".join(cells))
                    table_texts.append("\n".join(rows))

            return "\n\n".join(table_texts)
        except Exception as e:
            logger.debug(f"Table extraction failed: {e}")
            return ""

    async def _process_docx(self, file_path: Path) -> ProcessedDocument:
        """Extract text, headings, tables, and images from a DOCX file."""
        result = ProcessedDocument()

        try:
            doc = DocxDocument(str(file_path))
            current_section = None

            # --- Extract paragraphs ---
            for para in doc.paragraphs:
                if not para.text.strip():
                    continue

                # Detect headings
                if para.style and para.style.name.startswith("Heading"):
                    current_section = para.text.strip()

                result.text_blocks.append(TextBlock(
                    content=para.text.strip(),
                    page_number=None,
                    section_title=current_section,
                    block_type="text",
                ))

            # --- Extract tables ---
            for table in doc.tables:
                rows = []
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    rows.append(" | ".join(cells))
                if rows:
                    result.text_blocks.append(TextBlock(
                        content="\n".join(rows),
                        page_number=None,
                        section_title="Table",
                        block_type="table",
                    ))

            # --- Extract images ---
            for rel in doc.part.rels.values():
                if "image" in rel.reltype:
                    try:
                        image_data = rel.target_part.blob
                        if len(image_data) > 5000:
                            result.images.append(ExtractedImage(
                                image_bytes=image_data,
                                image_format="png",
                            ))
                    except Exception as e:
                        logger.warning(f"Failed to extract DOCX image: {e}")

            result.page_count = len(doc.paragraphs) // 30 or 1  # Rough estimate
            result.metadata = {"type": "docx"}

        except Exception as e:
            logger.error(f"Error processing DOCX: {e}")
            raise

        return result

    async def _process_pptx(self, file_path: Path) -> ProcessedDocument:
        """Extract slide content, notes, and images from a PPTX file."""
        result = ProcessedDocument()

        try:
            prs = Presentation(str(file_path))
            result.page_count = len(prs.slides)

            for slide_num, slide in enumerate(prs.slides, 1):
                slide_text_parts = []

                # --- Extract text from shapes ---
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        for para in shape.text_frame.paragraphs:
                            text = para.text.strip()
                            if text:
                                slide_text_parts.append(text)

                    # --- Extract images ---
                    if shape.shape_type == 13:  # Picture
                        try:
                            image = shape.image
                            image_data = image.blob
                            if len(image_data) > 5000:
                                result.images.append(ExtractedImage(
                                    image_bytes=image_data,
                                    page_number=slide_num,
                                    image_format=image.content_type.split("/")[-1] if image.content_type else "png",
                                ))
                        except Exception as e:
                            logger.warning(f"Failed to extract PPTX image: {e}")

                if slide_text_parts:
                    result.text_blocks.append(TextBlock(
                        content="\n".join(slide_text_parts),
                        page_number=slide_num,
                        section_title=slide_text_parts[0][:100] if slide_text_parts else None,
                        block_type="text",
                    ))

                # --- Extract notes ---
                if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                    notes = slide.notes_slide.notes_text_frame.text.strip()
                    if notes:
                        result.text_blocks.append(TextBlock(
                            content=f"[Speaker Notes] {notes}",
                            page_number=slide_num,
                            section_title="Speaker Notes",
                            block_type="text",
                        ))

            result.metadata = {"type": "pptx", "slide_count": len(prs.slides)}

        except Exception as e:
            logger.error(f"Error processing PPTX: {e}")
            raise

        return result

    async def _process_txt(self, file_path: Path) -> ProcessedDocument:
        """Read plain text file."""
        result = ProcessedDocument()

        try:
            text = file_path.read_text(encoding="utf-8", errors="replace")
            if text.strip():
                # Split by double newlines to create blocks
                paragraphs = text.split("\n\n")
                for i, para in enumerate(paragraphs):
                    if para.strip():
                        result.text_blocks.append(TextBlock(
                            content=para.strip(),
                            page_number=1,
                            section_title=None,
                            block_type="text",
                        ))
            result.page_count = 1
            result.metadata = {"type": "txt"}

        except Exception as e:
            logger.error(f"Error processing TXT: {e}")
            raise

        return result

    async def _process_image(self, file_path: Path) -> ProcessedDocument:
        """Process a standalone image file."""
        result = ProcessedDocument()

        try:
            image_bytes = file_path.read_bytes()
            result.images.append(ExtractedImage(
                image_bytes=image_bytes,
                page_number=1,
                image_format=file_path.suffix.lstrip("."),
            ))
            result.page_count = 1
            result.metadata = {"type": "image"}

        except Exception as e:
            logger.error(f"Error processing image: {e}")
            raise

        return result
