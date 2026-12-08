"""
DocuMind AI — FastAPI Application Entry Point
Main application setup with CORS, lifespan events, and router registration.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db

# Import models to register them with SQLAlchemy
from app.models.document import Document, DocumentChunk  # noqa: F401
from app.models.chat import Chat, Message  # noqa: F401

# Import routers
from app.routers import documents, chat, study

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Startup
    logger.info("🚀 Starting DocuMind AI...")
    logger.info(f"   Model: {settings.LLM_MODEL}")
    logger.info(f"   Embeddings: {settings.EMBEDDING_MODEL}")
    logger.info(f"   Upload Dir: {settings.upload_path}")
    logger.info(f"   Vector DB: {settings.vector_db_path}")
    logger.info(f"   Database: {settings.database_path}")

    # Initialize database tables
    await init_db()
    logger.info("✅ Database initialized")

    # Create required directories
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.vector_db_path.mkdir(parents=True, exist_ok=True)
    settings.database_path.mkdir(parents=True, exist_ok=True)
    logger.info("✅ Directories ready")

    if not settings.GOOGLE_API_KEY or settings.GOOGLE_API_KEY == "your_google_api_key_here":
        logger.warning("⚠️  GOOGLE_API_KEY not configured! Set it in your .env file.")
    else:
        logger.info("✅ Google API key configured")

    if not settings.GROQ_API_KEY or settings.GROQ_API_KEY == "your_groq_api_key_here":
        logger.warning("⚠️  GROQ_API_KEY not configured! Set it in your .env file.")
    else:
        logger.info("✅ Groq API key configured")

    logger.info("🟢 DocuMind AI is ready!")

    yield

    # Shutdown
    logger.info("👋 Shutting down DocuMind AI...")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description="AI-powered Document Intelligence — Chat with your documents",
    lifespan=lifespan,
)

# CORS middleware — allow frontend from any origin (for Vercel + Render deployment)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Chat-Id"],
)

# Register routers
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(study.router)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "name": settings.APP_TITLE,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "model": settings.LLM_MODEL,
        "embedding_model": settings.EMBEDDING_MODEL,
        "api_key_configured": bool(
            settings.GROQ_API_KEY and
            settings.GROQ_API_KEY != "your_groq_api_key_here"
        ),
    }
