"""DocOS Backend - FastAPI Application Entry Point"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .api.routes import api_router
from .core.config import get_settings
from .core.logging import setup_logging, get_logger
from .providers import get_gemini_provider

# Setup
setup_logging()
logger = get_logger("main")

app = FastAPI(
    title="DocOS - AI-Native PDF Editor",
    version="1.0.0",
    description="AI-powered document scene graph editor with layered reconstruction"
)

# CORS - allow all origins for Colab/ngrok access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all API routes
app.include_router(api_router)


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    settings = get_settings()
    gemini = get_gemini_provider()
    return {
        "status": "ok",
        "version": "1.0.0",
        "demo_mode": settings.demo_mode,
        "gemini_available": gemini.is_available(),
        "storage_root": str(settings.storage_root),
        "gemini_keys_count": len(settings.gemini_keys),
    }


@app.on_event("startup")
async def startup():
    """Application startup."""
    settings = get_settings()
    logger.info(f"DocOS Backend starting...")
    logger.info(f"Storage root: {settings.storage_root}")
    logger.info(f"Demo mode: {settings.demo_mode}")
    logger.info(f"Gemini keys: {len(settings.gemini_keys)}")

    # Ensure storage directories exist
    _ = settings.storage_path
    _ = settings.uploads_path
    _ = settings.projects_path
    _ = settings.exports_path
    _ = settings.training_data_path

    logger.info("DocOS Backend ready!")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
