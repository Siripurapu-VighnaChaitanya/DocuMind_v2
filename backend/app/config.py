"""
DocuMind AI — Application Configuration
Loads settings from .env file using Pydantic Settings.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # --- API Keys ---
    GOOGLE_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    # --- Model Configuration ---
    LLM_MODEL: str = "openai/gpt-oss-20b"
    EMBEDDING_MODEL: str = "models/gemini-embedding-2"

    # --- Chunking ---
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200

    # --- File Upload ---
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: set[str] = {
        ".pdf", ".docx", ".pptx", ".txt",
        ".png", ".jpg", ".jpeg"
    }

    # --- Paths (relative to backend/) ---
    UPLOAD_DIR: str = "uploads"
    VECTOR_DB_DIR: str = "vector_db"
    DATABASE_DIR: str = "database"

    # --- App ---
    APP_TITLE: str = "DocuMind AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def base_dir(self) -> Path:
        """Base directory of the backend project."""
        return Path(__file__).resolve().parent.parent

    @property
    def upload_path(self) -> Path:
        path = self.base_dir / self.UPLOAD_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def vector_db_path(self) -> Path:
        path = self.base_dir / self.VECTOR_DB_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def database_path(self) -> Path:
        path = self.base_dir / self.DATABASE_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def database_url(self) -> str:
        db_file = self.database_path / "documind.db"
        return f"sqlite+aiosqlite:///{db_file}"

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
