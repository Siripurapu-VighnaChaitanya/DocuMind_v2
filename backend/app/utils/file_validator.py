"""
DocuMind AI — File Validation Utilities
Validates uploaded files for type, size, and sanitizes filenames.
"""

import os
import re
import uuid
from pathlib import Path
from fastapi import UploadFile, HTTPException, status
from app.config import get_settings


settings = get_settings()


def validate_file(file: UploadFile) -> None:
    """
    Validate an uploaded file for type and size.
    Raises HTTPException if validation fails.
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No filename provided."
        )

    # Check file extension
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' is not supported. "
                   f"Allowed: {', '.join(sorted(settings.ALLOWED_EXTENSIONS))}"
        )

    # Check file size (read content-length header if available)
    if file.size and file.size > settings.max_file_size_bytes:
        max_mb = settings.MAX_FILE_SIZE_MB
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds the maximum limit of {max_mb}MB."
        )


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing special characters
    and prepending a UUID for uniqueness.
    """
    # Get extension
    ext = Path(filename).suffix.lower()
    # Clean the stem
    stem = Path(filename).stem
    stem = re.sub(r'[^\w\s-]', '', stem)  # Remove special chars
    stem = re.sub(r'\s+', '_', stem.strip())  # Replace spaces with underscores
    stem = stem[:100]  # Limit length

    # Generate unique filename
    unique_id = uuid.uuid4().hex[:8]
    return f"{unique_id}_{stem}{ext}"


def get_file_type(filename: str) -> str:
    """Get the file type category from filename."""
    ext = Path(filename).suffix.lower()
    type_map = {
        ".pdf": "pdf",
        ".docx": "docx",
        ".pptx": "pptx",
        ".txt": "txt",
        ".png": "image",
        ".jpg": "image",
        ".jpeg": "image",
    }
    return type_map.get(ext, "unknown")
