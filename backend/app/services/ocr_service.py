"""
DocuMind AI — OCR Service
Detects scanned PDF pages and extracts text using Tesseract OCR.
"""

import logging
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image
import io

from app.utils.text_splitter import TextBlock

logger = logging.getLogger(__name__)

# Check if Tesseract is available
TESSERACT_AVAILABLE = False
try:
    import pytesseract
    # Try to get tesseract version to verify installation
    pytesseract.get_tesseract_version()
    TESSERACT_AVAILABLE = True
    logger.info("Tesseract OCR is available.")
except Exception:
    logger.warning(
        "Tesseract OCR is not installed or not in PATH. "
        "OCR features will be disabled. "
        "Install Tesseract: https://github.com/tesseract-ocr/tesseract"
    )


class OCRService:
    """Handles OCR for scanned PDF pages."""

    # Minimum text length to consider a page as "has text"
    MIN_TEXT_LENGTH = 50

    # Minimum image area ratio to consider a page as "scanned"
    MIN_IMAGE_AREA_RATIO = 0.5

    def is_available(self) -> bool:
        """Check if Tesseract OCR is installed and available."""
        return TESSERACT_AVAILABLE

    def is_scanned_page(self, page: fitz.Page) -> bool:
        """
        Detect if a PDF page is likely a scanned image.
        A scanned page typically has very little text but large images.
        """
        text = page.get_text("text").strip()
        has_minimal_text = len(text) < self.MIN_TEXT_LENGTH

        if not has_minimal_text:
            return False

        # Check if page has large images
        image_list = page.get_images(full=True)
        if not image_list:
            return False

        # Check if images cover a significant portion of the page
        page_area = page.rect.width * page.rect.height
        total_image_area = 0

        for img_info in image_list:
            try:
                xref = img_info[0]
                base_image = fitz.Pixmap(page.parent, xref)
                img_area = base_image.width * base_image.height
                total_image_area += img_area
                base_image = None  # Release
            except Exception:
                continue

        ratio = total_image_area / page_area if page_area > 0 else 0
        return ratio > self.MIN_IMAGE_AREA_RATIO

    async def extract_text_from_page(self, page: fitz.Page, page_number: int) -> TextBlock | None:
        """
        Run OCR on a single PDF page.

        Args:
            page: PyMuPDF page object.
            page_number: 1-indexed page number.

        Returns:
            TextBlock with OCR-extracted text, or None if OCR fails.
        """
        if not TESSERACT_AVAILABLE:
            return None

        try:
            # Render page to image at 300 DPI for good OCR quality
            mat = fitz.Matrix(300 / 72, 300 / 72)  # 300 DPI
            pix = page.get_pixmap(matrix=mat)

            # Convert to PIL Image
            img_data = pix.tobytes("png")
            image = Image.open(io.BytesIO(img_data))

            # Convert to grayscale for better OCR accuracy
            image = image.convert("L")

            # Run OCR
            text = pytesseract.image_to_string(image, lang="eng")

            if text and text.strip():
                return TextBlock(
                    content=text.strip(),
                    page_number=page_number,
                    section_title="[OCR Extracted]",
                    block_type="text",
                )

        except Exception as e:
            logger.error(f"OCR failed for page {page_number}: {e}")

        return None

    async def process_scanned_pdf(
        self,
        file_path: Path,
        existing_text_blocks: list[TextBlock]
    ) -> list[TextBlock]:
        """
        Scan a PDF for pages that need OCR and extract text.

        Args:
            file_path: Path to the PDF file.
            existing_text_blocks: Already extracted text blocks.

        Returns:
            Updated list of text blocks with OCR results merged in.
        """
        if not TESSERACT_AVAILABLE:
            logger.info("Skipping OCR: Tesseract not available")
            return existing_text_blocks

        try:
            doc = fitz.open(str(file_path))

            # Find pages that already have text
            pages_with_text = set()
            for block in existing_text_blocks:
                if block.page_number and len(block.content) > self.MIN_TEXT_LENGTH:
                    pages_with_text.add(block.page_number)

            # Run OCR on pages without adequate text
            ocr_blocks = []
            for page_num in range(len(doc)):
                page_number = page_num + 1

                if page_number in pages_with_text:
                    continue

                page = doc[page_num]
                if self.is_scanned_page(page):
                    logger.info(f"Running OCR on scanned page {page_number}")
                    block = await self.extract_text_from_page(page, page_number)
                    if block:
                        ocr_blocks.append(block)

            doc.close()

            # Merge OCR blocks with existing blocks
            all_blocks = existing_text_blocks + ocr_blocks
            all_blocks.sort(key=lambda b: b.page_number or 0)

            if ocr_blocks:
                logger.info(f"OCR extracted text from {len(ocr_blocks)} scanned pages")

            return all_blocks

        except Exception as e:
            logger.error(f"OCR processing failed: {e}")
            return existing_text_blocks
