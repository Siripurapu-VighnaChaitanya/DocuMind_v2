"""
DocuMind AI — Image Understanding Service
Uses Gemini Vision to analyze images extracted from documents.
"""

import base64
import logging
from tenacity import retry, wait_exponential, stop_after_attempt

from app.config import get_settings
from app.services.document_processor import ExtractedImage
from app.utils.text_splitter import TextBlock

logger = logging.getLogger(__name__)
settings = get_settings()


class ImageService:
    """Analyzes images using Google Gemini Vision."""

    def __init__(self):
        self._model = None

    def _get_model(self):
        """Lazy-initialize the Gemini model."""
        if self._model is None:
            from langchain_google_genai import ChatGoogleGenerativeAI
            self._model = ChatGoogleGenerativeAI(
                model="gemini-2.5-flash-lite",
                google_api_key=settings.GOOGLE_API_KEY,
                temperature=0.3,
            )
        return self._model

    async def analyze_image(self, image: ExtractedImage) -> str:
        """
        Analyze a single image using Gemini Vision.

        Args:
            image: ExtractedImage with image bytes.

        Returns:
            Detailed text description of the image content.
        """
        try:
            model = self._get_model()

            # Encode image to base64
            b64_image = base64.b64encode(image.image_bytes).decode("utf-8")
            mime_type = f"image/{image.image_format}"
            if image.image_format == "jpg":
                mime_type = "image/jpeg"

            # Create multimodal message
            from langchain_core.messages import HumanMessage

            message = HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": (
                            "Analyze this image in detail. Describe:\n"
                            "1. What type of visual this is (diagram, chart, graph, "
                            "flowchart, screenshot, table, photo, architecture diagram, etc.)\n"
                            "2. The main content and data shown\n"
                            "3. Key labels, text, or annotations visible\n"
                            "4. Any relationships, trends, or patterns\n"
                            "5. The overall meaning or purpose of this visual\n\n"
                            "Provide a comprehensive description that would help someone "
                            "understand this image without seeing it."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{b64_image}"
                        },
                    },
                ]
            )

            @retry(wait=wait_exponential(multiplier=2, min=4, max=60), stop=stop_after_attempt(5), reraise=True)
            async def _invoke_with_retry():
                return await model.ainvoke([message])

            response = await _invoke_with_retry()
            description = response.content

            if description:
                logger.info(f"Image analyzed successfully (page {image.page_number})")
                return description

        except Exception as e:
            logger.error(f"Image analysis failed: {e}")

        return "Image could not be analyzed."

    async def analyze_images(self, images: list[ExtractedImage]) -> list[TextBlock]:
        """
        Analyze all extracted images and return text blocks with descriptions.

        Args:
            images: List of ExtractedImage objects.

        Returns:
            List of TextBlock objects with image descriptions.
        """
        if not images:
            return []

        if not settings.GOOGLE_API_KEY:
            logger.warning("No Google API key configured. Skipping image analysis.")
            return []

        text_blocks = []
        for i, image in enumerate(images):
            logger.info(f"Analyzing image {i + 1}/{len(images)}")

            description = await self.analyze_image(image)
            image.description = description

            text_blocks.append(TextBlock(
                content=f"[Image Description] {description}",
                page_number=image.page_number,
                section_title="Image Analysis",
                block_type="image_description",
            ))

        logger.info(f"Analyzed {len(text_blocks)} images successfully")
        return text_blocks
